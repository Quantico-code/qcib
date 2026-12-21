"""Unit tests for configuration handling and secret hygiene."""

from pathlib import Path

from qcib.config import RunConfig, load_config, save_config


def test_defaults_are_safe():
    config = RunConfig()
    assert config.harness == "mock"
    assert config.track == "a"
    assert config.context == "default"
    assert config.repetitions == 1


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "config.yaml"
    config = RunConfig(harness="openai-agent", model="test-model", endpoint="http://127.0.0.1:9/v1")
    save_config(config, path)
    loaded = load_config(path)
    assert loaded == config


def test_config_never_contains_secret_values(tmp_path, monkeypatch):
    # The key VALUE must never be written to disk; only the env var NAME is.
    monkeypatch.setenv("QCIB_TEST_KEY", "sk-super-secret")
    config = RunConfig(harness="openai-agent", api_key_env="QCIB_TEST_KEY")
    path = save_config(config, tmp_path / "config.yaml")
    text = path.read_text(encoding="utf-8")
    assert "sk-super-secret" not in text
    assert config.api_key() == "sk-super-secret"


def test_invalid_context_rejected():
    import pydantic

    try:
        RunConfig(context="512k")
    except pydantic.ValidationError:
        pass
    else:
        raise AssertionError("invalid context should be rejected")


def test_api_key_absent_is_none(monkeypatch):
    monkeypatch.delenv("QCIB_MISSING_KEY", raising=False)
    assert RunConfig(api_key_env="QCIB_MISSING_KEY").api_key() is None
