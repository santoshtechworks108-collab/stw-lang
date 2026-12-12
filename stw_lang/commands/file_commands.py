"""File command handlers for STW Lang 2.0."""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any

from stw_lang.errors import STWError
from stw_lang.registry import CommandRegistry
from stw_lang.stdlib import filesystem

_VALUE = r'(?:"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|.+?)'
_QUOTED = r'(?:"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')'


def _decode(value: str, *, content: bool = False, env: Any = None) -> str:
    value = value.strip()
    is_quoted = len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}
    if is_quoted:
        body = value[1:-1]
        body = re.sub(r"\\([\\\"'])", r"\1", body)
        if content:
            body = body.replace("\\n", "\n").replace("\\t", "\t")
        value = body
    elif content:
        value = value.replace("\\n", "\n").replace("\\t", "\t")

    if env is not None:
        def replace_var(m: re.Match) -> str:
            var_name = m.group(1)
            if env.has(var_name):
                return str(env.get(var_name))
            return m.group(0)

        value = re.sub(r"\[([A-Za-z_]\w*)\]", replace_var, value)

    return value


def handle_crt_file(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    line = f"CRT FILE {raw_args}".strip()
    m = match or re.fullmatch(
        r"CRT\s+FILE\s+(" + _VALUE + r")(?:\s+AT\s+(" + _QUOTED + r"|[^\s]+))?(?:\s+WITH\s+(.+))?",
        line, flags=re.IGNORECASE | re.DOTALL
    )
    if not m or not m.group(1):
        raise STWError('Syntax error in CRT FILE. Usage: CRT FILE <filename> [AT <location>] [WITH <content>]')
    filename = _decode(m.group(1), env=env)
    at_loc = _decode(m.group(2), env=env) if m.lastindex and m.lastindex >= 2 and m.group(2) else None
    content = _decode(m.group(3) or "", content=True, env=env) if m.lastindex and m.lastindex >= 3 and m.group(3) else ""

    working_dir = Path(at_loc).expanduser() if at_loc else env.working_directory
    path = filesystem.crt_file(filename, content, working_dir=working_dir)
    return CommandResult(f"Created {path}")


def handle_crt_folder(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    line = f"CRT FOLDER {raw_args}".strip()
    m = match or re.fullmatch(
        r"CRT\s+FOLDER\s+(" + _VALUE + r")(?:\s+AT\s+(" + _QUOTED + r"|[^\s]+))?",
        line, flags=re.IGNORECASE | re.DOTALL
    )
    if not m or not m.group(1):
        raise STWError('Syntax error in CRT FOLDER. Usage: CRT FOLDER <folder_name> [AT <location>]')
    folder_name = _decode(m.group(1), env=env)
    at_loc = _decode(m.group(2), env=env) if m.lastindex and m.lastindex >= 2 and m.group(2) else None

    working_dir = Path(at_loc).expanduser() if at_loc else env.working_directory
    path = filesystem.crt_folder(folder_name, working_dir=working_dir)
    return CommandResult(f"Created folder {path}")


def handle_write_file(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match or re.fullmatch(r"WRITE\s+(" + _VALUE + r")\s+WITH\s+(.*)", f"WRITE {raw_args}".strip(), flags=re.IGNORECASE | re.DOTALL)
    if not m or not m.group(1) or m.group(2) is None:
        raise STWError('Syntax error in WRITE. Usage: WRITE <filename> WITH <content>')
    filename = _decode(m.group(1), env=env)
    content = _decode(m.group(2), content=True, env=env)
    path = filesystem.write_file(filename, content, append=False, working_dir=env.working_directory)
    return CommandResult(f"Wrote {path}")


def handle_append_file(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match or re.fullmatch(r"APPEND\s+(" + _VALUE + r")\s+WITH\s+(.*)", f"APPEND {raw_args}".strip(), flags=re.IGNORECASE | re.DOTALL)
    if not m or not m.group(1) or m.group(2) is None:
        raise STWError('Syntax error in APPEND. Usage: APPEND <filename> WITH <content>')
    filename = _decode(m.group(1), env=env)
    content = _decode(m.group(2), content=True, env=env)
    path = filesystem.write_file(filename, content, append=True, working_dir=env.working_directory)
    return CommandResult(f"Appended to {path}")


def handle_read_file(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match or re.fullmatch(r"READ\s+(" + _VALUE + r")", f"READ {raw_args}".strip(), flags=re.IGNORECASE | re.DOTALL)
    if not m or not m.group(1):
        raise STWError('Syntax error in READ. Usage: READ <filename>')
    filename = _decode(m.group(1), env=env)
    path, content = filesystem.read_file(filename, working_dir=env.working_directory)
    return CommandResult(f"{path}\n\n{content}" if content else f"{path}\n\n(empty file)")


def handle_list_dir(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    target = _decode(raw_args, env=env) if raw_args.strip() else "."
    items = filesystem.list_dir(target, working_dir=env.working_directory)
    if not items:
        return CommandResult(f"Directory {target} is empty.")
    output = f"Contents of {target}:\n" + "\n".join(f"  {item}" for item in items)
    return CommandResult(output)


def handle_find_file(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match
    if not m or not m.group(1):
        line = f"FIND FILE {raw_args}".strip()
        m = re.fullmatch(r"FIND\s+FILE\s+(" + _VALUE + r")(?:\s+IN\s+(" + _VALUE + r"))?", line, flags=re.IGNORECASE | re.DOTALL)

    if not m or not m.group(1):
        raise STWError('Syntax error in FIND FILE. Usage: FIND FILE <pattern> [IN <directory>]')

    pattern = _decode(m.group(1), env=env)
    search_dir = _decode(m.group(2), env=env) if m.lastindex and m.lastindex >= 2 and m.group(2) else "."
    matches = filesystem.find_file(pattern, search_dir=search_dir, working_dir=env.working_directory)

    if not matches:
        return CommandResult(f"No files matching '{pattern}' found in {search_dir}.")

    output = f"Found {len(matches)} match{'es' if len(matches) != 1 else ''}:\n" + "\n".join(f"  {m}" for m in matches)
    return CommandResult(output)


def handle_copy_file(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match
    if not m or not m.group(1):
        line = f"COPY FILE {raw_args}".strip()
        m = re.fullmatch(r"COPY\s+FILE\s+(" + _VALUE + r")\s+TO\s+(" + _VALUE + r")", line, flags=re.IGNORECASE | re.DOTALL)

    if not m or not m.group(1) or not m.group(2):
        raise STWError('Syntax error in COPY FILE. Usage: COPY FILE <source> TO <destination>')

    src, dst = _decode(m.group(1), env=env), _decode(m.group(2), env=env)
    res = filesystem.copy_file(src, dst, working_dir=env.working_directory)
    return CommandResult(f"Copied {src} -> {res}")


def handle_move_file(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match
    if not m or not m.group(1):
        line = f"MOVE FILE {raw_args}".strip()
        m = re.fullmatch(r"MOVE\s+FILE\s+(" + _VALUE + r")\s+TO\s+(" + _VALUE + r")", line, flags=re.IGNORECASE | re.DOTALL)

    if not m or not m.group(1) or not m.group(2):
        raise STWError('Syntax error in MOVE FILE. Usage: MOVE FILE <source> TO <destination>')

    src, dst = _decode(m.group(1), env=env), _decode(m.group(2), env=env)
    res = filesystem.move_file(src, dst, working_dir=env.working_directory)
    return CommandResult(f"Moved {src} -> {res}")


def handle_rename_file(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match
    if not m or not m.group(1):
        line = f"RENAME FILE {raw_args}".strip()
        m = re.fullmatch(r"RENAME\s+FILE\s+(" + _VALUE + r")\s+TO\s+(" + _VALUE + r")", line, flags=re.IGNORECASE | re.DOTALL)

    if not m or not m.group(1) or not m.group(2):
        raise STWError('Syntax error in RENAME FILE. Usage: RENAME FILE <source> TO <new_name>')

    src, new_name = _decode(m.group(1), env=env), _decode(m.group(2), env=env)
    res = filesystem.rename_file(src, new_name, working_dir=env.working_directory)
    return CommandResult(f"Renamed {src} -> {res}")


def handle_open_file(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match or re.fullmatch(r"OPEN\s+FILE\s+(" + _VALUE + r")", f"OPEN FILE {raw_args}".strip(), flags=re.IGNORECASE | re.DOTALL)
    if not m or not m.group(1):
        raise STWError('Syntax error in OPEN FILE. Usage: OPEN FILE <filename>')

    filename = _decode(m.group(1), env=env)
    path = filesystem.open_file(filename, working_dir=env.working_directory)
    return CommandResult(f"Opened file {path}")


def handle_delete_file(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match or re.fullmatch(r"(?:DEL|DELETE)(?:\s+FILE)?\s+(" + _VALUE + r")", f"DEL {raw_args}".strip(), flags=re.IGNORECASE | re.DOTALL)
    if not m or not m.group(1):
        raise STWError('Syntax error in DELETE. Usage: DELETE FILE <filename>')
    filename = _decode(m.group(1), env=env)
    runtime = getattr(env, "runtime", None)
    interactive = runtime.config.interactive if runtime else False
    handler = runtime.confirmation_handler if runtime else None
    path = filesystem.delete_file(
        filename,
        working_dir=env.working_directory,
        confirm=interactive,
        io_handler=handler if interactive else None,
    )
    return CommandResult(f"Deleted {path}")


def handle_burn(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match or re.fullmatch(r"BURN\s+(" + _VALUE + r")", f"BURN {raw_args}".strip(), flags=re.IGNORECASE | re.DOTALL)
    if not m or not m.group(1):
        raise STWError('Syntax error in BURN. Usage: BURN <filename_or_pattern>')

    target = _decode(m.group(1), env=env)
    msg = filesystem.burn_file(target, working_dir=env.working_directory, confirm=True)
    return CommandResult(msg)


def handle_restore(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match or re.fullmatch(r"RESTORE\s+(" + _VALUE + r")", f"RESTORE {raw_args}".strip(), flags=re.IGNORECASE | re.DOTALL)
    if not m or not m.group(1):
        raise STWError('Syntax error in RESTORE. Usage: RESTORE <item_id_or_name>')

    item_id = _decode(m.group(1))
    msg = filesystem.restore_file(item_id)
    return CommandResult(msg)


def register_file_commands(registry: CommandRegistry) -> None:
    registry.register(
        names=["CRT FILE", "CREATE FILE"],
        handler=handle_crt_file,
        description="Create a file and parent directories; optional WITH content.",
        example='CRT FILE "notes.txt" WITH "Initial content"',
        category="Filesystem",
        pattern=r"CRT\s+FILE\s+(" + _VALUE + r")(?:\s+AT\s+(" + _QUOTED + r"|[^\s]+))?(?:\s+WITH\s+(.+))?",
    )
    registry.register(
        names=["CRT FOLDER", "CREATE FOLDER"],
        handler=handle_crt_folder,
        description="Create a directory and parent directories.",
        example='CRT FOLDER "my_project"',
        category="Filesystem",
        pattern=r"CRT\s+FOLDER\s+(" + _VALUE + r")(?:\s+AT\s+(" + _QUOTED + r"|[^\s]+))?",
    )
    registry.register(
        names=["WRITE"],
        handler=handle_write_file,
        description="Replace a file's contents with text.",
        example='WRITE "notes.txt" WITH "Updated content"',
        category="Filesystem",
        pattern=r"WRITE\s+(" + _VALUE + r")\s+WITH\s+(.+)",
    )
    registry.register(
        names=["APPEND"],
        handler=handle_append_file,
        description="Append text to a file.",
        example='APPEND "notes.txt" WITH "More content"',
        category="Filesystem",
        pattern=r"APPEND\s+(" + _VALUE + r")\s+WITH\s+(.+)",
    )
    registry.register(
        names=["READ"],
        handler=handle_read_file,
        description="Display a UTF-8 text file.",
        example='READ "notes.txt"',
        category="Filesystem",
        pattern=r"READ\s+(" + _VALUE + r")",
    )
    registry.register(
        names=["LIST"],
        handler=handle_list_dir,
        description="List contents of a directory.",
        example='LIST "my_folder"',
        category="Filesystem",
    )
    registry.register(
        names=["FIND FILE"],
        handler=handle_find_file,
        description="Find files matching pattern in directory.",
        example='FIND FILE "main" IN "src"',
        category="Filesystem",
        pattern=r"FIND\s+FILE\s+(" + _VALUE + r")(?:\s+IN\s+(" + _VALUE + r"))?",
    )
    registry.register(
        names=["COPY FILE"],
        handler=handle_copy_file,
        description="Copy file or directory.",
        example='COPY FILE "notes.txt" TO "backup/"',
        category="Filesystem",
        pattern=r"COPY\s+FILE\s+(" + _VALUE + r")\s+TO\s+(" + _VALUE + r")",
    )
    registry.register(
        names=["MOVE FILE"],
        handler=handle_move_file,
        description="Move file or directory.",
        example='MOVE FILE "report.pdf" TO "docs/"',
        category="Filesystem",
        pattern=r"MOVE\s+FILE\s+(" + _VALUE + r")\s+TO\s+(" + _VALUE + r")",
    )
    registry.register(
        names=["RENAME FILE"],
        handler=handle_rename_file,
        description="Rename a file or directory.",
        example='RENAME FILE "old.txt" TO "new.txt"',
        category="Filesystem",
        pattern=r"RENAME\s+FILE\s+(" + _VALUE + r")\s+TO\s+(" + _VALUE + r")",
    )
    registry.register(
        names=["OPEN FILE"],
        handler=handle_open_file,
        description="Open file with OS default desktop viewer.",
        example='OPEN FILE "report.pdf"',
        category="Filesystem",
        pattern=r"OPEN\s+FILE\s+(" + _VALUE + r")",
    )
    registry.register(
        names=["DEL FILE", "DELETE FILE", "DELETE", "DEL"],
        handler=handle_delete_file,
        description="Delete a file or folder.",
        example='DEL FILE "temp.txt"',
        category="Filesystem",
        pattern=r"(?:DEL|DELETE)(?:\s+FILE)?\s+(" + _VALUE + r")",
    )
    registry.register(
        names=["BURN"],
        handler=handle_burn,
        description="Move item to recoverable STW trash with confirmation.",
        example='BURN "notes.txt"',
        category="Filesystem",
        pattern=r"BURN\s+(" + _VALUE + r")",
    )
    registry.register(
        names=["RESTORE"],
        handler=handle_restore,
        description="Restore a burned item from STW Trash.",
        example='RESTORE "notes.txt"',
        category="Filesystem",
        pattern=r"RESTORE\s+(" + _VALUE + r")",
    )
