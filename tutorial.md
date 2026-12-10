# STW Lang 2.0 — Comprehensive Tutorial & Execution Guide

Presented by **Santosh TechWorks** | Author: **Santosh Choubey**

Welcome to the definitive reference manual and ready-to-use template suite for **STW Lang 2.0**. STW (Santosh TechWorks Automation Language) is a human-friendly domain-specific automation language, desktop application framework, developer CLI, and AI-driven study space engine built in Python.

---

## 1. Project Overview & Architecture

### 1.1 What STW Project Does
STW Lang simplifies desktop automation, file and directory management, web scraping, educational research reporting, PDF creation, developer environment orchestration (Python, Git, Flutter), tweakable classroom/developer humor (`stwJokes`), and GUI desktop app building into readable, high-level commands and scripts.

Key capabilities include:
- **Declarative & Imperative Scripting (.stw):** English-like commands (`Alotment:`, `MANIPULATE DATA:`, `IF`, `REPEAT`, `FOR EACH`, `WHILE`, `FUNCTION`) for file manipulation, system queries, process launches, data structures, and program flow.
- **Desktop Application Engine:** Multi-platform windowing engine (PySide6 / Qt backend) supporting custom layouts (Grid, Vertical, Horizontal), themes (e.g. `FUTURISTIC --LIVE(CELESTIAL)`), responsive component placement, and event handlers.
- **Selective Module Architecture:** On-demand modular runtime extensions loaded via `USE <ModuleName>` (`stwOperations`, `stwWebOperations`, `stwPDFOperations`, `stwStudySpace`, `stwJokes`).
- **Web Scraping & Sobha AI LLM Research Refinement:** Autonomous web search, article extraction, multi-stage LLM query expansion, and sequential chunk-by-chunk content polishing (`LLM ON` / `LLM OFF` / `LLM STATUS`).
- **Local-First Joke Bank (`stwJokes`):** 124-joke local JSON seed bank (`stwjokes.json`) supporting tweakable category and language flags (`--hindi-lang`, `--Teacher&Students`, `--mom-son`, `--python`, `--mathematics`, `--science`, `--ai`) with automatic Sobha AI fallback.
- **PDF & Visual Report Engine:** Automated PDF document generation powered by ReportLab with branded theme presets (`hero`, `professional`, `vibrant`) and visual asset embedding.
- **Developer Workflow Automation:** Standardized, non-destructive CLI and REPL control for Python environments (`PY`), `pip`, Git repositories (`GIT`), and Flutter projects (`FLUTTER`).
- **STW Doctor:** Diagnostic tool for validating environment PATH, dependencies, virtual environments, and automated environment fixes.
- **Deterministic Natural Language Intent Adapter:** Offline request translator that safely maps plain English requests into validated STW commands.

### 1.2 Module & Component Architecture

```
                               +-----------------------------+
                               |     STW CLI & REPL          |
                               |    (stw_lang/cli.py)         |
                               +--------------+--------------+
                                              |
                                              v
                               +-----------------------------+
                               |    Interpreter & Runtime    |
                               |   (stw_lang/interpreter.py) |
                               +--------------+--------------+
                                              |
      +-----------------------+---------------+---------------+-----------------------+
      |                       |                               |                       |
      v                       v                               v                       v
+-----------+       +-------------------+           +-------------------+   +--------------------+
|  Lexer &  |       | Command Registry  |           |  Module Manager   |   | Application Engine |
|  Parser   |       | & Handlers        |           |  (Selective Load) |   | (PySide6 Backend)  |
+-----------+       +-------------------+           +---------+---------+   +--------------------+
                              |                               |
                              v                               v
                    +--------------------+          +-------------------+
                    | File, System, Web, |          | stwOperations     |
                    | Fun, Developer,    |          | stwWebOperations  |
                    | Project & UI Cmds  |          | stwPDFOperations  |
                    +--------------------+          | stwStudySpace     |
                                                    | stwJokes          |
                                                    +---------+---------+
                                                              |
                                                              v
                                                    +-------------------+
                                                    | Scraper, LLM      |
                                                    | Refiner & PDF     |
                                                    | Reporter Engines  |
                                                    +-------------------+
```

