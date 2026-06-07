# Agent Configuration Schema

Reference for per-agent `agents/<agent-name>/agent-config.json` files.

This schema is consumed by `agent_definition.py`, which converts it to SDK v2 `PromptAgentDefinition` format for the `azure-ai-projects` SDK.

CI/CD should discover agent configs from the repository root with a pattern such as `agents/*/agent-config.json`. Each agent directory should contain its config and prompt:

```text
agents/
  copper-signal/
    agent-config.json
    prompt.md
```

---

## Top-Level Structure

```json
{
    "agent": { ... }
}
```

| Section | Purpose |
|---------|---------|
| `agent` | Defines the agent identity, model, tools, and system prompt |

---

## `agent` Section

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | `string` | Yes | Unique agent name registered in Azure AI Foundry. Changing this creates a **new** agent instead of updating the existing one. |
| `model` | `string` | Yes | Model deployment name to use (e.g., `gpt-4o-mini`, `gpt-4o`).  |
| `instructions_file` | `string` | Yes | Relative path (from repo root) to the system prompt markdown file. The agent reads this file at deployment time. |
| `metadata` | `object` | Yes | Key-value pairs attached to the agent for tracking. |

### `agent.metadata`

| Field | Type | Description |
|-------|------|-------------|
| `environment` | `string` | Environment name (`dev`, `test`, `prod`). Used for filtering and dashboards. |
| `deployed_by` | `string` | Deployer identifier. Set to `ci-cd-pipeline` for automated deployments; overridden locally during manual runs. |
| `version` | `string` | Semantic version or git SHA. The CI/CD pipeline replaces `will-be-set-by-pipeline` at deploy time. Do not hardcode a version here. |
