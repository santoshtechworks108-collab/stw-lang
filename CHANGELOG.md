# Changelog - STW Lang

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