- `stw_lang/cli.py`: Entry point for CLI execution (`stw`), script execution, `-c` command evaluation, syntax validation (`check`), and REPL launch.
- `stw_lang/lexer.py`, `parser.py`, `ast_nodes.py`: Tokenizes, parses AST nodes, and validates syntax for `.stw` scripts and interactive commands.
- `stw_lang/interpreter.py`: Evaluates AST nodes, manages variables and scopes in `Environment`, handles control flows (`IF`, `REPEAT`, `FOR`, `WHILE`, `FUNCTION`), and invokes registered commands or modules.
- `stw_lang/registry.py` & `commands/`: Central command registry mapping string patterns to handlers across file, system, web, fun, application, project, UI, and workflow modules.
- `stw_lang/modules/manager.py`: Implements selective on-demand module loading via `USE <ModuleName>`.
  - `stwOperations`: File and filesystem management API.
  - `stwWebOperations`: Web search, research scraping, and report management.
  - `stwPDFOperations`: PDF document compilation and theme manager.
  - `stwStudySpace`: Educational study notes, mind maps, formula handbooks, quizzes, and exam question bank generator.
  - `stwJokes`: Local-first seed bank (`stw_lang/assets/stwjokes.json`) with tweakable flags and Sobha AI fallback.
- `stw_lang/scraper.py`: Multi-source web search (DuckDuckGo, Wikipedia), HTML parsing, text extraction, sentence clipping, and noise filtering.
- `stw_lang/llm_refiner.py`: Pre-scrape search query optimization, post-scrape sequential markdown section polishing, and Sobha AI text generation (`generate_text`).
- `stw_lang/reporter.py`: ReportLab PDF compiler with layout tables, headers, footers, cover pages, and themes (`hero`, `professional`, `vibrant`).
- `stw_lang/application.py` & `backends/pyside6.py`: GUI application parser and Qt window launcher.
- `stw_lang/doctor/`: Diagnostics engine (`diagnostics.py`) and automatic repair runner (`fixer.py`).

---

## 2. CLI Commands & Execution Reference

### 2.1 STW CLI Executable & Flags

The primary command line entry point is `stw`.

| Syntax / Command | Purpose | Required Arguments / Env Vars | Expected Output |
|---|---|---|---|
| `stw` | Starts the interactive STW REPL shell with command history (`~/.stw_lang_history`). | None | STW banner and interactive prompt `stw> `. |
| `stw <script.stw> [args...]` | Executes an STW script file. Passes optional arguments as `$ARGS`. | Path to `.stw` script file. | Execution logs, command outputs, or created files. |
| `stw run <script.stw> [args...]` | Explicit subcommand to run an STW script file. | Path to `.stw` script file. | Execution output or script results. |
| `stw check <script.stw>` | Validates syntax of `.stw` script without executing code. | Path to `.stw` script file. | `Syntax OK: '<script>' validated successfully with zero errors.` or syntax error details. |
| `stw -c "<command>"` or `stw --command "<command>"` | Executes a single STW command inline. | Quoted STW command string. | Result output of the command. |
| `stw --debug` | Enables verbose Python exception tracebacks on unexpected errors. | None (flag). | Standard output plus tracebacks if an error occurs. |
| `stw --version` | Displays installed STW version. | None (flag). | `stw 2.0.3` |

---

### 2.2 Built-in Language & Shell Commands

#### Filesystem Commands
- **`CRT FILE <filename> [AT <location>] [WITH <content>]`**
  - **Purpose:** Creates a file and any missing parent directories.
  - **Arguments:** `<filename>` (required), `AT <location>` (optional path), `WITH <content>` (optional text).
  - **Expected Output:** `Created <path>`
- **`CRT FOLDER <folder_name> [AT <location>]`**
  - **Purpose:** Creates a directory and missing parent folders.
  - **Expected Output:** `Created folder <path>`
- **`WRITE <filename> WITH <content>`**
  - **Purpose:** Overwrites file content with new text.
  - **Expected Output:** `Wrote <path>`
- **`APPEND <filename> WITH <content>`**
  - **Purpose:** Appends text to the end of a file.
  - **Expected Output:** `Appended to <path>`
- **`READ <filename>`**
  - **Purpose:** Reads and displays UTF-8 text from a file.
  - **Expected Output:** `<path>\n\n<content>`
- **`LIST [<directory>]`**
  - **Purpose:** Displays file and directory listing.
  - **Expected Output:** `Contents of <dir>:\n  item1\n  item2`
