"""Interprete de comandos internos y proxy a shell del sistema."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from prompt_toolkit.completion import Completer, Completion, PathCompleter
from prompt_toolkit.document import Document

from ui.theme import Theme


@dataclass
class ExecResult:
    """Resultado de la ejecucion de un comando."""

    output: str
    should_exit: bool = False


class FoxCompleter(Completer):
    """Autocompletado para comandos /slash, binarios y rutas."""

    def __init__(self, slash_commands: Iterable[str]) -> None:
        self._slash = sorted(set(slash_commands))
        self._path = PathCompleter(expanduser=True)
        self._system_commands = sorted(self._discover_system_commands())

    def _discover_system_commands(self) -> set[str]:
        commands: set[str] = set()
        path_env = os.environ.get("PATH", "")
        for folder in path_env.split(os.pathsep):
            if not folder:
                continue
            directory = Path(folder)
            if not directory.exists() or not directory.is_dir():
                continue
            try:
                for item in directory.iterdir():
                    if os.name == "nt":
                        if item.suffix.lower() in {".exe", ".cmd", ".bat", ".ps1"}:
                            commands.add(item.stem)
                    else:
                        if os.access(item, os.X_OK) and item.is_file():
                            commands.add(item.name)
            except OSError:
                continue
        return commands

    def get_completions(self, document: Document, complete_event):
        text = document.text_before_cursor
        word = document.get_word_before_cursor(WORD=True)

        if text.startswith("/"):
            for cmd in self._slash:
                if cmd.startswith(text):
                    yield Completion(cmd, start_position=-len(text))
            return

        if any(sep in word for sep in ("/", "\\", ".", "~")):
            yield from self._path.get_completions(document, complete_event)
            return

        if not text.strip() or " " not in text:
            for cmd in self._system_commands:
                if cmd.startswith(word):
                    yield Completion(cmd, start_position=-len(word))


class CommandInterpreter:
    """Procesa comandos /slash y comandos del sistema."""

    VERSION = "v0.14.3"

    def __init__(self) -> None:
        self._context = {"session_commands": 0}

    def reset_context(self) -> None:
        self._context = {"session_commands": 0}

    def slash_commands(self) -> list[str]:
        return ["/new", "/help", "/models", "/clear", "/exit"]

    def help_text(self) -> str:
        return (
            f"{Theme.title('Comandos /slash disponibles')}\n"
            f"{Theme.info('/new')}    Nueva sesion (atajo: Ctrl+X N)\n"
            f"{Theme.info('/help')}   Mostrar ayuda (atajo: Ctrl+X H)\n"
            f"{Theme.info('/models')} Listar agentes IA (simulado)\n"
            f"{Theme.info('/clear')}  Limpiar pantalla\n"
            f"{Theme.info('/exit')}   Cerrar Fox Shell\n"
        )

    def execute(self, raw_command: str) -> ExecResult:
        self._context["session_commands"] += 1
        if raw_command.startswith("/"):
            return self._execute_slash(raw_command)
        return self._execute_shell(raw_command)

    def _execute_slash(self, raw_command: str) -> ExecResult:
        parts = shlex.split(raw_command)
        command = parts[0] if parts else ""

        if command == "/new":
            self.reset_context()
            return ExecResult(Theme.success("Sesion reiniciada."))
        if command == "/help":
            return ExecResult(self.help_text())
        if command == "/models":
            return ExecResult(
                "\n".join(
                    [
                        Theme.title("Modelos (simulado)"),
                        "- fox-mini: rapido y economico",
                        "- fox-pro: balanceado para codigo",
                        "- fox-ultra: maximo contexto y precision",
                    ]
                )
            )
        if command == "/clear":
            os.system("cls" if os.name == "nt" else "clear")
            return ExecResult("")
        if command == "/exit":
            return ExecResult(Theme.muted("Cerrando Fox Shell..."), should_exit=True)

        return ExecResult(Theme.error(f"Comando interno desconocido: {command}"))

    def _execute_shell(self, command: str) -> ExecResult:
        process = self._run_subprocess(command)
        chunks: list[str] = []

        if process.stdout:
            chunks.append(process.stdout.rstrip())
        if process.stderr:
            chunks.append(Theme.error(process.stderr.rstrip()))
        if process.returncode != 0 and not process.stderr:
            chunks.append(Theme.error(f"Comando finalizo con codigo {process.returncode}"))

        output = "\n".join(part for part in chunks if part)
        return ExecResult(output)

    def _run_subprocess(self, command: str) -> subprocess.CompletedProcess[str]:
        if os.name == "nt":
            shell_exe = shutil.which("powershell") or "powershell"
            cmdline = [shell_exe, "-NoLogo", "-NoProfile", "-Command", command]
            return subprocess.run(cmdline, capture_output=True, text=True, check=False)

        shell_exe = shutil.which("bash") or "/bin/sh"
        cmdline = [shell_exe, "-lc", command]
        return subprocess.run(cmdline, capture_output=True, text=True, check=False)
