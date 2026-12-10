"""Abstract Syntax Tree (AST) node definitions for STW Lang 2.0."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Tuple


@dataclass
class ASTNode:
    """Base class for all AST nodes."""
    line: int = 1
    column: int = 1


@dataclass
class ProgramNode(ASTNode):
    """Represents a full STW script or interactive block."""
    statements: list[ASTNode] = field(default_factory=list)


@dataclass
class LiteralNode(ASTNode):
    """Represents a literal value (string, number, boolean, null)."""
    value: Any = None
    raw: str = ""


@dataclass
class IdentifierNode(ASTNode):
    """Represents an identifier or symbol name."""
    name: str = ""


@dataclass
class AssignmentNode(ASTNode):
    """Represents a single variable assignment statement (name = expr)."""
    target: str = ""
    expression: str = ""
    raw_text: str = ""


@dataclass
class AssignmentBlockNode(ASTNode):
    """Represents an ASSIGNMENT: ... SAVE block."""
    assignments: list[AssignmentNode] = field(default_factory=list)


@dataclass
class ManipulateDataBlockNode(ASTNode):
    """Represents a MANIPULATE DATA: ... OVER block."""
    statements: list[ASTNode] = field(default_factory=list)


@dataclass
class SetNode(ASTNode):
    """Represents SET <target> TO <expression>."""
    target: str = ""
    expression: str = ""


@dataclass
class ShowNode(ASTNode):
    """Represents SHOW <target_expression>."""
    expression: str = ""


@dataclass
class UpdateNode(ASTNode):
    """Represents UPDATE <target> TO <expression>."""
    target: str = ""
    expression: str = ""


@dataclass
class AddNode(ASTNode):
    """Represents ADD <item_expr> TO <collection_var>."""
    item_expression: str = ""
    collection_var: str = ""


@dataclass
class RemoveNode(ASTNode):
    """Represents REMOVE <item_expr> FROM <collection_var>."""
    item_expression: str = ""
    collection_var: str = ""


@dataclass
class ClearNode(ASTNode):
    """Represents CLEAR <collection_var>."""
    collection_var: str = ""


@dataclass
class ElifBlock(ASTNode):
    """Represents an ELSE IF block inside an IF node."""
    condition: str = ""
    statements: list[ASTNode] = field(default_factory=list)


@dataclass
class IfNode(ASTNode):
    """Represents IF ... ELSE IF ... ELSE ... END IF."""
    condition: str = ""
    then_statements: list[ASTNode] = field(default_factory=list)
    elif_blocks: list[ElifBlock] = field(default_factory=list)
    else_statements: list[ASTNode] = field(default_factory=list)


@dataclass
class RepeatNode(ASTNode):
    """Represents REPEAT <count> TIMES ... END REPEAT."""
    count_expression: str = ""
    statements: list[ASTNode] = field(default_factory=list)


@dataclass
class ForEachNode(ASTNode):
    """Represents FOR EACH <var> IN <iterable> ... END FOR."""
    var_name: str = ""
    iterable_expression: str = ""
    statements: list[ASTNode] = field(default_factory=list)


@dataclass
class WhileNode(ASTNode):
    """Represents WHILE <condition> ... END WHILE."""
    condition: str = ""
    statements: list[ASTNode] = field(default_factory=list)


@dataclass
class FunctionDefNode(ASTNode):
    """Represents FUNCTION <name> [WITH <params>] ... END FUNCTION."""
    name: str = ""
    parameters: list[str] = field(default_factory=list)
    body: list[ASTNode] = field(default_factory=list)


@dataclass
class ReturnNode(ASTNode):
    """Represents RETURN <expression>."""
    expression: str = ""


@dataclass
class CallNode(ASTNode):
    """Represents CALL <func_name> [WITH <args>]."""
    func_name: str = ""
    arguments: list[str] = field(default_factory=list)


@dataclass
class PrintNode(ASTNode):
    """Represents PRINT <expression>."""
    expression: str = ""


@dataclass
class AskNode(ASTNode):
    """Represents ASK <prompt_expr> AND STORE IN <target_var>."""
    prompt_expression: str = ""
    target_var: str = ""


@dataclass
class InputNode(ASTNode):
    """Represents INPUT <target_var>."""
    target_var: str = ""


@dataclass
class DisplayNode(ASTNode):
    """Represents DISPLAY <expression>."""
    expression: str = ""


@dataclass
class RunScriptNode(ASTNode):
    """Represents RUN FILE <path_expr> [IN CURRENT]."""
    script_path_expression: str = ""
    in_current: bool = False


@dataclass
class CommandCallNode(ASTNode):
    """Represents a STW command invocation (e.g. CRT FILE "notes.txt")."""
    command: str = ""
    target: ASTNode | None = None
    args: list[ASTNode] = field(default_factory=list)
    options: dict[str, ASTNode] = field(default_factory=dict)
    raw_text: str = ""


@dataclass
class InitializeApplicationNode(ASTNode):
    pass


@dataclass
class CreateWindowNode(ASTNode):
    title_expression: str = ""


@dataclass
class DeviceNode(ASTNode):
    device: str = ""


@dataclass
class WindowSizeNode(ASTNode):
    width: int | None = None
    height: int | None = None
    autofit: bool = False


@dataclass
class WindowThemeNode(ASTNode):
    theme: str = ""
    effect: str | None = None


@dataclass
class AddComponentNode(ASTNode):
    kind: str = ""
    text_expression: str = ""
    identifier: str | None = None
    input_type: str = "TEXT"
    choices: list[str] = field(default_factory=list)
    default_expression: str | None = None


@dataclass
class ComponentGroupNode(ASTNode):
    layout: str = ""
    item_expressions: list[str] = field(default_factory=list)
    columns: int = 1


@dataclass
class SetComponentPropertyNode(ASTNode):
    identifier: str = ""
    property_name: str = ""
    expression: str = ""


@dataclass
class PositionComponentNode(ASTNode):
    identifier: str | None = None
    position: str = "CENTER"


@dataclass
class EventHandlerNode(ASTNode):
    event: str = ""
    identifier: str = ""
    body: list[ASTNode] = field(default_factory=list)


@dataclass
class ApplicationDialogNode(ASTNode):
    kind: str = "message"
    expression: str = ""


@dataclass
class RunApplicationNode(ASTNode):
    pass


@dataclass
class UseModuleNode(ASTNode):
    module_name: str = ""


@dataclass
class ResearchCallNode(ASTNode):
    topic_expression: str = ""
    destination_expression: str | None = None
    deep: bool = False
    prepare_quiz: bool = False


@dataclass
class StudySpaceQuizNode(ASTNode):
    action: str = ""
    params: dict[str, Any] = field(default_factory=dict)


@dataclass
class StudySpaceNotesNode(ASTNode):
    topic_expression: str = ""
    location_expression: str = ""
    depth: str = "Standard"
    with_mindmap: bool = True
    exam_ready: bool = False
    theme: str = "hero"
    output_format: str = "both"


@dataclass
class StudySpaceQnANode(ASTNode):
    book_title: str = ""
    grade_class: str = ""
    chapter: str = ""
    location: str = ""
    exam_ready: bool = True
    marking_tiers: list[int] = field(default_factory=list)
    quiz_count: Any = "Numerous"
    theme: str = "hero"
    assets: str | None = None

