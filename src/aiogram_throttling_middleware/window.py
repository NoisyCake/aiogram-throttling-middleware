from pydantic import BaseModel, ConfigDict, PositiveInt

from .actions import BaseAction


class Window(BaseModel):
    """Fixed time window that limits how many updates a user can send.
    
    The window starts with the user's first update and lasts `size`
    seconds. If the user sends more than `limit` updates within it,
    they are muted: all their updates are dropped for `mute_duration`
    seconds, after which the window starts over.
    
    Attributes:
        name: Unique window name.
        size: Window length in seconds.
        limit: Maximum number of updates allowed within the window.
        mute_duration: Mute length in seconds. Defaults to `size`.
        extend_mute: Whether each update received during a mute
            restarts it.
        action: Action performed once, when the user gets muted.
    """
    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)
    
    name: str
    size: PositiveInt
    limit: PositiveInt
    mute_duration: int | None = None
    extend_mute: bool = True
    action: BaseAction | None = None
    
    
    @property
    def effective_mute_duration(self) -> int:
        """Mute length in seconds, with the default applied."""
        return self.mute_duration if self.mute_duration is not None else self.size