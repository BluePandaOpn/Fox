"""Motor visual avanzado para Fox Shell v0.1.1."""

from __future__ import annotations

import shutil
import sys
import threading
import time
from dataclasses import dataclass
from datetime import datetime

from core.executor import EnvironmentSnapshot


@dataclass
class SpinnerState:
    """Estado compartido para animaciones de spinner."""

    frame: str = "⠋"
    running: bool = False


class FoxPalette:
    """Paleta ANSI 256 + RGB TrueColor para renderizado de alto impacto."""

    reset = "\033[0m"
    bold = "\033[1m"

    def c256(self, code: int, text: str) -> str:
        return f"\033[38;5;{code}m{text}{self.reset}"

    def bg256(self, code: int, text: str) -> str:
        return f"\033[48;5;{code}m{text}{self.reset}"

    def rgb(self, r: int, g: int, b: int, text: str) -> str:
        return f"\033[38;2;{r};{g};{b}m{text}{self.reset}"

    def rgb_bg(self, r: int, g: int, b: int, text: str) -> str:
        return f"\033[48;2;{r};{g};{b}m{text}{self.reset}"

    def gradient(self, text: str, start: tuple[int, int, int], end: tuple[int, int, int]) -> str:
        if not text:
            return ""
        size = max(1, len(text) - 1)
        out: list[str] = []
        for i, char in enumerate(text):
            ratio = i / size
            r = int(start[0] + (end[0] - start[0]) * ratio)
            g = int(start[1] + (end[1] - start[1]) * ratio)
            b = int(start[2] + (end[2] - start[2]) * ratio)
            out.append(self.rgb(r, g, b, char))
        return "".join(out)

    def title(self, text: str) -> str:
        return f"{self.bold}{self.c256(153, text)}"

    def info(self, text: str) -> str:
        return self.c256(87, text)

    def muted(self, text: str) -> str:
        return self.c256(245, text)

    def ok(self, text: str) -> str:
        return self.c256(120, text)

    def warn(self, text: str) -> str:
        return self.c256(221, text)

    def err(self, text: str) -> str:
        return self.c256(204, text)