- **`FIND FILE <pattern> [IN <directory>]`**
  - **Purpose:** Searches for files matching glob/text pattern.
  - **Expected Output:** `Found X matches:\n  <file1>`
- **`COPY FILE <source> TO <destination>`**
  - **Purpose:** Copies file or directory to target location.
  - **Expected Output:** `Copied <src> -> <dst>`
- **`MOVE FILE <source> TO <destination>`**
  - **Purpose:** Moves file or folder to new path.
  - **Expected Output:** `Moved <src> -> <dst>`
- **`RENAME FILE <source> TO <new_name>`**
  - **Purpose:** Renames file or folder.
  - **Expected Output:** `Renamed <src> -> <dst>`
- **`OPEN FILE <filename>`**
  - **Purpose:** Opens file in desktop default program.
  - **Expected Output:** `Opened file <path>`
- **`DEL FILE <filename>` / `DELETE FILE <filename>`**
  - **Purpose:** Deletes file or directory permanently (prompts in interactive mode).
  - **Expected Output:** `Deleted <path>`
- **`BURN <filename_or_pattern>`**
  - **Purpose:** Safely moves target to STW recoverable trash store.
  - **Expected Output:** `BURNED: <path> -> Trash item ID: <id>`
- **`RESTORE <item_id_or_name>`**
  - **Purpose:** Restores item from STW Trash back to original location.
  - **Expected Output:** `Restored <item_id> -> <path>`

#### System, LLM & Module Commands
- **`USE <ModuleName>`**
  - **Purpose:** Loads STW module into current execution scope. Modules: `stwOperations`, `stwWebOperations`, `stwPDFOperations`, `stwStudySpace`, `stwJokes`.
  - **Expected Output:** `Loaded module <ModuleName> successfully.`
- **`LLM ON` / `LLM OFF` / `LLM STATUS`**
  - **Purpose:** Enables, disables, or inspects the Sobha AI LLM refinement pipeline (`STW_LLM_ENABLED`, active endpoint, and model name).
  - **Expected Output:** `LLM refinement is ON (model: qwen2.5:7b, endpoint: http://127.0.0.1:11434/v1).`
- **`HELP [<topic>]`**
  - **Purpose:** Shows global help or specific command syntax.
  - **Expected Output:** Command documentation summary.
- **`CLEAR`**
  - **Purpose:** Clears terminal screen output.
  - **Expected Output:** Terminal screen cleared.
- **`EXIT` / `QUIT` / `BYE`**
  - **Purpose:** Exits STW interactive shell session.
- **`SYS INFO`**
  - **Purpose:** Displays OS, Python version, platform, architecture, and memory summary.
- **`SYS OS`**
  - **Purpose:** Displays OS platform, release, and build details.
- **`SYS MEMORY`**
  - **Purpose:** Displays system RAM total, available, and percentage used.
- **`SYS DISK [<drive>]`**
  - **Purpose:** Displays storage total, used, and free space for disk drive.
- **`SYS PROCESS`**
  - **Purpose:** Lists top active system processes.
- **`SYS ENV`**
  - **Purpose:** Displays current active environment variables.
- **`WAIT <number> [SECONDS|MINUTES]`**
  - **Purpose:** Pauses execution for specified duration.
- **`OPEN URL <url>`**
  - **Purpose:** Launches web link in system default web browser.

#### Fun & Classroom Humor Commands (`stwJokes`)
- **`TELL me Jokes [--<flag> ...]`** / **`JOKE [<topic>] [--<flag> ...]`**
  - **Purpose:** Serves a clean, family-friendly joke from the local 124-joke seed bank (`stwjokes.json`) with optional Sobha AI fallback.
  - **Supported Modifiers:**
    - Language: `--hindi-lang`, `--hinglish`, `--english`
    - Categories: `--Teacher&Students`, `--mom-son`, `--programming`, `--python`, `--mathematics`, `--science`, `--school-exams`, `--logic`, `--ai`
    - Source Overrides: `--local` (force local JSON bank), `--ai` (generate fresh joke via Sobha AI)
  - **Example:** `TELL me Jokes --hindi-lang --Teacher&Students`

#### Application & Doctor Commands
- **`OPEN APP <app_name>`**
  - **Purpose:** Launches an application executable by name (e.g., `notepad`, `calc`).
  - **Expected Output:** `Launched application '<app_name>' (PID: <pid>).`
