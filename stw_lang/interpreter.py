"""Interpreter engine for STW Lang 2.0."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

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
from stw_lang.application import ApplicationManager, Component, EventHandler
from stw_lang.commands import register_all_commands
from stw_lang.environment import Environment
from stw_lang.errors import (
    ControlFlowError,
    ExecutionLimitError,
    STWError,
    UndefinedVariableError,
)
from stw_lang.evaluator import evaluate_expression
from stw_lang.parser import CommandResult, Parser, parse_program
from stw_lang.registry import CommandRegistry
from stw_lang.runtime import Runtime, RuntimeMode


class ReturnSignal(Exception):
    """Internal signal for returning a value from a STW function."""

    def __init__(self, value: Any) -> None:
        self.value = value


class Interpreter:
    """Evaluates and executes STW Lang AST nodes, statements, and scripts."""

    def __init__(
        self,
        runtime: Runtime | None = None,
        registry: CommandRegistry | None = None,
        io_handler: Any = None,
        application_backend: Any = None,
    ) -> None:
        self.runtime = runtime or Runtime.get_instance()
        self.registry = registry or CommandRegistry.get_instance()
        self.io_handler = io_handler
        self.call_depth = 0
        self.runtime.interpreter = self
        self.application = ApplicationManager(backend=application_backend)
        self._last_component_id: str | None = None
        self.studyspace_context: dict[str, Any] = {}
        register_all_commands(self.registry)

    def execute_source(self, source: str, report_directory: Path | None = None) -> CommandResult:
        program = parse_program(source)
        return self.execute_ast(program, report_directory=report_directory)

    def execute_line(self, command_line: str, report_directory: Path | None = None) -> CommandResult:
        return self.execute_source(command_line, report_directory=report_directory)

    def execute_ast(self, node: ASTNode, report_directory: Path | None = None) -> CommandResult:
        if isinstance(node, ProgramNode):
            outputs = []
            clear = False
            should_exit = False
            for stmt in node.statements:
                res = self.execute_ast(stmt, report_directory=report_directory)
                if res.output:
                    outputs.append(res.output)
                if res.clear_screen:
                    clear = True
                if res.should_exit:
                    should_exit = True
                    break
            return CommandResult(output="\n".join(outputs), clear_screen=clear, should_exit=should_exit)

        if isinstance(node, UseModuleNode):
            raw_name = node.module_name.strip('"\'')
            canonical = self.runtime.module_manager.normalize_name(raw_name)
            if canonical in self.runtime.module_manager.available_modules:
                mod = self.runtime.load_module(canonical)
                return CommandResult(f"Loaded module {mod.name} successfully.")

            is_path = any(c in node.module_name for c in ('/', '\\', '.')) or node.module_name.startswith(('"', "'"))
            file_path = self.runtime.current_env.resolve_path(raw_name)
            if file_path.is_file():
                self.run_script_file(file_path, in_current=True)
                return CommandResult(f"Loaded file {file_path} successfully.")
            elif is_path:
                return CommandResult(f"Loaded file location: {raw_name}")
            else:
                raise STWError(f"Unknown module '{raw_name}'. Supported modules: {list(self.runtime.module_manager.available_modules)}")

        if isinstance(node, ResearchCallNode):
            web_mod = self._require_loaded_module("stwWebOperations", node.line)
            topic = evaluate_expression(node.topic_expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
            destination = report_directory or self.runtime.current_env.working_directory
            if node.destination_expression:
                destination = evaluate_expression(node.destination_expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
                destination = self._resolve_workflow_destination(destination, report_directory)

            if self.studyspace_context.get("topic") != str(topic) or node.prepare_quiz:
                self.studyspace_context.pop("quiz_questions", None)
                self.studyspace_context.pop("quiz_result", None)
            self.studyspace_context["topic"] = str(topic)
            if node.prepare_quiz:
                self.studyspace_context["prepare_quiz"] = True

            md_path, pdf_path = web_mod.perform_research(str(topic), destination=destination, runtime=self.runtime, deep=node.deep)

            if pdf_path:
                msg = f"Research reports generated:\n  PDF      {pdf_path}\n  Markdown {md_path}"
            else:
                msg = f"Research report generated:\n  Markdown {md_path}"
            return CommandResult(msg)

        if isinstance(node, StudySpaceQuizNode):
            study_mod = self._require_loaded_module("stwStudySpace", node.line)
            topic = self.studyspace_context.get("topic", "General Knowledge")
            quiz_count_value = self.studyspace_context.get("quiz_count", 10)
            if isinstance(quiz_count_value, int):
                quiz_count = quiz_count_value
            elif str(quiz_count_value).isdigit():
                quiz_count = int(quiz_count_value)
            else:
                raise STWError(
                    "QuizCount must be an integer from 1 to 20 for local quizzes; "
                    "Numerous is supported only for question banks."
                )
            timer_value = self.studyspace_context.get("timer", 40)
            if isinstance(timer_value, int):
                timer_sec = timer_value
            elif str(timer_value).isdigit():
                timer_sec = int(timer_value)
            else:
                raise STWError("Timer must be a positive number of seconds.")
            level = str(self.studyspace_context.get("level", "School"))
            grade = self.studyspace_context.get("grade", None)
            host = str(self.studyspace_context.get("host", "Local"))
            theme = str(self.studyspace_context.get("theme", "hero"))
            assets = self.studyspace_context.get("assets", None)

            username = self.studyspace_context.get("username", "Participant")
            questions = self.studyspace_context.get("quiz_questions") if node.action == "OPEN_QUIZSESSION" else None
            if not questions:
                questions = study_mod.prepare_quiz(
                    topic=topic, quiz_count=quiz_count, timer_sec=timer_sec,
                    level=level, grade=grade, host=host, theme=theme, assets=assets, runtime=self.runtime,
                )
                self.studyspace_context["quiz_questions"] = questions
                self.studyspace_context.pop("quiz_result", None)

            collect_answers = self.runtime.config.interactive and (
                node.action == "GEN_QUIZ" or self.studyspace_context.get("check_answer")
            )
            if collect_answers:
                answers: dict[int, str] = {}
                for question in questions:
                    options = "\n".join(
                        f"  {chr(65 + index)}. {option}" for index, option in enumerate(question.options)
                    )
                    prompt = f"Q{question.id}: {question.question}\n{options}\nAnswer (A-D): "
                    response = self._get_user_input(prompt).strip().upper()
                    if response in {"A", "B", "C", "D"}:
                        answers[question.id] = question.options[ord(response) - ord("A")]
                self.studyspace_context["quiz_result"] = study_mod.evaluate_quiz_performance(
                    str(username), questions, answers,
                )

            quiz_result = self.studyspace_context.get("quiz_result")
            if node.action == "GEN_QUIZ":
                question_lines = []
                for question in questions:
                    question_lines.append(f"Q{question.id}. {question.question}")
                    question_lines.extend(
                        f"  {chr(65 + index)}. {option}" for index, option in enumerate(question.options)
                    )
                output = (
                    f"Generated Quiz [Topic: {topic}, Questions: {len(questions)}, "
                    f"Timer: {timer_sec}s/q (not enforced), Host: {host}]\n"
                    + "\n".join(question_lines)
                )
                if quiz_result:
                    output += f"\nScore: {quiz_result.score}/{quiz_result.total} ({quiz_result.grade_label})"
            elif node.action == "GEN_QUIZSESSION":
                output = f"Generated Quiz Session for {username} [Topic: {topic}, Questions: {len(questions)}]"
            else:
                if quiz_result:
                    output = (
                        f"Quiz Session Performance Analysis for {quiz_result.username}\n"
                        f"Topic: {topic} | Level: {level}\n"
                        f"Score: {quiz_result.score}/{quiz_result.total} ({quiz_result.grade_label})\n"
                        f"Weak Areas: {', '.join(quiz_result.weak_areas) if quiz_result.weak_areas else 'None'}\n"
                        f"Recurring Mistakes: {', '.join(quiz_result.recurring_mistakes) if quiz_result.recurring_mistakes else 'None'}\n"
                        f"Recommendations: {'; '.join(quiz_result.recommendations)}"
                    )
                else:
                    output = (
                        f"Quiz Session Performance Analysis for {username}\n"
                        f"Topic: {topic} | Level: {level}\n"
                        f"Score: Pending participant responses\n"
                        "Weak Areas: Pending participant responses\n"
                        "Recurring Mistakes: Pending participant responses\n"
                        "Recommendations: Complete the quiz to generate personalized feedback."
                    )

            if study_mod.last_research_warning:
                output += f"\nResearch note: {study_mod.last_research_warning}"
            return CommandResult(output)

        if isinstance(node, StudySpaceNotesNode):
            study_mod = self._require_loaded_module("stwStudySpace", node.line)
            location = evaluate_expression(node.location_expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
            location = self._resolve_workflow_destination(location, report_directory)
            topic = self.studyspace_context.get("topic", "General Notes")
            depth = self.studyspace_context.get("notes_depth", "Robust")
            grade = self.studyspace_context.get("grade")
            with_mindmap = self.studyspace_context.get("with_mindmap", True)
            exam_ready = self.studyspace_context.get("exam_ready", False)
            theme = self.studyspace_context.get("theme", "hero")
            assets = self.studyspace_context.get("assets")
            if assets:
                assets = self._resolve_workflow_destination(assets, report_directory)
            module_manager = self.runtime.module_manager
            cached_research = None
            if module_manager.is_module_loaded("stwWebOperations"):
                web_module = module_manager.get_module("stwWebOperations")
                cached_research = getattr(web_module, "last_research_result", None)

            md_path, pdf_path = study_mod.generate_notes(
                topic=topic, destination=location, depth=depth,
                include_mindmap=with_mindmap, exam_ready=exam_ready,
                theme=theme, output_format=node.output_format, assets=assets, runtime=self.runtime,
                research_result=cached_research,
                grade=grade,
            )

            outputs = []
            if md_path:
                outputs.append(f"  Markdown {md_path}")
            if pdf_path:
                outputs.append(f"  PDF      {pdf_path}")
            return CommandResult("Educational Notes generated:\n" + "\n".join(outputs))

        if isinstance(node, StudySpaceQnANode):
            study_mod = self._require_loaded_module("stwStudySpace", node.line)
            location = evaluate_expression(node.location, environment=self.runtime.current_env, interpreter=self, line=node.line)
            location = self._resolve_workflow_destination(location, report_directory)
            book_title = self.studyspace_context.get("book_title", "Textbook")
            grade_class = self.studyspace_context.get("grade_class", "Class 10")
            chapter = self.studyspace_context.get("chapter", "Chapter 1")
            exam_ready = self.studyspace_context.get("exam_ready", True)
            marking_tiers = self.studyspace_context.get("marking_tiers", [1, 2, 3, 4, 5, 6])
            quiz_count = self.studyspace_context.get("quiz_count", "Numerous")
            theme = self.studyspace_context.get("theme", "hero")
            assets = self.studyspace_context.get("assets", None)
            if assets:
                assets = self._resolve_workflow_destination(assets, report_directory)

            md_path, pdf_path = study_mod.generate_question_bank(
                book_title=book_title, grade_class=grade_class, chapter=chapter,
                destination=location, exam_ready=exam_ready, marking_tiers=marking_tiers,
                quiz_count=quiz_count, theme=theme, assets=assets, runtime=self.runtime,
            )

            output = f"Textbook Question Bank generated:\n  Markdown {md_path}"
            if pdf_path:
                output += f"\n  PDF      {pdf_path}"
            return CommandResult(output)

        if isinstance(node, AssignmentBlockNode):
            count = 0
            for assign in node.assignments:
                val = evaluate_expression(assign.expression, environment=self.runtime.current_env, interpreter=self, line=assign.line)
                self.runtime.current_env.set(assign.target, val)
                count += 1
            return CommandResult(f"[{self.runtime.author}] {count} assignment{'s' if count != 1 else ''} saved successfully.")

        if isinstance(node, ManipulateDataBlockNode):
            outputs = []
            for stmt in node.statements:
                res = self.execute_ast(stmt, report_directory=report_directory)
                if res.output:
                    outputs.append(res.output)
            return CommandResult(output="\n".join(outputs))

        if isinstance(node, AssignmentNode):
            val = evaluate_expression(node.expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
            self.runtime.current_env.set(node.target, val)
            return CommandResult()

        if isinstance(node, SetNode):
            val = evaluate_expression(node.expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
            self.runtime.current_env.set(node.target, val)
            return CommandResult()

        if isinstance(node, ShowNode):
            val = evaluate_expression(node.expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
            formatted = self._format_value(val)
            return CommandResult(output=formatted)

        if isinstance(node, UpdateNode):
            val = evaluate_expression(node.expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
            self.runtime.current_env.set(node.target, val)
            return CommandResult()

        if isinstance(node, AddNode):
            val = evaluate_expression(node.item_expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
            self.runtime.current_env.add_to_collection(node.collection_var, val)
            return CommandResult()

        if isinstance(node, RemoveNode):
            val = evaluate_expression(node.item_expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
            self.runtime.current_env.remove_from_collection(node.collection_var, val)
            return CommandResult()

        if isinstance(node, ClearNode):
            self.runtime.current_env.clear_collection(node.collection_var)
            return CommandResult()

        if isinstance(node, IfNode):
            cond_val = evaluate_expression(node.condition, environment=self.runtime.current_env, interpreter=self, line=node.line)
            if bool(cond_val):
                return self.execute_ast(ProgramNode(statements=node.then_statements), report_directory=report_directory)

            for elif_b in node.elif_blocks:
                elif_cond_val = evaluate_expression(elif_b.condition, environment=self.runtime.current_env, interpreter=self, line=elif_b.line)
                if bool(elif_cond_val):
                    return self.execute_ast(ProgramNode(statements=elif_b.statements), report_directory=report_directory)

            if node.else_statements:
                return self.execute_ast(ProgramNode(statements=node.else_statements), report_directory=report_directory)

            return CommandResult()

        if isinstance(node, RepeatNode):
            count_val = evaluate_expression(node.count_expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
            try:
                count = int(count_val)
            except (ValueError, TypeError) as exc:
                raise STWError(f"REPEAT count must be an integer, got {type(count_val).__name__}", line=node.line) from exc

            outputs = []
            max_limit = self.runtime.config.max_loop_iterations
            if count > max_limit:
                raise ExecutionLimitError(f"Repeat iteration count ({count}) exceeds maximum limit ({max_limit})", line=node.line)

            for _ in range(count):
                res = self.execute_ast(ProgramNode(statements=node.statements), report_directory=report_directory)
                if res.output:
                    outputs.append(res.output)

            return CommandResult(output="\n".join(outputs))

        if isinstance(node, ForEachNode):
            iterable_val = evaluate_expression(node.iterable_expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
            if not hasattr(iterable_val, "__iter__"):
                raise STWError(f"Value '{node.iterable_expression}' is not iterable", line=node.line)

            outputs = []
            iterations = 0
            max_limit = self.runtime.config.max_loop_iterations

            for item in iterable_val:
                iterations += 1
                if iterations > max_limit:
                    raise ExecutionLimitError(f"Loop iteration count exceeds maximum limit ({max_limit})", line=node.line)

                self.runtime.current_env.set_local(node.var_name, item)
                res = self.execute_ast(ProgramNode(statements=node.statements), report_directory=report_directory)
                if res.output:
                    outputs.append(res.output)

            return CommandResult(output="\n".join(outputs))

        if isinstance(node, WhileNode):
            outputs = []
            iterations = 0
            max_limit = self.runtime.config.max_loop_iterations

            while True:
                cond_val = evaluate_expression(node.condition, environment=self.runtime.current_env, interpreter=self, line=node.line)
                if not bool(cond_val):
                    break

                iterations += 1
                if iterations > max_limit:
                    raise ExecutionLimitError(f"Infinite loop detected: iterations exceeded maximum limit ({max_limit})", line=node.line)

                res = self.execute_ast(ProgramNode(statements=node.statements), report_directory=report_directory)
                if res.output:
                    outputs.append(res.output)

            return CommandResult(output="\n".join(outputs))

        if isinstance(node, FunctionDefNode):
            self.runtime.register_function(node.name, node)
            return CommandResult()

        if isinstance(node, ReturnNode):
            val = evaluate_expression(node.expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
            raise ReturnSignal(val)

        if isinstance(node, CallNode):
            arg_vals = [
                evaluate_expression(a, environment=self.runtime.current_env, interpreter=self, line=node.line)
                for a in node.arguments
            ]
            ret = self.invoke_function(node.func_name, arg_vals, line=node.line, report_directory=report_directory)
            return CommandResult(output=self._format_value(ret) if ret is not None else "")

        if isinstance(node, PrintNode):
            val = evaluate_expression(node.expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
            return CommandResult(output=str(val) if val is not None else "")

        if isinstance(node, DisplayNode):
            val = evaluate_expression(node.expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
            return CommandResult(output=str(val) if val is not None else "")

        if isinstance(node, AskNode):
            prompt = evaluate_expression(node.prompt_expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
            if self.application.initialized and self.application.backend is not None:
                user_input = self.application.backend.ask(str(prompt))
            else:
                user_input = self._get_user_input(str(prompt) + " ")
            if node.target_var:
                self.runtime.current_env.set(node.target_var, user_input)
            return CommandResult()

        if isinstance(node, InputNode):
            user_input = self._get_user_input(f"Enter {node.target_var}: ")
            self.runtime.current_env.set(node.target_var, user_input)
            return CommandResult()

        if isinstance(node, RunScriptNode):
            try:
                script_path_str = evaluate_expression(node.script_path_expression, environment=self.runtime.current_env, interpreter=self, line=node.line)
            except Exception:
                script_path_str = node.script_path_expression.strip('"\'')
            script_path = self.runtime.current_env.resolve_path(str(script_path_str))
            return self.run_script_file(script_path, in_current=node.in_current)

        if isinstance(node, InitializeApplicationNode):
            self.application.initialize()
            return CommandResult()

        if isinstance(node, CreateWindowNode):
            title = evaluate_expression(
                node.title_expression, environment=self.runtime.current_env,
                interpreter=self, line=node.line,
            )
            self.application.create_window(str(title), node.line)
            return CommandResult()

        if isinstance(node, DeviceNode):
            self.application.require_initialized(node.line)
            self.application.device = node.device.lower()
            return CommandResult()

        if isinstance(node, WindowSizeNode):
            self.application.require_initialized(node.line)
            if node.autofit:
                self.application.autofit = True
            else:
                if not node.width or not node.height:
                    raise STWError("Window width and height must be positive integers.", line=node.line)
                self.application.window.resize(node.width, node.height)
            return CommandResult()

        if isinstance(node, WindowThemeNode):
            self.application.require_initialized(node.line)
            self.application.themes.configure(node.theme, node.effect, node.line)
            return CommandResult()

        if isinstance(node, AddComponentNode):
            text = evaluate_expression(
                node.text_expression, environment=self.runtime.current_env,
                interpreter=self, line=node.line,
            )
            default_value = None
            if node.default_expression is not None:
                default_value = evaluate_expression(
                    node.default_expression, environment=self.runtime.current_env,
                    interpreter=self, line=node.line,
                )
            identifier = node.identifier or self.application.next_identifier(node.kind)
            component = Component(
                identifier=identifier,
                kind=node.kind,
                text=str(text),
                binding=identifier if node.kind in ("input", "checkbox", "dropdown") else None,
                input_type=node.input_type,
                choices=node.choices,
                default_value=default_value,
                line=node.line,
            )
            self.application.add_component(component, node.line)
            self._last_component_id = identifier
            return CommandResult()

        if isinstance(node, ComponentGroupNode):
            self.application.require_initialized(node.line)
            identifiers = []
            for expression in node.item_expressions:
                text = evaluate_expression(
                    expression, environment=self.runtime.current_env,
                    interpreter=self, line=node.line,
                )
                identifier = self.application.next_identifier("button")
                self.application.add_component(
                    Component(identifier=identifier, kind="button", text=str(text)),
                    node.line,
                )
                identifiers.append(identifier)
                self._last_component_id = identifier
            self.application.layouts.add_group(node.layout, identifiers, node.columns, node.line)
            return CommandResult()

        if isinstance(node, SetComponentPropertyNode):
            value = evaluate_expression(
                node.expression, environment=self.runtime.current_env,
                interpreter=self, line=node.line,
            )
            self.application.update_component(node.identifier, node.property_name, value, node.line)
            return CommandResult()

        if isinstance(node, PositionComponentNode):
            identifier = node.identifier or self._last_component_id
            if not identifier:
                raise STWError(".PlaceAtCenter requires a previously created component.", line=node.line)
            self.application.components.get(identifier, node.line).position = node.position
            return CommandResult()

        if isinstance(node, EventHandlerNode):
            self.application.require_initialized(node.line)
            self.application.events.register(
                EventHandler(node.identifier, node.event, node.body, node.line),
                self.application.components,
            )
            return CommandResult()

        if isinstance(node, ApplicationDialogNode):
            message = evaluate_expression(
                node.expression, environment=self.runtime.current_env,
                interpreter=self, line=node.line,
            )
            if self.application.backend is not None:
                self.application.show_dialog(node.kind, str(message))
                return CommandResult()
            return CommandResult(output=str(message))

        if isinstance(node, RunApplicationNode):
            self.application.run(self, node.line)
            return CommandResult()

        if isinstance(node, CommandCallNode):
            line_str = node.raw_text.strip()
            if not line_str or line_str.startswith("#"):
                return CommandResult()

            if node.command == "STUDYSPACE_CONFIG":
                self._update_studyspace_config(node.raw_text)
                return CommandResult()

            match_result = self.registry.match(line_str)
            if match_result:
                spec, match_info = match_result
                return spec.handler(
                    env=self.runtime.current_env,
                    report_directory=report_directory,
                    **match_info,
                )

            raise STWError(f"Command '{node.command}' is not recognized.", line=node.line)

        return CommandResult()

    def invoke_function(
        self,
        name: str,
        arg_values: list[Any],
        line: int = 1,
        report_directory: Path | None = None,
    ) -> Any:
        func_node = self.runtime.get_function(name)
        if not func_node:
            raise STWError(f"Undefined function: {name}", line=line)

        if self.call_depth >= self.runtime.config.max_recursion_depth:
            raise ExecutionLimitError(f"Maximum recursion depth ({self.runtime.config.max_recursion_depth}) exceeded in function '{name}'", line=line)

        self.call_depth += 1
        # Push a new local environment frame for function execution
        local_env = Environment(parent=self.runtime.global_env, working_directory=self.runtime.current_env.working_directory)
        prev_env = self.runtime.current_env
        self.runtime.current_env = local_env

        try:
            for param_name, val in zip(func_node.parameters, arg_values):
                local_env.set_local(param_name, val)

            self.execute_ast(ProgramNode(statements=func_node.body), report_directory=report_directory)
            return None
        except ReturnSignal as sig:
            return sig.value
        finally:
            self.runtime.current_env = prev_env
            self.call_depth -= 1

    def run_script_file(self, script_path: Path, in_current: bool = False) -> CommandResult:
        from stw_lang.scripting.loader import load_script

        loaded = load_script(script_path)
        script_source = loaded.source if loaded.source is not None else "\n".join(sl.text for sl in loaded.lines)

        prev_env = self.runtime.current_env
        if not in_current:
            # Isolated script execution environment
            self.runtime.current_env = Environment(parent=self.runtime.global_env, working_directory=script_path.resolve().parent)
        else:
            self.runtime.current_env.working_directory = script_path.resolve().parent

        try:
            res = self.execute_source(script_source, report_directory=script_path.resolve().parent)
            return res
        except STWError as exc:
            raise STWError(
                exc.raw_message,
                code=exc.code,
                line=exc.line,
                file=str(script_path.resolve()),
            ) from exc
        finally:
            if not in_current:
                self.runtime.current_env = prev_env

    def _get_user_input(self, prompt: str) -> str:
        if self.io_handler and hasattr(self.io_handler, "input"):
            return self.io_handler.input(prompt)
        try:
            return input(prompt)
        except EOFError as exc:
            raise STWError("User input is not available in non-interactive environment") from exc

    def _require_loaded_module(self, name: str, line: int) -> Any:
        if not self.runtime.module_manager.is_module_loaded(name):
            raise STWError(f"Module {name} is required here; load it with 'Use {name}'.", line=line)
        module = self.runtime.module_manager.get_module(name)
        if module is None:
            raise STWError(f"Module {name} is unavailable.", line=line)
        return module

    def _resolve_workflow_destination(self, value: Any, report_directory: Path | None) -> Path:
        path = Path(str(value)).expanduser()
        if path.is_absolute():
            return path
        base = report_directory or self.runtime.current_env.working_directory
        return (base / path).resolve()

    def _format_value(self, val: Any) -> str:
        if val is None:
            return "NULL"
        if isinstance(val, bool):
            return "TRUE" if val else "FALSE"
        if isinstance(val, (dict, list, tuple)):
            import json
            try:
                return json.dumps(val, indent=2, default=str)
            except TypeError:
                return str(val)
        return str(val)

    def _update_studyspace_config(self, raw_text: str) -> None:
        import re
        clean = raw_text.strip()
        lower = clean.lower()
        normalized = re.sub(r"\s*([:.()])\s*", r"\1", lower)

        if normalized.startswith("timer:"):
            m = re.fullmatch(r"timer\s*:\s*(\d+)\s*(?:s|sec|seconds?)?", clean, re.IGNORECASE)
            if not m or not 1 <= int(m.group(1)) <= 3600:
                raise STWError("Timer must be between 1 and 3600 seconds (for example, Timer: 40sec).")
            self.studyspace_context["timer"] = int(m.group(1))

        if normalized.startswith("quizcount:"):
            m = re.fullmatch(r"quizcount\s*:\s*(\w+)", clean, re.IGNORECASE)
            if not m:
                raise STWError("QuizCount must be an integer or Numerous.")
            val = m.group(1)
            if val.casefold() == "numerous":
                self.studyspace_context["quiz_count"] = "Numerous"
            elif val.isdigit() and 1 <= int(val) <= 20:
                self.studyspace_context["quiz_count"] = int(val)
            else:
                raise STWError("QuizCount must be between 1 and 20, or Numerous.")

        m = re.search(r"level\s*:\s*(\w+)", clean, re.IGNORECASE)
        if m:
            self.studyspace_context["level"] = m.group(1).capitalize()
            self.studyspace_context["notes_depth"] = m.group(1).capitalize()

        m = re.search(r"grade\s*:\s*(\w+)", clean, re.IGNORECASE)
        if m:
            self.studyspace_context["grade"] = m.group(1)

        if normalized.startswith("host:"):
            m = re.fullmatch(r"""host\s*:\s*["']?([A-Za-z]+)["']?""", clean, re.IGNORECASE)
            if not m:
                raise STWError("Host must be a single mode name, such as Local.")
            self.studyspace_context["host"] = m.group(1)

        if normalized.startswith((".assets", "assets:")):
            m = re.search(r"(?:\s*\.\s*assets|assets)\s*[:\(]\s*['\"]?([^'\"\)]+)['\"]?", clean, re.IGNORECASE)
            if not m or not m.group(1).strip():
                raise STWError("Assets requires a non-empty image path.")
            self.studyspace_context["assets"] = m.group(1)

        m = re.search(r"(?:\.theme|themes)\s*[:\(]\s*['\"]?([^'\"\)]+)['\"]?", clean, re.IGNORECASE)
        if m:
            self.studyspace_context["theme"] = m.group(1)

        if "popwindow" in lower:
            m_user = re.search(r"input\s*\(\s*['\"]([^'\"]+)['\"]", clean, re.IGNORECASE)
            username = "Participant"
            if m_user:
                prompt_label = m_user.group(1)
                if self.io_handler and hasattr(self.io_handler, "input"):
                    username = self.io_handler.input(f"Enter {prompt_label}: ")
            self.studyspace_context["username"] = username

        if "checkanswer" in lower:
            self.studyspace_context["check_answer"] = True

        if "prepareperformanceanalysis" in lower:
            self.studyspace_context["performance_analysis"] = True

        if "preparenotes" in lower:
            self.studyspace_context["with_mindmap"] = ("mindmap" in lower)

        m_ed = re.search(
            r"edsearch\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]([^'\"]+)['\"]",
            clean,
            re.IGNORECASE,
        )
        if m_ed:
            self.studyspace_context["book_title"] = m_ed.group(1)
            self.studyspace_context["grade_class"] = m_ed.group(2)
            self.studyspace_context["chapter"] = m_ed.group(3)

        if re.search(r"-\s*-\s*examready", lower):
            self.studyspace_context["exam_ready"] = True

        if normalized.startswith("structure.marking"):
            m_mark = re.fullmatch(r"structure\s*\.\s*marking\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)", clean, re.IGNORECASE)
            if not m_mark:
                raise STWError("Structure.Marking syntax is Structure.Marking(start, end), using marks 1 through 6.")
            start_m, end_m = int(m_mark.group(1)), int(m_mark.group(2))
            if start_m < 1 or end_m > 6 or start_m > end_m:
                raise STWError("Structure.Marking requires an inclusive range from 1 to 6, such as Structure.Marking(1,6).")
            self.studyspace_context["marking_tiers"] = list(range(start_m, end_m + 1))
