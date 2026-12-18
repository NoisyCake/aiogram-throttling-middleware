from dataclasses import dataclass

from .actions import BaseAction


@dataclass(frozen=True)
class Window:
    name: str
    size: int
    limit: int
    action: BaseAction | None = None