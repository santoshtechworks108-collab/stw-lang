"""Lexer and tokenizer for STW Lang 2.0."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
import re

from stw_lang.errors import LexerError


class TokenType(Enum):
    IDENTIFIER = auto()
    KEYWORD = auto()
    STRING = auto()
    NUMBER = auto()
    BOOLEAN = auto()
    NULL = auto()
    OPERATOR = auto()
    SYMBOL = auto()
    NEWLINE = auto()
    EOF = auto()


@dataclass(frozen=True)
class Token:
    type: TokenType
    value: str
    line: int
    column: int
    raw: str = ""

    def is_keyword(self, name: str) -> bool:
        return self.type in (TokenType.KEYWORD, TokenType.IDENTIFIER) and self.value.upper() == name.upper()


KEYWORDS = {
    "ASSIGNMENT:", "ALOTMENT:", "ALOTMENT", "ALLOTMENT:", "ALLOTMENT", "MANIPULATE", "DATA:", "SAVE", "OVER",
    "SET", "TO", "FROM", "ADD", "REMOVE", "CLEAR", "SHOW", "UPDATE",
    "IF", "ELSE", "END", "REPEAT", "TIMES", "FOR", "EACH", "IN", "WHILE",
    "FUNCTION", "WITH", "RETURN", "CALL", "PRINT", "ASK", "AND", "STORE",
    "DISPLAY", "INPUT", "RUN", "FILE", "CURRENT", "USE", "LLM",
    "NOT", "OR", "TRUE", "FALSE", "NULL",
}


class Lexer:
    """Converts STW Lang source text into a stream of tokens."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.length = len(source)
        self.pos = 0
        self.line = 1
        self.column = 1

    def _peek(self, offset: int = 0) -> str:
        index = self.pos + offset
        return self.source[index] if index < self.length else ""

    def _advance(self) -> str:
        char = self._peek()
        if char:
            self.pos += 1
            if char == "\n":
                self.line += 1
                self.column = 1
            else:
                self.column += 1
        return char

    def tokenize(self) -> list[Token]:
        tokens: list[Token] = []
        while self.pos < self.length:
            char = self._peek()

            # Whitespace (spaces and tabs, preserving newlines)
            if char in (" ", "\t", "\r"):
                self._advance()
                continue

            # Comments (# ...)
            if char == "#":
                while self.pos < self.length and self._peek() != "\n":
                    self._advance()
                continue

            # Newline token
            if char == "\n":
                line, col = self.line, self.column
                self._advance()
                tokens.append(Token(TokenType.NEWLINE, "\n", line, col, raw="\n"))
                continue

            # Multi-character operators and symbols
            two_chars = char + self._peek(1)
            if two_chars in ("==", "!=", ">=", "<=", "//", "**"):
                line, col = self.line, self.column
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.OPERATOR, two_chars, line, col, raw=two_chars))
                continue

            # Single-character operators
            if char in ("=", "+", "-", "*", "/", "%", ">", "<"):
                line, col = self.line, self.column
                op = self._advance()
                tokens.append(Token(TokenType.OPERATOR, op, line, col, raw=op))
                continue

            # Structural symbols (, : ( ) [ ] { } .)
            if char in (",", ":", "(", ")", "[", "]", "{", "}", "."):
                line, col = self.line, self.column
                sym = self._advance()
                tokens.append(Token(TokenType.SYMBOL, sym, line, col, raw=sym))
                continue

            # Strings (quoted)
            if char in ('"', "'"):
                tokens.append(self._scan_string(char))
                continue

            # Numbers
            if char.isdigit() or (char == "." and self._peek(1).isdigit()):
                tokens.append(self._scan_number())
                continue

            # Identifiers & Keywords
            if char.isalpha() or char in ("_", "$", "@"):
                tokens.append(self._scan_identifier())
                continue

            # Unknown character
            line, col = self.line, self.column
            unknown_char = self._advance()
            tokens.append(Token(TokenType.SYMBOL, unknown_char, line, col, raw=unknown_char))

        tokens.append(Token(TokenType.EOF, "", self.line, self.column, raw=""))
        return tokens

    def _scan_string(self, quote_char: str) -> Token:
        start_line, start_col = self.line, self.column
        self._advance()
        chars: list[str] = []
        raw_chars: list[str] = [quote_char]

        while self.pos < self.length:
            char = self._peek()
            if char == quote_char:
                raw_chars.append(self._advance())
                value = "".join(chars)
                raw = "".join(raw_chars)
                if re.match(r"""^['"][A-Za-z]:\\|^['"]\\\\""", raw):
                    value_chars: list[str] = []
                    path_value = raw[1:-1]
                    index = 0
                    while index < len(path_value):
                        if path_value[index] == "\\" and index + 1 < len(path_value):
                            next_char = path_value[index + 1]
                            if next_char in ('"', "'", "\\"):
                                value_chars.append(next_char)
                                index += 2
                                continue
                        value_chars.append(path_value[index])
                        index += 1
                    value = "".join(value_chars)
                return Token(TokenType.STRING, value, start_line, start_col, raw=raw)
            if char == "\n":
                raw_chars.append(self._advance())
                chars.append("\n")
                continue
            if char == "\\":
                raw_chars.append(self._advance())
                next_char = self._peek()
                if not next_char:
                    break
                if next_char == "\n":
                    raw_chars.append(self._advance())
                    chars.append("\n")
                    continue
                raw_chars.append(self._advance())
                if next_char == "n":
                    chars.append("\n")
                elif next_char == "t":
                    chars.append("\t")
                elif next_char in ('"', "'", "\\"):
                    chars.append(next_char)
                else:
                    chars.append("\\" + next_char)
            else:
                raw_chars.append(self._advance())
                chars.append(char)

        return Token(TokenType.STRING, "".join(chars), start_line, start_col, raw="".join(raw_chars))

    def _scan_number(self) -> Token:
        start_line, start_col = self.line, self.column
        num_str = ""
        has_decimal = False
        while self.pos < self.length:
            char = self._peek()
            if char.isdigit():
                num_str += self._advance()
            elif char == "." and not has_decimal and self._peek(1).isdigit():
                has_decimal = True
                num_str += self._advance()
            else:
                break
        return Token(TokenType.NUMBER, num_str, start_line, start_col, raw=num_str)

    def _scan_identifier(self) -> Token:
        start_line, start_col = self.line, self.column
        ident_chars: list[str] = []
        while self.pos < self.length:
            char = self._peek()
            if char.isalnum() or char in ("_", "$", "@"):
                ident_chars.append(self._advance())
            elif char == ":" and (
                "".join(ident_chars).upper() in ("ASSIGNMENT", "DATA")
            ):
                ident_chars.append(self._advance())
                break
            else:
                break

        val = "".join(ident_chars)
        upper_val = val.upper()
        if upper_val == "TRUE":
            return Token(TokenType.BOOLEAN, "TRUE", start_line, start_col, raw=val)
        if upper_val == "FALSE":
            return Token(TokenType.BOOLEAN, "FALSE", start_line, start_col, raw=val)
        if upper_val == "NULL":
            return Token(TokenType.NULL, "NULL", start_line, start_col, raw=val)
        if upper_val in KEYWORDS or upper_val in ("ASSIGNMENT:", "MANIPULATE DATA:"):
            return Token(TokenType.KEYWORD, upper_val, start_line, start_col, raw=val)

        return Token(TokenType.IDENTIFIER, val, start_line, start_col, raw=val)


def tokenize(source: str) -> list[Token]:
    return Lexer(source).tokenize()