- **`CLOSE APP <app_name>`**
  - **Purpose:** Prompts confirmation and terminates process by name.
- **`DOCTOR` / `STW DOCTOR [--FULL|--FIX]`**
  - **Purpose:** Runs STW system diagnostics, PATH inspection, dependency checks, or automatic environment repair (`--FIX`).

#### Web & Research Commands
- **`RESEARCH "<topic>" [TO "<directory>"]`** (Alias: `REPORT`)
  - **Purpose:** Researches a topic, scrapes web sources, refines content via LLM pipeline, and compiles Markdown and PDF reports.
  - **Expected Output:** `Research reports generated:\n  PDF <path.pdf>\n  Markdown <path.md>`
- **`SRCH "<query>"`** / **`SEARCH "<query>"`**
  - **Purpose:** Opens default web browser searching DuckDuckGo.
- **`YT "<query>"`** / **`YOUTUBE "<query>"`**
  - **Purpose:** Opens YouTube video search results in browser.

#### Developer Workflow Commands
- **Python & Pip Workflow (`PY` / `pip`):**
  - `PY VERSION`: Lists all detected Python executables on PATH.
  - `PY CHECK`: Inspects python availability and highlights selected interpreter.
  - `PY SELECT "<path>"`: Sets active Python binary for subsequent STW commands.
  - `PY RUN "<script.py>" [args...]`: Executes python script non-destructively.
  - `PY INSTALL "<package>"` or `pip install <package>`: Installs pip package in active Python environment.
  - `PY LIST PACKAGES` or `pip list`: Lists installed pip packages in active Python environment.
  - `PY SHOW PACKAGE "<pkg>"` or `pip show <package>`: Shows detailed pip package info.
  - `PY VENV CREATE "<path>"`: Creates Python virtual environment.
  - `PY VENV ACTIVATE "<path>"`: Activates virtual environment in STW scope.
  - `PY VENV INFO`: Shows current active virtual environment.
- **Git Workflow (`GIT`):**
  - `GIT INIT`: Initializes Git repository in working directory.
  - `GIT STATUS`: Shows repository status and branch info.
  - `GIT ADD ALL`: Stages all changes.
  - `GIT COMMIT "<message>"`: Creates commit with message.
  - `GIT LOG`: Shows recent commit history summary.
  - `GIT BRANCH`: Lists branches.
  - `GIT BRANCH CREATE "<name>"`: Creates new branch.
  - `GIT BRANCH SWITCH "<name>"`: Prompts confirmation and switches branch.
  - `GIT PULL`: Prompts confirmation and pulls remote changes.
  - `GIT PUSH`: Pushes commits to configured remote repository.
- **Flutter Workflow (`FLUTTER`):**
  - `FLUTTER VERSION`: Displays Flutter SDK version.
  - `FLUTTER DOCTOR`: Runs Flutter environment diagnostics.
  - `FLUTTER CREATE "<project_name>"`: Creates new Flutter app.
  - `FLUTTER RUN`: Runs Flutter app on target device.
  - `FLUTTER BUILD APK`: Compiles release Android APK.
  - `FLUTTER CLEAN`: Prompts confirmation and removes build/ cache.
  - `FLUTTER PUB GET`: Prompts confirmation and fetches pub dependencies.

#### Deterministic Intent & Project Commands
- **`INTERPRET "<natural language request>"`**
  - **Purpose:** Converts plain-English requests (e.g. "Create a folder named Demo") to validated STW commands offline.
- **`GEN README`** / **`GENERATE README`**
  - **Purpose:** Auto-generates structured `README.md` in current project folder.

---

## 3. Ready-to-Use & Placeholder Script Templates

Below are complete, copy-pasteable templates for every major workflow supported by STW Lang.

---

### Template 1: Automated Research & PDF Generation Script (`.stw`)

Save this file as `research_workflow.stw` and run with: `stw research_workflow.stw`

