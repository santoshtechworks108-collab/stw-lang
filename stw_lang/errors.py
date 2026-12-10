"""Application and language exceptions for STW Lang 2.0."""

from __future__ import annotations


class STWError(Exception):
    """Base user-facing command or runtime error with error code support."""

    def __init__(
        self,
        message: str,
        code: str | None = None,
        line: int | None = None,
        file: str | None = None,
        expression: str | None = None,
    ) -> None:
        self.raw_message = message
        self.code = code
        self.line = line
        self.file = file
        self.expression = expression

        parts = []
        if code:
            parts.append(f"STW ERROR {code}")
        if file and line:
            parts.append(f"at {file}:{line}")
        elif line:
            parts.append(f"at line {line}")
        if expression:
            parts.append(f"in '{expression}'")

        header = " ".join(parts)
        full_msg = f"{header}: {message}" if header else message
        super().__init__(full_msg)


class LexerError(STWError):
    def __init__(self, message: str, line: int | None = None, column: int | None = None) -> None:
        super().__init__(message, code="E101", line=line)


class ParseError(STWError):
    def __init__(self, message: str, code: str = "E103", line: int | None = None) -> None:
        super().__init__(message, code=code, line=line)


class UndefinedVariableError(STWError):
    def __init__(self, var_name: str, line: int | None = None) -> None:
        super().__init__(f"Undefined variable: {var_name}", code="E102", line=line)


class TypeMismatchError(STWError):
    def __init__(self, message: str, line: int | None = None) -> None:
        super().__init__(message, code="E104", line=line)


class ExpressionError(STWError):
    def __init__(self, message: str, line: int | None = None) -> None:
        super().__init__(message, code="E105", line=line)


class ControlFlowError(STWError):
    def __init__(self, message: str, line: int | None = None) -> None:
        super().__init__(message, code="E106", line=line)


class ExecutionLimitError(STWError):
    def __init__(self, message: str, line: int | None = None) -> None:
        super().__init__(message, code="E107", line=line)


class CommandNotFoundError(STWError):
    def __init__(self, command: str, line: int | None = None) -> None:
        super().__init__(f"Command '{command}' is not recognized.", code="E102", line=line)
