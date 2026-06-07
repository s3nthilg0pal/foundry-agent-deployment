# =============================================================================
# agent_definition.py — THE core file that defines what an agent IS
# =============================================================================
#
# 🎯 PURPOSE:
#   This file reads a per-agent config (agents/<agent-name>/agent-config.json)
#   and constructs everything needed to create/update an agent via the SDK.
#
# 🧠 KEY CONCEPT:
#   There is NO "agent artifact" in Foundry. An agent is just:
#     1. A name
#     2. A model deployment to use
#     3. Instructions (system prompt)
#     4. Tools (code interpreter, functions, Bing, etc.)
#     5. Metadata (key-value pairs for tracking)
#
#   This file assembles all of those from version-controlled sources.
#   The deploy_agent.py script then calls the SDK to create/update it.
#
# 🔄 CI/CD FLOW:
#   Code change → PR → CI validates → Merge → CD calls deploy_agent.py
#   → deploy_agent.py loads this config → SDK creates/versions the agent
#
# =============================================================================

import json
import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class AgentConfig:
    """
    Everything needed to create a Foundry agent.

    This dataclass is populated from the per-agent JSON config file.
    It's the "blueprint" that the deploy script uses to call the SDK.
    """

    name: str
    model: str
    instructions: str
    tools: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def to_sdk_params(self) -> dict:
        """
        Convert this config into the parameters that the
        azure-ai-projects SDK v2 expects for agents.create_version().

        SDK v2 uses a PromptAgentDefinition object instead of flat params.
        """
        from azure.ai.projects.models import PromptAgentDefinition

        # Build definition — include all SDK-compatible tools
        definition_kwargs = {
            "model": self.model,
            "instructions": self.instructions,
        }

        definition = PromptAgentDefinition(**definition_kwargs)
        return {
            "name": self.name,
            "definition": definition,
            "metadata": self.metadata,
        }


def load_agent_config(agent_name: str, project_root: Path | None = None) -> AgentConfig:
    """
    Load configuration for a specific agent.

    This function:
    1. Reads the per-agent JSON config file
    2. Loads the system prompt from the referenced file
    3. Resolves tool definitions into SDK-compatible format
    4. Returns a fully-populated AgentConfig ready for deployment

    Args:
        agent_name: Agent directory name under agents/
        project_root: Root of the project (defaults to repo root)

    Returns:
        AgentConfig with all fields populated from config + prompt files

    Example:
        >>> config = load_agent_config("copper-signal")
        >>> print(config.name)
        'copper-signal'
        >>> print(config.model)
        'gpt-4o-mini'
    """
    if project_root is None:
        project_root = Path(__file__).resolve().parent.parent

    # -------------------------------------------------------------------------
    # Step 1: Load the per-agent config file
    # -------------------------------------------------------------------------
    agents_root = project_root / "agents"
    config_path = agents_root / agent_name / "agent-config.json"
    if not config_path.exists():
        available_agents = sorted(
            path.parent.name for path in agents_root.glob("*/agent-config.json")
        )
        available = ", ".join(available_agents) if available_agents else "none"
        raise FileNotFoundError(
            f"No config file for agent '{agent_name}'. "
            f"Expected: {config_path}\n"
            f"Available agents: {available}"
        )

    with open(config_path) as f:
        raw_config = json.load(f)

    agent_config = raw_config["agent"]

    # -------------------------------------------------------------------------
    # Step 2: Load the system prompt from file
    # -------------------------------------------------------------------------
    # The instructions_file in the config points to a markdown file containing
    # the system prompt. This lets you version-control prompts separately
    # and keep each agent's config and prompt together.
    # -------------------------------------------------------------------------
    instructions_file = project_root / agent_config["instructions_file"]
    if not instructions_file.exists():
        raise FileNotFoundError(
            f"System prompt file not found: {instructions_file}\n"
            f"Referenced by: {config_path}"
        )

    instructions = instructions_file.read_text(encoding="utf-8").strip()
    # -------------------------------------------------------------------------
    # Step 3: Set metadata (useful for tracking deployments)
    # -------------------------------------------------------------------------
    metadata = dict(agent_config.get("metadata", {}))
    # Add git commit SHA if available (set by CI/CD pipeline)
    git_sha = os.environ.get("GIT_SHA", os.environ.get("GITHUB_SHA", "local"))
    metadata["git_sha"] = git_sha[:8]  # Short SHA for readability
    version = os.environ.get("AGENT_VERSION") or os.environ.get("BUILD_BUILDNUMBER")
    if metadata.get("version") == "will-be-set-by-pipeline":
        metadata["version"] = version or metadata["git_sha"]

    # -------------------------------------------------------------------------
    # Step 4: Return the fully-populated config
    # -------------------------------------------------------------------------
    return AgentConfig(
        name=agent_config["name"],
        model=agent_config["model"],
        instructions=instructions,
        metadata=metadata,
    )
