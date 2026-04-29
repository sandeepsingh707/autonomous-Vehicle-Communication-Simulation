from dataclasses import dataclass


MESSAGE_TYPES = {
    "collision_warning": {
        "priority": 3,
        "deadline_ms": 120,
        "size_bytes": 350,
    },
    "position_update": {
        "priority": 2,
        "deadline_ms": 500,
        "size_bytes": 220,
    },
    "infotainment": {
        "priority": 1,
        "deadline_ms": 2000,
        "size_bytes": 1200,
    },
}


@dataclass
class Message:
    message_id: int
    message_type: str
    source: str
    destination: str
    created_at: float
    priority: int
    deadline_ms: float
    size_bytes: int
    transport_mode: str
    retries: int = 0

    @property
    def is_critical(self) -> bool:
        return self.message_type == "collision_warning"


@dataclass
class DeliveryResult:
    message: Message
    delivered: bool
    arrival_time: float | None
    delay_ms: float | None
    missed_deadline: bool
    path: list[str]
    dropped_reason: str | None = None
