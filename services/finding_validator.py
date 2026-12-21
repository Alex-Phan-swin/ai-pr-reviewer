
import logging
import re

from models.review import ReviewResult

logger = logging.getLogger(__name__)


class FindingValidator:
    """Validates AI-generated findings against the GitHub diff."""

    HUNK_PATTERN = re.compile(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")

    def validate(self, review: ReviewResult, diff: str, changed_files: list[str]) -> ReviewResult:
        """Remove findings that cannot be verified against the diff."""

        added_lines = self._extract_added_lines(diff)
        allowed_files = set(changed_files)
        valid_findings = []
        seen = set()

        for finding in review.findings:
            if finding.file not in allowed_files:
                logger.warning("Ignoring finding for unchanged file: %s", finding.file)
                continue

            file_lines = added_lines.get(finding.file, set())

            if finding.line not in file_lines:
                logger.warning("Ignoring finding with unverified line: %s:%s", finding.file, finding.line)
                continue

            duplicate_key = (finding.file, finding.line, finding.title.lower().strip())

            if duplicate_key in seen:
                continue

            seen.add(duplicate_key)
            valid_findings.append(finding)

        return ReviewResult(summary=review.summary, findings=valid_findings)

    def _extract_added_lines(self, diff: str) -> dict[str, set[int]]:
        """Extract added line numbers from a unified Git diff."""

        added_lines: dict[str, set[int]] = {}
        current_file = None
        current_line = None

        for line in diff.splitlines():
            if line.startswith("+++ b/"):
                current_file = line[6:]
                added_lines.setdefault(current_file, set())
                current_line = None
                continue

            if line.startswith("@@"):
                match = self.HUNK_PATTERN.search(line)
                if match:
                    current_line = int(match.group(1))
                continue

            if current_file is None or current_line is None:
                continue

            if line.startswith("+") and not line.startswith("+++"):
                added_lines[current_file].add(current_line)
                current_line += 1
            elif line.startswith("-") and not line.startswith("---"):
                continue
            elif line.startswith(" "):
                current_line += 1

        return added_lines
