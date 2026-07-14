from enum import StrEnum


class Program(StrEnum):
    FEDERAL = "federal"
    REGIONAL = "regional"


class CheckStatus(StrEnum):
    APPROVED = "approved"
    REJECTED = "rejected"
    IN_PROGRESS = "check_in_progress"


class DocumentType(StrEnum):
    CONTRACT = "contract"
    SPECIFICATION = "specification"
    INVOICE = "invoice"
    ACT = "act"


class IssueLevel(StrEnum):
    ERROR = "error"
    WARNING = "warning"
