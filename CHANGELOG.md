# Changelog - STW Lang

## [2.1.0] - Interactive Quiz Generator & Global CLI Release

### New Features & Enhancements
- **Automated Global CLI Registration**: `pip install stw-lang` and `pip install --upgrade stw-lang` automatically register the `stw` console script globally across Command Prompt, PowerShell, Bash, and Zsh.
- **Interactive Quiz Generator (`GEN QUIZ`)**:
  - Added `GEN QUIZ "<Topic>|<Chapter>|<Subject>" [--grade6 ... --grade12]` custom command.
  - Interactive 10-question quiz sessions with randomized option order (A-D).
  - Detailed post-quiz answer key review displaying User Answer, Correct Answer, and Explanations.
  - Added "Powered by Santosh TechWorks" branding on quiz headers and performance summaries.
- **Enhanced File Operations**:
  - Full multiline string literal support in `Lexer._scan_string()` for `APPEND` and `WRITE` commands.
  - Fixed empty string handling (`WITH ""`) in `handle_append_file` and `handle_write_file`.
  - Improved string escape sequence (`\n`, `\t`) decoding across quoted and unquoted parameters in `_decode()`.
- **Script & Path Resolution Fixes**:
  - Expanded `Parser` statement rules to parse `STW RUN <script>`, `RUN <script>`, and `RUN SCRIPT <script>`.
  - Added unquoted script path fallback handling in `RunScriptNode`.
  - Added `subcommand == "run"` argument validation in `stw_lang.cli`.

## [2.0.1] - Security & Reliability Audit Release

### Security Improvements
- **Centralized Filesystem Protection**:
  - Implemented platform-aware protected path ancestry detection across Windows, Linux, and macOS in `stw_lang.stdlib.filesystem`.
  - Added strict symlink resolution (`resolve(strict=False)`) to prevent path traversal escapes.
  - Enforced destination path validation on `copy_file`, `move_file`, `rename_file`, `write_file`, `crt_file`, and `crt_folder`.
  - Allowed normal project and file operations inside user home directories while protecting the home directory itself from deletion, renaming, or replacement.
  - Required interactive confirmation for destructive deletion operations.
- **Unsafe Shell Execution Removal**:
  - Removed all instances of `os.system` and `shell=True` across standard library (`filesystem`, `system`, `applications`) and diagnostic utilities.
  - Replaced system command execution with safe argument-list process calls using `shell=False` or native platform APIs (`os.startfile`).

### REPL Reliability & Error Recovery
- Added robust error recovery in `stw_lang.repl.run_repl`.
- Syntax errors or incomplete multiline block parsing now reset the block accumulator while preserving defined environment variables and functions.
- Runtime errors clear the active execution context cleanly without clearing previous session variables.
- KeyboardInterrupt (`Ctrl+C`) resets active input buffers and safely restores the prompt.

### Cross-Platform Testing & Quality Assurance
- Replaced platform-dependent virtual environment paths in test suites.
- Added comprehensive regression test suite (`tests/test_security_filesystem.py`) covering protected path ancestry, destination checks, symlink escapes, shell injection resilience, and REPL state recovery.
- Verified test suite execution with 100% pass rate.
