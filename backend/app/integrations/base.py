from dataclasses import dataclass
from typing import Literal


IntegrationStatusName = Literal["not_configured", "configured", "healthy", "unavailable"]


@dataclass(frozen=True)
class IntegrationStatus:
    name: str
    status: IntegrationStatusName
    detail: str

    def as_dict(self) -> dict[str, str]:
        return {
            "name": self.name,
            "status": self.status,
            "detail": self.detail,
        }
