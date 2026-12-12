"""Project and StudySpace management commands for STW Lang 2.0."""

from __future__ import annotations

import inspect
import re
import uuid
from dataclasses import dataclass
from typing import Any

from stw_lang.errors import STWError
from stw_lang.registry import CommandRegistry
from stw_lang.runtime import Runtime

SUPPORTED_GRADES = frozenset({6, 7, 8, 9, 10, 11, 12})


@dataclass(frozen=True)
class QuizQuery:
    topic: str
    chapter: str | None
    subject: str | None
    grade_num: int | None
    grade_label: str
    question_count: int
    seed: str


def handle_gen_readme(env: Any, raw_args: str = "", **kwargs) -> Any:
    from stw_lang.parser import CommandResult
    from stw_lang.help_system import generate_readme

    path = generate_readme(directory=env.working_directory)
    return CommandResult(f"Generated {path}")


def _normalize_spaced_flags(text: str) -> str:
    """Collapse lexer-spaced flag tokens like '- - grade 8' back into '--grade8'."""
    text = re.sub(r"(?:(?<=\s)|^)-\s+-\s*", "--", text)
    text = re.sub(r"--grade[\s-]*(\d+)", r"--grade\1", text, flags=re.IGNORECASE)
    while re.search(r"(--[A-Za-z0-9_-]+)\s*([\-])\s*([A-Za-z0-9_-]+)", text):
        text = re.sub(r"(--[A-Za-z0-9_-]+)\s*([\-])\s*([A-Za-z0-9_-]+)", r"\1\2\3", text)
    return text


def _parse_quiz_args(raw_args: str) -> QuizQuery:
    """Parse and validate topic, chapter, subject, and grade/count flags."""
    text = _normalize_spaced_flags((raw_args or "").strip())

    flags = re.findall(r"--([A-Za-z0-9_-]+)", text)
    topic_part = re.sub(r"--[A-Za-z0-9_-]+", "", text).strip()

    if len(topic_part) >= 2 and topic_part[0] == topic_part[-1] and topic_part[0] in {'"', "'"}:
        topic_part = topic_part[1:-1].strip()

    if not topic_part:
        raise STWError(
            'Syntax error in GEN QUIZ. Usage: GEN QUIZ "<Topic>|<Chapter>|<Subject>" [--grade6..12]'
        )

    parts = [p.strip() for p in topic_part.split("|") if p.strip()]
    topic = parts[0] if parts else ""
    chapter = parts[1] if len(parts) >= 2 else None
    subject = parts[2] if len(parts) >= 3 else None

    if not topic:
        raise STWError("Topic cannot be empty in GEN QUIZ.")

    grade_num: int | None = None
    question_count = 10

    for flag in flags:
        m_grade = re.match(r"^(?:grade|class)(\d+)$", flag, re.IGNORECASE)
        if m_grade:
            parsed_grade = int(m_grade.group(1))
            if parsed_grade not in SUPPORTED_GRADES:
                raise STWError(
                    f"Unsupported grade level '--grade{parsed_grade}'. "
                    f"Supported levels are Classes {min(SUPPORTED_GRADES)} to {max(SUPPORTED_GRADES)}."
                )
            grade_num = parsed_grade
            continue

        m_count = re.match(r"^(?:count|q)(\d+)$", flag, re.IGNORECASE)
        if m_count:
            question_count = max(1, min(30, int(m_count.group(1))))

    grade_label = f"Class {grade_num}" if grade_num else "Standard"

    return QuizQuery(
        topic=topic,
        chapter=chapter,
        subject=subject,
        grade_num=grade_num,
        grade_label=grade_label,
        question_count=question_count,
        seed=uuid.uuid4().hex[:8],
    )


def _invoke_prepare_quiz(study_mod: Any, query: QuizQuery, runtime: Any) -> list[Any]:
    """Pass clean topic and optional metadata arguments accepted by prepare_quiz."""
    candidate_kwargs = {
        "topic": query.topic,  # ALWAYS keep clean so template interpolation stays clean!
        "chapter": query.chapter,
        "subject": query.subject,
        "quiz_count": query.question_count,
        "grade": None if query.grade_label == "Standard" else query.grade_label,
        "grade_level": query.grade_num,
        "seed": query.seed,
        "runtime": runtime,
    }

    sig = inspect.signature(study_mod.prepare_quiz)
    accepted_params = sig.parameters
    has_var_keyword = any(
        p.kind == inspect.Parameter.VAR_KEYWORD for p in accepted_params.values()
    )

    if has_var_keyword:
        filtered_kwargs = candidate_kwargs
    else:
        filtered_kwargs = {
            k: v for k, v in candidate_kwargs.items() if k in accepted_params
        }

    return study_mod.prepare_quiz(**filtered_kwargs)


def _format_option_letter(options: list[str], target_text: str) -> tuple[str, str]:
    clean_target = (target_text or "").strip().lower()
    idx = next(
        (i for i, opt in enumerate(options) if opt.strip().lower() == clean_target),
        None,
    )
    if idx is not None:
        letter = chr(65 + idx)
        return letter, f"{letter}. {options[idx]}"
    return "", target_text or "N/A"


