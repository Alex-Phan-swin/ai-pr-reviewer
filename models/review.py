from pydantic import BaseModel
from enum import StrEnum

class Severity(StrEnum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

class FindingCategory(StrEnum):
    BUG = "BUG"
    SECURITY = "SECURITY"
    PERFORMANCE = "PERFORMANCE"
    ERROR_HANDLING = "ERROR_HANDLING"
    MAINTAINABILITY = "MAINTAINABILITY"
    TESTING = "TESTING"
    STYLE = "STYLE"


class ReviewFinding(BaseModel):

    file: str
    line: int
    severity: Severity
    category: FindingCategory
    title: str
    description: str
    suggestion: str