"""Branded Markdown and PDF report generation for STW Lang 2.0 with themes and assets."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import re
from shutil import copy2
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    HRFlowable,
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from stw_lang.errors import STWError
from stw_lang.scraper import Research
from stw_lang.stdlib.filesystem import is_critical_path, is_protected_target

LOGO = Path(__file__).resolve().parent / "assets" / "Santosh_TechWorks_Developer_Icon_512.png"
SUPPORTED_ASSET_SUFFIXES = {".png", ".jpg", ".jpeg"}


def _resolve_visual_asset(
        assets: str | Path | dict[str, Any] | None,
) -> Path | None:
    """Validate the optional raster image embedded in a PDF masthead."""
    if assets is None:
        return None

    if isinstance(assets, dict):
        unknown_keys = set(assets) - {"logo", "icon"}
        if unknown_keys:
            raise STWError(
                "Unsupported PDF asset key(s): "
                f"{', '.join(sorted(map(str, unknown_keys)))}. Use 'logo' or 'icon'."
            )
        asset_value = assets.get("logo") or assets.get("icon")
    else:
        asset_value = assets

    if not isinstance(asset_value, (str, Path)) or not str(asset_value).strip():
        raise STWError("PDF assets must be a non-empty path or a mapping with a 'logo' or 'icon' path.")

    asset_path = Path(asset_value).expanduser().resolve()
    if not asset_path.is_file():
        raise STWError(f"PDF visual asset does not exist or is not a file: {asset_path}")
    if asset_path.suffix.lower() not in SUPPORTED_ASSET_SUFFIXES:
        supported = ", ".join(sorted(SUPPORTED_ASSET_SUFFIXES))
        raise STWError(f"Unsupported PDF visual asset type for {asset_path}; use: {supported}.")

    try:
        with asset_path.open("rb") as stream:
            signature = stream.read(8)
        if (
                asset_path.suffix.lower() == ".png" and signature != b"\x89PNG\r\n\x1a\n"
        ) or (
                asset_path.suffix.lower() in {".jpg", ".jpeg"} and not signature.startswith(b"\xff\xd8\xff")
        ):
            raise ValueError("file content does not match its PNG/JPEG extension")
        width, height = ImageReader(str(asset_path)).getSize()
        if width <= 0 or height <= 0:
            raise ValueError("image dimensions must be positive")
    except (ImportError, OSError, TypeError, ValueError) as exc:
        raise STWError(
            f"PDF visual asset is not a readable PNG/JPEG image: {asset_path}: {exc}"
        ) from exc
    return asset_path


@dataclass(frozen=True)
class PDFTheme:
    name: str
    primary: colors.Color
    secondary: colors.Color
    accent: colors.Color
    text: colors.Color
    background: colors.Color
    border: colors.Color
    bar_text: colors.Color


THEMES: dict[str, PDFTheme] = {
    "hero": PDFTheme(
        name="hero",
        primary=colors.HexColor("#0F172A"),
        secondary=colors.HexColor("#1E3A8A"),
        accent=colors.HexColor("#22B8E6"),
        text=colors.HexColor("#475569"),
        background=colors.HexColor("#EFF8FC"),
        border=colors.HexColor("#CBD5E1"),
        bar_text=colors.white,
    ),
    "professional": PDFTheme(
        name="professional",
        primary=colors.HexColor("#1E293B"),
        secondary=colors.HexColor("#0F172A"),
        accent=colors.HexColor("#3B82F6"),
        text=colors.HexColor("#334155"),
        background=colors.HexColor("#F8FAFC"),
        border=colors.HexColor("#E2E8F0"),
        bar_text=colors.white,
    ),
    "vibrant": PDFTheme(
        name="vibrant",
        primary=colors.HexColor("#1E1B4B"),
        secondary=colors.HexColor("#4F46E5"),
        accent=colors.HexColor("#06B6D4"),
        text=colors.HexColor("#1E293B"),
        background=colors.HexColor("#F0FDFA"),
        border=colors.HexColor("#CBD5E1"),
        bar_text=colors.white,
    ),
}


def get_theme(name: str = "hero") -> PDFTheme:
    clean = (name or "hero").strip().lower()
    if clean in {"", "standard"}:
        clean = "hero"
    try:
        return THEMES[clean]
    except KeyError as exc:
        supported = ", ".join(THEMES)
        raise STWError(f"Unknown PDF theme '{name}'. Supported themes: {supported}.") from exc


def _slug(topic: str) -> str:
    value = re.sub(r"[^\w.-]+", "_", topic.strip(), flags=re.UNICODE).strip("._")
    value = re.sub(r"_+", "_", value[:80]).strip("._")
    return value or "Research"


def _strip_emojis_for_type1(text: str) -> str:
    """Replace common non-WinAnsi symbols/emojis with ASCII/Latin-1 safe equivalents for Type1 Helvetica."""
    replacements = {
        "📐": "[NUMERICAL]",
        "🟢": "[ANSWER]",
        "✅": "[OK]",
        "❌": "[X]",
        "⚠️": "[NOTE]",
        "⚠": "[NOTE]",
        "💡": "[TIP]",
        "📌": "[KEY]",
        "🔹": "•",
        "🔸": "•",
        "▶": ">",
        "→": "->",
        "←": "<-",
        "↔": "<->",
        "⇒": "=>",
        "⇔": "<=>",
        "⟹": "=>",
        "≈": "~=",
        "≤": "<=",
        "≥": ">=",
        "≠": "!=",
        "∝": " proportional to ",
        "∞": "infinity",
        "√": "sqrt",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    # Strip remaining astral-plane emojis (U+10000 and above) that render as missing glyphs in Helvetica
    return re.sub(r"[\U00010000-\U0010FFFF]", "", text)


def _extract_balanced_arg(text: str, start_idx: int) -> tuple[str, int] | None:
    """Extract content inside {...} starting at start_idx, handling arbitrary brace nesting."""
    if start_idx >= len(text) or text[start_idx] != "{":
        return None
    depth = 0
    for i in range(start_idx, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start_idx + 1 : i], i + 1
    return None


def _replace_macro_1arg(text: str, macro: str, formatter: Any) -> str:
    """Replace all occurrences of \\macro{arg} using balanced-brace extraction."""
    token = f"\\{macro}{{"
    while True:
        idx = text.find(token)
        if idx == -1:
            break
        brace_start = idx + len(macro) + 1
        extracted = _extract_balanced_arg(text, brace_start)
        if not extracted:
            # Malformed brace: strip macro prefix to prevent infinite loop
            text = text[:idx] + text[idx + len(macro) + 1 :]
            continue
        arg, end_idx = extracted
        text = text[:idx] + formatter(arg) + text[end_idx:]
    return text


def _replace_macro_2arg(text: str, macro: str, formatter: Any) -> str:
    """Replace all occurrences of \\macro{arg1}{arg2} using balanced-brace extraction."""
    token = f"\\{macro}{{"
    while True:
        idx = text.find(token)
        if idx == -1:
            break
        brace1_start = idx + len(macro) + 1
        ext1 = _extract_balanced_arg(text, brace1_start)
        if not ext1:
            text = text[:idx] + text[idx + len(macro) + 1 :]
            continue
        arg1, next_idx = ext1
        # Allow optional whitespace between {arg1} and {arg2}
        brace2_start = next_idx
        while brace2_start < len(text) and text[brace2_start].isspace():
            brace2_start += 1
        ext2 = _extract_balanced_arg(text, brace2_start)
        if not ext2:
            text = text[:idx] + arg1 + text[next_idx:]
            continue
        arg2, end_idx = ext2
        text = text[:idx] + formatter(arg1, arg2) + text[end_idx:]
    return text


def _convert_latex_expr(expr: str) -> str:
    """Convert a raw LaTeX math expression into XML-escaped text with valid <sup>/<sub> tags."""
    s = expr.strip()

    # 1. Expand structural macros with nested braces first
    s = _replace_macro_2arg(s, "frac", lambda a, b: f"({a} / {b})")
    s = _replace_macro_2arg(s, "dfrac", lambda a, b: f"({a} / {b})")
    s = _replace_macro_2arg(s, "tfrac", lambda a, b: f"({a} / {b})")
    s = _replace_macro_1arg(s, "sqrt", lambda a: f"sqrt({a})")
    s = _replace_macro_1arg(s, "text", lambda a: a)
    s = _replace_macro_1arg(s, "mathrm", lambda a: a)
    s = _replace_macro_1arg(s, "mathbf", lambda a: a)
    s = _replace_macro_1arg(s, "mathit", lambda a: a)
    s = _replace_macro_1arg(s, "vec", lambda a: f"{a}->")
    s = _replace_macro_1arg(s, "bar", lambda a: a)
    s = _replace_macro_1arg(s, "hat", lambda a: a)

    # 2. Replace Greek letters, operators, and standard LaTeX commands (longest keys first)
    latex_symbols = [
        (r"\leftrightarrow", "<->"),
        (r"\Leftrightarrow", "<=>"),
        (r"\rightarrow", "->"),
        (r"\Rightarrow", "=>"),
        (r"\leftarrow", "<-"),
        (r"\Leftarrow", "<="),
        (r"\implies", "=>"),
        (r"\approx", "~="),
        (r"\propto", " proportional to "),
        (r"\infty", "infinity"),
        (r"\times", "×"),
        (r"\div", "÷"),
        (r"\cdot", "·"),
        (r"\pm", "±"),
        (r"\mp", "∓"),
        (r"\leq", "<="),
        (r"\geq", ">="),
        (r"\neq", "!="),
        (r"\le", "<="),
        (r"\ge", ">="),
        (r"\ne", "!="),
        (r"\degree", "°"),
        (r"\circ", "°"),
        (r"\alpha", "α"),
        (r"\beta", "β"),
        (r"\gamma", "γ"),
        (r"\Gamma", "Γ"),
        (r"\delta", "δ"),
        (r"\Delta", "Δ"),
        (r"\epsilon", "ε"),
        (r"\varepsilon", "ε"),
        (r"\zeta", "ζ"),
        (r"\eta", "η"),
        (r"\theta", "θ"),
        (r"\Theta", "Θ"),
        (r"\iota", "ι"),
        (r"\kappa", "κ"),
        (r"\lambda", "λ"),
        (r"\Lambda", "Λ"),
        (r"\mu", "μ"),
        (r"\nu", "ν"),
        (r"\xi", "ξ"),
        (r"\pi", "π"),
        (r"\Pi", "Π"),
        (r"\rho", "ρ"),
        (r"\sigma", "σ"),
        (r"\Sigma", "Σ"),
        (r"\tau", "τ"),
        (r"\upsilon", "υ"),
        (r"\phi", "φ"),
        (r"\varphi", "φ"),
        (r"\Phi", "Φ"),
        (r"\chi", "χ"),
        (r"\psi", "ψ"),
        (r"\Psi", "Ψ"),
        (r"\omega", "ω"),
        (r"\Omega", "Ω"),
        (r"\arcsin", "arcsin"),
        (r"\arccos", "arccos"),
        (r"\arctan", "arctan"),
        (r"\sin", "sin"),
        (r"\cos", "cos"),
        (r"\tan", "tan"),
        (r"\cot", "cot"),
        (r"\sec", "sec"),
        (r"\csc", "csc"),
        (r"\log", "log"),
        (r"\ln", "ln"),
        (r"\lim", "lim"),
        (r"\left(", "("),
        (r"\right)", ")"),
        (r"\left[", "["),
        (r"\right]", "]"),
        (r"\left|", "|"),
        (r"\right|", "|"),
        (r"\qquad", "  "),
        (r"\quad", " "),
        (r"\,", " "),
        (r"\;", " "),
        (r"\!", ""),
    ]
    for cmd, repl in latex_symbols:
        s = s.replace(cmd, repl)

    # Clean up remaining unknown backslash commands (e.g. \displaystyle -> "")
    s = re.sub(r"\\[a-zA-Z]+", "", s)

    # 3. Extract superscripts and subscripts into tokens BEFORE XML escaping
    #    so `<` and `>` inside math (e.g. `r < i`) are safely escaped without breaking `<sup>`/`<sub>`.
    sub_sup_tokens: list[tuple[str, str]] = []

    def _store_script(tag: str, content: str) -> str:
        idx = len(sub_sup_tokens)
        sub_sup_tokens.append((tag, content))
        return f"\x04SCRIPT{idx}\x05"

    # Braced superscripts/subscripts: ^{...} and _{...}
    while "^{" in s:
        idx = s.find("^{")
        ext = _extract_balanced_arg(s, idx + 1)
        if not ext:
            s = s[:idx] + s[idx + 2 :]
            continue
        arg, end_idx = ext
        s = s[:idx] + _store_script("sup", arg) + s[end_idx:]

    while "_{" in s:
        idx = s.find("_{")
        ext = _extract_balanced_arg(s, idx + 1)
        if not ext:
            s = s[:idx] + s[idx + 2 :]
            continue
        arg, end_idx = ext
        s = s[:idx] + _store_script("sub", arg) + s[end_idx:]

    # Single-character superscripts/subscripts: ^2, ^n, _1, _c
    s = re.sub(r"\^([0-9a-zA-Z°+\-])", lambda m: _store_script("sup", m.group(1)), s)
    s = re.sub(r"_([0-9a-zA-Z]+)", lambda m: _store_script("sub", m.group(1)), s)

    # Remove leftover curly braces used for grouping
    s = s.replace("{", "").replace("}", "")
    s = re.sub(r"\(\(([^()]+)\)\)", r"(\1)", s)
    s = re.sub(r"\s+", " ", s).strip()

    # 4. XML-escape the math text and restore <sup>/<sub> tags with escaped inner content
    escaped_s = escape(s)
    for idx, (tag, content) in enumerate(sub_sup_tokens):
        clean_inner = escape(content.replace("{", "").replace("}", "").strip())
        escaped_s = escaped_s.replace(f"\x04SCRIPT{idx}\x05", f"<{tag}>{clean_inner}</{tag}>")

    return escaped_s


def _format_markdown_inline(text: str, theme: PDFTheme) -> str:
    """Safely convert inline Markdown and LaTeX math into valid ReportLab Paragraph XML."""
    if not text:
        return ""

    text = _strip_emojis_for_type1(text)
    placeholders: list[str] = []

    def _save_ph(xml_snippet: str) -> str:
        idx = len(placeholders)
        placeholders.append(xml_snippet)
        return f"\x02PH{idx}\x03"

    # 1. Extract inline code `...` first so math/markdown inside code isn't altered
    def _code_repl(m: re.Match[str]) -> str:
        inner = escape(m.group(1))
        return _save_ph(f'<font name="Courier" color="{theme.secondary.hexval()}"><b>{inner}</b></font>')

    working = re.sub(r"`([^`]+)`", _code_repl, text)

    # 2. Extract display math $$...$$ and \[...\]
    def _display_math_repl(m: re.Match[str]) -> str:
        converted = _convert_latex_expr(m.group(1))
        return _save_ph(f"<b>{converted}</b>")

    working = re.sub(r"\$\$(.*?)\$\$", _display_math_repl, working, flags=re.DOTALL)
    working = re.sub(r"\\\[(.*?)\\\]", _display_math_repl, working, flags=re.DOTALL)

    # 3. Extract inline math $...$ and \(...\)
    def _inline_math_repl(m: re.Match[str]) -> str:
        converted = _convert_latex_expr(m.group(1))
        return _save_ph(f"<i>{converted}</i>")

    working = re.sub(r"(?<!\\)\$([^\$\n]+?)(?<!\\)\$", _inline_math_repl, working)
    working = re.sub(r"\\\((.*?)\\\)", _inline_math_repl, working)

    # 4. Extract Markdown links [label](url)
    def _link_repl(m: re.Match[str]) -> str:
        label = escape(m.group(1))
        url = escape(m.group(2), {'"': "&quot;"})
        return _save_ph(f'<link href="{url}" color="{theme.secondary.hexval()}"><u>{label}</u></link>')

    working = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _link_repl, working)

    # 5. Escape all remaining plain prose so `<`, `>`, `&` never break ReportLab's XML parser
    escaped = escape(working)

    # 6. Apply bold and italic Markdown formatting on XML-safe prose
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)
    escaped = re.sub(r"__(.+?)__", r"<b>\1</b>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<i>\1</i>", escaped)
    escaped = re.sub(r"\b_([^_]+?)_\b", r"<i>\1</i>", escaped)

    # 7. Restore all protected XML snippets (in reverse order in case of nesting)
    for idx in range(len(placeholders) - 1, -1, -1):
        escaped = escaped.replace(f"\x02PH{idx}\x03", placeholders[idx])

    return escaped


def _safe_paragraph(
        raw_text: str,
        style: ParagraphStyle,
        theme: PDFTheme,
        is_already_xml: bool = False,
) -> Paragraph:
    """Construct a ReportLab Paragraph with a guaranteed fallback if XML parsing ever fails."""
    xml_text = raw_text if is_already_xml else _format_markdown_inline(raw_text, theme)
    try:
        return Paragraph(xml_text, style)
    except Exception:
        # Fallback to strictly escaped plain text so PDF generation never crashes on malformed input
        return Paragraph(escape(_strip_emojis_for_type1(raw_text)), style)


def _markdown(report: Research, generated: str) -> str:
    display_topic = report.topic[:1].upper() + report.topic[1:]
    lines = [
        f"# {display_topic} — Research Report",
        "",
        "![Santosh TechWorks](assets/Santosh_TechWorks_Developer_Icon_512.png)",
        "",
        "**Presented by Santosh TechWorks**  ",
        f"Generated: {generated}",
        "",
        "## Overview",
        "",
        f"This report compiles public reference material on **{display_topic}**. "
        "The summaries below are source excerpts, not independently verified conclusions.",
        "",
        "## Key Concepts & Details",
        "",
    ]
    for source in report.sources:
        paragraphs = [p.strip() for p in source.text.split("\n") if p.strip()]
        formatted_text = "\n\n".join(paragraphs) if paragraphs else source.text
        lines.extend([f"### {source.title}", "", formatted_text, ""])
    lines.extend(["## Historical / Technical Context", ""])
    if report.sources:
        lines.append(
            f"The collected material covers {len(report.sources)} distinct source"
            f"{'s' if len(report.sources) != 1 else ''}. Review the references below "
            "for context and further detail."
        )
    lines.extend(["", "## References & Sources", ""])
    for index, source in enumerate(report.sources, 1):
        lines.append(f"{index}. [{source.title}]({source.url})")
    lines.extend(["", "---", "Santosh TechWorks | Engineered for Human-Friendly Automation", ""])
    return "\n".join(lines)


def _footer(canvas: Any, document: Any) -> None:
    canvas.saveState()
    width, _ = A4
    theme = getattr(document, "_stw_theme", THEMES["hero"])
    canvas.setStrokeColor(theme.border)
    canvas.setLineWidth(0.6)
    canvas.line(0.55 * inch, 0.53 * inch, width - 0.55 * inch, 0.53 * inch)
    canvas.setFont("Helvetica-Bold", 7)
    canvas.setFillColor(theme.text)
    canvas.drawString(0.55 * inch, 0.34 * inch, "SANTOSH TECHWORKS")
    canvas.setFont("Helvetica", 7)
    canvas.drawCentredString(width / 2, 0.34 * inch, "STW LANG | DOCUMENT REPORT")
    canvas.drawRightString(width - 0.55 * inch, 0.34 * inch, f"Page {document.page}")
    canvas.restoreState()


def _section_bar(title: str, style: ParagraphStyle, width: float, theme: PDFTheme) -> Table:
    clean_title = _strip_emojis_for_type1(title).upper()
    bar = Table([[Paragraph(escape(clean_title), style)]], colWidths=[width])
    bar.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), theme.primary),
        ("LINEBEFORE", (0, 0), (0, 0), 3, theme.accent),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return bar


def _metadata_cell(
        label: str,
        value: str,
        label_style: ParagraphStyle,
        value_style: ParagraphStyle,
        width: float,
        theme: PDFTheme,
) -> Table:
    cell = Table(
        [[Paragraph(escape(label.upper()), label_style)], [Paragraph(escape(value), value_style)]],
        colWidths=[width],
    )
    cell.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), theme.background),
        ("BOX", (0, 0), (-1, -1), 0.5, theme.border),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return cell


def write_report(
        report: Research,
        directory: Path | None = None,
        theme_name: str = "hero",
        asset_path: str | Path | None = None,
        generate_pdf: bool = True,
        overwrite: bool = True,
) -> tuple[Path, Path]:
    """Write the PDF and companion Markdown report into the selected directory."""
    directory = (directory or Path.cwd()).resolve()
    generated = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    stem = f"{_slug(report.topic)}_Report"
    pdf_path, md_path = directory / f"{stem}.pdf", directory / f"{stem}.md"
    theme = get_theme(theme_name)
    chosen_logo = _resolve_visual_asset(asset_path) or LOGO

    try:
        if is_critical_path(directory):
            raise STWError(f"Report output directory is protected: {directory}")
        directory.mkdir(parents=True, exist_ok=True)
        if is_protected_target(pdf_path) or is_protected_target(md_path):
            raise STWError(f"Report output is a protected system path: {directory}")
        if LOGO.is_file():
            logo_copy = directory / "assets" / LOGO.name
            logo_copy.parent.mkdir(parents=True, exist_ok=True)
            if not logo_copy.exists():
                copy2(LOGO, logo_copy)
        markdown = _markdown(report, generated)
        if not overwrite:
            new_markdown = re.sub(r"(?m)^Generated: .*$", "Generated: <timestamp>", markdown)
            try:
                with md_path.open("x", encoding="utf-8") as stream:
                    stream.write(markdown)
            except FileExistsError:
                old_markdown = re.sub(
                    r"(?m)^Generated: .*$",
                    "Generated: <timestamp>",
                    md_path.read_text(encoding="utf-8"),
                )
                if old_markdown != new_markdown:
                    raise STWError(f"Refusing to overwrite existing report: {md_path}")
        else:
            md_path.write_text(markdown, encoding="utf-8")

        if generate_pdf:
            if not overwrite and pdf_path.exists():
                raise STWError(f"Refusing to overwrite existing report: {pdf_path}")
        else:
            return pdf_path, md_path

        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(
            name="STWMasthead", parent=styles["BodyText"], fontName="Helvetica-Bold",
            fontSize=7, leading=10, textColor=theme.accent, spaceAfter=3,
        ))
        styles.add(ParagraphStyle(
            name="STWMastheadTitle", parent=styles["Title"], fontName="Helvetica-Bold",
            fontSize=17, leading=20, textColor=colors.white, alignment=TA_LEFT, spaceAfter=3,
        ))
        styles.add(ParagraphStyle(
            name="STWMastheadSub", parent=styles["BodyText"], fontName="Helvetica",
            fontSize=7.5, leading=10, textColor=colors.HexColor("#CBD5E1"),
        ))
        styles.add(ParagraphStyle(
            name="STWSectionBar", parent=styles["BodyText"], fontName="Helvetica-Bold",
            fontSize=9, leading=12, textColor=theme.bar_text,
        ))
        styles.add(ParagraphStyle(
            name="STWMetaLabel", parent=styles["BodyText"], fontName="Helvetica-Bold",
            fontSize=6, leading=8, textColor=theme.secondary,
        ))
        styles.add(ParagraphStyle(
            name="STWMetaValue", parent=styles["BodyText"], fontName="Helvetica-Bold",
            fontSize=7.5, leading=10, textColor=theme.primary,
        ))
        styles.add(ParagraphStyle(
            name="STWSourceTitle", parent=styles["BodyText"], fontName="Helvetica-Bold",
            fontSize=9, leading=12, textColor=theme.primary, spaceAfter=2,
        ))
        styles.add(ParagraphStyle(
            name="STWBody", parent=styles["BodyText"], fontName="Helvetica",
            fontSize=8.5, leading=12, textColor=theme.text, spaceAfter=0,
        ))

        width, _ = A4
        content_width = width - 1.1 * inch
        story = []

        display_topic = report.topic[:1].upper() + report.topic[1:]
        if chosen_logo.is_file():
            logo = Image(str(chosen_logo), width=0.82 * inch, height=0.82 * inch, kind="proportional")
            brand = [
                Paragraph("SANTOSH TECHWORKS | RESEARCH BRIEF", styles["STWMasthead"]),
                Paragraph(escape(display_topic), styles["STWMastheadTitle"]),
                Paragraph(f"Presented by Santosh TechWorks | Theme: {theme.name.capitalize()}", styles["STWMastheadSub"]),
            ]
            header = Table([[brand, logo]], colWidths=[content_width - 1.05 * inch, 1.05 * inch])
            header.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), theme.primary),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ]))
            story.extend([header, Spacer(1, 10)])

        metadata = Table([[
            _metadata_cell(
                "Subject", "Public research", styles["STWMetaLabel"], styles["STWMetaValue"], content_width / 4, theme,
                                                                                              ),
            _metadata_cell(
                "Topic", display_topic, styles["STWMetaLabel"], styles["STWMetaValue"], content_width / 4, theme,
                                                                                        ),
            _metadata_cell(
                "Resource type", "Research brief", styles["STWMetaLabel"], styles["STWMetaValue"], content_width / 4, theme,
                                                                                                   ),
            _metadata_cell(
                "Generated", generated, styles["STWMetaLabel"], styles["STWMetaValue"], content_width / 4, theme,
                                                                                        ),
        ]], colWidths=[content_width / 4] * 4)
        metadata.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.extend([metadata, Spacer(1, 9)])
        story.append(_section_bar("Overview", styles["STWSectionBar"], content_width, theme))
        summary = Table([[
            Paragraph(
                f"This report compiles public reference material on <b>{escape(display_topic)}</b>. "
                "The summaries below are source excerpts, not independently verified conclusions.",
                styles["STWBody"],
            )
        ]], colWidths=[content_width])
        summary.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), theme.background),
            ("BOX", (0, 0), (-1, -1), 0.6, theme.border),
            ("LINEBEFORE", (0, 0), (0, 0), 3, theme.accent),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        story.extend([summary, Spacer(1, 9)])
        story.append(_section_bar("Key Concepts and Details", styles["STWSectionBar"], content_width, theme))
        story.append(Spacer(1, 6))

        for index, source in enumerate(report.sources, 1):
            source_title = _safe_paragraph(
                f'<font color="{theme.secondary.hexval()}">{index:02d} | </font>{escape(source.title)}',
                styles["STWSourceTitle"],
                theme,
                is_already_xml=True,
            )
            paragraphs = [p.strip() for p in source.text.split("\n") if p.strip()]
            body_paragraphs = [
                _safe_paragraph(p, styles["STWBody"], theme)
                for p in (paragraphs if paragraphs else [source.text])
            ]
            card_rows = [[source_title]] + [[p] for p in body_paragraphs]
            card = Table(card_rows, colWidths=[content_width])
            card.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), theme.background),
                ("BOX", (0, 0), (-1, -1), 0.5, theme.border),
                ("LINEBEFORE", (0, 0), (0, -1), 2.5, theme.accent),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))
            story.extend([card, Spacer(1, 6)])

        story.extend([
            _section_bar("Historical and Technical Context", styles["STWSectionBar"], content_width, theme),
            Spacer(1, 5),
            Paragraph(
                f"The collected material covers {len(report.sources)} distinct source(s). "
                "Consult the references below for context and further detail.",
                styles["STWBody"],
            ),
            Spacer(1, 8),
            _section_bar("References and Sources", styles["STWSectionBar"], content_width, theme),
            Spacer(1, 5),
        ])
        for index, source in enumerate(report.sources, 1):
            label = escape(source.title)
            url = escape(source.url, {'"': "&quot;"})
            story.append(Paragraph(
                f'{index}. <link href="{url}" color="{theme.secondary.hexval()}">{label}</link>',
                styles["STWBody"],
            ))
        document = SimpleDocTemplate(
            str(pdf_path), pagesize=A4, rightMargin=0.55 * inch,
            leftMargin=0.55 * inch, topMargin=0.55 * inch, bottomMargin=0.7 * inch,
            title=f"{report.topic} | STW Lang Research Report",
            author="Santosh TechWorks",
        )
        setattr(document, "_stw_theme", theme)
        document.build(story, onFirstPage=_footer, onLaterPages=_footer)
    except STWError:
        raise
    except (OSError, ValueError) as exc:
        raise STWError(f"Could not generate the research report: {exc}") from exc
    return pdf_path, md_path


def write_pdf(
        source_content_or_path: str | Path,
        location: str | Path | None = None,
        output_filename: str | None = None,
        theme_name: str = "hero",
        assets: str | Path | dict[str, Any] | None = None,
        title: str = "Document",
        overwrite: bool = False,
) -> Path:
    """Generate a PDF document from text, markdown content, or a file."""
    location_path = Path(location).expanduser().resolve() if location else Path.cwd().resolve()
    if is_critical_path(location_path):
        raise STWError(f"PDF output directory is protected: {location_path}")

    filename = output_filename or "Document.pdf"
    if not filename.lower().endswith(".pdf"):
        filename += ".pdf"
    if Path(filename).name != filename or filename in (".", "..") or any(char in filename for char in ("/", "\\")):
        raise STWError(f"PDF output filename must be a filename, not a path: {filename}")
    theme = get_theme(theme_name)
    asset_file = _resolve_visual_asset(assets)
    content_text = ""
    source_path = None
    if isinstance(source_content_or_path, (str, Path)):
        candidate = Path(source_content_or_path).expanduser()
        try:
            if candidate.is_file():
                source_path = candidate
                content_text = candidate.read_text(encoding="utf-8")
                if not output_filename:
                    filename = f"{candidate.stem}.pdf"
            else:
                content_text = str(source_content_or_path)
        except (OSError, UnicodeError) as exc:
            raise STWError(f"Could not read PDF source {candidate}: {exc}") from exc

    pdf_path = location_path / filename
    if is_protected_target(pdf_path):
        raise STWError(f"PDF output is a protected system path: {pdf_path}")
    if pdf_path.exists() and not overwrite:
        raise STWError(f"Refusing to overwrite existing PDF: {pdf_path}")
    try:
        location_path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise STWError(f"Could not create PDF output directory {location_path}: {exc}") from exc

    chosen_logo = asset_file if asset_file and asset_file.is_file() else LOGO

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="STWPDFMasthead", parent=styles["BodyText"], fontName="Helvetica-Bold",
        fontSize=7, leading=10, textColor=theme.accent, spaceAfter=2,
    ))
    styles.add(ParagraphStyle(
        name="STWPDFTitle", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=16, leading=19, textColor=colors.white, alignment=TA_LEFT, spaceAfter=2,
    ))
    styles.add(ParagraphStyle(
        name="STWPDFSub", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=7.5, leading=10, textColor=colors.HexColor("#CBD5E1"),
    ))
    styles.add(ParagraphStyle(
        name="STWPDFSection", parent=styles["Heading2"], fontName="Helvetica-Bold",
        fontSize=11, leading=14, textColor=theme.primary, spaceBefore=10, spaceAfter=4,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="STWPDFBody", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=9, leading=13, textColor=theme.text, spaceAfter=6,
    ))

    width, _ = A4
    content_width = width - 1.1 * inch
    story: list[Any] = []

    doc_title = title
    if source_path:
        doc_title = source_path.stem.replace("_", " ")

    if chosen_logo and chosen_logo.is_file():
        logo_img = Image(str(chosen_logo), width=0.8 * inch, height=0.8 * inch, kind="proportional")
        brand = [
            Paragraph("SANTOSH TECHWORKS | PDF ENGINE", styles["STWPDFMasthead"]),
            Paragraph(escape(doc_title), styles["STWPDFTitle"]),
            Paragraph(f"Visual Theme: {theme.name.capitalize()}", styles["STWPDFSub"]),
        ]
        header = Table([[brand, logo_img]], colWidths=[content_width - 1.0 * inch, 1.0 * inch])
        header.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), theme.primary),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        story.extend([header, Spacer(1, 12)])

    parsed_story = _parse_markdown_to_story(content_text, styles, theme, content_width)
    story.extend(parsed_story)

    document = SimpleDocTemplate(
        str(pdf_path), pagesize=A4, rightMargin=0.55 * inch,
        leftMargin=0.55 * inch, topMargin=0.55 * inch, bottomMargin=0.7 * inch,
        title=f"{doc_title} | STW Lang PDF",
        author="Santosh TechWorks",
    )
    setattr(document, "_stw_theme", theme)
    reserved_output = False
    try:
        if not overwrite:
            with pdf_path.open("xb"):
                pass
            reserved_output = True
        document.build(story, onFirstPage=_footer, onLaterPages=_footer)
    except FileExistsError as exc:
        raise STWError(f"Refusing to overwrite existing PDF: {pdf_path}") from exc
    except Exception as exc:
        if reserved_output:
            pdf_path.unlink(missing_ok=True)
        raise STWError(f"Could not generate PDF {pdf_path}: {exc}") from exc
    return pdf_path


def _split_markdown_blocks(content_text: str) -> list[tuple[str, list[str]]]:
    """Line-by-line state machine that splits Markdown into typed structural blocks."""
    normalized = content_text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    blocks: list[tuple[str, list[str]]] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # 1. Fenced code block (``` or ~~~)
        if stripped.startswith("```") or stripped.startswith("~~~"):
            fence = stripped[:3]
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith(fence):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1  # consume closing fence
            blocks.append(("code", code_lines))
            continue

        # 2. Standalone display math block ($$ ... $$)
        if stripped.startswith("$$"):
            math_lines = [stripped]
            if not (stripped.endswith("$$") and len(stripped) > 2):
                i += 1
                while i < n:
                    math_lines.append(lines[i])
                    if lines[i].strip().endswith("$$"):
                        break
                    i += 1
            i += 1
            blocks.append(("math_block", math_lines))
            continue

        # 3. Horizontal rule
        if re.match(r"^(?:-\s*){3,}$|^(?:\*\s*){3,}$|^(?:_\s*){3,}$", stripped):
            blocks.append(("hr", [stripped]))
            i += 1
            continue

        # 4. ATX Headings (# through ######)
        if re.match(r"^#{1,6}\s+", stripped):
            blocks.append(("heading", [stripped]))
            i += 1
            continue

        # 5. Blockquotes / Callouts (> ...)
        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                quote_lines.append(lines[i])
                i += 1
            blocks.append(("quote", quote_lines))
            continue

        # 6. Markdown Table (header line with | followed by separator |---|)
        if "|" in stripped and (i + 1) < n and re.match(r"^\s*\|?\s*:?-+:?\s*\|", lines[i + 1].strip()):
            table_lines: list[str] = []
            while i < n and "|" in lines[i].strip() and lines[i].strip():
                table_lines.append(lines[i])
                i += 1
            blocks.append(("table", table_lines))
            continue

        # 7. Bullet or Numbered List
        if re.match(r"^\s*(?:[*\-+]\s+|\d+[.)]\s+)", line):
            list_lines: list[str] = []
            while i < n:
                curr = lines[i]
                curr_s = curr.strip()
                if not curr_s:
                    break
                if re.match(r"^\s*(?:[*\-+]\s+|\d+[.)]\s+)", curr):
                    list_lines.append(curr)
                    i += 1
                elif curr.startswith(("  ", "\t")) and not curr_s.startswith(("#", ">", "```")):
                    # Continuation line of previous list item
                    list_lines[-1] = list_lines[-1] + " " + curr_s
                    i += 1
                else:
                    break
            blocks.append(("list", list_lines))
            continue

        # 8. Standard Paragraph (collect contiguous lines until structural boundary)
        para_lines: list[str] = []
        while i < n:
            curr = lines[i]
            curr_s = curr.strip()
            if not curr_s:
                break
            if (
                    curr_s.startswith(("```", "~~~", ">", "$$"))
                    or re.match(r"^#{1,6}\s+", curr_s)
                    or re.match(r"^(?:-\s*){3,}$|^(?:\*\s*){3,}$|^(?:_\s*){3,}$", curr_s)
                    or re.match(r"^\s*(?:[*\-+]\s+|\d+[.)]\s+)", curr)
                    or ("|" in curr_s and (i + 1) < n and re.match(r"^\s*\|?\s*:?-+:?\s*\|", lines[i + 1].strip()))
            ):
                break
            para_lines.append(curr_s)
            i += 1
        blocks.append(("paragraph", [" ".join(para_lines)]))

    return blocks


def _build_table_flowable(
        lines: list[str],
        styles: Any,
        theme: PDFTheme,
        content_width: float,
) -> Table | None:
    """Build a styled, auto-proportioned ReportLab Table from Markdown table lines."""
    table_rows: list[list[str]] = []
    for line in lines:
        if re.match(r"^\s*\|?\s*:?-+:?\s*\|", line.strip()):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        table_rows.append(cells)

    if not table_rows:
        return None

    col_count = max(len(r) for r in table_rows)
    if col_count == 0:
        return None

    # Compute content-weighted column widths (clamped so narrow columns don't collapse)
    raw_weights = [1.0] * col_count
    for row in table_rows:
        for c_idx in range(min(col_count, len(row))):
            visible_len = max(4, min(45, len(re.sub(r"[\$`*_]", "", row[c_idx]))))
            raw_weights[c_idx] = max(raw_weights[c_idx], float(visible_len))
    total_weight = sum(raw_weights)
    col_widths = [(w / total_weight) * content_width for w in raw_weights]

    header_cell_style = ParagraphStyle(
        name="STWTableHeaderCell",
        parent=styles["BodyText"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=11,
        textColor=theme.bar_text,
    )
    body_cell_style = ParagraphStyle(
        name="STWTableBodyCell",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=theme.text,
    )

    formatted_table_data: list[list[Paragraph]] = []
    for r_idx, row in enumerate(table_rows):
        is_header = r_idx == 0
        cell_style = header_cell_style if is_header else body_cell_style
        row_cells = []
        for c_idx in range(col_count):
            cell_raw = row[c_idx] if c_idx < len(row) else ""
            row_cells.append(_safe_paragraph(cell_raw, cell_style, theme))
        formatted_table_data.append(row_cells)

    table = Table(formatted_table_data, colWidths=col_widths, repeatRows=1)
    t_style = [
        ("BACKGROUND", (0, 0), (-1, 0), theme.primary),
        ("BOX", (0, 0), (-1, -1), 0.5, theme.border),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, theme.border),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    for r_idx in range(1, len(formatted_table_data)):
        bg = theme.background if r_idx % 2 == 1 else colors.white
        t_style.append(("BACKGROUND", (0, r_idx), (-1, r_idx), bg))
    table.setStyle(TableStyle(t_style))
    return table


def _parse_markdown_to_story(
        content_text: str,
        styles: Any,
        theme: PDFTheme,
        content_width: float,
) -> list[Any]:
    """Parse Markdown text into structured ReportLab flowable elements."""
    story: list[Any] = []
    blocks = _split_markdown_blocks(content_text)

    style_h1 = ParagraphStyle(
        name="STWPDFH1", parent=styles["BodyText"], fontName="Helvetica-Bold",
        fontSize=12.5, leading=16, textColor=colors.white,
    )
    style_h2 = ParagraphStyle(
        name="STWPDFH2", parent=styles["Heading2"], fontName="Helvetica-Bold",
        fontSize=11.5, leading=15, textColor=theme.primary, spaceBefore=12, spaceAfter=4,
        keepWithNext=True,
    )
    style_h3 = ParagraphStyle(
        name="STWPDFH3", parent=styles["Heading3"], fontName="Helvetica-Bold",
        fontSize=10, leading=13, textColor=theme.secondary, spaceBefore=8, spaceAfter=3,
        keepWithNext=True,
    )
    style_h4 = ParagraphStyle(
        name="STWPDFH4", parent=styles["BodyText"], fontName="Helvetica-Bold",
        fontSize=9, leading=12, textColor=theme.primary, spaceBefore=6, spaceAfter=2,
        keepWithNext=True,
    )
    style_body = styles["STWPDFBody"]
    style_math_block = ParagraphStyle(
        name="STWPDFMathBlock", parent=styles["BodyText"], fontName="Helvetica-Bold",
        fontSize=9.5, leading=13, textColor=theme.primary, alignment=TA_CENTER,
    )
    style_list = ParagraphStyle(
        name="STWPDFList", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=8.5, leading=12, textColor=theme.text, spaceAfter=3,
        leftIndent=16, firstLineIndent=-11,
    )
    style_callout_title = ParagraphStyle(
        name="STWPDFCalloutTitle", parent=styles["BodyText"], fontName="Helvetica-Bold",
        fontSize=8.5, leading=11, textColor=colors.white,
    )
    style_callout_body = ParagraphStyle(
        name="STWPDFCalloutBody", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=8.2, leading=11.5, textColor=theme.primary, spaceAfter=3,
    )
    style_callout_answer = ParagraphStyle(
        name="STWPDFCalloutAnswer", parent=styles["BodyText"], fontName="Helvetica-Bold",
        fontSize=8.5, leading=12, textColor=colors.HexColor("#065F46"),
    )
    style_code = ParagraphStyle(
        name="STWPDFCode", parent=styles["BodyText"], fontName="Courier",
        fontSize=8, leading=11, textColor=theme.primary, spaceAfter=2,
    )

    for block_type, lines in blocks:
        if block_type == "code":
            code_paragraphs = [
                Paragraph(escape(_strip_emojis_for_type1(line)) if line.strip() else "&nbsp;", style_code)
                for line in lines
            ]
            if not code_paragraphs:
                code_paragraphs = [Paragraph("&nbsp;", style_code)]
            card = Table([[code_paragraphs]], colWidths=[content_width])
            card.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("BOX", (0, 0), (-1, -1), 0.5, theme.border),
                ("LINEBEFORE", (0, 0), (0, -1), 2.5, theme.accent),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))
            story.extend([card, Spacer(1, 6)])

        elif block_type == "math_block":
            raw_math = " ".join(lines).strip()
            if raw_math.startswith("$$") and raw_math.endswith("$$") and len(raw_math) > 4:
                raw_math = raw_math[2:-2].strip()
            converted = _convert_latex_expr(raw_math)
            math_p = _safe_paragraph(f"<b>{converted}</b>", style_math_block, theme, is_already_xml=True)
            card = Table([[math_p]], colWidths=[content_width])
            card.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), theme.background),
                ("BOX", (0, 0), (-1, -1), 0.5, theme.border),
                ("LINEBEFORE", (0, 0), (0, -1), 2.5, theme.accent),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))
            story.extend([card, Spacer(1, 6)])

        elif block_type == "table":
            table = _build_table_flowable(lines, styles, theme, content_width)
            if table is not None:
                story.extend([table, Spacer(1, 7)])

        elif block_type == "quote":
            clean_lines = [re.sub(r"^\s*>\s?", "", l) for l in lines]
            quote_text = "\n".join(clean_lines).strip()
            is_numerical = any(
                k in quote_text.lower()
                for k in (
                    "numerical", "given data:", "given:", "to find:",
                    "formula", "step-by-step", "calculation:", "final answer:", "📐",
                )
            )

            if is_numerical:
                header_p = Paragraph("NUMERICAL PROBLEM & STEP-BY-STEP SOLUTION", style_callout_title)
                card_rows: list[Any] = []
                for line in clean_lines:
                    line_clean = line.strip()
                    if not line_clean:
                        continue
                    if any(marker in line_clean.lower() for marker in ("final answer:", "🟢")):
                        ans_p = _safe_paragraph(line_clean, style_callout_answer, theme)
                        ans_box = Table([[ans_p]], colWidths=[content_width - 20])
                        ans_box.setStyle(TableStyle([
                            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#ECFDF5")),
                            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#A7F3D0")),
                            ("LEFTPADDING", (0, 0), (-1, -1), 7),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                            ("TOPPADDING", (0, 0), (-1, -1), 4),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                        ]))
                        card_rows.append(ans_box)
                    else:
                        card_rows.append(_safe_paragraph(line_clean, style_callout_body, theme))

                if not card_rows:
                    card_rows.append(Paragraph("&nbsp;", style_callout_body))

                card_content = Table([[header_p]] + [[r] for r in card_rows], colWidths=[content_width])
                card_content.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), theme.primary),
                    ("BACKGROUND", (0, 1), (-1, -1), theme.background),
                    ("BOX", (0, 0), (-1, -1), 0.6, theme.border),
                    ("LINEBEFORE", (0, 0), (0, -1), 3.5, theme.accent),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]))
                story.extend([card_content, Spacer(1, 7)])
            else:
                paras = [
                    _safe_paragraph(l, style_callout_body, theme)
                    for l in clean_lines if l.strip()
                ]
                if not paras:
                    paras = [Paragraph("&nbsp;", style_callout_body)]
                card = Table([[paras]], colWidths=[content_width])
                card.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), theme.background),
                    ("BOX", (0, 0), (-1, -1), 0.5, theme.border),
                    ("LINEBEFORE", (0, 0), (0, -1), 3.0, theme.accent),
                    ("LEFTPADDING", (0, 0), (-1, -1), 9),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]))
                story.extend([card, Spacer(1, 6)])

        elif block_type == "hr":
            story.append(
                HRFlowable(width="100%", thickness=0.8, color=theme.border, spaceBefore=6, spaceAfter=6)
            )

        elif block_type == "heading":
            raw_heading = lines[0]
            level = len(raw_heading) - len(raw_heading.lstrip("#"))
            heading_text = raw_heading.lstrip("#").strip()

            if level == 1:
                story.extend([
                    _section_bar(heading_text, style_h1, content_width, theme),
                    Spacer(1, 5),
                ])
            elif level == 2:
                story.extend([
                    _safe_paragraph(heading_text, style_h2, theme),
                    HRFlowable(width="100%", thickness=0.5, color=theme.border, spaceBefore=2, spaceAfter=4),
                ])
            elif level == 3:
                story.append(_safe_paragraph(heading_text, style_h3, theme))
            else:
                story.append(_safe_paragraph(heading_text, style_h4, theme))

        elif block_type == "list":
            for line in lines:
                m = re.match(r"^(\s*)([*\-+]|\d+[.)])\s+(.*)", line)
                if m:
                    indent_spaces = len(m.group(1).replace("\t", "    "))
                    raw_marker = m.group(2).strip()
                    item_text = m.group(3).strip()
                    bullet_glyph = "•" if raw_marker in ("*", "-", "+") else escape(raw_marker)
                    formatted_item = _format_markdown_inline(item_text, theme)
                    item_style = (
                        style_list
                        if indent_spaces < 2
                        else ParagraphStyle(
                            name=f"STWPDFSubList_{indent_spaces}",
                            parent=style_list,
                            leftIndent=16 + min(36, indent_spaces * 6),
                        )
                    )
                    xml_line = (
                        f'<font color="{theme.secondary.hexval()}"><b>{bullet_glyph}</b></font> {formatted_item}'
                    )
                    story.append(_safe_paragraph(xml_line, item_style, theme, is_already_xml=True))
                else:
                    story.append(_safe_paragraph(line.strip(), style_body, theme))
            story.append(Spacer(1, 4))

        elif block_type == "paragraph":
            story.append(_safe_paragraph(lines[0], style_body, theme))

    return story