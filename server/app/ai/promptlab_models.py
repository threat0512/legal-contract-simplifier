from __future__ import annotations

from pydantic import BaseModel


class PromptLabModelSpec(BaseModel):
    """Specification for an Ollama model used in Prompt Lab."""

    id: str  # Ollama model name (e.g., 'llama3.2:8b')
    name: str
    description: str

    def __repr__(self) -> str:
        return f"PromptLabModelSpec(id='{self.id}', name='{self.name}')"


class PromptLabModelRegistry(BaseModel):
    """Registry of Ollama models used for Prompt Lab analysis."""

    models: dict[str, PromptLabModelSpec]
    favorite_model_id: str | None = None

    @classmethod
    def default(cls) -> PromptLabModelRegistry:
        """
        Create registry with 5 Ollama models (~7-8B parameters) for Prompt Lab.
        These are different from the evaluation models.
        The first model is marked as favorite.
        """
        items = [
            # FAVORITE - Fast and efficient for legal analysis
            PromptLabModelSpec(
                id="llama3.2:latest",
                name="Llama 3.2 8B",
                description="Meta's Llama 3.2 8B optimized for instruction following",
            ),
            PromptLabModelSpec(
                id="qwen2.5:7b",
                name="Qwen 2.5 7B",
                description="Alibaba's Qwen 2.5 7B with strong reasoning capabilities",
            ),
            PromptLabModelSpec(
                id="openchat:7b",
                name="OpenChat 7B",
                description="OpenChat 7B fine-tuned for conversational tasks",
            ),
            PromptLabModelSpec(
                id="starling-lm:7b",
                name="Starling 7B",
                description="Starling 7B trained with RLAIF for detailed responses",
            ),
            PromptLabModelSpec(
                id="solar:10.7b",
                name="Solar 10.7B",
                description="Upstage Solar 10.7B with depth-upscaled architecture",
            ),
        ]

        # First model is the favorite
        favorite = items[0].id

        return cls(models={m.id: m for m in items}, favorite_model_id=favorite)

    def list(self) -> list[PromptLabModelSpec]:
        """Return all registered Prompt Lab models as a list."""
        return list(self.models.values())

    def get(self, model_id: str) -> PromptLabModelSpec:
        """Get a specific Prompt Lab model by its Ollama model ID."""
        if model_id not in self.models:
            available = ", ".join(self.models.keys())
            raise KeyError(
                f"Prompt Lab model '{model_id}' not found in registry. Available: {available}"
            )
        return self.models[model_id]

    def get_favorite(self) -> PromptLabModelSpec | None:
        """Get the favorite model."""
        if self.favorite_model_id and self.favorite_model_id in self.models:
            return self.models[self.favorite_model_id]
        return None
