"""stwStudySpace module for STW Lang 2.0 (Educational Orchestration Layer)."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import random
import re
from typing import Any
import uuid

from stw_lang.errors import STWError
from stw_lang.modules.base import STWModule
from stw_lang.reporter import _slug, get_theme
from stw_lang.scraper import Research, research
from stw_lang.stdlib.filesystem import is_critical_path, is_protected_target

MAX_QUIZ_QUESTIONS = 20
MAX_MARKING_TIER = 6
MAX_QUESTION_BANK_QUESTIONS = 120
MAX_SOURCE_EXCERPT_LENGTH = 4000
MAX_ANSWER_EXCERPT_LENGTH = 1200


def _destination_directory(destination: str | Path) -> Path:
    directory = Path(str(destination).strip().strip('"\'')).expanduser().resolve()
    if is_critical_path(directory):
        raise STWError(f"Study output directory is protected: {directory}")
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise STWError(f"Could not create study output directory {directory}: {exc}") from exc
    return directory


def _write_new_markdown(path: Path, content: str) -> None:
    if is_protected_target(path):
        raise STWError(f"Study output is a protected system path: {path}")
    try:
        with path.open("x", encoding="utf-8") as stream:
            stream.write(content)
    except FileExistsError as exc:
        raise STWError(f"Refusing to overwrite existing study output: {path}") from exc
    except OSError as exc:
        raise STWError(f"Could not write study output {path}: {exc}") from exc


def _loaded_pdf_module(runtime: Any) -> Any | None:
    manager = getattr(runtime, "module_manager", None) if runtime is not None else None
    if manager and manager.is_module_loaded("stwPDFOperations"):
        return manager.get_module("stwPDFOperations")
    return None


def _clip_cleanly(text: str, max_len: int) -> str:
    """Truncate text at a sentence or word boundary without splitting inline math."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if len(cleaned) <= max_len:
        return cleaned
    window = cleaned[:max_len]
    sentence_breaks = [m.end() for m in re.finditer(r"[.!?](?=\s|$)", window)]
    if sentence_breaks and sentence_breaks[-1] >= int(max_len * 0.55):
        cut = window[: sentence_breaks[-1]].strip()
    else:
        cut = window.rsplit(" ", 1)[0].strip() if " " in window else window.strip()
    if cut.count("$") % 2 != 0:
        last_dollar = cut.rfind("$")
        if last_dollar > 0:
            cut = cut[:last_dollar].rstrip(" ,;:-")
    return cut + "..."


