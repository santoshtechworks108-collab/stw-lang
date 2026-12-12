"""Parser and block structure engine for STW Lang 2.0."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Any

from stw_lang.ast_nodes import (
    ASTNode,
    AddComponentNode,
    AddNode,
    ApplicationDialogNode,
    AskNode,
    AssignmentBlockNode,
    AssignmentNode,
    CallNode,
    ClearNode,
    ComponentGroupNode,
    CommandCallNode,
    CreateWindowNode,
    DeviceNode,
    DisplayNode,
    ElifBlock,
    EventHandlerNode,
    ForEachNode,
    FunctionDefNode,
    InitializeApplicationNode,
    IfNode,
    InputNode,
    ManipulateDataBlockNode,
    PrintNode,
    PositionComponentNode,
    ProgramNode,
    RemoveNode,
    RepeatNode,
    ReturnNode,
    RunApplicationNode,
    RunScriptNode,
    SetComponentPropertyNode,
    SetNode,
    ShowNode,
    StudySpaceNotesNode,
    StudySpaceQnANode,
    StudySpaceQuizNode,
    ResearchCallNode,
    UpdateNode,
    UseModuleNode,
    WhileNode,
    WindowSizeNode,
    WindowThemeNode,
)
from stw_lang.errors import ParseError, STWError
from stw_lang.lexer import Lexer, Token, TokenType, tokenize


@dataclass(frozen=True)
class CommandResult:
    output: str = ""
    clear_screen: bool = False
    should_exit: bool = False


class Parser:
    """Parses token streams or source code into a structured AST."""

    def __init__(self, source_or_tokens: str | list[Token]) -> None:
        if isinstance(source_or_tokens, str):
            self.tokens = tokenize(source_or_tokens)
            self.source = source_or_tokens
        else:
            self.tokens = source_or_tokens
            self.source = ""
        self.pos = 0

    def _peek(self, offset: int = 0) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        last_line = self.tokens[-1].line if self.tokens else 1
        return Token(TokenType.EOF, "", last_line, 1, raw="")

    def _advance(self) -> Token:
        token = self._peek()
        if token.type != TokenType.EOF:
            self.pos += 1
        return token

    def _skip_newlines(self) -> None:
        while self._peek().type == TokenType.NEWLINE:
            self._advance()

    def parse(self) -> ProgramNode:
        statements: list[ASTNode] = []
        self._skip_newlines()
        while self._peek().type != TokenType.EOF:
            stmt = self._parse_statement()
            if stmt:
                statements.append(stmt)
            self._skip_newlines()
        return ProgramNode(statements=statements)

    def _parse_statement(self) -> ASTNode | None:
        self._skip_newlines()
        token = self._peek()
        if token.type == TokenType.EOF:
            return None

        line = token.line
        app_statement = self._parse_application_statement()
        if app_statement is not None:
            return app_statement

        modular_statement = self._parse_modular_statement()
        if modular_statement is not None:
            return modular_statement

        # ASSIGNMENT: ... SAVE or Alotment:
        if token.is_keyword("ASSIGNMENT:") or token.is_keyword("ASSIGNMENT"):
            return self._parse_assignment_block(is_alotment=False)

        if token.is_keyword("ALOTMENT:") or token.is_keyword("ALOTMENT") or token.is_keyword("ALLOTMENT:") or token.is_keyword("ALLOTMENT"):
            return self._parse_assignment_block(is_alotment=True)

        # LLM ON / OFF / STATUS
        if token.is_keyword("LLM"):
            self._advance()
            arg = self._read_until_newline_or_eof().strip()
            return CommandCallNode(line=line, command="LLM", raw_text=f"LLM {arg}")

        # MANIPULATE DATA: ... OVER
        if (
            token.is_keyword("MANIPULATE")
            and self._peek(1).is_keyword("DATA:")
        ) or token.is_keyword("MANIPULATE DATA:"):
            return self._parse_manipulate_data_block()

        # IF ... END IF
        if token.is_keyword("IF"):
            return self._parse_if_statement()

        # REPEAT ... END REPEAT
        if token.is_keyword("REPEAT"):
            return self._parse_repeat_statement()

        # FOR EACH ... END FOR
        if token.is_keyword("FOR"):
            return self._parse_for_each_statement()

        # WHILE ... END WHILE
        if token.is_keyword("WHILE"):
            return self._parse_while_statement()

        # FUNCTION ... END FUNCTION
        if token.is_keyword("FUNCTION"):
            return self._parse_function_def()

        # RETURN
        if token.is_keyword("RETURN"):
            return self._parse_return_statement()

        # SET <var> TO <expr>
        if token.is_keyword("SET"):
            return self._parse_set_statement()

        # SHOW <expr>
        if token.is_keyword("SHOW"):
            return self._parse_show_statement()

        # UPDATE <target> TO <expr>
        if token.is_keyword("UPDATE"):
            return self._parse_update_statement()

        # ADD <item> TO <collection>
        if token.is_keyword("ADD"):
            return self._parse_add_statement()

        # REMOVE <item> FROM <collection>
        if token.is_keyword("REMOVE"):
            return self._parse_remove_statement()

        # CLEAR <collection>
        if token.is_keyword("CLEAR") and self._peek(1).type not in (TokenType.NEWLINE, TokenType.EOF):
            second = self._peek(1)
            if second.type in (TokenType.IDENTIFIER, TokenType.KEYWORD) and second.value.upper() not in ("FILE", "README", "HELP"):
                return self._parse_clear_statement()

        # PRINT <expr>
        if token.is_keyword("PRINT"):
            return self._parse_print_statement()

        # ASK <prompt> AND STORE IN <var>
        if token.is_keyword("ASK"):
            return self._parse_ask_statement()

        # INPUT <var>
        if token.is_keyword("INPUT"):
            return self._parse_input_statement()

        # DISPLAY <expr>
        if token.is_keyword("DISPLAY"):
            return self._parse_display_statement()

        # RUN FILE <path> [IN CURRENT] / RUN <path> / STW RUN <path>
        if (
            token.is_keyword("RUN") and not self._peek(1).is_keyword("APPLICATION")
        ) or (token.is_keyword("STW") and self._peek(1).is_keyword("RUN")):
            return self._parse_run_script_statement()

        # CALL <name> [WITH <args>]
        if token.is_keyword("CALL"):
            return self._parse_call_statement()

        # Variable Assignment (name = expr) outside ASSIGNMENT: block
        if (
            token.type in (TokenType.IDENTIFIER, TokenType.KEYWORD)
            and self._peek(1).type == TokenType.OPERATOR
            and self._peek(1).value == "="
        ):
            return self._parse_inline_assignment()

        # Fallback to single line command
        return self._parse_command_line()

    def _read_until_newline_or_eof(self) -> str:
        tokens = []
        while self._peek().type not in (TokenType.NEWLINE, TokenType.EOF):
            tokens.append(self._advance().raw)
        return " ".join(tokens)

    def _parse_assignment_block(self, is_alotment: bool = False) -> AssignmentBlockNode:
        line = self._advance().line  # Skip ASSIGNMENT: or ALOTMENT:
        if self._peek().type == TokenType.SYMBOL and self._peek().value == ":":
            self._advance()
        self._skip_newlines()

        assignments: list[AssignmentNode] = []
        statement_keywords = {
            "SHOW", "PRINT", "CRT", "CREATE", "WRITE", "APPEND", "READ", "LIST",
            "FIND", "COPY", "MOVE", "RENAME", "OPEN", "DEL", "DELETE", "BURN",
            "RESTORE", "USE", "LLM", "RESEARCH", "REPORT", "SRCH", "SEARCH", "YT",
            "YOUTUBE", "IF", "REPEAT", "FOR", "WHILE", "DEF", "FUNCTION", "SET",
            "UPDATE", "ADD", "REMOVE", "CLEAR", "STW", "DEVICE", "INPUT", "ON",
            "RUN", "PY", "GIT", "FLUTTER", "INTERPRET", "SAVE"
        }

        while self._peek().type != TokenType.EOF:
            self._skip_newlines()
            tok = self._peek()
            if tok.type == TokenType.EOF:
                break

            if tok.is_keyword("SAVE"):
                self._advance()
                break

            if is_alotment and tok.type in (TokenType.IDENTIFIER, TokenType.KEYWORD):
                if tok.value.upper() in statement_keywords and self._peek(1).type != TokenType.OPERATOR:
                    break

            if tok.type in (TokenType.IDENTIFIER, TokenType.KEYWORD):
                var_tok = self._advance()
                var_name = var_tok.value
                if self._peek().type == TokenType.OPERATOR and self._peek().value == "=":
                    self._advance()
                elif self._peek().type == TokenType.SYMBOL and self._peek().value == ":":
                    self._advance()
                else:
                    if is_alotment:
                        break

                expr_raw = self._read_multiline_expr()
                assignments.append(AssignmentNode(line=var_tok.line, target=var_name, expression=expr_raw, raw_text=f"{var_name} = {expr_raw}"))
            else:
                if is_alotment:
                    break
                self._advance()

        return AssignmentBlockNode(line=line, assignments=assignments)

    def _parse_manipulate_data_block(self) -> ManipulateDataBlockNode:
        line = self._advance().line
        if self._peek().is_keyword("DATA:") or self._peek().is_keyword("DATA"):
            self._advance()
        if self._peek().type == TokenType.SYMBOL and self._peek().value == ":":
            self._advance()
        self._skip_newlines()

        statements: list[ASTNode] = []
        while self._peek().type != TokenType.EOF:
            self._skip_newlines()
            if self._peek().is_keyword("OVER"):
                self._advance()
                break
            stmt = self._parse_statement()
            if stmt:
                statements.append(stmt)

        return ManipulateDataBlockNode(line=line, statements=statements)

    def _parse_if_statement(self) -> IfNode:
        if_tok = self._advance()  # Skip IF
        cond_expr = self._read_expr_until_newline()
        self._skip_newlines()

        then_stmts: list[ASTNode] = []
        elif_blocks: list[ElifBlock] = []
        else_stmts: list[ASTNode] = []

        curr_target = then_stmts

        while self._peek().type != TokenType.EOF:
            self._skip_newlines()
            tok = self._peek()

            if tok.is_keyword("END") and self._peek(1).is_keyword("IF"):
                self._advance()
                self._advance()
                break

            if tok.is_keyword("ELSE"):
                self._advance()
                if self._peek().is_keyword("IF"):
                    # ELSE IF ...
                    self._advance()
                    elif_cond = self._read_expr_until_newline()
                    elif_stmts: list[ASTNode] = []
                    elif_blocks.append(ElifBlock(line=tok.line, condition=elif_cond, statements=elif_stmts))
                    curr_target = elif_stmts
                else:
                    # ELSE ...
                    curr_target = else_stmts
                self._skip_newlines()
                continue

            stmt = self._parse_statement()
            if stmt:
                curr_target.append(stmt)

        return IfNode(line=if_tok.line, condition=cond_expr, then_statements=then_stmts, elif_blocks=elif_blocks, else_statements=else_stmts)

    def _parse_repeat_statement(self) -> RepeatNode:
        tok = self._advance()  # Skip REPEAT
        count_tokens = []
        while self._peek().type not in (TokenType.NEWLINE, TokenType.EOF) and not self._peek().is_keyword("TIMES"):
            count_tokens.append(self._advance().raw)
        if self._peek().is_keyword("TIMES"):
            self._advance()
        count_expr = " ".join(count_tokens)

        self._skip_newlines()
        body: list[ASTNode] = []
        while self._peek().type != TokenType.EOF:
            self._skip_newlines()
            if self._peek().is_keyword("END") and self._peek(1).is_keyword("REPEAT"):
                self._advance()
                self._advance()
                break
            stmt = self._parse_statement()
            if stmt:
                body.append(stmt)

        return RepeatNode(line=tok.line, count_expression=count_expr, statements=body)

    def _parse_for_each_statement(self) -> ForEachNode:
        tok = self._advance()  # Skip FOR
        if self._peek().is_keyword("EACH"):
            self._advance()
        var_tok = self._advance()
        var_name = var_tok.value
        if self._peek().is_keyword("IN"):
            self._advance()

        iterable_expr = self._read_expr_until_newline()
        self._skip_newlines()

        body: list[ASTNode] = []
        while self._peek().type != TokenType.EOF:
            self._skip_newlines()
            if self._peek().is_keyword("END") and self._peek(1).is_keyword("FOR"):
                self._advance()
                self._advance()
                break
            stmt = self._parse_statement()
            if stmt:
                body.append(stmt)

        return ForEachNode(line=tok.line, var_name=var_name, iterable_expression=iterable_expr, statements=body)

    def _parse_while_statement(self) -> WhileNode:
        tok = self._advance()  # Skip WHILE
        cond_expr = self._read_expr_until_newline()
        self._skip_newlines()

        body: list[ASTNode] = []
        while self._peek().type != TokenType.EOF:
            self._skip_newlines()
            if self._peek().is_keyword("END") and self._peek(1).is_keyword("WHILE"):
                self._advance()
                self._advance()
                break
            stmt = self._parse_statement()
            if stmt:
                body.append(stmt)

        return WhileNode(line=tok.line, condition=cond_expr, statements=body)

    def _parse_function_def(self) -> FunctionDefNode:
        tok = self._advance()  # Skip FUNCTION
        name_tok = self._advance()
        func_name = name_tok.value

        params: list[str] = []
        if self._peek().is_keyword("WITH"):
            self._advance()  # Skip WITH
            while self._peek().type not in (TokenType.NEWLINE, TokenType.EOF):
                p_tok = self._advance()
                if p_tok.type in (TokenType.IDENTIFIER, TokenType.KEYWORD):
                    params.append(p_tok.value)
                if self._peek().type == TokenType.SYMBOL and self._peek().value == ",":
                    self._advance()

        self._skip_newlines()
        body: list[ASTNode] = []
        while self._peek().type != TokenType.EOF:
            self._skip_newlines()
            if self._peek().is_keyword("END") and self._peek(1).is_keyword("FUNCTION"):
                self._advance()
                self._advance()
                break
            stmt = self._parse_statement()
            if stmt:
                body.append(stmt)

        return FunctionDefNode(line=tok.line, name=func_name, parameters=params, body=body)

    def _parse_return_statement(self) -> ReturnNode:
        tok = self._advance()  # Skip RETURN
        expr = self._read_expr_until_newline()
        return ReturnNode(line=tok.line, expression=expr)

    def _parse_set_statement(self) -> SetNode:
        tok = self._advance()  # Skip SET
        var_tok = self._advance()
        var_name = var_tok.value
        if self._peek().is_keyword("TO"):
            self._advance()
        expr = self._read_expr_until_newline()
        return SetNode(line=tok.line, target=var_name, expression=expr)

    def _parse_show_statement(self) -> ShowNode:
        tok = self._advance()  # Skip SHOW
        expr = self._read_expr_until_newline()
        return ShowNode(line=tok.line, expression=expr)

    def _parse_update_statement(self) -> UpdateNode:
        tok = self._advance()  # Skip UPDATE
        target_tokens = []
        while self._peek().type not in (TokenType.NEWLINE, TokenType.EOF) and not self._peek().is_keyword("TO"):
            target_tokens.append(self._advance().raw)
        target = " ".join(target_tokens)

        if self._peek().is_keyword("TO"):
            self._advance()
        expr = self._read_expr_until_newline()
        return UpdateNode(line=tok.line, target=target, expression=expr)

    def _parse_add_statement(self) -> AddNode:
        tok = self._advance()  # Skip ADD
        item_tokens = []
        while self._peek().type not in (TokenType.NEWLINE, TokenType.EOF) and not self._peek().is_keyword("TO"):
            item_tokens.append(self._advance().raw)
        item_expr = " ".join(item_tokens)

        if self._peek().is_keyword("TO"):
            self._advance()

        target_var = self._advance().value
        return AddNode(line=tok.line, item_expression=item_expr, collection_var=target_var)

    def _parse_remove_statement(self) -> RemoveNode:
        tok = self._advance()  # Skip REMOVE
        item_tokens = []
        while self._peek().type not in (TokenType.NEWLINE, TokenType.EOF) and not self._peek().is_keyword("FROM"):
            item_tokens.append(self._advance().raw)
        item_expr = " ".join(item_tokens)

        if self._peek().is_keyword("FROM"):
            self._advance()

        target_var = self._advance().value
        return RemoveNode(line=tok.line, item_expression=item_expr, collection_var=target_var)

    def _parse_clear_statement(self) -> ClearNode:
        tok = self._advance()  # Skip CLEAR
        target_var = self._advance().value
        return ClearNode(line=tok.line, collection_var=target_var)

    def _parse_print_statement(self) -> PrintNode:
        tok = self._advance()  # Skip PRINT
        expr = self._read_expr_until_newline()
        return PrintNode(line=tok.line, expression=expr)

    def _parse_ask_statement(self) -> AskNode:
        tok = self._advance()  # Skip ASK
        prompt_tokens = []
        while self._peek().type not in (TokenType.NEWLINE, TokenType.EOF) and not (
            self._peek().is_keyword("AND") and self._peek(1).is_keyword("STORE")
        ):
            prompt_tokens.append(self._advance().raw)
        prompt_expr = " ".join(prompt_tokens)

        target_var = ""
        if self._peek().is_keyword("AND"):
            self._advance()
        if self._peek().is_keyword("STORE"):
            self._advance()
        if self._peek().is_keyword("IN"):
            self._advance()
        if self._peek().type in (TokenType.IDENTIFIER, TokenType.KEYWORD):
            target_var = self._advance().value

        return AskNode(line=tok.line, prompt_expression=prompt_expr, target_var=target_var)

    def _parse_input_statement(self) -> InputNode:
        tok = self._advance()  # Skip INPUT
        var_tok = self._advance()
        return InputNode(line=tok.line, target_var=var_tok.value)

    def _parse_display_statement(self) -> DisplayNode:
        tok = self._advance()  # Skip DISPLAY
        expr = self._read_expr_until_newline()
        return DisplayNode(line=tok.line, expression=expr)

    def _parse_run_script_statement(self) -> RunScriptNode:
        tok = self._advance()  # Skip RUN or STW
        if tok.is_keyword("STW"):
            if self._peek().is_keyword("RUN"):
                self._advance()  # Skip RUN
        if self._peek().is_keyword("FILE") or self._peek().is_keyword("SCRIPT"):
            self._advance()

        path_tokens = []
        in_current = False
        while self._peek().type not in (TokenType.NEWLINE, TokenType.EOF):
            if self._peek().is_keyword("IN") and self._peek(1).is_keyword("CURRENT"):
                self._advance()
                self._advance()
                in_current = True
                break
            path_tokens.append(self._advance().raw)

        path_expr = " ".join(path_tokens)
        return RunScriptNode(line=tok.line, script_path_expression=path_expr, in_current=in_current)

    def _parse_call_statement(self) -> CallNode:
        tok = self._advance()  # Skip CALL
        func_tok = self._advance()
        func_name = func_tok.value

        args: list[str] = []
        if self._peek().is_keyword("WITH"):
            self._advance()  # Skip WITH
            args_raw = self._read_expr_until_newline()
            args = [a.strip() for a in args_raw.split(",") if a.strip()]

        return CallNode(line=tok.line, func_name=func_name, arguments=args)

    def _parse_inline_assignment(self) -> AssignmentNode:
        var_tok = self._advance()
        self._advance()  # Skip =
        expr = self._read_expr_until_newline()
        return AssignmentNode(line=var_tok.line, target=var_tok.value, expression=expr, raw_text=f"{var_tok.value} = {expr}")

    def _parse_command_line(self) -> CommandCallNode:
        line = self._peek().line
        raw_parts = []
        while self._peek().type not in (TokenType.NEWLINE, TokenType.EOF):
            raw_parts.append(self._advance().raw)
        raw_line = " ".join(raw_parts)
        first_word = raw_parts[0] if raw_parts else ""
        return CommandCallNode(line=line, command=first_word, raw_text=raw_line)

    def _peek_line_raw(self) -> str:
        parts = []
        offset = 0
        while self._peek(offset).type not in (TokenType.NEWLINE, TokenType.EOF):
            parts.append(self._peek(offset).raw)
            offset += 1
        return " ".join(parts)

    def _consume_line_raw(self) -> str:
        parts = []
        while self._peek().type not in (TokenType.NEWLINE, TokenType.EOF):
            parts.append(self._advance().raw)
        return " ".join(parts)

    def _parse_application_statement(self) -> ASTNode | None:
        raw = self._peek_line_raw().strip()
        line = self._peek().line

        if re.fullmatch(r"Stw\s*\.\s*main\s*\(\s*\)", raw, re.IGNORECASE):
            self._consume_line_raw()
            return InitializeApplicationNode(line=line)

        match = re.fullmatch(r'CRT\s+WINDOW\s+(.+)', raw, re.IGNORECASE)
        if match:
            self._consume_line_raw()
            return CreateWindowNode(line=line, title_expression=match.group(1))

        match = re.fullmatch(r"DEVICE\s+(desktop|android|web|ios)", raw, re.IGNORECASE)
        if match:
            self._consume_line_raw()
            return DeviceNode(line=line, device=match.group(1).lower())

        if re.fullmatch(r"SET\s+WINDOW\s+SIZE\s+TO\s+AUTOFIT", raw, re.IGNORECASE):
            self._consume_line_raw()
            return WindowSizeNode(line=line, autofit=True)
        match = re.fullmatch(r"SET\s+WINDOW\s+SIZE\s+TO\s+(\d+)\s+BY\s+(\d+)", raw, re.IGNORECASE)
        if match:
            self._consume_line_raw()
            return WindowSizeNode(line=line, width=int(match.group(1)), height=int(match.group(2)))

        match = re.fullmatch(
            r"SET\s+WINDOW\s+THEME\s+TO\s+([A-Z]+)"
            r"(?:\s*-\s*-\s*LIVE\s*\(\s*([A-Z]+)\s*\))?",
            raw,
            re.IGNORECASE,
        )
        if match:
            self._consume_line_raw()
            return WindowThemeNode(line=line, theme=match.group(1), effect=match.group(2))

        if re.fullmatch(r"RUN\s+APPLICATION", raw, re.IGNORECASE):
            self._consume_line_raw()
            return RunApplicationNode(line=line)

        match = re.fullmatch(r"ADD\s+(LABEL|BUTTON)\s+(.+?)(?:\s+AS\s+([A-Za-z_]\w*))?", raw, re.IGNORECASE)
        if match:
            self._consume_line_raw()
            return AddComponentNode(
                line=line, kind=match.group(1).lower(), text_expression=match.group(2),
                identifier=match.group(3),
            )

        match = re.fullmatch(
            r'INPUT\s+(.+?)\s+AS\s+([A-Za-z_]\w*)'
            r'(?:\s+TYPE\s+(TEXT|INTEGER|NUMBER|PASSWORD))?'
            r'(?:\s+DEFAULT\s+(.+))?',
            raw,
            re.IGNORECASE,
        )
        if match:
            self._consume_line_raw()
            return AddComponentNode(
                line=line, kind="input", text_expression=match.group(1),
                identifier=match.group(2), input_type=(match.group(3) or "TEXT").upper(),
                default_expression=match.group(4),
            )

        match = re.fullmatch(r"ADD\s+CHECKBOX\s+(.+?)\s+AS\s+([A-Za-z_]\w*)", raw, re.IGNORECASE)
        if match:
            self._consume_line_raw()
            return AddComponentNode(
                line=line, kind="checkbox", text_expression=match.group(1), identifier=match.group(2),
            )

        match = re.fullmatch(r"ADD\s+DROPDOWN\s+(.+?)\s+AS\s+([A-Za-z_]\w*)", raw, re.IGNORECASE)
        if match:
            self._consume_line_raw()
            expression = match.group(1)
            choices = [item.strip().strip("\"'") for item in expression.split(",")]
            if not choices or any(not item for item in choices):
                raise ParseError("A dropdown requires one or more comma-separated choices.", line=line)
            return AddComponentNode(
                line=line, kind="dropdown", text_expression='""',
                identifier=match.group(2), choices=choices,
            )

        group_match = re.fullmatch(
            r"ADD\s+BUTTONS\s+IN\s+(LIST|GRID|HORIZONTAL|VERTICAL)\s+VIEW"
            r"(?:\s+WITH\s+(\d+)\s+COLUMNS)?\s*:",
            raw,
            re.IGNORECASE,
        )
        if group_match:
            self._consume_line_raw()
            return self._parse_component_group(
                line, group_match.group(1).lower(),
                int(group_match.group(2) or 1),
            )

        match = re.fullmatch(
            r"SET\s+([A-Za-z_]\w*)\s+POSITION\s+TO\s+(CENTER)",
            raw,
            re.IGNORECASE,
        )
        if match:
            self._consume_line_raw()
            return PositionComponentNode(line=line, identifier=match.group(1), position=match.group(2).upper())

        if re.fullmatch(r"\.\s*PlaceAtCenter", raw, re.IGNORECASE):
            self._consume_line_raw()
            return PositionComponentNode(line=line, position="CENTER")

        match = re.fullmatch(
            r"SET\s+([A-Za-z_]\w*)\s+TEXT\s+TO\s+(.+)",
            raw,
            re.IGNORECASE,
        )
        if match:
            self._consume_line_raw()
            return SetComponentPropertyNode(
                line=line, identifier=match.group(1), property_name="TEXT", expression=match.group(2),
            )

        event_match = re.fullmatch(
            r"ON\s+(CLICK|CHANGE)\s+([A-Za-z_]\w*)",
            raw,
            re.IGNORECASE,
        )
        if re.fullmatch(r"ON\s+WINDOW\s+CLOSE", raw, re.IGNORECASE):
            self._consume_line_raw()
            return self._parse_event_handler(line, "close", "window")
        if event_match:
            self._consume_line_raw()
            return self._parse_event_handler(
                line, event_match.group(1).lower(), event_match.group(2),
            )

        for kind in ("MESSAGE", "WARNING", "ERROR"):
            match = re.fullmatch(rf"SHOW\s+{kind}\s+(.+)", raw, re.IGNORECASE)
            if match:
                self._consume_line_raw()
                return ApplicationDialogNode(
                    line=line, kind=kind.lower(), expression=match.group(1),
                )
        return None

    def _parse_component_group(self, line: int, layout: str, columns: int) -> ComponentGroupNode:
        items: list[str] = []
        while self._peek().type != TokenType.EOF:
            self._skip_newlines()
            if re.fullmatch(r"END\s+BUTTONS", self._peek_line_raw().strip(), re.IGNORECASE):
                self._consume_line_raw()
                break
            item = self._consume_line_raw().strip()
            if item:
                items.append(item)
        return ComponentGroupNode(line=line, layout=layout, item_expressions=items, columns=columns)

    def _parse_event_handler(self, line: int, event: str, identifier: str) -> EventHandlerNode:
        body: list[ASTNode] = []
        end_re = rf"END\s+{event}" if event in ("click", "change") else r"END\s+(?:CLOSE|EVENT)"
        while self._peek().type != TokenType.EOF:
            self._skip_newlines()
            if re.fullmatch(end_re, self._peek_line_raw().strip(), re.IGNORECASE):
                self._consume_line_raw()
                break
            statement = self._parse_statement()
            if statement:
                body.append(statement)
        return EventHandlerNode(line=line, event=event, identifier=identifier, body=body)

    def _read_expr_until_newline(self) -> str:
        parts = []
        while self._peek().type not in (TokenType.NEWLINE, TokenType.EOF):
            parts.append(self._advance().raw)
        return " ".join(parts)

    def _read_multiline_expr(self) -> str:
        parts = []
        depth = 0
        while self._peek().type != TokenType.EOF:
            tok = self._peek()
            if tok.type == TokenType.SYMBOL and tok.value in ("(", "[", "{"):
                depth += 1
            elif tok.type == TokenType.SYMBOL and tok.value in (")", "]", "}"):
                depth = max(0, depth - 1)

            if tok.type == TokenType.NEWLINE and depth == 0:
                break

            parts.append(self._advance().raw)

        return " ".join(parts)

    def _is_studyspace_config_line(self, raw: str) -> bool:
        s = raw.strip()
        if not s or s.startswith("#"):
            return False

        clean = re.sub(r"\s*([:\(\)\.-])\s*", r"\1", s.lower())
        prefixes = (
            "timer:", "quizcount:", "level:", "grade:", "host:",
            ".assets", "assets:", ".theme", "themes:", "runcrawlsearch",
            "popwindow", "checkanswer", "prepareperformanceanalysis",
            "preparenotes", "edsearch", "report.edsearch",
            "structure.marking", "--examready"
        )
        if any(clean.startswith(p) for p in prefixes):
            return True

        first_word = s.split()[0].upper()
        reserved = {
            "SHOW", "PRINT", "CRT", "CREATE", "WRITE", "APPEND", "READ", "LIST",
            "FIND", "COPY", "MOVE", "RENAME", "OPEN", "DEL", "DELETE", "BURN",
            "RESTORE", "USE", "LLM", "RESEARCH", "REPORT", "SRCH", "SEARCH", "YT",
            "YOUTUBE", "IF", "REPEAT", "FOR", "WHILE", "DEF", "FUNCTION", "SET",
            "UPDATE", "ADD", "REMOVE", "CLEAR", "RUN", "PY", "GIT", "FLUTTER",
            "INTERPRET", "SAVE", "ALOTMENT:", "ALLOTMENT:", "ALOTMENT", "ALLOTMENT"
        }
        if first_word in reserved:
            return False

        return False

    def _parse_modular_statement(self) -> ASTNode | None:
        raw = self._peek_line_raw().strip()
        line = self._peek().line

        burn_syntax = re.sub(r"\s*([().])\s*", r"\1", raw)
        if re.fullmatch(r"Burn\(Research\)\.md", burn_syntax, re.IGNORECASE):
            raise STWError(
                "Burn (Research).md is not implemented because its behavior is unspecified. "
                "The separate BURN <filename> command moves a file to recoverable STW Trash."
            )

        # USE <module> / USE "Location\file"
        match = re.fullmatch(r'USE\s+("([^"\\]|\\.)*"|\'([^\'\\]|\\.)*\'|[^\s]+)', raw, re.IGNORECASE)
        if match:
            self._consume_line_raw()
            val = match.group(1).strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
                val = val[1:-1]
            return UseModuleNode(line=line, module_name=val)

        # Research("topic", "destination") / Research("topic").deep / Research("topic").PrepareQuiz
        match = re.fullmatch(
            r'Research\s*\(\s*("([^"\\]|\\.)*"|\'([^\'\\]|\\.)*\'|[^,\)]+)(?:\s*,\s*("([^"\\]|\\.)*"|\'([^\'\\]|\\.)*\'|[^,\)]+))?\s*\)(?:\s*\.\s*(deep|PrepareQuiz))?',
            raw,
            re.IGNORECASE,
        )
        if match:
            self._consume_line_raw()
            topic_expr = match.group(1)
            dest_expr = match.group(4) if match.group(4) else None
            modifier = (match.group(7) or "").lower() if len(match.groups()) >= 7 and match.group(7) else ""
            return ResearchCallNode(
                line=line,
                topic_expression=topic_expr,
                destination_expression=dest_expr,
                deep=(modifier == "deep"),
                prepare_quiz=(modifier == "preparequiz"),
            )

        # GEN Quiz / GEN QuizSession
        match = re.fullmatch(r"GEN\s+(QuizSession|Quiz)(?:\s+WITH\s+(.+))?", raw, re.IGNORECASE)
        if match:
            self._consume_line_raw()
            action = f"GEN_{match.group(1).upper()}"
            with_param = match.group(2) or ""
            return StudySpaceQuizNode(line=line, action=action, params={"with": with_param})

        # Open QuizSession
        if re.fullmatch(r"Open\s+QuizSession", raw, re.IGNORECASE):
            self._consume_line_raw()
            return StudySpaceQuizNode(line=line, action="OPEN_QUIZSESSION")

        # GEN Notes AT "location" [as .pdf / as .md]
        match = re.fullmatch(
            r'GEN\s+Notes\s+AT\s+("([^"\\]|\\.)*"|\'([^\'\\]|\\.)*\'|[^\s]+)(?:\s+as\s+\.(pdf|md))?',
            raw,
            re.IGNORECASE,
        )
        if match:
            self._consume_line_raw()
            loc_expr = match.group(1)
            fmt_override = (match.group(4) or "both").lower() if match.group(4) else "both"
            return StudySpaceNotesNode(line=line, location_expression=loc_expr, output_format=fmt_override)

        # GEN Q&A AT "location"
        match = re.fullmatch(
            r'GEN\s+Q\s*&\s*A\s+AT\s+("([^"\\]|\\.)*"|\'([^\'\\]|\\.)*\'|[^\s]+)',
            raw,
            re.IGNORECASE,
        )
        if match:
            self._consume_line_raw()
            return StudySpaceQnANode(line=line, location=match.group(1))

        # StudySpace Configuration Lines
        if self._is_studyspace_config_line(raw):
            self._consume_line_raw()
            return CommandCallNode(line=line, command="STUDYSPACE_CONFIG", raw_text=raw)

        return None


def parse_program(source: str) -> ProgramNode:
    return Parser(source).parse()


def execute_command(command: str, *, report_directory: Path | None = None) -> CommandResult:
    """Parse and execute one line or block of STW Lang."""
    from stw_lang.interpreter import Interpreter

    interpreter = Interpreter()
    return interpreter.execute_line(command, report_directory=report_directory)


def execute_script(script_path: Path) -> list[tuple[int, CommandResult]]:
    """Execute script commands in order and annotate errors with line numbers."""
    from stw_lang.scripting.executor import execute_script_file

    return execute_script_file(script_path)
