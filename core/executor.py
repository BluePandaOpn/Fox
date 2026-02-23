"""Capa de ejecucion hibrida para Fox Shell v0.1.1."""

from __future__ import annotations

import os
import platform
import shlex
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ToolInfo:
    """Representa disponibilidad y version de una herramienta CLI."""

    name: str
    installed: bool
    version: str


@dataclass
class EnvironmentSnapshot:
    """Foto de capacidades del entorno local."""

    node: ToolInfo
    npm: ToolInfo
    tsc: ToolInfo
    powershell: ToolInfo
    command_index: list[str]


class FoxExecutor:
    """Ejecutor inteligente de comandos y scripts nativos."""

    def detect_environment(self) -> EnvironmentSnapshot:
        node = self._detect_tool("node", ["node", "--version"])
        npm = self._detect_tool("npm", ["npm", "--version"])
        tsc = self._detect_tool("tsc", ["tsc", "--version"])

        if os.name == "nt":
            ps_cmd = ["powershell", "-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"]
        else:
            ps_cmd = ["pwsh", "-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"]
        powershell = self._detect_tool("powershell", ps_cmd)
        command_index = self._discover_system_commands()

        return EnvironmentSnapshot(
            node=node,
            npm=npm,
            tsc=tsc,
            powershell=powershell,
            command_index=command_index,
        )

    def _detect_tool(self, name: str, version_cmd: list[str]) -> ToolInfo:
        exe = shutil.which(version_cmd[0])
        if not exe:
            return ToolInfo(name=name, installed=False, version="not-found")
        try:
            process = subprocess.run(version_cmd, capture_output=True, text=True, check=False, timeout=4)
            raw = (process.stdout or process.stderr).strip()
            version = raw.splitlines()[0] if raw else "unknown"
        except Exception:
            version = "unknown"
        return ToolInfo(name=name, installed=True, version=version)

    def _discover_system_commands(self) -> list[str]:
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
                        if item.is_file() and os.access(item, os.X_OK):
                            commands.add(item.name)
            except OSError:
                continue
        return sorted(commands)

    def run_command(self, command: str) -> tuple[int, str, str]:
        """Ejecuta un comando libre en shell del sistema."""
        if os.name == "nt":
            cmdline = ["powershell", "-NoLogo", "-NoProfile", "-Command", command]
        else:
            shell_exe = shutil.which("bash") or "/bin/sh"
            cmdline = [shell_exe, "-lc", command]
        process = subprocess.run(cmdline, capture_output=True, text=True, check=False)
        return process.returncode, process.stdout.strip(), process.stderr.strip()

    def run_file(self, file_path: Path) -> tuple[int, str, str, str]:
        """Resuelve el runtime por extension y ejecuta el archivo."""
        file_path = file_path.expanduser().resolve()
        if not file_path.exists():
            return 1, "", f"Archivo no encontrado: {file_path}", "generic"
        ext = file_path.suffix.lower()

        if os.name == "nt" and ext == ".ps1":
            return (*self._run_native(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(file_path)]), "native")
        if os.name == "nt" and ext == ".bat":
            return (*self._run_native(["cmd", "/c", str(file_path)]), "native")
        if os.name != "nt" and ext == ".sh":
            return (*self._run_native(["bash", str(file_path)]), "native")
        if ext == ".js":
            return (*self._run_native(["node", str(file_path)]), "node")
        if ext == ".ts":
            return (*self._run_typescript(file_path), "node")

        return 1, "", f"Extension no soportada para /run: {ext}", "generic"

    def _run_typescript(self, file_path: Path) -> tuple[int, str, str]:
        ts_node = shutil.which("ts-node")
        if ts_node:
            return self._run_native([ts_node, str(file_path)])
        # Fallback pragmatico usando npx para ejecucion rapida.
        return self._run_native(["npx", "ts-node", str(file_path)])

    def _run_native(self, cmdline: list[str]) -> tuple[int, str, str]:
        process = subprocess.run(cmdline, capture_output=True, text=True, check=False)
        return process.returncode, process.stdout.strip(), process.stderr.strip()

    def start_node_repl(self) -> tuple[int, str, str]:
        """Abre un REPL de Node heredando la terminal actual."""
        process = subprocess.run(["node"], check=False)
        return process.returncode, "REPL Node finalizado.", ""

    def format_result(self, code: int, out: str, err: str) -> str:
        chunks: list[str] = []
        if out:
            chunks.append(out)
        if err:
            chunks.append(f"\033[38;5;204m{err}\033[0m")
        if code != 0 and not err:
            chunks.append(f"\033[38;5;204mComando finalizado con codigo {code}\033[0m")
        return "\n".join(chunks)

    def system_report(self) -> str:
        """Genera un reporte compacto de hardware y sistema operativo."""
        lines = [
            "\033[1mFox /sys\033[0m",
            f"SO: {platform.system()} {platform.release()} ({platform.version()})",
            f"Arquitectura: {platform.machine()}",
            f"CPU: {platform.processor() or 'desconocido'}",
            f"Nucleos (logicos): {os.cpu_count() or 'n/a'}",
            f"Hostname: {platform.node()}",
        ]
        return "\n".join(lines)
