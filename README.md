# STW Lang 2.1

Presented by **Santosh TechWorks** | Author: **Santosh Choubey**

**STW Lang (`stw`)** is a human-friendly automation domain-specific language, desktop GUI application engine, educational study space platform, and developer CLI built in Python.

---

## Installation & Automated Global CLI Registration

Installing or upgrading `stw-lang` automatically configures and registers the **`stw`** executable globally on your system `PATH`. No manual environment variable setup is required.

### Install via PyPI

```bash
pip install --upgrade stw-lang
```

Upon installation, typing `stw` in any terminal (**Command Prompt**, **PowerShell**, **Bash**, or **Zsh**) will launch the STW Lang CLI automatically.

### Install from Source (Editable Mode)

```bash
git clone https://github.com/santoshtechworks108-collab/stw-lang.git
cd stw-lang
pip install -e .
```

---

## Quick Start & Global CLI Commands

Execute an STW script:
```bash
stw script.stw
```

Validate script syntax without executing:
```bash
stw check script.stw
```

Run environment diagnostics & PATH inspection:
```bash
stw doctor
```

Execute an inline research & PDF reporting command:
```bash
stw -c "RESEARCH \"Artificial Intelligence\" TO \"reports\""
```

Host an interactive 10-question quiz session inline:
```bash
stw -c "GEN QUIZ \"Market Segmentation|Chapter 1|Consumer Behaviour\" --grade12"
```

Try the tweakable humor engine inline:
```bash
stw -c "TELL me Jokes --hindi-lang --Teacher&Students"
```

Launch the interactive REPL shell:
```bash
stw
```

---

## Interactive Quiz Generation (`GEN QUIZ`)

STW Lang 2.1 introduces a built-in **Educational Quiz Generator** powered by `stwStudySpace` and Sobha AI.

### Command Syntax

```stw
GEN QUIZ "<Topic>|<Chapter>|<Subject>" [--grade6 ... --grade12]
```

### Key Features
- **Pipeline Metadata Syntax:** Pass `Topic`, `Chapter`, and `Subject` using `|` pipeline separators (e.g. `"Market Segmentation|Chapter 1|Consumer Behaviour"`).
- **Supported Grade Flags:** Use `--grade6`, `--grade7`, `--grade8`, `--grade9`, `--grade10`, `--grade11`, or `--grade12` to calibrate difficulty and academic depth.
- **Targeting Specific Grammar & Modal Concepts:** Pass specific grammar topics or modal keywords (e.g. `GEN QUIZ "Modal Verbs: Can, Could, Shall, Should|English Grammar|Class 8" --grade8`) to generate targeted language assessment sessions.
- **Randomized Choice Order (A–D):** Correct answer choices are dynamically shuffled per question so choice position varies unpredictably across choices **A**, **B**, **C**, and **D**.
- **Interactive Session & Post-Quiz Answer Key Review:** In interactive mode, STW prompts for answers question-by-question, evaluates performance, and outputs a detailed **Question Review & Key** displaying User Answer, Correct Answer (with choice letter), and Explanations.
- **Branded Headers:** Includes `"Powered by Santosh TechWorks"` branding on session headers and performance reports.

### Example

```stw
USE stwStudySpace

# Generate a 10-question Grade 12 Consumer Behaviour quiz
GEN QUIZ "Market Segmentation|Chapter 1|Consumer Behaviour" --grade12

# Generate a Grade 8 Modal Verbs grammar quiz
GEN QUIZ "Modal Auxiliaries: Can, Could, May, Might, Must, Shall, Should, Will, Would|Chapter 4|English Grammar" --grade8
```

---

## File Handling & Persistence Commands

STW Lang provides safe, UTF-8 persistent file management commands with path ancestry protection and multiline string support.

### Available Commands

| Command | Example | Description |
| :--- | :--- | :--- |
| **`CRT FILE` / `CREATE FILE`** | `CRT FILE "notes.txt" WITH "Initial content"` | Create a text file and required parent directories. |
| **`CRT FOLDER` / `CREATE FOLDER`** | `CRT FOLDER "my_workspace"` | Create a directory and required parent directories. |
| **`APPEND`** | `APPEND "notes.txt" WITH "\nLine 2\nLine 3"` | Amend/append UTF-8 text to an existing or new file. Supports multiline string literals (`\n`, `\t`). |
| **`WRITE`** | `WRITE "notes.txt" WITH "Overwritten text"` | Replace a file's entire content with text. |
| **`READ`** | `READ "notes.txt"` | Display UTF-8 file contents. |
| **`DEL FILE` / `DELETE FILE`** | `DEL FILE "temp.txt"` | Delete a file or directory with interactive confirmation. |
| **`BURN`** | `BURN "notes.txt"` | Move a file to recoverable STW Trash (`.artifacts/trash/`). |
| **`RESTORE`** | `RESTORE "notes.txt"` | Restore a burned item from STW Trash to its original location. |

