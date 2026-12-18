from dataclasses import dataclass

from .actions import BaseAction


@dataclass(frozen=True, kw_only=True)
class Window:
    name: str
    size: int
    limit: int
    mute_duration: int | None = None
    extend_mute: bool = True
    action: BaseAction | None = None
    
    
    @property
    def effective_mute_duration(self) -> int:
        return self.mute_duration if self.mute_duration is not None else self.size