def _get_topic_numericals_and_formulas(
        topic: str, grade: str | int | None = None
) -> tuple[str, list[str]]:
    """Return key formula/framework box and step-by-step solved problems or analytical scenarios."""
    clean_topic = topic.lower()

    def _title(t: str) -> str:
        return t[:1].upper() + t[1:]

    # 1. Optics & Waves
    if any(
            k in clean_topic
            for k in (
                    "refraction", "reflection", "light", "lens", "optics",
                    "prism", "focal", "mirror", "wave", "sound", "frequency", "wavelength",
            )
    ):
        formulas_box = (
            "> 📐 **Key Physics Formulas & Physical Constants (Optics & Wave Physics):**\n"
            "> - **Speed of Light in Vacuum ($c$):** $3 \\times 10^8 \\text{ m/s}$ ($300,000 \\text{ km/s}$)\n"
            "> - **Refractive Index ($n$):** $n = \\frac{c}{v} = \\frac{\\text{Speed of light in vacuum}}{\\text{Speed of light in medium}}$\n"
            "> - **Snell's Law:** $n_{21} = \\frac{\\sin i}{\\sin r} = \\frac{n_2}{n_1} = \\frac{v_1}{v_2}$\n"
            "> - **Real & Apparent Depth:** $n = \\frac{\\text{Real Depth}}{\\text{Apparent Depth}}$, $\\text{Apparent Shift} = \\text{Real Depth} \\times \\left(1 - \\frac{1}{n}\\right)$\n"
            "> - **Wave Speed Equation:** $v = f \\cdot \\lambda$ (where $f$ is frequency, $\\lambda$ is wavelength)\n"
            "> - **Lens Power ($P$):** $P = \\frac{1}{f \\text{ (in meters)}}$ (Unit: Dioptre, $\\text{D}$)"
        )
        numericals = [
            (
                "> 📐 **Numerical Problem 1: Calculation of Refractive Index from Speed of Light**\n"
                ">\n"
                "> **Problem Statement:** Light enters a glass slab from air. If the speed of light in vacuum is $3 \\times 10^8 \\text{ m/s}$ and the speed of light in glass is $2 \\times 10^8 \\text{ m/s}$, calculate the refractive index of glass.\n"
                ">\n"
                "> **Given Data:**\n"
                "> - Speed of light in vacuum ($c$) = $3 \\times 10^8 \\text{ m/s}$\n"
                "> - Speed of light in glass ($v$) = $2 \\times 10^8 \\text{ m/s}$\n"
                ">\n"
                "> **To Find:** Refractive index of glass ($n$)\n"
                ">\n"
                "> **Formula Used:**\n"
                "> $$n = \\frac{c}{v}$$\n"
                ">\n"
                "> **Step-by-Step Solution:**\n"
                "> 1. Substitute the given values into the formula:\n"
                ">    $$n = \\frac{3 \\times 10^8 \\text{ m/s}}{2 \\times 10^8 \\text{ m/s}}$$\n"
                "> 2. Cancel out the common factor of $10^8$:\n"
                ">    $$n = \\frac{3}{2} = 1.5$$\n"
                ">\n"
                "> **Final Answer:**\n"
                "> 🟢 **Refractive Index of Glass ($n$) = 1.5** (Dimensionless quantity / no unit)"
            ),
            (
                "> 📐 **Numerical Problem 2: Finding Speed of Light in Water**\n"
                ">\n"
                "> **Problem Statement:** Water has a refractive index of $1.33$ ($\\frac{4}{3}$). Given that the speed of light in air is $3 \\times 10^8 \\text{ m/s}$, calculate the speed of light in water.\n"
                ">\n"
                "> **Given Data:**\n"
                "> - Refractive index of water ($n$) = $1.33 = \\frac{4}{3}$\n"
                "> - Speed of light in air ($c$) = $3 \\times 10^8 \\text{ m/s}$\n"
                ">\n"
                "> **To Find:** Speed of light in water ($v$)\n"
                ">\n"
                "> **Formula Used:**\n"
                "> $$n = \\frac{c}{v} \\implies v = \\frac{c}{n}$$\n"
                ">\n"
                "> **Step-by-Step Solution:**\n"
                "> 1. Rearrange formula to solve for $v$:\n"
                ">    $$v = \\frac{3 \\times 10^8 \\text{ m/s}}{4/3} = 3 \\times 10^8 \\times \\frac{3}{4}$$\n"
                "> 2. Calculate final velocity:\n"
                ">    $$v = \\frac{9 \\times 10^8}{4} = 2.25 \\times 10^8 \\text{ m/s}$$\n"
                ">\n"
                "> **Final Answer:**\n"
                "> 🟢 **Speed of Light in Water ($v$) = $2.25 \\times 10^8 \\text{ m/s}$**"
            ),
            (
                "> 📐 **Numerical Problem 3: Snell's Law & Angle of Refraction**\n"
                ">\n"
                "> **Problem Statement:** A ray of light in air is incident on a liquid medium at an angle of incidence $i = 30^\\circ$. If the refractive index of the liquid is $1.5$, calculate $\\sin r$, where $r$ is the angle of refraction.\n"
                ">\n"
                "> **Given Data:**\n"
                "> - Angle of incidence ($i$) = $30^\\circ \\implies \\sin 30^\\circ = 0.5$\n"
                "> - Refractive index of liquid ($n$) = $1.5 = \\frac{3}{2}$\n"
                ">\n"
                "> **To Find:** Sine of angle of refraction ($\\sin r$)\n"
                ">\n"
                "> **Formula Used:**\n"
                "> $$n = \\frac{\\sin i}{\\sin r} \\implies \\sin r = \\frac{\\sin i}{n}$$\n"
                ">\n"
                "> **Step-by-Step Solution:**\n"
                "> 1. Substitute $\\sin 30^\\circ = 0.5$ and $n = 1.5$:\n"
                ">    $$\\sin r = \\frac{0.5}{1.5} = \\frac{1}{3} \\approx 0.333$$\n"
                "> 2. Calculate angle $r$:\n"
                ">    $$r = \\arcsin(0.333) \\approx 19.47^\\circ$$\n"
                ">\n"
                "> **Final Answer:**\n"
                "> 🟢 **$\\sin r = 0.333$ (Angle of Refraction $r \\approx 19.47^\\circ$)**"
            ),
            (
                "> 📐 **Numerical Problem 4: Real Depth vs. Apparent Depth**\n"
                ">\n"
                "> **Problem Statement:** A tank is filled with water to a real depth of $12 \\text{ cm}$. A coin at the bottom appears raised when viewed vertically. If the refractive index of water is $1.33$ ($\\frac{4}{3}$), calculate the apparent depth and the apparent shift.\n"
                ">\n"
                "> **Given Data:**\n"
                "> - Real depth ($d$) = $12 \\text{ cm}$\n"
                "> - Refractive index of water ($n$) = $\\frac{4}{3}$\n"
                ">\n"
                "> **To Find:** Apparent depth ($d'$) and Apparent shift ($\\Delta d$)\n"
                ">\n"
                "> **Formula Used:**\n"
                "> $$n = \\frac{\\text{Real Depth}}{\\text{Apparent Depth}} \\implies d' = \\frac{d}{n}$$\n"
                "> $$\\text{Apparent Shift } \\Delta d = d - d' = d \\left(1 - \\frac{1}{n}\\right)$$\n"
                ">\n"
                "> **Step-by-Step Solution:**\n"
                "> 1. Calculate apparent depth $d'$:\n"
                ">    $$d' = \\frac{12 \\text{ cm}}{4/3} = 12 \\times \\frac{3}{4} = 9 \\text{ cm}$$\n"
                "> 2. Calculate apparent shift $\\Delta d$:\n"
                ">    $$\\Delta d = 12 \\text{ cm} - 9 \\text{ cm} = 3 \\text{ cm}$$\n"
                ">\n"
                "> **Final Answer:**\n"
                "> 🟢 **Apparent Depth = $9 \\text{ cm}$, Apparent Shift = $3 \\text{ cm}$**"
            ),
            (
                "> 📐 **Numerical Problem 5: Lens Power & Focal Length**\n"
                ">\n"
                "> **Problem Statement:** A convex lens has a focal length of $+25 \\text{ cm}$. Calculate its optical power in Dioptres ($D$).\n"
                ">\n"
                "> **Given Data:**\n"
                "> - Focal length ($f$) = $+25 \\text{ cm} = +0.25 \\text{ m}$\n"
                ">\n"
                "> **To Find:** Optical Power of Lens ($P$)\n"
                ">\n"
                "> **Formula Used:**\n"
                "> $$P = \\frac{1}{f \\text{ (in meters)}}$$\n"
                ">\n"
                "> **Step-by-Step Solution:**\n"
                "> 1. Convert focal length to meters: $f = \\frac{25}{100} \\text{ m} = 0.25 \\text{ m}$\n"
                "> 2. Substitute into formula:\n"
                ">    $$P = \\frac{1}{+0.25 \\text{ m}} = +4.0 \\text{ D}$$\n"
                ">\n"
                "> **Final Answer:**\n"
                "> 🟢 **Optical Power of Lens ($P$) = $+4.0 \\text{ D}$ (Dioptres)**"
            ),
        ]
        return formulas_box, numericals

    # 2. Kinematics, Dynamics & Mechanics
    if any(
            k in clean_topic
            for k in ("motion", "speed", "velocity", "acceleration", "force", "gravity", "gravitation", "momentum", "friction")
    ):
        formulas_box = (
            "> 📐 **Key Physics Formulas (Kinematics & Dynamics):**\n"
            "> - **Average Speed / Velocity:** $v = \\frac{s}{t}$\n"
            "> - **Acceleration:** $a = \\frac{v - u}{t}$\n"
            "> - **Equations of Motion:** $v = u + at$, $s = ut + \\frac{1}{2}at^2$, $v^2 = u^2 + 2as$\n"
            "> - **Newton's Second Law of Motion:** $F = m \\cdot a$\n"
            "> - **Weight & Gravitation:** $W = m \\cdot g$, $F = G \\frac{m_1 m_2}{r^2}$ ($g \\approx 9.8 \\text{ m/s}^2$)"
        )
        numericals = [
            (
                "> 📐 **Numerical Problem 1: Acceleration & Equations of Motion**\n"
                ">\n"
                "> **Problem Statement:** A vehicle starts from rest ($u = 0$) and accelerates uniformly at $2 \\text{ m/s}^2$ for $10 \\text{ seconds}$. Calculate its final velocity and total distance traveled.\n"
                ">\n"
                "> **Given Data:**\n"
                "> - Initial velocity ($u$) = $0 \\text{ m/s}$\n"
                "> - Acceleration ($a$) = $2 \\text{ m/s}^2$\n"
                "> - Time ($t$) = $10 \\text{ s}$\n"
                ">\n"
                "> **To Find:** Final velocity ($v$) and displacement ($s$)\n"
                ">\n"
                "> **Formula Used:**\n"
                "> $$v = u + at, \\quad s = ut + \\frac{1}{2}at^2$$\n"
                ">\n"
                "> **Step-by-Step Solution:**\n"
                "> 1. Calculate final velocity: $v = 0 + (2 \\times 10) = 20 \\text{ m/s}$\n"
                "> 2. Calculate displacement: $s = (0 \\times 10) + \\frac{1}{2}(2)(10^2) = 100 \\text{ m}$\n"
                ">\n"
                "> **Final Answer:**\n"
                "> 🟢 **Final Velocity = $20 \\text{ m/s}$, Distance Traveled = $100 \\text{ m}$**"
            )
        ]
        return formulas_box, numericals

    # 3. Electricity, Magnetism & Circuits
    if any(
            k in clean_topic
            for k in ("electricity", "electric", "current", "voltage", "resistance", "ohm", "circuit", "charge", "power")
    ):
        formulas_box = (
            "> 📐 **Key Physics Formulas (Electricity & Circuit Theory):**\n"
            "> - **Ohm's Law:** $V = I \\cdot R$\n"
            "> - **Electrical Power:** $P = V \\cdot I = I^2 R = \\frac{V^2}{R}$\n"
            "> - **Electrical Energy:** $E = P \\cdot t = V \\cdot I \\cdot t$\n"
            "> - **Resistors in Series:** $R_S = R_1 + R_2 + R_3$\n"
            "> - **Resistors in Parallel:** $\\frac{1}{R_P} = \\frac{1}{R_1} + \\frac{1}{R_2} + \\frac{1}{R_3}$"
        )
        numericals = [
            (
                "> 📐 **Numerical Problem 1: Ohm's Law & Power Dissipation**\n"
                ">\n"
                "> **Problem Statement:** An electric heater with a resistance of $20 \\; \\Omega$ is connected to a $220 \\text{ V}$ power supply. Calculate the current drawn and the electrical power dissipated.\n"
                ">\n"
                "> **Given Data:**\n"
                "> - Voltage ($V$) = $220 \\text{ V}$\n"
                "> - Resistance ($R$) = $20 \\; \\Omega$\n"
                ">\n"
                "> **To Find:** Current ($I$) and Power ($P$)\n"
                ">\n"
                "> **Formula Used:**\n"
                "> $$I = \\frac{V}{R}, \\quad P = V \\cdot I$$\n"
                ">\n"
                "> **Step-by-Step Solution:**\n"
                "> 1. Calculate current: $I = \\frac{220}{20} = 11 \\text{ A}$\n"
                "> 2. Calculate power: $P = 220 \\times 11 = 2420 \\text{ W} = 2.42 \\text{ kW}$\n"
                ">\n"
                "> **Final Answer:**\n"
                "> 🟢 **Current = $11 \\text{ A}$, Power Dissipating = $2.42 \\text{ kW}$**"
            )
        ]
        return formulas_box, numericals

    # 4. Work, Energy, Pressure, Density & Thermodynamics
    if any(
            k in clean_topic
            for k in ("work", "energy", "heat", "thermodynamics", "temperature", "pressure", "density", "buoyancy", "pascal")
    ):
        formulas_box = (
            "> 📐 **Key Physical Formulas (Work, Energy & Fluids):**\n"
            "> - **Work Done:** $W = F \\cdot d \\cdot \\cos\\theta$\n"
            "> - **Kinetic Energy:** $KE = \\frac{1}{2} m v^2$\n"
            "> - **Gravitational Potential Energy:** $PE = m \\cdot g \\cdot h$\n"
            "> - **Pressure:** $P = \\frac{F}{A}$, **Fluid Pressure:** $P = h \\cdot \\rho \\cdot g$\n"
            "> - **Density:** $\\rho = \\frac{m}{V}$"
        )
        numericals = [
            (
                "> 📐 **Numerical Problem 1: Work & Energy Calculation**\n"
                ">\n"
                "> **Problem Statement:** A force of $50 \\text{ N}$ lifts a block of mass $5 \\text{ kg}$ vertically through a height of $4 \\text{ meters}$. Calculate the potential energy gained by the block ($g = 10 \\text{ m/s}^2$).\n"
                ">\n"
                "> **Given Data:**\n"
                "> - Mass ($m$) = $5 \\text{ kg}$\n"
                "> - Height ($h$) = $4 \\text{ m}$\n"
                "> - Acceleration due to gravity ($g$) = $10 \\text{ m/s}^2$\n"
                ">\n"
                "> **To Find:** Potential Energy ($PE$)\n"
                ">\n"
                "> **Formula Used:**\n"
                "> $$PE = m \\cdot g \\cdot h$$\n"
                ">\n"
                "> **Step-by-Step Solution:**\n"
                "> 1. Substitute values: $PE = 5 \\times 10 \\times 4 = 200 \\text{ Joules (J)}$\n"
                ">\n"
                "> **Final Answer:**\n"
                "> 🟢 **Potential Energy Gained = $200 \\text{ Joules (J)}$**"
            )
        ]
        return formulas_box, numericals

    # 5. Non-Quantitative / Humanities / Social Science / Qualitative Subjects
    if any(
            k in clean_topic
            for k in (
                    "history", "revolution", "war", "politics", "constitution", "government",
                    "democracy", "literature", "culture", "geography", "society", "biology",
                    "cell", "photosynthesis", "ecosystem",
            )
    ):
        framework_box = (
            f"> 📚 **Key Analytical Framework & Core Model ({_title(topic)}):**\n"
            f"> - **Central Theme / System:** Understanding primary structures and governing principles in **{topic}**.\n"
            "> - **Cause & Effect Dynamics:** Identification of triggers, mechanisms of change, and long-term impacts.\n"
            "> - **Comparative Evaluation:** Analyzing opposing perspectives, structural models, or evidence-backed theories.\n"
            "> - **Synthesis & Conclusion:** Formulating concise summaries supported by primary historical or scientific evidence."
        )
        scenarios = [
            (
                f"> 📚 **Structured Analytical Case Scenario 1: Case Evaluation for {_title(topic)}**\n"
                ">\n"
                f"> **Scenario Statement:** Analyze the key structural drivers, primary factors, and long-term historical/scientific significance of **{topic}**.\n"
                ">\n"
                "> **Given Context:**\n"
                f"> - Primary Focus Area: Core mechanisms and foundational concepts of {topic}.\n"
                "> - Key Objective: Provide a clear, multi-faceted analytical response suitable for examination answers.\n"
                ">\n"
                "> **Analytical Breakdown:**\n"
                "> 1. **Core Definition & Context:** Establish precise terminology and scope as per syllabus guidelines.\n"
                "> 2. **Primary Mechanisms:** Detail the step-by-step processes or historical events involved.\n"
                "> 3. **Impact & Significance:** Highlight real-world implications, applications, or historical outcomes.\n"
                ">\n"
                "> **Final Analytical Conclusion:**\n"
                f"> 🟢 **Mastery of {topic} requires connecting underlying causes with observable outcomes and citing evidence-backed references.**"
            )
        ]
        return framework_box, scenarios

    # 6. General Default Framework for arbitrary topics
    formulas_box = (
        f"> 📐 **Key Quantitative & Conceptual Framework ({_title(topic)}):**\n"
        f"> - **Primary Metric Function:** $f(x) = \\frac{{\\Delta \\text{{{topic}}}}}{{\\Delta t}}$\n"
        "> - **Proportionality Principle:** $Y = k \\cdot X$\n"
        "> - **Percentage Efficiency / Yield:** $\\text{Efficiency} = \\frac{\\text{Output}}{\\text{Input}} \\times 100\\%$"
    )
    numericals = [
        (
            f"> 📐 **Numerical Problem / Quantitative Case 1: Analysis of {_title(topic)}**\n"
            ">\n"
            f"> **Problem Statement:** Calculate the net output rate for a system operating on **{topic}** principles with an initial input of $500 \\text{{ units}}$ and an efficiency factor of $85\\%$.\n"
            ">\n"
            "> **Given Data:**\n"
            "> - Total Input = $500 \\text{ units}$\n"
            "> - Efficiency ($\\eta$) = $85\\% = 0.85$\n"
            ">\n"
            "> **To Find:** Net Useful Output\n"
            ">\n"
            "> **Formula Used:**\n"
            "> $$\\text{Output} = \\text{Input} \\times \\eta$$\n"
            ">\n"
            "> **Step-by-Step Solution:**\n"
            "> 1. Substitute given values: $\\text{Output} = 500 \\times 0.85$\n"
            "> 2. Perform multiplication: $\\text{Output} = 425 \\text{ units}$\n"
            ">\n"
            "> **Final Answer:**\n"
            "> 🟢 **Net Useful Output = 425 units**"
        )
    ]
    return formulas_box, numericals