### Multiline String & Escape Sequence Persistence

`APPEND` and `WRITE` commands preserve multiline formatting and escape sequences (`\n`, `\t`):

```stw
CRT FILE "log.txt" WITH "Log Header\n"
APPEND "log.txt" WITH "Event 1: System Initialized\nEvent 2: Session Started\n"
READ "log.txt"
```

---

## Core Features & Architecture

### 1. Scripting Engine (`.stw`)
Supports both English-like declarative and imperative automation syntax:
- `Alotment:` / `ASSIGNMENT:` / `SAVE` variable blocks
- `MANIPULATE DATA:` / `OVER` data transformation blocks
- Flow control: `IF` / `ELSE IF` / `ELSE` / `END IF`, `REPEAT` / `END REPEAT`, `FOR EACH` / `IN` / `END FOR`, `WHILE` / `END WHILE`
- Modular function definitions: `FUNCTION <name> WITH <params>` ... `RETURN <expr>` ... `END FUNCTION`

### 2. Desktop GUI Application Engine
Backend-independent desktop windowing framework built on **PySide6 / Qt**:
- Application declarations: `Stw.main()`, `CRT WINDOW "Title"`, `DEVICE desktop`, `SET WINDOW SIZE TO 800 BY 600`
- Futurism themes: `SET WINDOW THEME TO FUTURISTIC --LIVE(CELESTIAL)`
- Declarative components: `ADD LABEL`, `ADD BUTTON`, `INPUT "Prompt" AS var`, `ADD CHECKBOX`, `ADD DROPDOWN`, `ADD BUTTONS IN GRID VIEW`
- Event handlers: `ON CLICK button_id` ... `END CLICK`, `ON WINDOW CLOSE` ... `END CLOSE`

### 3. Selective On-Demand Module System
Load modules on demand using `USE <ModuleName>`:
- **`stwOperations`:** Filesystem, directory, and recoverable STW Trash management.
- **`stwWebOperations`:** Autonomous web scraping, Google/Bing search, YouTube lookup, and research reporting.
- **`stwPDFOperations`:** Professional PDF document generation with theme presets (`hero`, `professional`, `vibrant`).
- **`stwStudySpace`:** Educational notes, mind maps, interactive quizzes, and multi-tier exam question banks.
- **`stwJokes`:** Offline seed bank (124 jokes) with modifier flags (`--hindi-lang`, `--Teacher&Students`, `--python`, `--ai`) and Sobha AI fallback.

### 4. Sobha AI LLM Refiner (`LLM ON` / `LLM OFF` / `LLM STATUS`)
Sequential LLM query refiner and section-by-section Markdown reviewer compatible with local Ollama, LM Studio, or OpenAI endpoints.

### 5. Developer Workflow Integration
Run ecosystem tools natively within STW scripts or the REPL shell:
- **Python (`PY`):** `PY VERSION`, `PY CHECK`, `PY SELECT`, `PY VENV CREATE`, `PY VENV ACTIVATE`, `PY RUN "main.py"`, `PY INSTALL <package>`
- **Git (`GIT`):** `GIT STATUS`, `GIT INIT`, `GIT ADD ALL`, `GIT COMMIT "msg"`, `GIT LOG`, `GIT BRANCH`, `GIT PULL`, `GIT PUSH`
- **Flutter (`FLUTTER`):** `FLUTTER DOCTOR`, `FLUTTER CREATE <name>`, `FLUTTER RUN`, `FLUTTER BUILD APK`, `FLUTTER CLEAN`
- **Natural Language Intent (`INTERPRET`):** `INTERPRET "Create a folder called MyProject"`

### 6. System Diagnostics & Repair (`STW DOCTOR`)
Environment inspection tool validating Python interpreter, PATH, build tools, dependencies, and automated system repair (`stw doctor --fix`).

---

## Documentation & References

- **Language Reference & Tutorials:** [docs/developer-workflows.md](docs/developer-workflows.md) | [tutorial.md](tutorial.md)
- **Master Script Templates:** [script_template_stw.md](script_template_stw.md)
- **VS Code Extension:** [stw-vscode/README.md](stw-vscode/README.md)

---

## License

Copyright (c) **Santosh TechWorks**. All rights reserved.
