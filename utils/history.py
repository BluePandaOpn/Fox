"""Persistencia simple del historial de comandos."""

from __future__ import annotations

from pathlib import Path
from typing import List


class HistoryStore:
    """Guarda comandos en disco para sobrevivir entre sesiones."""

    def __init__(self, path: Path | None = None, limit: int = 2000) -> None:
        self.path = path or Path.home() / ".fox_shell_history"
        self.limit = limit
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)

    def append(self, command: str) -> None:
        command = command.strip()
        if not command:
            return

        records = self.read()
        records.append(command)
        records = records[-self.limit :]
        self.path.write_text("\n".join(records) + "\n", encoding="utf-8")

    def read(self, limit: int | None = None) -> List[str]:
        if not self.path.exists():
            return []
        content = self.path.read_text(encoding="utf-8").splitlines()
        if limit is not None:
            return content[-limit:]
        return content
