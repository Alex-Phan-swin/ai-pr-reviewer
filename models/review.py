from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator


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
    """One actionable issue found during code review."""

    model_config = ConfigDict(extra="forbid")

    file: str = Field(min_length=1)

    line: int = Field(gt=0)

    severity: Severity

    category: FindingCategory

    title: str = Field(min_length=1, max_length=200)

    description: str = Field(min_length=1)

    suggestion: str = Field(min_length=1)

    @field_validator("file")
    @classmethod
    def file_must_be_relative(cls, value: str) -> str:

        normalized = value.replace("\\", "/")

        if normalized.startswith("/") or ".." in normalized.split("/"):
            raise ValueError(
                "file must be a repository-relative path"
            )

        return value


class ReviewResult(BaseModel):
    """Structured response returned by the AI review service."""

    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1)

    findings: list[ReviewFinding] = Field(default_factory=list)