class UIEngine:
    """Renderizador del header, footer, hints y banners dinamicos."""

    def __init__(self, palette: FoxPalette, env: EnvironmentSnapshot) -> None:
        self.palette = palette
        self.env = env
        self.spinner = SpinnerState()
        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._spin_loop, daemon=True)
        self.frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        self._frame_index = 0

    def start_animations(self) -> None:
        self.spinner.running = True
        self._stop_event.clear()
        if not self._thread.is_alive():
            self._thread = threading.Thread(target=self._spin_loop, daemon=True)
            self._thread.start()

    def stop_animations(self) -> None:
        self.spinner.running = False
        self._stop_event.set()
        if self._thread.is_alive():
            self._thread.join(timeout=0.5)

    def _spin_loop(self) -> None:
        while not self._stop_event.is_set():
            if self.spinner.running:
                self._frame_index = (self._frame_index + 1) % len(self.frames)
                self.spinner.frame = self.frames[self._frame_index]
            time.sleep(0.1)

    def render_header(self) -> str:
        """Header adaptativo en gradiente segun estado del entorno."""
        degraded = not self.env.node.installed or not self.env.powershell.installed
        start = (255, 120, 80) if degraded else (80, 220, 255)
        end = (255, 40, 170) if degraded else (120, 255, 170)
        fox = [
            "███████╗ ██████╗ ██╗  ██╗",
            "██╔════╝██╔═══██╗╚██╗██╔╝",
            "█████╗  ██║   ██║ ╚███╔╝ ",
            "██╔══╝  ██║   ██║ ██╔██╗ ",
            "██║     ╚██████╔╝██╔╝ ██╗",
            "╚═╝      ╚═════╝ ╚═╝  ╚═╝",
        ]
        lines = [self.palette.gradient(row, start, end) for row in fox]
        status = self.palette.warn("DEGRADED") if degraded else self.palette.ok("ONLINE")
        subtitle = f"{self.palette.title('Fox Shell Engine v0.1.1')}  {status}"
        tagline = self.palette.muted("Minimal shell. Maximum orchestration.")
        return "\n".join(lines + [subtitle, tagline, ""])

    def render_boot_cards(self) -> str:
        """Tarjetas de estado para runtimes detectados."""
        node = self._tool_card("🟢 Node", self.env.node.installed, self.env.node.version)
        npm = self._tool_card("📦 npm", self.env.npm.installed, self.env.npm.version)
        tsc = self._tool_card("🧩 tsc", self.env.tsc.installed, self.env.tsc.version)
        ps = self._tool_card("⚡ PowerShell", self.env.powershell.installed, self.env.powershell.version)
        return "\n".join([node, npm, tsc, ps, ""])

    def render_quick_actions(self) -> str:
        """Panel rapido para comandos slash principales."""
        rows = [
            f"{self.palette.info('/sys')}         Estado de sistema y hardware",
            f"{self.palette.info('/run <file>')}  Ejecuta .ps1/.bat/.sh/.js/.ts",
            f"{self.palette.info('/node')}        Abre REPL embebido de Node.js",
            f"{self.palette.info('/help')}        Lista de comandos disponibles",
        ]
        top = self.palette.c256(153, "┌ Quick Actions ─────────────────────────────────────┐")
        bottom = self.palette.c256(153, "└─────────────────────────────────────────────────────┘")
        body = "\n".join(self.palette.c256(250, f"  {row}") for row in rows)
        return f"{top}\n{body}\n{bottom}\n"

    def _tool_card(self, label: str, installed: bool, version: str) -> str:
        status = self.palette.ok("OK") if installed else self.palette.err("MISSING")
        return f"{self.palette.info(label)} {status} {self.palette.muted(version)}"

    def render_native_script_banner(self, name: str) -> str:
        """Banner neon para ejecucion de scripts nativos."""
        text = f" EJECUTANDO SCRIPT NATIVO: {name} "
        border = self.palette.rgb(57, 255, 20, "═" * max(20, len(text)))
        body = self.palette.rgb(57, 255, 20, f"║{text}║")
        return f"\n{border}\n{body}\n{border}\n"

    def render_prompt(self, cwd: str, version: str) -> str:
        prefix = self.palette.c256(87, f"fox@{version}")
        path = self.palette.c256(250, f"[{cwd}]")
        caret = self.palette.c256(51, "❯ ")
        return f"{prefix} {path} {caret}"

    def render_input_hint(self) -> str:
        return self.palette.muted("hint: /sys  /run <file>  /node")

    def render_footer(self, status: str) -> str:
        """Footer tripartito: izquierda, centro y derecha."""
        width = shutil.get_terminal_size((120, 20)).columns
        now = datetime.now().strftime("%H:%M:%S")
        left = f" fox v0.1.1 | {self.spinner.frame} Node: {self.env.node.version} | PS: {self.env.powershell.version} "
        center = f" {now} "
        right_label = f" Status: {status} "
        right = self.palette.rgb_bg(0, 102, 255, f"\033[38;2;255;255;255m{right_label}\033[0m")

        free = max(1, width - len(left) - len(center) - len(right_label))
        left_gap = free // 2
        right_gap = free - left_gap

        left_part = self.palette.c256(250, left + (" " * left_gap))
        center_part = self.palette.c256(87, center + (" " * right_gap))
        return f"{left_part}{center_part}{right}"

    def run_with_spinner(self, label: str, job):
        """Ejecuta una tarea mostrando spinner sin bloquear feedback visual."""
        done = threading.Event()
        result_holder: dict[str, object] = {"result": None}

        def _worker() -> None:
            result_holder["result"] = job()
            done.set()

        def _paint() -> None:
            while not done.is_set():
                line = f"\r{self.palette.info(self.spinner.frame)} {self.palette.muted(label)}"
                sys.stdout.write(line)
                sys.stdout.flush()
                time.sleep(0.08)
            sys.stdout.write("\r" + (" " * (len(label) + 8)) + "\r")
            sys.stdout.flush()

        worker = threading.Thread(target=_worker, daemon=True)
        painter = threading.Thread(target=_paint, daemon=True)
        worker.start()
        painter.start()
        worker.join()
        done.set()
        painter.join()

        result = result_holder["result"]
        if isinstance(result, tuple):
            return result
        return (1, "", "Fallo interno al recuperar resultado")