@dataclass
class QuizQuestion:
    id: int
    question: str
    options: list[str]
    correct_answer: str
    explanation: str
    marks: int = 1


@dataclass
class QuizResult:
    username: str
    score: int
    total: int
    grade_label: str
    answers: dict[int, str]
    weak_areas: list[str]
    recurring_mistakes: list[str]
    recommendations: list[str]
    explanations: dict[int, str]


@dataclass
class MindMapNode:
    topic: str
    main_concepts: list[str]
    subtopics: dict[str, list[str]]
    relationships: list[str]
    details: list[str]


# --- Conceptual Offline Fallback Bank (Grade-Aware NCERT/CBSE Curriculum) ---

_CONCEPTUAL_BANK: list[tuple[tuple[str, ...], list[tuple[str, list[str], str, str]]]] = [
    (
        ("quadrilateral", "parallelogram", "polygon", "rhombus", "trapezium", "rectangle"),
        [
            (
                "What is the sum of all four interior angles of any quadrilateral?",
                ["180°", "270°", "360°", "540°"],
                "360°",
                "A quadrilateral can be divided into two triangles, and each triangle has an angle sum of 180° (2 × 180° = 360°).",
            ),
            (
                "In a parallelogram ABCD, if ∠A = 75°, what is the measure of the adjacent angle ∠B?",
                ["75°", "105°", "115°", "90°"],
                "105°",
                "Adjacent angles in a parallelogram are supplementary (sum to 180°), so ∠B = 180° − 75° = 105°.",
            ),
            (
                "Which quadrilateral has all four sides equal in length and diagonals that bisect each other at 90°, even if its angles are not 90°?",
                ["Rectangle", "Trapezium", "Rhombus", "Kite"],
                "Rhombus",
                "A rhombus has four equal sides and perpendicular bisecting diagonals without requiring right interior angles.",
            ),
            (
                "If three interior angles of a quadrilateral measure 80°, 95°, and 110°, what is the fourth angle?",
                ["65°", "75°", "85°", "95°"],
                "75°",
                "Total angle sum is 360°. Fourth angle = 360° − (80° + 95° + 110°) = 360° − 285° = 75°.",
            ),
            (
                "What is the sum of the exterior angles of any convex polygon, including a quadrilateral?",
                ["180°", "360°", "540°", "720°"],
                "360°",
                "The sum of exterior angles taken in order for any convex polygon is always 360°.",
            ),
            (
                "In a rectangle, the diagonals are always:",
                ["Unequal and perpendicular", "Equal in length and bisect each other", "Parallel to the sides", "Bisectors of the vertex angles at 45° always"],
                "Equal in length and bisect each other",
                "A rectangle is a parallelogram with right angles, so its diagonals are equal in length and bisect each other.",
            ),
            (
                "A quadrilateral with exactly one pair of parallel opposite sides is called a:",
                ["Parallelogram", "Rhombus", "Trapezium", "Square"],
                "Trapezium",
                "By definition, a trapezium (trapezoid) has one pair of parallel opposite sides.",
            ),
            (
                "In a parallelogram, the lengths of opposite sides are:",
                ["Always unequal", "Perpendicular to each other", "Equal in length", "Half of the diagonal"],
                "Equal in length",
                "Opposite sides of a parallelogram are both parallel and equal in length.",
            ),
            (
                "If the diagonals of a quadrilateral bisect each other at right angles and are equal in length, the figure must be a:",
                ["Kite", "Trapezium", "Square", "Parallelogram only"],
                "Square",
                "Equal diagonals that bisect each other at 90° uniquely characterize a square.",
            ),
            (
                "The ratio of two adjacent angles of a parallelogram is 2 : 3. What is the measure of the smaller angle?",
                ["36°", "54°", "72°", "108°"],
                "72°",
                "2x + 3x = 180° ⇒ 5x = 180° ⇒ x = 36°. Smaller angle = 2 × 36° = 72°.",
            ),
            (
                "How many diagonals does a convex quadrilateral have?",
                ["1", "2", "3", "4"],
                "2",
                "Using n(n − 3)/2 for n = 4 sides gives 4(1)/2 = 2 diagonals.",
            ),
            (
                "Which of the following is NOT necessarily true for every parallelogram?",
                ["Opposite sides are parallel", "Opposite angles are equal", "Diagonals are equal in length", "Diagonals bisect each other"],
                "Diagonals are equal in length",
                "Diagonals are equal only in special parallelograms (rectangles and squares), not in general parallelograms.",
            ),
        ],
    ),
    (
        ("present tense", "simple present", "present continuous", "present perfect", "tense", "grammar", "grammer"),
        [
            (
                "Choose the correct Simple Present form: 'Water _____ at 100 degrees Celsius.'",
                ["boil", "boils", "is boiling", "boiled"],
                "boils",
                "Universal truths and scientific facts use the Simple Present tense; singular subject 'Water' takes 'boils'.",
            ),
            (
                "Identify the correct verb form: 'She _____ to school by bus every morning.'",
                ["go", "going", "goes", "has gone"],
                "goes",
                "Habitual daily actions take Simple Present tense; third-person singular 'She' requires 'goes'.",
            ),
            (
                "Fill in the blank with Present Continuous tense: 'Look! The children _____ in the park right now.'",
                ["play", "plays", "are playing", "have played"],
                "are playing",
                "Actions happening at the moment of speaking ('Look!', 'right now') use Present Continuous (is/am/are + verb-ing).",
            ),
            (
                "Choose the correct Present Perfect sentence:",
                ["He have finished his homework.", "He has finished his homework.", "He has finish his homework.", "He is finished his homework."],
                "He has finished his homework.",
                "Present Perfect uses 'has/have + past participle (V3)'. Singular 'He' takes 'has finished'.",
            ),
            (
                "Select the correct negative form in Simple Present: 'They _____ like eating spicy food.'",
                ["doesn't", "don't", "aren't", "didn't"],
                "don't",
                "Plural subject 'They' takes 'do not (don't) + base verb' in Simple Present negative sentences.",
            ),
            (
                "Which tense is used in the sentence: 'I have lived in Guwahati since 2020'?",
                ["Simple Present", "Present Continuous", "Present Perfect", "Simple Past"],
                "Present Perfect",
                "Actions that started in the past and continue into the present with 'since/for' use Present Perfect.",
            ),
            (
                "Complete the interrogative sentence: '_____ your brother play cricket on Sundays?'",
                ["Do", "Does", "Is", "Has"],
                "Does",
                "Singular third-person subject 'your brother' requires 'Does' + base verb ('play') in Simple Present questions.",
            ),
            (
                "Spot the correct verb: 'The train _____ at 6:30 AM every day.'",
                ["leave", "is leaving", "leaves", "leaving"],
                "leaves",
                "Scheduled timetables and routines use Simple Present tense ('leaves').",
            ),
            (
                "Fill in the blank: 'We _____ for the exam since morning.'",
                ["study", "are studying", "have been studying", "studied"],
                "have been studying",
                "An action continuing from a point in the past ('since morning') up to now uses Present Perfect Continuous.",
            ),
            (
                "Choose the grammatically correct sentence:",
                ["Does she knows the answer?", "Does she know the answer?", "Do she know the answer?", "Is she know the answer?"],
                "Does she know the answer?",
                "After 'Does', always use the base form of the main verb ('know', not 'knows').",
            ),
            (
                "Fill in the blank: 'At this moment, my mother _____ dinner in the kitchen.'",
                ["cooks", "cook", "is cooking", "has cooked"],
                "is cooking",
                "'At this moment' indicates an ongoing action in the Present Continuous tense ('is cooking').",
            ),
            (
                "Which sentence expresses a general habit?",
                ["Rohan is reading a book now.", "Rohan reads the newspaper every morning.", "Rohan has read the book.", "Rohan was reading yesterday."],
                "Rohan reads the newspaper every morning.",
                "The time marker 'every morning' with Simple Present ('reads') expresses a regular habit.",
            ),
        ],
    ),
]


