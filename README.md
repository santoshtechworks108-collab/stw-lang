# STW Lang 2.0

Presented by **Santosh TechWorks** | Author: **Santosh Choubey**

STW Lang is a human-friendly automation domain-specific language, desktop GUI application framework, educational study space engine, and developer CLI built in Python.

## Installation

Install from PyPI:

```bash
pip install --upgrade stw-lang
```

Or install from source in editable mode:

```bash
pip install -e .
```

## Quick Start

Execute an STW script:

```bash
stw script.stw
```

Validate syntax:

```bash
stw check script.stw
```

Run environment diagnostics:

```bash
stw doctor
```

Execute an inline research command:

```bash
stw -c "RESEARCH \"Artificial Intelligence\" TO \"reports\""
```

Try the tweakable humor engine inline:

```bash
stw -c "TELL me Jokes --hindi-lang --Teacher&Students"
```

Launch the interactive REPL:

```bash
stw
```

## Features

- **Declarative & Imperative Scripting (.stw):** English-like automation commands (`Alotment:`, `MANIPULATE DATA:`, `IF`, `REPEAT`, `FOR EACH`, `WHILE`) for file manipulation, system queries, process launches, data structures, and program flow.
- **Desktop Application Engine:** Multi-platform windowing engine (PySide6 / Qt backend) supporting custom layouts, live futuristic themes (`FUTURISTIC --LIVE(CELESTIAL)`), responsive component placement, and event handlers.
- **Selective On-Demand Modules:**
    - `stwOperations` — Filesystem, directory, and recoverable STW Trash (`BURN` / `RESTORE`) management.
    - `stwWebOperations` — Autonomous web search, multi-source scraping, and research reporting.
    - `stwPDFOperations` — Branded PDF document generation and theme management.
    - `stwStudySpace` — Curriculum-aligned notes, concept mind maps, interactive quizzes, and multi-tier exam question banks.
    - `stwJokes` — Local-first 124-joke seed bank (`stwjokes.json`) with tweakable modifiers (`--hindi-lang`, `--Teacher&Students`, `--mom-son`, `--python`, `--mathematics`, `--science`, `--ai`) and Sobha AI fallback.
- **Web Scraping & Sobha AI LLM Refiner (`LLM ON` / `LLM OFF` / `LLM STATUS`):** Pre-scrape educational query optimization and sequential section-by-section Markdown refinement powered by OpenAI-compatible local or hosted LLMs.
- **PDF & Visual Report Engine:** ReportLab compiler with theme presets (`hero`, `professional`, `vibrant`).
- **Developer Workflows:** Integrated CLI and REPL control for Python (`PY`), `pip`, Git (`GIT`), and Flutter (`FLUTTER`).
- **STW Doctor:** Diagnostic tool for validating environment PATH, dependencies, virtual environments, and automated fixes.

For complete documentation, script templates, and language references, see [tutorial.md](https://github.com/santoshtechworks108-collab/stw-lang/blob/main/tutorial.md).

## License

Copyright (c) Santosh TechWorks. All rights reserved.