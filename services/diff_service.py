import logging

from config.settings import Settings, get_settings

logger = logging.getLogger(__name__)


class DiffService:
    """Prepares pull request diffs for AI analysis."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    def prepare_diff(self, diff: str) -> str:
        """Clean and limit the diff before sending it to Ollama."""

        if not diff or not diff.strip():
            return ""

        max_chars = self.settings.max_diff_chars

        if len(diff) > max_chars:
            logger.warning("Diff exceeds maximum length. Truncating.")
            diff = diff[:max_chars]

        return diff.strip()

    def get_changed_files(self, files: list[dict]) -> list[str]:
        """Extract filenames from the changed file information."""

        return [
            file["filename"]
            for file in files
            if file.get("filename")
        ]