"""Definiciones de tema ANSI y componentes visuales de Fox Shell."""

from __future__ import annotations

import shutil


class Theme:
    """Estilos ANSI pensados para VS Code terminal."""

    RESET = "\033[0m"
    BOLD = "\033[1m"

    FG_BG = "\033[38;5;250m"
    FG_TITLE = "\033[38;5;153m"
    FG_CYAN = "\033[38;5;51m"
    FG_GREEN = "\033[38;5;114m"
    FG_ERROR = "\033[38;5;204m"
    FG_MUTED = "\033[38;5;245m"

    BG_ACCENT = "\033[48;5;31m"
    FG_ON_ACCENT = "\033[38;5;255m"

    @classmethod
    def apply(cls, text: str, color: str) -> str:
        return f"{color}{text}{cls.RESET}"

    @classmethod
    def prompt(cls, text: str) -> str:
        return f"<ansicyan>{text}</ansicyan>"

    @classmethod
    def title(cls, text: str) -> str:
        return cls.apply(text, cls.BOLD + cls.FG_TITLE)

    @classmethod
    def info(cls, text: str) -> str:
        return cls.apply(text, cls.FG_CYAN)

    @classmethod
    def success(cls, text: str) -> str:
        return cls.apply(text, cls.FG_GREEN)

    @classmethod
    def error(cls, text: str) -> str:
        return cls.apply(text, cls.FG_ERROR)

    @classmethod
    def muted(cls, text: str) -> str:
        return cls.apply(text, cls.FG_MUTED)


def render_header() -> str:
    """Banner principal tipo Zen."""
    banner = [
        "███████╗ ██████╗ ██╗  ██╗",
        "██╔════╝██╔═══██╗╚██╗██╔╝",
        "█████╗  ██║   ██║ ╚███╔╝ ",
        "██╔══╝  ██║   ██║ ██╔██╗ ",
        "██║     ╚██████╔╝██╔╝ ██╗",
        "╚═╝      ╚═════╝ ╚═╝  ╚═╝",
    ]
    title = Theme.title("Fox Shell")
    version = Theme.muted("v0.14.3")
    joined = "\n".join(Theme.apply(line, Theme.FG_BG) for line in banner)
    tagline = Theme.muted("Minimal shell. Maximum orchestration.")
    return f"{joined}\n{title} {version}\n{tagline}\n"


def render_quick_menu() -> str:
    """Tabla de comandos rapidos al iniciar."""
    lines = [
        Theme.title("Quick Menu"),
        "+----------+---------------------------------+",
        f"| {Theme.info('/new'):8} | Nueva sesion (ctrl+x n)         |",
        f"| {Theme.info('/help'):8} | Ayuda (ctrl+x h)                |",
        f"| {Theme.info('/models'):8} | Listar agentes de IA (simulado) |",
        "+----------+---------------------------------+",
        Theme.muted("enter send  |  tab BUILD AGENT"),
        "",
    ]
    return "\n".join(lines)


def render_status_bar() -> str:
    """Barra inferior persistente para prompt_toolkit."""
    width = shutil.get_terminal_size((100, 20)).columns
    left = " fox v0.14.3 ~ "
    right = " tab | BUILD AGENT "
    spacer = " " * max(1, width - len(left) - len(right))

    left_colored = f"\033[38;5;250m{left}\033[0m"
    right_colored = f"\033[48;5;31m\033[38;5;255m{right}\033[0m"
    return f"{left_colored}{spacer}{right_colored}"
