"""Safe expression parser and evaluator for STW Lang 2.0."""

from __future__ import annotations

import re
from typing import Any

from stw_lang.errors import ExpressionError, TypeMismatchError, UndefinedVariableError
from stw_lang.lexer import Lexer, Token, TokenType


class Evaluator:
    """Evaluates STW Lang expressions using a safe precedence-climbing parser."""

    def __init__(self, expression_text: str, environment: Any = None, interpreter: Any = None, line: int = 1) -> None:
        self.expression_text = expression_text.strip()
        self.environment = environment
        self.interpreter = interpreter
        self.line = line
        tokens = Lexer(self.expression_text).tokenize()
        # Filter out trailing EOF and NEWLINE tokens
        self.tokens = [t for t in tokens if t.type not in (TokenType.EOF, TokenType.NEWLINE)]
        self.pos = 0

    def evaluate(self) -> Any:
        if not self.tokens:
            return None
        try:
            result = self._parse_or()
            if self.pos < len(self.tokens):
                return self._evaluate_juxtaposed_fallback()
            return result
        except ExpressionError as exc:
            if "Unexpected token" in str(exc) and self.environment:
                return self._evaluate_juxtaposed_fallback()
            raise

    def _evaluate_juxtaposed_fallback(self) -> str:
        parts: list[str] = []
        i = 0
        while i < len(self.tokens):
            tok = self.tokens[i]
            val = ""
            if tok.type == TokenType.STRING:
                val = tok.value
                if self.environment:
                    val = re.sub(r"\[([A-Za-z_]\w*)\]", lambda m: str(self.environment.get(m.group(1), m.group(0))), val)
                i += 1
            elif tok.type in (TokenType.IDENTIFIER, TokenType.KEYWORD):
                var_name = tok.value
                if self.environment and self.environment.has(var_name):
                    val = str(self.environment.get(var_name))
                else:
                    val = tok.raw or var_name
                i += 1
            elif tok.type == TokenType.OPERATOR and tok.value == "+":
                i += 1
                continue
            elif tok.type == TokenType.SYMBOL and tok.value in ("]", ")"):
                i += 1
                continue
            else:
                val = tok.raw or tok.value
                i += 1

            if val:
                if parts and parts[-1] and not parts[-1][-1].isspace() and not val[0].isspace() and val[0] not in ".,!?:;/":
                    if not parts[-1].endswith("/") and not val.startswith("/"):
                        parts.append(" ")
                parts.append(val)

        return "".join(parts)

    def _peek(self) -> Token | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def _advance(self) -> Token:
        token = self._peek()
        if token:
            self.pos += 1
        return token

    # --- Precedence Levels ---

    def _parse_or(self) -> Any:
        left = self._parse_and()
        while True:
            token = self._peek()
            if token and token.is_keyword("OR"):
                self._advance()
                right = self._parse_and()
                left = bool(left) or bool(right)
            else:
                break
        return left

    def _parse_and(self) -> Any:
        left = self._parse_not()
        while True:
            token = self._peek()
            if token and token.is_keyword("AND"):
                self._advance()
                right = self._parse_not()
                left = bool(left) and bool(right)
            else:
                break
        return left

    def _parse_not(self) -> Any:
        token = self._peek()
        if token and token.is_keyword("NOT"):
            self._advance()
            operand = self._parse_not()
            return not bool(operand)
        return self._parse_comparison()

    def _parse_comparison(self) -> Any:
        left = self._parse_additive()
        while True:
            token = self._peek()
            if token and token.type == TokenType.OPERATOR and token.value in ("==", "!=", ">=", "<=", ">", "<"):
                op = token.value
                self._advance()
                right = self._parse_additive()
                try:
                    if op == "==":
                        left = (left == right)
                    elif op == "!=":
                        left = (left != right)
                    elif op == ">=":
                        left = (left >= right)
                    elif op == "<=":
                        left = (left <= right)
                    elif op == ">":
                        left = (left > right)
                    elif op == "<":
                        left = (left < right)
                except TypeError as exc:
                    raise TypeMismatchError(f"Cannot compare {type(left).__name__} and {type(right).__name__}", line=self.line) from exc
            else:
                break
        return left

    def _parse_additive(self) -> Any:
        left = self._parse_multiplicative()
        while True:
            token = self._peek()
            if token and token.type == TokenType.OPERATOR and token.value in ("+", "-"):
                op = token.value
                self._advance()
                right = self._parse_multiplicative()
                if op == "+":
                    if isinstance(left, str) or isinstance(right, str):
                        left = str(left) + str(right)
                    elif isinstance(left, list) and isinstance(right, list):
                        left = left + right
                    else:
                        try:
                            left = left + right
                        except TypeError as exc:
                            raise TypeMismatchError(f"Cannot add {type(left).__name__} and {type(right).__name__}", line=self.line) from exc
                elif op == "-":
                    try:
                        left = left - right
                    except TypeError as exc:
                        raise TypeMismatchError(f"Cannot subtract {type(right).__name__} from {type(left).__name__}", line=self.line) from exc
            else:
                break
        return left

    def _parse_multiplicative(self) -> Any:
        left = self._parse_exponent()
        while True:
            token = self._peek()
            if token and token.type == TokenType.OPERATOR and token.value in ("*", "/", "//", "%"):
                op = token.value
                self._advance()
                right = self._parse_exponent()
                if op in ("/", "//", "%") and right == 0:
                    raise ExpressionError("Division by zero", line=self.line)
                try:
                    if op == "*":
                        left = left * right
                    elif op == "/":
                        left = left / right
                    elif op == "//":
                        left = left // right
                    elif op == "%":
                        left = left % right
                except TypeError as exc:
                    raise TypeMismatchError(f"Cannot compute {op} with {type(left).__name__} and {type(right).__name__}", line=self.line) from exc
            else:
                break
        return left

    def _parse_exponent(self) -> Any:
        left = self._parse_unary()
        token = self._peek()
        if token and token.type == TokenType.OPERATOR and token.value == "**":
            self._advance()
            right = self._parse_exponent()
            try:
                left = left ** right
            except TypeError as exc:
                raise TypeMismatchError(f"Cannot compute power with {type(left).__name__} and {type(right).__name__}", line=self.line) from exc
        return left

    def _parse_unary(self) -> Any:
        token = self._peek()
        if token and token.type == TokenType.OPERATOR and token.value in ("+", "-"):
            op = token.value
            self._advance()
            operand = self._parse_unary()
            return -operand if op == "-" else operand
        return self._parse_primary()

    def _parse_primary(self) -> Any:
        token = self._peek()
        if not token:
            raise ExpressionError("Unexpected end of expression", line=self.line)

        # Function Call: CALL <name> [WITH <args>]
        if token.is_keyword("CALL"):
            return self._parse_call_expression()

        # Strings
        if token.type == TokenType.STRING:
            self._advance()
            val = token.value
            if self.environment:
                val = re.sub(r"\[([A-Za-z_]\w*)\]", lambda m: str(self.environment.get(m.group(1), m.group(0))), val)
            return val

        # Numbers
        if token.type == TokenType.NUMBER:
            self._advance()
            return float(token.value) if "." in token.value else int(token.value)

        # Booleans
        if token.type == TokenType.BOOLEAN:
            self._advance()
            return True if token.value.upper() == "TRUE" else False

        # Null
        if token.type == TokenType.NULL:
            self._advance()
            return None

        # Parentheses or Tuples: (...)
        if token.type == TokenType.SYMBOL and token.value == "(":
            self._advance()
            if self._peek() and self._peek().type == TokenType.SYMBOL and self._peek().value == ")":
                self._advance()
                return ()
            first = self._parse_or()
            if self._peek() and self._peek().type == TokenType.SYMBOL and self._peek().value == ",":
                elements = [first]
                while self._peek() and self._peek().type == TokenType.SYMBOL and self._peek().value == ",":
                    self._advance()
                    if self._peek() and self._peek().type == TokenType.SYMBOL and self._peek().value == ")":
                        break
                    elements.append(self._parse_or())
                if self._peek() and self._peek().type == TokenType.SYMBOL and self._peek().value == ")":
                    self._advance()
                return tuple(elements)
            else:
                if self._peek() and self._peek().type == TokenType.SYMBOL and self._peek().value == ")":
                    self._advance()
                return first

        # Lists: [...]
        if token.type == TokenType.SYMBOL and token.value == "[":
            self._advance()
            elements = []
            if not (self._peek() and self._peek().type == TokenType.SYMBOL and self._peek().value == "]"):
                while True:
                    elements.append(self._parse_or())
                    if self._peek() and self._peek().type == TokenType.SYMBOL and self._peek().value == ",":
                        self._advance()
                    else:
                        break
            if self._peek() and self._peek().type == TokenType.SYMBOL and self._peek().value == "]":
                self._advance()
            return elements

        # Dictionaries: {...}
        if token.type == TokenType.SYMBOL and token.value == "{":
            self._advance()
            mapping = {}
            if not (self._peek() and self._peek().type == TokenType.SYMBOL and self._peek().value == "}"):
                while True:
                    key = self._parse_or()
                    if self._peek() and self._peek().type == TokenType.SYMBOL and self._peek().value == ":":
                        self._advance()
                    val = self._parse_or()
                    mapping[key] = val
                    if self._peek() and self._peek().type == TokenType.SYMBOL and self._peek().value == ",":
                        self._advance()
                    else:
                        break
            if self._peek() and self._peek().type == TokenType.SYMBOL and self._peek().value == "}":
                self._advance()
            return mapping

        # Identifier / Variable / Property access (e.g. name, profile.name)
        if token.type in (TokenType.IDENTIFIER, TokenType.KEYWORD):
            ident = self._advance().value
            value = self._get_variable_value(ident)

            # Property / Subscript access chaining (e.g. profile.name or items[0])
            while self._peek():
                next_tok = self._peek()
                if next_tok.type == TokenType.SYMBOL and next_tok.value == ".":
                    self._advance()
                    prop_tok = self._advance()
                    if not prop_tok or prop_tok.type not in (TokenType.IDENTIFIER, TokenType.KEYWORD):
                        raise ExpressionError(f"Expected property name after '.' in '{ident}'", line=self.line)
                    prop_name = prop_tok.value
                    if isinstance(value, dict):
                        value = value.get(prop_name)
                    elif hasattr(value, prop_name):
                        value = getattr(value, prop_name)
                    else:
                        raise ExpressionError(f"Property '{prop_name}' not found on object", line=self.line)
                elif next_tok.type == TokenType.SYMBOL and next_tok.value == "[":
                    self._advance()
                    index_val = self._parse_or()
                    if self._peek() and self._peek().type == TokenType.SYMBOL and self._peek().value == "]":
                        self._advance()
                    try:
                        value = value[index_val]
                    except (IndexError, KeyError, TypeError) as exc:
                        raise ExpressionError(f"Invalid index or key access '{index_val}'", line=self.line) from exc
                else:
                    break
            return value

        raise ExpressionError(f"Unexpected token '{token.raw}'", line=self.line)

    def _parse_call_expression(self) -> Any:
        self._advance()  # Skip CALL
        func_token = self._advance()
        if not func_token or func_token.type not in (TokenType.IDENTIFIER, TokenType.KEYWORD):
            raise ExpressionError("Expected function name after CALL", line=self.line)
        func_name = func_token.value

        args = []
        if self._peek() and self._peek().is_keyword("WITH"):
            self._advance()  # Skip WITH
            while self.pos < len(self.tokens):
                args.append(self._parse_or())
                if self._peek() and self._peek().type == TokenType.SYMBOL and self._peek().value == ",":
                    self._advance()
                else:
                    break

        if self.interpreter:
            return self.interpreter.invoke_function(func_name, args, line=self.line)
        raise ExpressionError(f"Function calls are not supported in this evaluation context", line=self.line)

    def _get_variable_value(self, name: str) -> Any:
        if self.environment and self.environment.has(name):
            return self.environment.get(name)
        raise UndefinedVariableError(name, line=self.line)


def evaluate_expression(expression_text: str, environment: Any = None, interpreter: Any = None, line: int = 1) -> Any:
    """Convenience function to safely parse and evaluate an STW expression."""
    return Evaluator(expression_text, environment=environment, interpreter=interpreter, line=line).evaluate()
