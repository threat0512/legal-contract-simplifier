from __future__ import annotations

from pydantic import BaseModel

from .promptlab_models import PromptLabModelRegistry, PromptLabModelSpec
from .prompts import PromptRegistry, PromptTemplate


class AgentSpec(BaseModel):
    id: str
    name: str
    description: str
    prompt_id: str
    allowed_model_ids: list[str] | None = None

    def prompt(self, prompts: PromptRegistry) -> PromptTemplate:
        return prompts.get(self.prompt_id)

    def allowed_models(self, models: PromptLabModelRegistry) -> list[PromptLabModelSpec]:
        """Get the list of models allowed for this agent."""
        if not self.allowed_model_ids:
            return models.list()
        return [models.get(m) for m in self.allowed_model_ids]

    def __repr__(self) -> str:
        return f"AgentSpec(id='{self.id}', name='{self.name}')"


class AgentRegistry(BaseModel):
    agents: dict[str, AgentSpec]

    @classmethod
    def default(cls) -> AgentRegistry:
        items = [
            AgentSpec(
                id="agent_plain",
                name="Plain English",
                description="Explain contract language to non-lawyers in simple terms.",
                prompt_id="tone_plain_english",
                allowed_model_ids=None,  # Any model can handle plain English
            ),
            AgentSpec(
                id="agent_legal",
                name="Formal Legal",
                description="Provide concise attorney-style analysis with precise terminology.",
                prompt_id="tone_formal_legal",
                allowed_model_ids=None,
            ),
            AgentSpec(
                id="agent_compliance",
                name="Risk-Averse Compliance",
                description="Identify risks and provide conservative mitigation strategies.",
                prompt_id="tone_risk_averse",
                allowed_model_ids=None,
            ),
            AgentSpec(
                id="agent_negotiator",
                name="Negotiator (Business Impact)",
                description="Analyze leverage points and business trade-offs in contract language.",
                prompt_id="tone_negotiator",
                allowed_model_ids=None,
            ),
            AgentSpec(
                id="agent_auditor",
                name="Auditor (Checklist)",
                description="Generate terse, structured audit notes suitable for reports.",
                prompt_id="tone_auditor",
                allowed_model_ids=None,
            ),
        ]
        return cls(agents={a.id: a for a in items})

    def list(self) -> list[AgentSpec]:
        return list(self.agents.values())

    def get(self, agent_id: str) -> AgentSpec:
        """Get a specific agent by ID."""
        if agent_id not in self.agents:
            available = ", ".join(self.agents.keys())
            raise KeyError(f"Agent '{agent_id}' not found in registry. Available: {available}")
        return self.agents[agent_id]
