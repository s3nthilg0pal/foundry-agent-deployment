import json
from pathlib import Path

import pytest

from agents.agent_definition import AgentConfig, load_agent_config


PROJECT_ROOT = Path(__file__).resolve().parents[1]
AGENTS_ROOT = PROJECT_ROOT / "agents"


def agent_config_paths() -> list[Path]:
    return sorted(AGENTS_ROOT.glob("*/agent-config.json"))


def agent_names() -> list[str]:
    return [path.parent.name for path in agent_config_paths()]


def test_at_least_one_agent_config_exists() -> None:
    assert agent_config_paths()


@pytest.mark.parametrize("config_path", agent_config_paths(), ids=lambda path: path.parent.name)
def test_agent_config_has_required_schema_fields(config_path: Path) -> None:
    raw_config = json.loads(config_path.read_text(encoding="utf-8"))

    assert set(raw_config) == {"agent"}

    agent_config = raw_config["agent"]
    assert isinstance(agent_config["name"], str)
    assert agent_config["name"] == config_path.parent.name
    assert isinstance(agent_config["model"], str)
    assert agent_config["model"]
    assert isinstance(agent_config["instructions_file"], str)
    assert isinstance(agent_config["metadata"], dict)

    metadata = agent_config["metadata"]
    assert metadata["environment"] == "dev"
    assert metadata["deployed_by"] == "ci-cd-pipeline"
    assert metadata["version"] == "will-be-set-by-pipeline"


@pytest.mark.parametrize("config_path", agent_config_paths(), ids=lambda path: path.parent.name)
def test_agent_config_references_existing_prompt(config_path: Path) -> None:
    raw_config = json.loads(config_path.read_text(encoding="utf-8"))
    prompt_path = PROJECT_ROOT / raw_config["agent"]["instructions_file"]

    assert prompt_path == config_path.parent / "prompt.md"
    assert prompt_path.exists()
    assert prompt_path.read_text(encoding="utf-8").strip()


@pytest.mark.parametrize("agent_name", agent_names())
def test_load_agent_config_returns_populated_config(agent_name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_SHA", "1234567890abcdef")
    monkeypatch.setenv("AGENT_VERSION", "20260607.1")

    config = load_agent_config(agent_name, PROJECT_ROOT)

    assert isinstance(config, AgentConfig)
    assert config.name == agent_name
    assert config.model == "gpt-4o-mini"
    assert config.instructions
    assert config.metadata["git_sha"] == "12345678"
    assert config.metadata["version"] == "20260607.1"


def test_load_agent_config_reports_available_agents_for_unknown_agent() -> None:
    with pytest.raises(FileNotFoundError) as exc_info:
        load_agent_config("missing-agent", PROJECT_ROOT)

    message = str(exc_info.value)
    assert "missing-agent" in message
    for agent_name in agent_names():
        assert agent_name in message
