"""Script loading and execution package for STW Lang 2.0."""

from stw_lang.scripting.executor import execute_script_file
from stw_lang.scripting.loader import load_script, LoadedScript, ScriptLine

__all__ = ["load_script", "LoadedScript", "ScriptLine", "execute_script_file"]
