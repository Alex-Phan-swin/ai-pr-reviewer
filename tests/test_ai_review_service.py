
from unittest.mock import AsyncMock
import pytest

from models.review import Severity, FindingCategory
from services.ai_review_service import AIReviewService
from services.ollama_service import OllamaService


@pytest.fixture
def mock_ollama():
    return AsyncMock(spec=OllamaService)


@pytest.mark.asyncio
async def test_ai_review_returns_structured_review(mock_ollama):
    mock_ollama.generate.return_value = """
    {
        "summary": "A hardcoded password was introduced.",
        "findings": [
            {
                "file": "src/auth.py",
                "line": 2,
                "severity": "HIGH",
                "category": "SECURITY",
                "title": "Hardcoded password",
                "description": "The password is hardcoded.",
                "suggestion": "Use secure credential storage."
            }
        ]
    }
    """

    service = AIReviewService(ollama_service=mock_ollama)

    diff = """\
diff --git a/src/auth.py b/src/auth.py
--- a/src/auth.py
+++ b/src/auth.py
@@ -1,2 +1,3 @@
 def login():
+    password = "admin"
     return False
"""

    result = await service.review(
        diff=diff,
        changed_files=[{"filename": "src/auth.py"}],
    )

    assert result.summary == "A hardcoded password was introduced."
    assert len(result.findings) == 1

    finding = result.findings[0]
    assert finding.file == "src/auth.py"
    assert finding.line == 2
    assert finding.severity == Severity.HIGH
    assert finding.category == FindingCategory.SECURITY


@pytest.mark.asyncio
async def test_ai_review_handles_empty_diff(mock_ollama):
    service = AIReviewService(ollama_service=mock_ollama)

    result = await service.review(diff="", changed_files=[])

    assert result.findings == []
    mock_ollama.generate.assert_not_called()


@pytest.mark.asyncio
async def test_ai_review_rejects_invalid_json(mock_ollama):
    mock_ollama.generate.return_value = "This is not valid JSON."

    service = AIReviewService(ollama_service=mock_ollama)

    diff = """\
diff --git a/src/auth.py b/src/auth.py
--- a/src/auth.py
+++ b/src/auth.py
@@ -1,1 +1,2 @@
 def login():
+    return False
"""

    with pytest.raises(ValueError):
        await service.review(
            diff=diff,
            changed_files=[{"filename": "src/auth.py"}],
        )