```stw
# ==============================================================================
# STW Lang 2.0 Template: Automated Web Research & PDF Report Generator
# Purpose: Researches a topic, refines markdown content, and builds a PDF report.
# ==============================================================================

# 1. Load required STW modules
USE stwWebOperations
USE stwPDFOperations
USE stwOperations

# 2. Assign topic and destination directory
Alotment:
Topic = "Quantum Computing Principles and Applications"
Output_Directory = "outputs/quantum_research"
SAVE

SHOW "Querying for: " + Topic + " -> Output: " + Output_Directory

# 3. Create target directory
CRT FOLDER "[Output_Directory]"
SHOW "Created directory: " + Output_Directory

# 4. Enable Sobha AI LLM refinement & execute research pipeline
LLM ON
RESEARCH Topic TO Output_Directory

# 5. Verify and open generated PDF report
PRINT "Research workflow completed successfully."
OPEN FILE "[Output_Directory]/Quantum_Computing_Principles_and_Applications_Report.pdf"
```

#### Example Output:
- **Generated Markdown:** `outputs/quantum_research/Quantum_Computing_Principles_and_Applications_Report.md`
- **Generated PDF:** `outputs/quantum_research/Quantum_Computing_Principles_and_Applications_Report.pdf` (Styled with `hero` theme, cover title block, table of contents, and masthead logo).

---

### Template 2: Study Space Notes & Exam Question Bank Script (`.stw` & Python)

Save this file as `study_generator.stw` and run with: `stw study_generator.stw`

```stw
# ==============================================================================
# STW Lang 2.0 Template: Study Notes & Comprehensive Exam Question Bank
# Purpose: Generates ICSE/CBSE notes, formulas, mind maps, and multi-tier question banks.
# ==============================================================================

USE stwStudySpace
USE stwPDFOperations
USE stwOperations

# Configurable Parameters
[PLACEHOLDER_SUBJECT_TOPIC] = "Refraction of Light"
[PLACEHOLDER_CLASS_GRADE] = "Class 8 ICSE"
[PLACEHOLDER_DESTINATION_DIR] = "outputs/physics_class8"

# 1. Create target output directory
CRT FOLDER "[PLACEHOLDER_DESTINATION_DIR]"

PRINT "Generating study notes and mind map for " + [PLACEHOLDER_SUBJECT_TOPIC]

# 2. Optional classroom ice-breaker while preparing notes
TELL me Jokes --hindi-lang --Teacher&Students
```

#### Python Equivalent Template (`generate_study_space.py`):
```python
"""STW Study Space Automation Script (Python API)."""

from pathlib import Path
from stw_lang.runtime import Runtime
from stw_lang.modules.study_space import STWStudySpace

# Initialize STW Runtime & Module
runtime = Runtime.get_instance()
study_space = STWStudySpace()
study_space.load(runtime)

# ------------------------------------------------------------------------------
# PLACEHOLDER CONFIGURATION
# ------------------------------------------------------------------------------
TOPIC = "[PLACEHOLDER: Refraction of Light]"
GRADE = "[PLACEHOLDER: Class 8 ICSE]"
OUTPUT_DIR = Path("[PLACEHOLDER: outputs/class8_physics]")
THEME = "[PLACEHOLDER: hero]"  # Options: 'hero', 'professional', 'vibrant'

# 1. Generate Comprehensive Exam Notes & Mind Map
print(f"Generating notes for '{TOPIC}' ({GRADE})...")
md_notes, pdf_notes = study_space.generate_notes(
    topic=TOPIC,
    destination=OUTPUT_DIR,
    depth="Comprehensive",
    include_mindmap=True,
    exam_ready=True,
    theme=THEME,
    output_format="both",
    grade=GRADE
)
print(f"Notes Generated: {md_notes} | {pdf_notes}")

# 2. Generate Multi-Tier Exam Question Bank
print("Generating exam question bank with marking schemes...")
md_qb, pdf_qb = study_space.generate_question_bank(
    book_title="Concise Physics",
    grade_class=GRADE,
    chapter=TOPIC,
    destination=OUTPUT_DIR,
    exam_ready=True,
    marking_tiers=["1 Mark (MCQ/Short)", "2 Marks (Conceptual)", "3 Marks (Numerical)", "5 Marks (Long/Diagram)"],
    quiz_count="Numerous",
    theme=THEME
)
print(f"Question Bank Generated: {md_qb} | {pdf_qb}")
```

#### Example Output:
- `chapter-10_Refraction_of_light_ICSE_Notes.md` & `.pdf`
- Includes: Formula Summaries, Concept Mind Map, Key Definitions, Sample Solved Numericals, and 1/2/3/5-Mark Exam Questions with detailed Marking Schemes.

