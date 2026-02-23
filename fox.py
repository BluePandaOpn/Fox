"""Motor principal REPL para Fox Shell Engine v0.1.1."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from prompt_toolkit import PromptSession
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.completion import Completer, Completion, PathCompleter
from prompt_toolkit.document import Document
from prompt_toolkit.formatted_text import ANSI
from prompt_toolkit.history import InMemoryHistory
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.patch_stdout import patch_stdout

from core.executor import EnvironmentSnapshot, FoxExecutor
from ui.engine import FoxPalette, UIEngine
from utils.history import HistoryStore


@dataclass
class RuntimeState:
    """Estado mutable de la sesion activa."""

    running: bool = True
    status: str = "READY"


class FoxCompleter(Completer):
    """Autocompletador para slash commands, rutas y binarios del sistema."""

    def __init__(self, slash_commands: list[str], binaries: list[str]) -> None:
        self._slash = sorted(set(slash_commands))
        self._binaries = sorted(set(binaries))
        self._path = PathCompleter(expanduser=True)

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
            for cmd in self._binaries:
                if cmd.startswith(word):
                    yield Completion(cmd, start_position=-len(word))


class FoxEngine:
    """Orquestador principal de UI, comandos slash y ejecucion hibrida."""

    VERSION = "0.1.1"

    def __init__(self) -> None:
        self.state = RuntimeState()
        self.config = self._load_config()
        self.history_store = HistoryStore(path=Path(self.config["history_file"]))
        self.executor = FoxExecutor()
        self.environment: EnvironmentSnapshot = self.executor.detect_environment()
        self.palette = FoxPalette()
        self.ui = UIEngine(self.palette, self.environment)
        self.completer = FoxCompleter(self._slash_commands(), self.environment.command_index)
        self.session = PromptSession(
            history=self._load_history(),
            completer=self.completer,
            complete_while_typing=False,
            auto_suggest=AutoSuggestFromHistory(),
            bottom_toolbar=self._footer,
            reserve_space_for_menu=8,
        )
        self.bindings = self._build_bindings()

    def _load_config(self) -> dict:
        config_path = Path("fox.config.json")
        if not config_path.exists():
            return {
                "version": self.VERSION,
                "theme": "zen-neon",
                "history_file": str(Path.home() / ".fox_shell_history"),
                "aliases": {},
            }
        with config_path.open("r", encoding="utf-8") as handler:
            data = json.load(handler)
        data.setdefault("history_file", str(Path.home() / ".fox_shell_history"))
        data.setdefault("aliases", {})
        return data

    def _load_history(self) -> InMemoryHistory:
        history = InMemoryHistory()
        for item in self.history_store.read():
            history.append_string(item)
        return history

    def _build_bindings(self) -> KeyBindings:
        kb = KeyBindings()

        @kb.add("c-x", "h")
        def _show_help(_event) -> None:
            print(self._help_text())

        @kb.add("c-x", "n")
        def _new_session(_event) -> None:
            print(self.palette.ok("Sesion limpia, continuamos."))  # Estado liviano, sin contexto complejo.

        return kb

    def _footer(self) -> ANSI:
        return ANSI(self.ui.render_footer(self.state.status))

    def _slash_commands(self) -> list[str]:
        return ["/help", "/sys", "/run", "/node", "/clear", "/exit"]

    def _prompt_message(self) -> ANSI:
        cwd = Path.cwd().as_posix()
        return ANSI(self.ui.render_prompt(cwd, self.VERSION))

    def _help_text(self) -> str:
        return (
            f"{self.palette.title('Comandos Slash v0.1.1')}\n"
            f"{self.palette.info('/sys')}              Info avanzada del hardware y SO\n"
            f"{self.palette.info('/run [file]')}       Ejecucion inteligente por extension\n"
            f"{self.palette.info('/node')}             Iniciar REPL de Node.js embebido\n"
            f"{self.palette.info('/clear')}            Limpiar pantalla\n"
            f"{self.palette.info('/exit')}             Salir de Fox Shell\n"
        )

    def _print_boot(self) -> None:
        print(self.ui.render_header())
        print(self.ui.render_boot_cards())
        print(self.ui.render_quick_actions())
        print(self.palette.muted("Tip: usa TAB para completar y Ctrl+X H para ayuda.\n"))

    def _resolve_alias(self, raw: str) -> str:
        aliases: dict = self.config.get("aliases", {})
        first = raw.split(" ", 1)[0]
        if first in aliases:
            tail = raw[len(first) :].lstrip()
            return f"{aliases[first]} {tail}".strip()
        return raw

    def _should_offer_node(self, raw: str) -> Optional[Path]:
        candidate = Path(raw.strip()).expanduser()
        if candidate.exists() and candidate.is_file() and candidate.suffix.lower() in {".js", ".ts"}:
            return candidate
        return None

    def _confirm_node_execution(self, file_path: Path) -> bool:
        answer = self.session.prompt(
            ANSI(self.palette.warn(f"\n¿Ejecutar con Node.js? [{file_path.name}] (s/N): "))
        )
        return answer.strip().lower() in {"s", "si", "y", "yes"}

    def _execute_slash(self, raw: str) -> tuple[str, bool]:
        parts = raw.split()
        command = parts[0]

        if command == "/help":
            return self._help_text(), False
        if command == "/clear":
            os.system("cls" if os.name == "nt" else "clear")
            return "", False
        if command == "/exit":
            return self.palette.muted("Cerrando Fox Shell..."), True
        if command == "/sys":
            return self.executor.system_report(), False
        if command == "/node":
            if not self.environment.node.installed:
                return self.palette.err("Node.js no esta instalado en este entorno."), False
            self.state.status = "BUSY"
            code, out, err = self.ui.run_with_spinner(
                "Iniciando REPL de Node.js",
                self.executor.start_node_repl,
            )
            self.state.status = "READY"
            return self.executor.format_result(code, out, err), False
        if command == "/run":
            if len(parts) < 2:
                return self.palette.err("Uso: /run [archivo]"), False
            target = Path(" ".join(parts[1:])).expanduser()
            self.state.status = "BUSY"
            code, out, err, style = self.ui.run_with_spinner(
                "Resolviendo runtime",
                lambda: self.executor.run_file(target),
            )
            self.state.status = "READY"
            if style == "native":
                print(self.ui.render_native_script_banner(target.name))
            return self.executor.format_result(code, out, err), False

        return self.palette.err(f"Comando desconocido: {command}"), False

    def _execute_input(self, raw: str) -> tuple[str, bool]:
        command = self._resolve_alias(raw.strip())
        if not command:
            return "", False

        if command.startswith("/"):
            return self._execute_slash(command)

        js_or_ts = self._should_offer_node(command)
        if js_or_ts and self._confirm_node_execution(js_or_ts):
            self.state.status = "BUSY"
            code, out, err, style = self.ui.run_with_spinner(
                "Ejecucion Node.js",
                lambda: self.executor.run_file(js_or_ts),
            )
            self.state.status = "READY"
            if style == "native":
                print(self.ui.render_native_script_banner(js_or_ts.name))
            return self.executor.format_result(code, out, err), False

        self.state.status = "BUSY"
        code, out, err = self.ui.run_with_spinner(
            "Ejecutando comando",
            lambda: self.executor.run_command(command),
        )
        self.state.status = "READY"
        return self.executor.format_result(code, out, err), False

    def run(self) -> None:
        self.ui.start_animations()
        self._print_boot()
        with patch_stdout():
            while self.state.running:
                try:
                    raw = self.session.prompt(
                        self._prompt_message(),
                        rprompt=ANSI(self.ui.render_input_hint()),
                        key_bindings=self.bindings,
                        refresh_interval=0.15,
                    )
                except (KeyboardInterrupt, EOFError):
                    print(self.palette.muted("\nSaliendo..."))
                    break

                if not raw.strip():
                    continue
                self.history_store.append(raw.strip())
                output, exit_flag = self._execute_input(raw)
                if output:
                    print(output)
                if exit_flag:
                    self.state.running = False
        self.ui.stop_animations()


def main() -> Optional[int]:
    engine = FoxEngine()
    engine.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
