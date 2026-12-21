
from config.settings import Settings
from services.diff_service import DiffService


def test_prepare_diff_returns_clean_diff():
    settings = Settings(_env_file=None, app_env="testing", max_diff_chars=1000)
    service = DiffService(settings)
    result = service.prepare_diff("  +print('hello')  ")
    assert result == "+print('hello')"



def test_prepare_diff_truncates_large_diff():
    settings = Settings(
        _env_file=None,
        app_env="testing",
        max_diff_chars=1000,
    )
    service = DiffService(settings)
    result = service.prepare_diff("A" * 2000)
    assert len(result) == 1000



def test_prepare_diff_handles_empty_diff():
    service = DiffService()
    assert service.prepare_diff("") == ""


def test_get_changed_files():
    service = DiffService()
    files = [{"filename": "src/auth.py"}, {"filename": "src/user.py"}]
    result = service.get_changed_files(files)
    assert result == ["src/auth.py", "src/user.py"]
