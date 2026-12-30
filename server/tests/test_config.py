"""Settings: .env is found from the project folder, and missing values fail with a clear error."""

from pathlib import Path

import pytest

from reflens.config import ENV_FILE, MissingSettingsError, Settings, load_settings

# Every setting without a default, as its environment variable name.
REQUIRED = [name.upper() for name, field in Settings.model_fields.items() if field.is_required()]


def test_env_file_is_in_the_project_folder() -> None:
    # Anchored to the project folder (this file's grandparent), not the current directory.
    assert Path(__file__).resolve().parent.parent / ".env" == ENV_FILE


def test_reads_the_given_env_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Environment variables win over the file, so clear any that the shell has set.
    for name in [*REQUIRED, "LOG_LEVEL"]:
        monkeypatch.delenv(name, raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("".join(f"{name}=placeholder\n" for name in REQUIRED) + "LOG_LEVEL=DEBUG\n")
    assert load_settings(env_file).log_level == "DEBUG"


def test_missing_settings_are_named(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in REQUIRED:
        monkeypatch.delenv(name, raising=False)
    env_file = tmp_path / ".env"  # doesn't exist
    with pytest.raises(MissingSettingsError) as exc_info:
        load_settings(env_file)
    message = str(exc_info.value)
    assert all(name in message for name in REQUIRED)
    assert f"{env_file} (not found)" in message
