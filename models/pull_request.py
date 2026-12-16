from pydantic import BaseModel, ConfigDict, Field


class ChangedFile(BaseModel):
    """A file changed in a GitHub pull request."""

    model_config = ConfigDict(extra="forbid")

    filename: str = Field(min_length=1)

    status: str = Field(min_length=1)

    additions: int = Field(default=0, ge=0)

    deletions: int = Field(default=0, ge=0)

    changes: int = Field(default=0, ge=0)

    patch: str | None = None


class PullRequestInfo(BaseModel):
    """The pull request metadata and its changed files."""

    model_config = ConfigDict(extra="forbid")

    repository_owner: str = Field(min_length=1)

    repository_name: str = Field(min_length=1)

    number: int = Field(gt=0)

    title: str = Field(min_length=1)

    description: str = ""

    base_sha: str = Field(min_length=1)

    head_sha: str = Field(min_length=1)

    files: list[ChangedFile] = Field(default_factory=list)