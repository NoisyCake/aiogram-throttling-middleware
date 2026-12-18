from pydantic import BaseModel, ConfigDict, PositiveInt

from .actions import BaseAction


class Window(BaseModel):
    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)
    
    name: str
    size: PositiveInt
    limit: PositiveInt
    mute_duration: int | None = None
    extend_mute: bool = True
    action: BaseAction | None = None
    
    
    @property
    def effective_mute_duration(self) -> int:
        return self.mute_duration if self.mute_duration is not None else self.size