import pytest
from pydantic import ValidationError

from models.pull_request import ChangedFile, PullRequestInfo

from models.review import (
    FindingCategory,
    ReviewFinding,
    ReviewResult,
    Severity,
)


def test_changed_file_can_be_created():

    changed_file = ChangedFile(
        filename="src/app.py",
        status="modified",
        additions=4,
        deletions=2,
        changes=6,
        patch="@@ -1,2 +1,4 @@",
    )

    assert changed_file.filename == "src/app.py"

    assert changed_file.changes == 6


def test_pull_request_defaults_files_to_empty_list():

    pull_request = PullRequestInfo(
        repository_owner="example",
        repository_name="demo",
        number=12,
        title="Add validation",
        base_sha="abc123",
        head_sha="def456",
    )

    assert pull_request.files == []


def test_review_finding_can_be_created():

    finding = ReviewFinding(
        file="src/app.py",
        line=10,
        severity=Severity.HIGH,
        category=FindingCategory.BUG,
        title="Missing validation",
        description="Input is used before being validated.",
        suggestion="Validate the input before using it.",
    )

    assert finding.severity == Severity.HIGH

    assert finding.line == 10


def test_review_finding_rejects_line_zero():

    with pytest.raises(ValidationError):

        ReviewFinding(
            file="src/app.py",
            line=0,
            severity="HIGH",
            category="BUG",
            title="Invalid line",
            description="Example",
            suggestion="Example",
        )


@pytest.mark.parametrize(
    "path",
    [
        "/etc/passwd",
        "../secret.txt",
        "src/../../secret.txt",
    ],
)
def test_review_finding_rejects_absolute_or_traversal_paths(path):

    with pytest.raises(ValidationError):

        ReviewFinding(
            file=path,
            line=1,
            severity="HIGH",
            category="BUG",
            title="Unsafe path",
            description="Example",
            suggestion="Example",
        )


def test_review_result_can_contain_findings():

    finding = ReviewFinding(
        file="src/app.py",
        line=10,
        severity=Severity.MEDIUM,
        category=FindingCategory.MAINTAINABILITY,
        title="Consider extracting function",
        description="This function has several responsibilities.",
        suggestion="Split it into smaller functions.",
    )

    result = ReviewResult(
        summary="One maintainability issue was found.",
        findings=[finding],
    )

    assert len(result.findings) == 1