def handle_gen_quiz(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    raw_str = (raw_args or "").strip()
    if not raw_str and match and getattr(match, "lastindex", 0) and match.group(1):
        raw_str = match.group(1).strip()

    if not raw_str:
        raise STWError(
            'Syntax error in GEN QUIZ. Usage: GEN QUIZ "<Topic>|<Chapter>|<Subject>" [--grade6..12]'
        )

    query = _parse_quiz_args(raw_str)

    runtime = getattr(env, "runtime", None) or Runtime.get_instance()
    if not runtime.module_manager.is_module_loaded("stwStudySpace"):
        runtime.module_manager.load_module("stwStudySpace", runtime=runtime)
    study_mod = runtime.module_manager.get_module("stwStudySpace")

    questions = _invoke_prepare_quiz(study_mod, query, runtime)
    if not questions:
        raise STWError(
            f"Unable to generate quiz questions for '{query.topic}' ({query.grade_label}). Please try again."
        )

    header_lines = [
        "=== STW Interactive Quiz Session ===",
        "Powered by Santosh TechWorks (STW)",
        f"Topic:     {query.topic}",
    ]
    if query.chapter:
        header_lines.append(f"Chapter:   {query.chapter}")
    if query.subject:
        header_lines.append(f"Subject:   {query.subject}")
    header_lines.extend([
        f"Grade:     {query.grade_label}",
        f"Questions: {len(questions)}",
        "------------------------------------",
    ])

    interpreter = getattr(runtime, "interpreter", None)
    interactive = getattr(runtime.config, "interactive", False)
    answers: dict[int, str] = {}

    if interactive and interpreter:
        header_str = "\n".join(header_lines)
        if getattr(interpreter, "io_handler", None) and hasattr(interpreter.io_handler, "print"):
            interpreter.io_handler.print(header_str)
        else:
            print(header_str)

        for question in questions:
            opts = "\n".join(f"  {chr(65 + idx)}. {opt}" for idx, opt in enumerate(question.options))
            prompt = f"\nQ{question.id}. {question.question}\n{opts}\nAnswer (A-D): "

            while True:
                response = interpreter._get_user_input(prompt).strip().upper()
                if response in {"A", "B", "C", "D"} and (ord(response) - ord("A")) < len(question.options):
                    answers[question.id] = question.options[ord(response) - ord("A")]
                    break
                if response in {"SKIP", "S", ""}:
                    break
                err_msg = "Invalid input. Please enter A, B, C, or D (or press Enter to skip)."
                if getattr(interpreter, "io_handler", None) and hasattr(interpreter.io_handler, "print"):
                    interpreter.io_handler.print(err_msg)
                else:
                    print(err_msg)

        result = study_mod.evaluate_quiz_performance("Participant", questions, answers)

        review_blocks = []
        for q in questions:
            _, correct_str = _format_option_letter(q.options, q.correct_answer)
            user_ans_text = answers.get(q.id, "")
            if user_ans_text:
                u_letter, _ = _format_option_letter(q.options, user_ans_text)
                user_str = f"{u_letter} ({user_ans_text})" if u_letter else user_ans_text
            else:
                user_str = "No answer provided"

            block = (
                    f"\nQ{q.id}. {q.question}\n"
                    + "\n".join(f"  {chr(65 + idx)}. {opt}" for idx, opt in enumerate(q.options))
                    + f"\nUser Answer:    {user_str}"
                    + f"\nCorrect Answer: {correct_str}"
            )
            if getattr(q, "explanation", None):
                block += f"\nExplanation:    {q.explanation}"
            review_blocks.append(block)

        summary = (
                f"\n=== Quiz Performance Summary ===\n"
                f"Powered by Santosh TechWorks (STW)\n"
                f"Score: {result.score}/{result.total} ({result.grade_label})\n"
                f"Weak Areas: {', '.join(result.weak_areas) if result.weak_areas else 'None'}\n"
                f"Recommendations: {'; '.join(result.recommendations)}\n\n"
                f"--- Detailed Question Review & Key ---\n"
                + "\n".join(review_blocks)
        )
        return CommandResult(summary)

    # Non-interactive mode: output full quiz text with Answer Key
    output_lines = list(header_lines)
    for question in questions:
        output_lines.append(f"\nQ{question.id}. {question.question}")
        output_lines.append("\n".join(f"  {chr(65 + idx)}. {opt}" for idx, opt in enumerate(question.options)))
        _, correct_str = _format_option_letter(question.options, question.correct_answer)
        output_lines.append(f"Correct Answer: {correct_str}")
        if getattr(question, "explanation", None):
            output_lines.append(f"Explanation:    {question.explanation}")

    return CommandResult("\n".join(output_lines))


def register_project_commands(registry: CommandRegistry) -> None:
    registry.register(
        names=["GEN README", "GENERATE README"],
        handler=handle_gen_readme,
        description="Generate or update the current directory README.md.",
        example="GEN README",
        category="Project",
        pattern=r"GEN(?:ERATE)?\s+README",
    )
    registry.register(
        names=["GEN QUIZ", "GENERATE QUIZ"],
        handler=handle_gen_quiz,
        description="Generate and host an interactive 10-question quiz session with optional grade flags (--grade6 to --grade12).",
        example='GEN QUIZ "Quadrilateral|Chapter 8|Maths" --grade8',
        category="Project",
        pattern=r"GEN(?:ERATE)?\s+QUIZ(?:\s+(.+))?",
    )