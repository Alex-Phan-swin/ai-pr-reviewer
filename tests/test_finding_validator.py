
from models.review import (
    ReviewFinding,
    ReviewResult,
    Severity,
    FindingCategory,
)
from services.finding_validator import FindingValidator


def test_validator_accepts_finding_on_added_line():
    diff = """\
diff --git a/src/auth.py b/src/auth.py
--- a/src/auth.py
+++ b/src/auth.py
@@ -1,2 +1,3 @@
 def login():
+    password = "admin"
     return False
"""
    review = ReviewResult(
        summary="Potential security issue.",
        findings=[
            ReviewFinding(
                file="src/auth.py",
                line=2,
                severity=Severity.HIGH,
                category=FindingCategory.SECURITY,
                title="Hardcoded password",
                description="A password is hardcoded.",
                suggestion="Use secure credential storage.",
            )
        ],
    )

    result = FindingValidator().validate(review, diff, ["src/auth.py"])
    assert len(result.findings) == 1


def test_validator_rejects_unchanged_file():
    diff = """\
diff --git a/src/auth.py b/src/auth.py
--- a/src/auth.py
+++ b/src/auth.py
@@ -1,1 +1,2 @@
 def login():
+    return False
"""
    review = ReviewResult(
        summary="Review completed.",
        findings=[
            ReviewFinding(
                file="src/database.py",
                line=2,
                severity=Severity.HIGH,
                category=FindingCategory.BUG,
                title="Database issue",
                description="An issue was detected.",
                suggestion="Fix the issue.",
            )
        ],
    )

    result = FindingValidator().validate(review, diff, ["src/auth.py"])
    assert result.findings == []


def test_validator_rejects_finding_on_context_line():
    diff = """\
diff --git a/src/auth.py b/src/auth.py
--- a/src/auth.py
+++ b/src/auth.py
@@ -1,2 +1,3 @@
 def login():
+    return False
     return True
"""
    review = ReviewResult(
        summary="Review completed.",
        findings=[
            ReviewFinding(
                file="src/auth.py",
                line=1,
                severity=Severity.MEDIUM,
                category=FindingCategory.BUG,
                title="Incorrect logic",
                description="Potential logic issue.",
                suggestion="Review the return statement.",
            )
        ],
    )

    result = FindingValidator().validate(review, diff, ["src/auth.py"])
    assert result.findings == []
