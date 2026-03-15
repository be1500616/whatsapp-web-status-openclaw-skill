"""
Status result value type.
"""

from dataclasses import dataclass
from enum import Enum


class StatusResultKind(str, Enum):
    SUCCESS = "success"
    UNCONFIRMED = "unconfirmed"
    AUTH_FAILED = "auth_failed"
    VALIDATION_ERROR = "validation_error"
    BROWSER_ERROR = "browser_error"


@dataclass
class StatusResult:
    """Result of a status update attempt."""

    kind: StatusResultKind
    message: str = ""

    @property
    def success(self) -> bool:
        return self.kind == StatusResultKind.SUCCESS

    def __str__(self) -> str:
        return f"{self.kind.value}: {self.message}" if self.message else self.kind.value
