# STW Lang Extension for VS Code & Cursor

This extension provides syntax highlighting and language support for **STW Lang 2.0** (`.stw` script files).

## Features

- **Single-Line Comments:** `# comment`
- **String Literals:** Double-quoted `"..."` and single-quoted `'...'` strings with inline variable interpolation (`^Topic`, `[Output_Directory]`, `$ARGS`)
- **Control & Action Keywords:** `USE`, `SHOW`, `CRT`, `FOLDER`, `LLM`, `ON`, `RESEARCH`, `TO`, `PRINT`, `OPEN`, `FILE`, `SET`, `WRITE`, `APPEND`, `READ`, `LIST`, `FIND`, `COPY`, `MOVE`, `RENAME`, `DEL`, `DELETE`, `BURN`, `RESTORE`, `HELP`, `CLEAR`, `EXIT`, `SYS`, `INFO`, `WAIT`, `IF`, `REPEAT`, `FOR`, `WHILE`, `DEF`, `FUNCTION`, `RUN`, `INTERPRET`, `GEN`, etc.
- **Assignment & Declarations:** `Allotment:`, `Assignment:`, `Topic`, `Output_Directory`
- **Modules & Variable Highlighting:** Module names following `USE` (e.g. `stwWebOperations`, `stwPDFOperations`, `stwOperations`, `stwStudySpace`) and variables (`^Topic`, `$ARGS`, `[Output_Directory]`)
- **Operators:** `=` and comparison/arithmetic operators

---

## Folder Structure

```
stw-vscode/
├── package.json
├── language-configuration.json
├── README.md
└── syntaxes/
    └── stw.tmLanguage.json
```

---

## Local Installation Instructions

### Option 1: Direct Extension Folder Copy (Recommended)

#### For VS Code:
- **Windows:** Copy the `stw-vscode` directory to `%USERPROFILE%\.vscode\extensions\stw-lang`
  ```cmd
  xcopy /E /I "E:\STW_lang\stw-vscode" "%USERPROFILE%\.vscode\extensions\stw-lang"
  ```
- **macOS / Linux:**
  ```bash
  cp -r E:/STW_lang/stw-vscode ~/.vscode/extensions/stw-lang
  ```

#### For Cursor:
- **Windows:** Copy the `stw-vscode` directory to `%USERPROFILE%\.cursor\extensions\stw-lang`
  ```cmd
  xcopy /E /I "E:\STW_lang\stw-vscode" "%USERPROFILE%\.cursor\extensions\stw-lang"
  ```
- **macOS / Linux:**
  ```bash
  cp -r E:/STW_lang/stw-vscode ~/.cursor/extensions/stw-lang
  ```

### Option 2: Package into `.vsix` and Install

1. Install `vsce` (Visual Studio Code Extension Manager):
   ```bash
   npm install -g @vscode/vsce
   ```
2. Navigate to the extension folder and package it:
   ```bash
   cd E:/STW_lang/stw-vscode
   vsce package
   ```
   This generates `stw-lang-2.0.0.vsix`.
3. In VS Code or Cursor:
   - Press `Ctrl+Shift+P` (or `Cmd+Shift+P` on macOS)
   - Type `Extensions: Install from VSIX...`
   - Select `stw-lang-2.0.0.vsix` and click **Install**.

---

## Restart Editor
After copying or installing the extension, restart VS Code or Cursor. Opening any `.stw` file will automatically activate **STW Lang** syntax highlighting!
