"""Data shapes for the helpdesk."""
from dataclasses import dataclass
from enum import Enum


class Status(str, Enum):
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass
class Ticket:
    id: int
    employee: str
    system: str
    reason: str
    status: Status = Status.PENDING_APPROVAL
    approver: str | None = None