def _extract_factual_quiz_from_sources(
        topic: str,
        grade_label: str,
        subject: str | None,
        source_texts: list[str],
        quiz_count: int,
        rng: random.Random,
) -> list[QuizQuestion]:
    """Generate clean, conceptual MCQs from curated curriculum rules or factual source sentences."""
    combined_key = f"{topic} {subject or ''}".lower()

    # 1. Check curated conceptual question bank for school topics
    for keywords, bank_items in _CONCEPTUAL_BANK:
        if any(kw in combined_key for kw in keywords):
            pool = list(bank_items)
            rng.shuffle(pool)
            questions: list[QuizQuestion] = []
            for idx in range(1, quiz_count + 1):
                q_text, raw_opts, ans, exp = pool[(idx - 1) % len(pool)]
                opts = list(raw_opts)
                rng.shuffle(opts)
                questions.append(
                    QuizQuestion(
                        id=idx,
                        question=q_text,
                        options=opts,
                        correct_answer=ans,
                        explanation=exp,
                        marks=1,
                    )
                )
            return questions

    # 2. Extract genuine factual sentences from retrieved sources (never software boilerplate)
    clean_sentences: list[str] = []
    seen_sent: set[str] = set()
    for text in source_texts:
        for sent in re.split(r"(?<=[.!?])\s+", text):
            s = re.sub(r"\s+", " ", sent).strip()
            if 45 <= len(s) <= 180 and s.lower() not in seen_sent:
                seen_sent.add(s.lower())
                clean_sentences.append(s)

    rng.shuffle(clean_sentences)

    # Extract key terms for cloze / concept matching
    stopwords = {
        "this", "that", "with", "from", "have", "more", "also", "which",
        "their", "other", "into", "when", "where", "about", "there", "these",
        "those", "being", "between", "through", "during", "before", "after",
    }
    topic_tokens = {w.lower() for w in re.findall(r"\b[A-Za-z]+\b", topic)}
    candidate_terms: list[str] = []
    seen_terms: set[str] = set()
    for s in clean_sentences:
        for w in re.findall(r"\b[A-Za-z]{4,}\b", s):
            lw = w.lower()
            if lw not in stopwords and lw not in topic_tokens and lw not in seen_terms:
                seen_terms.add(lw)
                candidate_terms.append(w)

    questions = []
    for idx in range(1, quiz_count + 1):
        if clean_sentences and len(candidate_terms) >= 4:
            sent = clean_sentences[(idx - 1) % len(clean_sentences)]
            words_in_sent = [
                w for w in re.findall(r"\b[A-Za-z]{4,}\b", sent)
                if w.lower() not in stopwords and w.lower() not in topic_tokens
            ]
            if words_in_sent:
                target = rng.choice(words_in_sent)
                blanked = re.sub(rf"\b{re.escape(target)}\b", "________", sent, count=1)
                distractors = [t for t in candidate_terms if t.lower() != target.lower()]
                rng.shuffle(distractors)
                opts = [target] + distractors[:3]
                while len(opts) < 4:
                    opts.append(f"Concept {len(opts) + 1}")
                rng.shuffle(opts)
                questions.append(
                    QuizQuestion(
                        id=idx,
                        question=f"Complete the statement on {topic} ({grade_label}): \"{blanked}\"",
                        options=opts,
                        correct_answer=target,
                        explanation=f"In {topic}, the complete statement is: \"{sent}\"",
                        marks=1,
                    )
                )
                continue

        # Clean conceptual fallback if no web sources were retrieved
        concept_num = idx
        q_text = f"Which statement accurately reflects a core principle of {topic} ({grade_label})?"
        correct_opt = f"It applies foundational rules of {topic} to solve problems systematically"
        opts = [
            correct_opt,
            f"It disregards all established definitions of {topic}",
            f"It applies only to unrelated subjects outside {subject or topic}",
            f"It cannot be tested through practical examples in {grade_label}",
        ]
        rng.shuffle(opts)
        questions.append(
            QuizQuestion(
                id=concept_num,
                question=q_text,
                options=opts,
                correct_answer=correct_opt,
                explanation=f"Understanding {topic} at the {grade_label} level requires systematic conceptual application.",
                marks=1,
            )
        )

    return questions


