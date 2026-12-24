import json
import logging

from models.review import ReviewResult
from services.diff_service import DiffService
from services.ollama_service import OllamaService
from services.finding_validator import FindingValidator

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are an experienced senior software engineer performing a code review on a GitHub pull request.

Review the provided code changes for genuine issues.

Focus on:
- Bugs and incorrect logic
- Security vulnerabilities
- Performance problems
- Missing or incorrect error handling
- Maintainability problems
- Testing problems

Rules:
1. Only report issues supported by the provided code.
2. Do not invent problems.
3. Focus on meaningful issues rather than minor style preferences.
4. Report only issues in changed code.
5. Use repository-relative file paths.
6. Use line numbers from the new version of the file.
7. Severity must be CRITICAL, HIGH, MEDIUM or LOW.
8. Category must be BUG, SECURITY, PERFORMANCE, ERROR_HANDLING, MAINTAINABILITY, TESTING or STYLE.
9. If there are no genuine findings, return an empty findings array.
10. Return valid JSON only.

Required JSON structure:

{
  "summary": "Short summary of the review",
  "findings": [
    {
      "file": "src/example.py",
      "line": 10,
      "severity": "HIGH",
      "category": "BUG",
      "title": "Short issue title",
      "description": "Explain the problem",
      "suggestion": "Explain how to fix it"
    }
  ]
}
"""


class AIReviewService:
    """Uses Ollama to analyse pull request code changes."""

    def __init__(
        self,
        ollama_service: OllamaService | None = None,
        diff_service: DiffService | None = None,
        finding_validator: FindingValidator | None = None,
    ):
        self.ollama_service = ollama_service or OllamaService()
        self.diff_service = diff_service or DiffService()
        self.finding_validator = finding_validator or FindingValidator()

    async def review(self, diff: str, changed_files: list[dict]) -> ReviewResult:
        """Generate a structured AI code review."""

        prepared_diff = self.diff_service.prepare_diff(diff)

        if not prepared_diff:
            return ReviewResult(
                summary="No code changes were available for review.",
                findings=[],
            )

        filenames = self.diff_service.get_changed_files(changed_files)
        user_prompt = self._build_prompt(prepared_diff, filenames)

        logger.info("Sending code diff to Ollama.")

        response = await self.ollama_service.generate(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        try:
            review_data = json.loads(response)
            review_result = ReviewResult.model_validate(review_data)
        except (json.JSONDecodeError, ValueError) as exc:
            raise ValueError(f"Could not parse AI review response: {exc}") from exc

        validated_result = self.finding_validator.validate(
            review_result, prepared_diff, filenames
        )

        logger.info(
            "AI review completed with %s valid findings.",
            len(validated_result.findings),
        )

        return validated_result

    def _build_prompt(self, diff: str, filenames: list[str]) -> str:
        """Build the user prompt containing the code changes."""

        files_text = "\n".join(f"- {filename}" for filename in filenames)

        return (
            "Review the following GitHub pull request changes.\n\n"
            f"Changed files:\n{files_text}\n\n"
            "Code diff:\n"
            "```diff\n"
            f"{diff}\n"
            "```"
        )

    async def close(self) -> None:
        """Close the underlying Ollama HTTP client."""

        await self.ollama_service.close()