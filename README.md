# STW Lang 2.0

Presented by **Santosh TechWorks** | Author: **Santosh Choubey**

STW Lang is a human-friendly automation domain-specific language, desktop GUI application framework, educational study space engine, and developer CLI built in Python.

## Installation

```bash
pip install stw-lang
```

Or from source / editable mode:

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

Execute an inline command:

```bash
stw -c "RESEARCH \"Artificial Intelligence\" TO \"reports\""
```

Launch the interactive REPL:

```bash
stw
```

## Features

- **Declarative & Imperative Scripting (.stw):** English-like automation commands for file manipulation, system queries, process launches, data structures, and program flow.
- **Desktop Application Engine:** Multi-platform windowing engine (PySide6 / Qt backend) supporting custom layouts, live futuristic themes, responsive component placement, and event handlers.
- **Selective On-Demand Modules:** `stwOperations`, `stwWebOperations`, `stwPDFOperations`, `stwStudySpace`.
- **Web Scraping & LLM Research Refinement:** Autonomous multi-source search, text extraction, and section-by-section content polishing.
- **PDF & Visual Report Engine:** ReportLab compiler with theme presets (`hero`, `professional`, `vibrant`).
- **Developer Workflows:** Non-destructive CLI control for Python (`PY`), Git (`GIT`), and Flutter (`FLUTTER`).
- **STW Doctor:** Diagnostic tool for validating environment PATH, dependencies, virtual environments, and automated fixes.

For complete documentation, script templates, and language references, see [tutorial.md](https://github.com/santoshtechworks108-collab/stw-lang/blob/main/tutorial.md).

## License

Copyright (c) Santosh TechWorks. All rights reserved.