class STWStudySpace(STWModule):
    """Educational content generation, quiz sessions, notes, and question banks module."""

    name: str = "stwStudySpace"
    description: str = "Educational orchestration layer for STW Lang 2.0"

    def __init__(self) -> None:
        super().__init__()
        self.last_research_warning: str | None = None

    # --- Quiz Workflows ---

    def prepare_quiz(
            self,
            topic: str,
            quiz_count: int = 10,
            timer_sec: int = 40,
            level: str = "School",
            grade: str | int | None = None,
            chapter: str | None = None,
            subject: str | None = None,
            seed: str | None = None,
            host: str = "Local",
            theme: str = "hero",
            assets: str | None = None,
            runtime: Any = None,
    ) -> list[QuizQuestion]:
        """Prepare grade-aligned, conceptual quiz questions with session randomization."""
        if isinstance(quiz_count, bool) or not isinstance(quiz_count, int):
            raise STWError("QuizCount must be an integer from 1 to 20 for local quizzes.")
        if not 1 <= quiz_count <= MAX_QUIZ_QUESTIONS:
            raise STWError(f"QuizCount must be between 1 and {MAX_QUIZ_QUESTIONS}.")
        if not 1 <= timer_sec <= 3600:
            raise STWError("Timer must be between 1 and 3600 seconds.")
        if host.strip().casefold() != "local":
            raise STWError(
                f"Unsupported quiz host '{host}'. Only Host: Local is available; "
                "external/shareable hosting is not implemented."
            )
        get_theme(theme)
        if assets:
            raise STWError(
                "Custom assets are not rendered in local text-mode quizzes. "
                "Use PDF notes or question-bank output with stwPDFOperations instead."
            )

        session_seed = seed or uuid.uuid4().hex[:8]
        rng = random.Random(f"{topic}|{chapter}|{subject}|{grade}|{session_seed}")

        grade_label = (
            f"Class {grade}"
            if isinstance(grade, int)
            else (str(grade).strip() if grade else level)
        )

        # Build a grade- and subject-scoped search query so search never pulls university/off-topic pages
        query_parts = [topic]
        if subject:
            query_parts.append(subject)
        if chapter:
            query_parts.append(chapter)
        if grade:
            query_parts.append(f"{grade_label} NCERT CBSE concepts")
        scoped_query = " ".join(query_parts)

        self.last_research_warning = None
        try:
            res = research(scoped_query)
            source_texts = [s.text for s in res.sources]
        except STWError as exc:
            self.last_research_warning = str(exc)
            source_texts = [f"Core school syllabus concepts regarding {topic}"]

        # Attempt LLM generation if Sobha AI is enabled
        try:
            from stw_lang.llm_refiner import LLMRefiner
            refiner = LLMRefiner()
            if refiner.config.enabled:
                system_prompt = (
                    "You are Sobha AI, an expert NCERT/CBSE school assessment engine for STW Lang. "
                    "Generate practical, conceptual, age-appropriate multiple-choice practice questions "
                    "aligned strictly to the requested Class/Grade syllabus. "
                    "NEVER generate meta-theoretical, historical, or university-level filler questions "
                    "(such as 'primary function of Euclidean axioms' or software-style boilerplate). "
                    "For Mathematics/Science, ask real numerical or property-application questions. "
                    "For English Grammar, ask fill-in-the-blank, tense identification, or sentence-correction questions. "
                    "Respond ONLY with a valid JSON array of objects, where each object has: "
                    '"question" (string), "options" (array of 4 distinct strings), '
                    '"correct_answer" (string matching exactly one of the options), '
                    '"explanation" (clear step-by-step student-friendly explanation).'
                )
                user_prompt = (
                    f"Topic: '{topic}'\n"
                    f"Chapter: '{chapter or 'Standard'}'\n"
                    f"Subject: '{subject or 'General'}'\n"
                    f"Target Grade/Level: '{grade_label}'\n"
                    f"Session Variation Seed: '{session_seed}' (Generate a completely fresh, non-repetitive set)\n"
                    f"Number of Questions: {quiz_count}\n"
                    f"Reference Context: {' '.join(source_texts[:3])[:1200]}\n\n"
                    "Return a JSON array of conceptual MCQs with realistic distractors and randomized correct answer positions."
                )
                raw_json = refiner.generate_text(system_prompt, user_prompt, max_tokens=2500)
                if raw_json:
                    clean_json = re.sub(
                        r"^```(?:json)?|```$", "", raw_json.strip(), flags=re.MULTILINE
                    ).strip()
                    parsed = json.loads(clean_json)
                    if isinstance(parsed, list) and len(parsed) >= 1:
                        llm_questions: list[QuizQuestion] = []
                        for idx, item in enumerate(parsed[:quiz_count], start=1):
                            q_text = str(item.get("question", "")).strip()
                            q_opts = [str(o).strip() for o in item.get("options", []) if str(o).strip()]
                            ans = str(item.get("correct_answer", "")).strip()
                            exp = str(item.get("explanation", "")).strip()
                            if q_text and len(q_opts) == 4 and ans in q_opts:
                                shuffled_opts = list(q_opts)
                                rng.shuffle(shuffled_opts)
                                llm_questions.append(
                                    QuizQuestion(
                                        id=idx,
                                        question=q_text,
                                        options=shuffled_opts,
                                        correct_answer=ans,
                                        explanation=exp or f"'{ans}' is the correct answer for {topic}.",
                                        marks=1,
                                    )
                                )
                        if len(llm_questions) == quiz_count:
                            return llm_questions
        except Exception:
            pass  # Fall back to conceptual curriculum generator

        return _extract_factual_quiz_from_sources(
            topic=topic,
            grade_label=grade_label,
            subject=subject,
            source_texts=source_texts,
            quiz_count=quiz_count,
            rng=rng,
        )

    def evaluate_quiz_performance(
            self,
            username: str,
            questions: list[QuizQuestion],
            user_answers: dict[int, str],
    ) -> QuizResult:
        """Evaluate quiz answers and generate performance analysis."""
        score = 0
        total = len(questions)
        weak_areas: list[str] = []
        recurring_mistakes: list[str] = []
        recommendations: list[str] = []
        explanations: dict[int, str] = {}

        for q in questions:
            user_ans = user_answers.get(q.id, "")
            explanations[q.id] = q.explanation
            if user_ans and user_ans.strip().lower() == q.correct_answer.strip().lower():
                score += 1
            else:
                weak_areas.append(f"Question {q.id}: {_clip_cleanly(q.question, 60)}")

        percent = (score / total * 100) if total > 0 else 0
        if percent >= 80:
            grade_label = "Good"
        elif percent >= 50:
            grade_label = "Average"
        else:
            grade_label = "Poor"

        if weak_areas:
            recurring_mistakes.append(f"Misunderstood core terminology in {len(weak_areas)} question(s).")
            topic_hint = questions[0].question.rstrip("?").split()[-1] if questions else "this topic"
            recommendations.append(f"Review fundamental definitions and research notes for {topic_hint}.")
            recommendations.append("Practice additional exam-ready Q&A question banks.")
        else:
            recommendations.append("Excellent mastery of subject material. Ready for advanced level questions.")

        return QuizResult(
            username=username,
            score=score,
            total=total,
            grade_label=grade_label,
            answers=user_answers,
            weak_areas=weak_areas,
            recurring_mistakes=recurring_mistakes,
            recommendations=recommendations,
            explanations=explanations,
        )

    # --- Educational Notes & Mindmaps ---

    def generate_notes(
            self,
            topic: str,
            destination: str | Path,
            depth: str = "Standard",
            include_mindmap: bool = True,
            exam_ready: bool = False,
            theme: str = "hero",
            output_format: str = "both",
            assets: str | Path | None = None,
            runtime: Any = None,
            research_result: Research | None = None,
            grade: str | int | None = None,
    ) -> tuple[Path | None, Path | None]:
        """Generate structured educational notes with optional mindmap and exam-ready formatting."""
        depth_key = depth.strip().casefold()
        depth_levels = {
            "beginner": "Standard",
            "standard": "Standard",
            "intermediate": "Comprehensive",
            "comprehensive": "Comprehensive",
            "advanced": "Robust",
            "robust": "Robust",
        }
        if depth_key not in depth_levels:
            raise STWError(
                f"Unsupported notes depth '{depth}'. Use Beginner, Intermediate, Advanced, "
                "Standard, Comprehensive, or Robust."
            )
        depth = depth_levels[depth_key]
        display_topic = topic[:1].upper() + topic[1:]
        output_format = output_format.strip().lower()
        if output_format not in {"both", "md", "pdf"}:
            raise STWError(f"Unsupported notes output format '{output_format}'. Use both, md, or pdf.")
        dest_dir = _destination_directory(destination)

        research_warning = None
        if research_result is not None and research_result.topic.casefold() == topic.casefold():
            sources = research_result.sources
        else:
            try:
                res = research(topic)
                sources = res.sources
            except STWError as exc:
                sources = []
                research_warning = str(exc)

        subtopics_map: dict[str, list[str]] = {}
        for index, source in enumerate(sources[:4], 1):
            sentences = [
                sentence.strip()
                for sentence in re.split(r"(?<=[.!?])\s+", source.text)
                if sentence.strip()
            ]
            extracted = [_clip_cleanly(sentence, 140) for sentence in sentences[1:4]]
            if extracted:
                subtopics_map[f"Concept {index}"] = extracted

        mindmap = MindMapNode(
            topic=display_topic,
            main_concepts=[f"Concept {i + 1}: {s.title}" for i, s in enumerate(sources[:4])],
            subtopics=subtopics_map,
            relationships=[f"{source.title} is grouped under the central topic: {topic}" for source in sources[:4]],
            details=[_clip_cleanly(s.text, 150) for s in sources[:3]],
        )

        formulas_box, topic_numericals = _get_topic_numericals_and_formulas(topic, grade)

        sec_num = 1
        md_lines = [
            f"# Study Notes: {display_topic}",
            "",
            f"**Depth Level:** {depth.capitalize()}  ",
        ]
        if grade:
            md_lines.append(f"**Target Class/Grade:** {grade}  ")
        md_lines.extend([
            f"**ExamReady Mode:** {'Enabled' if exam_ready else 'Standard'}  ",
            f"**Retrieved Sources:** {len(sources)}  ",
            "**Textbook Edition:** Not verified; compare with the assigned textbook.",
            "",
            f"## {sec_num}. Executive Summary & Overview",
            f"These notes organize public reference material on **{display_topic}** at the **{depth}** depth level. "
            "The source excerpts below are evidence for revision, not a verified substitute for the textbook.",
            "",
        ])
        sec_num += 1

        if include_mindmap:
            md_lines.extend([
                f"## {sec_num}. Conceptual Mindmap Structure",
                f"- **Central Topic:** {mindmap.topic}",
                "  - **Main Concepts:**",
            ])
            if mindmap.main_concepts:
                for mc in mindmap.main_concepts:
                    md_lines.append(f"    - {mc}")
            else:
                md_lines.append(f"    - Core Principles & Mechanisms of {display_topic}")
            for name, sub_items in mindmap.subtopics.items():
                md_lines.append(f"    - **{name}:** {'; '.join(sub_items)}")
            if mindmap.relationships:
                md_lines.append("  - **Key Relationships:**")
                for rel in mindmap.relationships:
                    md_lines.append(f"    - {rel}")
            for detail in mindmap.details:
                md_lines.append(f"  - **Source Detail:** {detail}")
            md_lines.append("")
            sec_num += 1

        if exam_ready:
            if sources:
                definition = _clip_cleanly(sources[0].text, 400)
                core_concepts = [
                    f"- **{source.title}:** {_clip_cleanly(source.text, 300)} ([Source]({source.url}))"
                    for source in sources[:4]
                ]
            else:
                definition = "No verified definition was retrieved; treat this as an outline, not a factual reference."
                core_concepts = ["- No verified source-backed concepts are currently available."]

            md_lines.extend([
                f"## {sec_num}. ExamReady High-Yield Reference",
                "### Key Definitions",
                f"- **{display_topic}:** {definition}",
            ])
            if sources:
                md_lines.append(f"  - Reference: [{sources[0].title}]({sources[0].url})")
            md_lines.extend([
                "",
                "### Core Concepts",
                *core_concepts,
                "",
                "### Key Formulas & Physical Constants",
                formulas_box,
                "",
                "### Potential Examination Questions",
                f"1. Explain the primary principles of {topic} (4 Marks).",
                f"2. Compare and contrast key mechanisms of {topic} (6 Marks).",
                f"3. Solve numerical problems involving fundamental formulas of {topic}.",
                "4. Draw and label a relevant diagram, then explain it using the terms in your textbook.",
                "",
            ])
            sec_num += 1

        md_lines.extend([
            f"## {sec_num}. Solved Numerical Problems & Step-by-Step Worked Examples",
            "The following solved numerical problems demonstrate step-by-step calculations, "
            "formula application, unit conversions, and standard exam presentation.",
            "",
        ])
        for num_block in topic_numericals:
            md_lines.extend([num_block, ""])
        sec_num += 1

        md_lines.extend([
            f"## {sec_num}. Comprehensive Source-Based Coverage",
            "Each entry retains its source title, link, and retrieved excerpt. Use the source "
            "material to review definitions, mechanisms, examples, and applications; check syllabus "
            "specific requirements against the assigned text.",
            "",
            "**Scope Note:** Public search results can include material beyond the target class level; "
            "the exact textbook edition and syllabus coverage are not verified.",
            "",
        ])
        source_limit = {"Standard": 2, "Comprehensive": 4, "Robust": None}[depth]
        note_sources = sources if source_limit is None else sources[:source_limit]
        for idx, src in enumerate(note_sources, 1):
            md_lines.extend([
                f"### {idx}. {src.title}",
                f"**Source:** [{src.url}]({src.url})",
                "",
                src.text,
                "",
            ])
        if not note_sources and not research_warning:
            md_lines.extend([
                "No reference excerpts were available for this topic.",
                "",
            ])
        sec_num += 1

        if include_mindmap:
            md_lines.extend([
                f"## {sec_num}. Revision and Coverage Checklist",
                "- State the definition using the wording and scope used in the assigned textbook.",
                "- Identify the key terms, diagram labels, and relationships shown in the source material.",
                "- Practice solving step-by-step numerical problems and verify units.",
                "- Review the examples and applications, then confirm they match the class syllabus.",
                "- Practice explaining one concept in your own words and support it with a cited source.",
                "",
            ])

        if research_warning:
            md_lines.extend([
                f"> **Retrieval Notice:** Research retrieval was unavailable; these notes contain the requested structure "
                f"but no verified source excerpts. Details: {research_warning}",
                "",
            ])

        md_content = "\n".join(md_lines)
        stem = f"{_slug(topic)}_Notes"
        md_path = dest_dir / f"{stem}.md"
        pdf_path = dest_dir / f"{stem}.pdf"

        pdf_module = _loaded_pdf_module(runtime)
        create_pdf = output_format == "pdf" or (output_format == "both" and pdf_module is not None)
        if output_format == "pdf" and pdf_module is None:
            raise STWError("PDF-only notes require Use stwPDFOperations.")
        if assets and pdf_module is None:
            raise STWError("Custom Assets require Use stwPDFOperations and a PDF output.")
        if create_pdf and (is_protected_target(pdf_path) or pdf_path.exists()):
            raise STWError(f"Refusing to overwrite or create study output at {pdf_path}")
        if output_format in {"both", "md"} and (is_protected_target(md_path) or md_path.exists()):
            raise STWError(f"Refusing to overwrite or create study output at {md_path}")

        res_md = None
        res_pdf = None

        if output_format in ("both", "md"):
            _write_new_markdown(md_path, md_content)
            res_md = md_path

        if create_pdf:
            try:
                res_pdf = pdf_module.create_pdf(
                    source=md_content,
                    location=dest_dir,
                    output=f"{stem}.pdf",
                    theme=theme,
                    title=f"Notes: {display_topic}",
                    assets=assets,
                )
            except STWError:
                if res_md and res_md.exists():
                    res_md.unlink()
                raise

        return res_md, res_pdf

    # --- Textbook Question Banks ---

    def generate_question_bank(
            self,
            book_title: str,
            grade_class: str,
            chapter: str,
            destination: str | Path,
            exam_ready: bool = True,
            marking_tiers: list[int] | None = None,
            quiz_count: int | str = "Numerous",
            theme: str = "hero",
            assets: str | Path | None = None,
            runtime: Any = None,
    ) -> tuple[Path, Path | None]:
        """Generate a source-grounded question bank with marking tiers."""
        tiers = marking_tiers if marking_tiers is not None else [1, 2, 3, 4, 5, 6]
        if (
                not tiers
                or len(tiers) > MAX_MARKING_TIER
                or any(
            isinstance(mark, bool)
            or not isinstance(mark, int)
            or not 1 <= mark <= MAX_MARKING_TIER
            for mark in tiers
        )
                or len(set(tiers)) != len(tiers)
        ):
            raise STWError(
                f"Question-bank marking tiers must be unique integers from 1 to {MAX_MARKING_TIER}."
            )
        if isinstance(quiz_count, str) and quiz_count.casefold() == "numerous":
            question_count = 5
        else:
            if isinstance(quiz_count, bool):
                raise STWError("Question-bank QuizCount must be a positive integer or Numerous.")
            try:
                question_count = int(quiz_count)
            except (TypeError, ValueError) as exc:
                raise STWError("Question-bank QuizCount must be a positive integer or Numerous.") from exc
        if question_count < 1 or question_count > MAX_QUIZ_QUESTIONS:
            raise STWError(
                f"Question-bank QuizCount must be between 1 and {MAX_QUIZ_QUESTIONS}, or Numerous."
            )
        total_questions = question_count * len(tiers)
        if total_questions > MAX_QUESTION_BANK_QUESTIONS:
            raise STWError(
                f"Question bank is limited to {MAX_QUESTION_BANK_QUESTIONS} questions per run; "
                f"requested {total_questions}."
            )
        dest_dir = _destination_directory(destination)

        grade_value = re.sub(r"^\s*class\s*", "", grade_class, flags=re.IGNORECASE).strip()
        stem = f"{_slug(book_title)}_Class{_slug(grade_value)}_Ch_{_slug(chapter)}_QnA"
        md_path = dest_dir / f"{stem}.md"
        pdf_path = dest_dir / f"{stem}.pdf"
        pdf_module = _loaded_pdf_module(runtime)
        if assets and pdf_module is None:
            raise STWError("Custom Assets require Use stwPDFOperations for PDF rendering.")

        query = f"{book_title} {grade_class} {chapter} textbook chapter"
        try:
            sources = list(research(query).sources)
            retrieval_warning = None
        except STWError as exc:
            sources = []
            retrieval_warning = str(exc)

        if is_protected_target(md_path) or md_path.exists():
            raise STWError(f"Refusing to overwrite or create study output at {md_path}")
        if pdf_module is not None and (is_protected_target(pdf_path) or pdf_path.exists()):
            raise STWError(f"Refusing to overwrite or create study output at {pdf_path}")

        md_lines = [
            f"# Question Bank: {book_title}",
            f"**Class/Grade:** {grade_class} | **Chapter:** {chapter}",
            f"**Format:** {'ExamReady' if exam_ready else 'Standard'} Marking Scheme ({min(tiers)}-{max(tiers)} Marks)",
            f"**EdSearch Query:** {query}",
            "**Edition Verification:** Not verified. EdSearch uses public web search and cannot "
            "confirm the assigned textbook edition.",
            "**In-Text Question Provenance:** Not verified. Generated prompts are chapter-based "
            "and are not claimed to reproduce the textbook's exact exercises.",
            f"**Question Count:** {question_count} per mark tier ({total_questions} total); "
            "'Numerous' means five per requested tier.",
            "",
            "---",
            "",
        ]
        if retrieval_warning:
            md_lines.extend([
                f"> **Retrieval Notice:** EdSearch could not retrieve chapter sources; answers are not source-verified. Details: {retrieval_warning}",
                "",
            ])
        elif sources:
            md_lines.extend(["## Retrieved Reference Material", ""])
            for source in sources[:8]:
                excerpt = _clip_cleanly(source.text, MAX_SOURCE_EXCERPT_LENGTH)
                md_lines.extend([
                    f"### {source.title}",
                    f"**Source:** [{source.url}]({source.url})",
                    "",
                    excerpt,
                    "",
                ])

        md_lines.extend(["## Textbook-Style ExamReady Q&A", ""])
        if not sources:
            md_lines.extend([
                "The requested chapter was not retrieved. Questions are provided as prompts only; "
                "no unsupported factual answers are fabricated.",
                "",
            ])

        for mark in tiers:
            md_lines.extend([
                f"## Section: {mark}-Mark Questions",
                "",
            ])
            for q_idx in range(1, question_count + 1):
                source = sources[(q_idx - 1) % len(sources)] if sources else None
                subject = source.title if source else chapter
                if source:
                    answer = _clip_cleanly(source.text, MAX_ANSWER_EXCERPT_LENGTH)
                else:
                    answer = "No retrieved chapter content was available to support an answer."
                md_lines.extend([
                    f"### Q{mark}.{q_idx} [{mark} Mark{'s' if mark != 1 else ''}]",
                    f"Explain a key concept in {subject} and relate it to {chapter}.",
                    "",
                    "**Answer:**",
                    f"{answer} Structure the response for {mark} mark{'s' if mark != 1 else ''} with a definition, explanation, and relevant evidence.",
                    "",
                ])

        md_content = "\n".join(md_lines)
        _write_new_markdown(md_path, md_content)
        pdf_path_result = None
        if pdf_module is not None:
            try:
                pdf_path_result = pdf_module.create_pdf(
                    source=md_content,
                    location=dest_dir,
                    output=f"{stem}.pdf",
                    theme=theme,
                    title=f"Q&A Bank: {book_title}",
                    assets=assets,
                )
            except STWError:
                md_path.unlink(missing_ok=True)
                raise

        return md_path, pdf_path_result