---

### Template 3: Interactive Quiz & Assessment Engine Script (Python)

```python
"""STW Interactive Quiz Engine Script."""

from stw_lang.runtime import Runtime
from stw_lang.modules.study_space import STWStudySpace

runtime = Runtime.get_instance()
study = STWStudySpace()

# ------------------------------------------------------------------------------
# PLACEHOLDER CONFIGURATION
# ------------------------------------------------------------------------------
QUIZ_TOPIC = "[PLACEHOLDER: Photosynthesis and Plant Respiration]"
STUDENT_NAME = "[PLACEHOLDER: Alex Developer]"
QUESTION_COUNT = 5  # Number of quiz questions

# 1. Prepare Quiz Questions
print(f"Preparing {QUESTION_COUNT} questions on {QUIZ_TOPIC}...")
questions = study.prepare_quiz(
    topic=QUIZ_TOPIC,
    quiz_count=QUESTION_COUNT,
    timer_sec=30,
    level="High School"
)

# 2. Simulate User Answers (or prompt user input)
user_answers = {}
for q in questions:
    print(f"\nQuestion {q.id}: {q.question}")
    for option in q.options:
        print(f"  {option}")
    # PLACEHOLDER: Pick answer option (e.g. "A")
    user_answers[q.id] = q.options[0][0] if q.options else "A"

# 3. Evaluate Quiz Performance
result = study.evaluate_quiz_performance(
    username=STUDENT_NAME,
    questions=questions,
    user_answers=user_answers
)

# 4. Display Results Summary
print("\n==========================================")
print(f"Quiz Results for {result.username}")
print(f"Score: {result.score} / {result.total} ({result.grade_label})")
print("Weak Areas:", ", ".join(result.weak_areas) if result.weak_areas else "None")
print("Recommendations:", ", ".join(result.recommendations))
print("==========================================")
```

---

### Template 4: Desktop GUI Application Script (`.stw`)

Save this file as `calculator_app.stw` and run with: `stw calculator_app.stw`

```stw
# ==============================================================================
# STW Lang 2.0 Template: Interactive Desktop GUI Application
# Purpose: Builds a desktop calculator app using PySide6 backend with grid layouts.
# ==============================================================================

Stw.main()

# 1. Window Configuration
CRT WINDOW "[PLACEHOLDER_APP_TITLE: STW Interactive Calculator]"
DEVICE desktop
SET WINDOW SIZE TO 400 BY 500
SET WINDOW THEME TO FUTURISTIC --LIVE(CELESTIAL)

# 2. UI Input Controls
INPUT "[PLACEHOLDER_LABEL_1: Enter First Number]" AS first_num TYPE INTEGER DEFAULT 10
INPUT "[PLACEHOLDER_LABEL_2: Enter Second Number]" AS second_num TYPE INTEGER DEFAULT 5

# 3. Display Label
ADD LABEL "Result will appear here" AS result_label
.PlaceAtCenter

# 4. Action Buttons
ADD BUTTON "[PLACEHOLDER_BTN_TEXT: Calculate Sum]" AS calc_button

# 5. Interactive Event Handler
ON CLICK calc_button
    SET sum_result TO first_num + second_num
    SET result_label TEXT TO "Total Sum: " + sum_result
    SHOW MESSAGE "Calculated Sum: " + sum_result
END CLICK

# 6. Grid Layout for Keypad Buttons
ADD BUTTONS IN GRID VIEW WITH 2 COLUMNS:
    "Clear Form"
    "Exit App"
END BUTTONS

# 7. Launch Desktop Application Loop
RUN APPLICATION
```

#### Example Output:
- Displays a native desktop Qt window titled **STW Interactive Calculator** with futuristic live celestial theme, text inputs, styled buttons, grid layouts, and message popups.

---

### Template 5: Filesystem & Backup Automation Script (`.stw`)

Save this file as `file_backup.stw` and run with: `stw file_backup.stw`

```stw
# ==============================================================================
# STW Lang 2.0 Template: Automated File System Operations & Trash Backup
# Purpose: Bulk folder management, file filtering, copying, burning, and restoring.
# ==============================================================================

USE stwOperations

# ------------------------------------------------------------------------------
# PLACEHOLDER VARIABLES
# ------------------------------------------------------------------------------
[PLACEHOLDER_SOURCE_DIR] = "data/documents"
[PLACEHOLDER_BACKUP_DIR] = "data/backups"
[PLACEHOLDER_TEMP_FILE] = "data/documents/temp_log.txt"

# 1. Create Workspace Directories
CRT FOLDER "[PLACEHOLDER_SOURCE_DIR]"
CRT FOLDER "[PLACEHOLDER_BACKUP_DIR]"

# 2. Create and Populate Sample File
CRT FILE "[PLACEHOLDER_TEMP_FILE]" WITH "System Event Log - Entry #1\nStatus: OK"

# 3. Append Log Data
APPEND "[PLACEHOLDER_TEMP_FILE]" WITH "\nSystem Event Log - Entry #2\nStatus: WARNING"

# 4. Read Content
READ "[PLACEHOLDER_TEMP_FILE]"

# 5. Copy File to Backup Directory
COPY FILE "[PLACEHOLDER_TEMP_FILE]" TO "[PLACEHOLDER_BACKUP_DIR]/temp_log_backup.txt"

# 6. Find all text files in source directory
FIND FILE "*.txt" IN "[PLACEHOLDER_SOURCE_DIR]"

# 7. Safely Burn (Trash) Temporary File
BURN "[PLACEHOLDER_TEMP_FILE]"

# 8. Restore Burned File
RESTORE "temp_log.txt"

PRINT "Filesystem backup and restore workflow finished."
```

---

### Template 6: Python Environment & Package Manager Script (`.stw`)

Save this file as `python_env_setup.stw` and run with: `stw python_env_setup.stw`

```stw
# ==============================================================================
# STW Lang 2.0 Template: Python Virtual Environment & Script Execution
# Purpose: Manages virtual environments, installs packages, and executes Python scripts.
# ==============================================================================

# ------------------------------------------------------------------------------
# PLACEHOLDER CONFIGURATION
# ------------------------------------------------------------------------------
[PLACEHOLDER_VENV_PATH] = ".venv_automation"
[PLACEHOLDER_PACKAGE] = "requests"
[PLACEHOLDER_PYTHON_SCRIPT] = "scripts/fetch_data.py"

# 1. Check Python Interpreters available on PATH
PY CHECK

# 2. Create Virtual Environment
PY VENV CREATE "[PLACEHOLDER_VENV_PATH]"

# 3. Activate Virtual Environment in STW Execution Scope
PY VENV ACTIVATE "[PLACEHOLDER_VENV_PATH]"
PY VENV INFO

# 4. Install Required Package
# PY INSTALL "[PLACEHOLDER_PACKAGE]"

# 5. List Installed Packages
PY LIST PACKAGES

# 6. Run External Python Script with Arguments
# PY RUN "[PLACEHOLDER_PYTHON_SCRIPT]" "arg1" "arg2"
```

---

### Template 7: Git Repository Workflow Script (`.stw`)

Save this file as `git_workflow.stw` and run with: `stw git_workflow.stw`

```stw
# ==============================================================================
# STW Lang 2.0 Template: Git Repository Management
# Purpose: Automates repository status checks, staging, committing, and branching.
# ==============================================================================

# ------------------------------------------------------------------------------
# PLACEHOLDER CONFIGURATION
# ------------------------------------------------------------------------------
[PLACEHOLDER_BRANCH_NAME] = "feature/stw-automation"
[PLACEHOLDER_COMMIT_MSG] = "Automated commit via STW Lang workflow"

# 1. Inspect Working Tree Status
GIT STATUS

# 2. Stage All Changes
GIT ADD ALL

# 3. Commit Staged Changes
GIT COMMIT "[PLACEHOLDER_COMMIT_MSG]"

# 4. Show Recent Commit History
GIT LOG

# 5. List and Create Branch
GIT BRANCH
GIT BRANCH CREATE "[PLACEHOLDER_BRANCH_NAME]"

# 6. Switch Branch (Requires confirmation in interactive mode)
# GIT BRANCH SWITCH "[PLACEHOLDER_BRANCH_NAME]"

# 7. Push Changes to Remote
# GIT PUSH
```

---

### Template 8: Flutter Cross-Platform Build Script (`.stw`)

Save this file as `flutter_build.stw` and run with: `stw flutter_build.stw`

```stw
# ==============================================================================
# STW Lang 2.0 Template: Flutter Project Management & Build Pipeline
# Purpose: Validates Flutter SDK setup, creates apps, fetches dependencies, and builds APK.
# ==============================================================================

# ------------------------------------------------------------------------------
# PLACEHOLDER CONFIGURATION
# ------------------------------------------------------------------------------
[PLACEHOLDER_FLUTTER_APP] = "MyStwFlutterApp"

# 1. Validate Flutter Version and Diagnostics
FLUTTER VERSION
FLUTTER DOCTOR

# 2. Create Flutter Project (Run outside existing Flutter directory)
# FLUTTER CREATE "[PLACEHOLDER_FLUTTER_APP]"

# 3. Project-level commands (Execute inside Flutter project directory containing pubspec.yaml)
# FLUTTER PUB GET
# FLUTTER BUILD APK
# FLUTTER CLEAN
```

---

### Template 9: Core Language Syntax & Data Structure Logic Script (`.stw`)

Save this file as `core_logic.stw` and run with: `stw core_logic.stw`

```stw
# ==============================================================================
# STW Lang 2.0 Template: Data Structures, Functions, and Control Flow Logic
# Purpose: Demonstrates ASSIGNMENT, MANIPULATE DATA, FUNCTION, IF, REPEAT, FOR EACH, WHILE.
# ==============================================================================

# ------------------------------------------------------------------------------
# 1. Declarative Data Assignment Block
# ------------------------------------------------------------------------------
ASSIGNMENT:

developer_name = "[PLACEHOLDER: Santosh Choubey]"
experience_years = 5
is_active = TRUE
skills_list = ["Python", "STW Lang", "Flutter", "Qt"]
config_map = {
    "theme": "hero",
    "debug": FALSE
}

SAVE

# ------------------------------------------------------------------------------
# 2. Data Manipulation Block
# ------------------------------------------------------------------------------
MANIPULATE DATA:

SHOW developer_name
UPDATE experience_years TO 6
ADD "Dart" TO skills_list
REMOVE "Qt" FROM skills_list
UPDATE config_map.debug TO TRUE

OVER

# ------------------------------------------------------------------------------
# 3. User-Defined Functions
# ------------------------------------------------------------------------------
FUNCTION calculate_score WITH base_score, bonus
    SET final_score TO base_score * 2 + bonus
    RETURN final_score
END FUNCTION

# ------------------------------------------------------------------------------
# 4. Conditional Logic & Function Calling
# ------------------------------------------------------------------------------
SET score TO CALL calculate_score WITH 10, 5

IF score >= 25
    PRINT "High Score Achieved: " + score
ELSE IF score >= 15
    PRINT "Moderate Score: " + score
ELSE
    PRINT "Low Score: " + score
END IF

# ------------------------------------------------------------------------------
# 5. Iteration & Loops
# ------------------------------------------------------------------------------
PRINT "--- Iterating Skills List ---"
FOR EACH skill IN skills_list
    PRINT "Skill item: " + skill
END FOR

PRINT "--- Fixed Count Loop ---"
REPEAT 3 TIMES
    PRINT "Executing loop iteration..."
END REPEAT

PRINT "--- While Loop ---"
SET counter TO 3
WHILE counter > 0
    PRINT "Counter remaining: " + counter
    SET counter TO counter - 1
END WHILE

# ------------------------------------------------------------------------------
# 6. Tweakable Fun & System Diagnostics
# ------------------------------------------------------------------------------
USE stwJokes
TELL me Jokes --programming
SHOW BANNER
SYS INFO
```

---

## 4. Quick Execution Cheat Sheet

| Task | Execution Command |
|---|---|
| **Run Script** | `stw my_script.stw` |
| **Check Script Syntax** | `stw check my_script.stw` |
| **Run Research Command** | `stw -c "RESEARCH \"Artificial Intelligence\""` |
| **Tell a Classroom Joke** | `stw -c "TELL me Jokes --hindi-lang --Teacher&Students"` |
| **Toggle Sobha AI Refiner** | `stw -c "LLM STATUS"` |
| **Launch Interactive Shell** | `stw` |
| **Run Environment Doctor** | `stw -c "STW DOCTOR --FULL"` |
| **Run Environment Doctor Repair** | `stw -c "STW DOCTOR --FIX"` |

---

*Tutorial created for STW Lang 2.0. Copyright (c) Santosh TechWorks.*