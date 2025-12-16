from __future__ import annotations

from pydantic import BaseModel


class EvaluatorModelSpec(BaseModel):
    """Specification for an Ollama evaluator model."""

    id: str  # Ollama model name (e.g., 'llama3.1:latest')
    name: str
    description: str

    def __repr__(self) -> str:
        return f"EvaluatorModelSpec(id='{self.id}', name='{self.name}')"


class EvaluatorModelRegistry(BaseModel):
    """Registry of Ollama models used for evaluating classifications."""

    models: dict[str, EvaluatorModelSpec]

    @classmethod
    def default(cls) -> EvaluatorModelRegistry:
        """
        Create registry with 3 Ollama models (~7-8B parameters).
        All models run for every evaluation.
        """
        items = [
            EvaluatorModelSpec(
                id="llama3.1:latest",
                name="Llama 3.1 8B",
                description="Meta's Llama 3.1 8B model, excellent for evaluation tasks",
            ),
            EvaluatorModelSpec(
                id="mistral:7b",
                name="Mistral 7B",
                description="Mistral's efficient 7B model with strong reasoning",
            ),
            EvaluatorModelSpec(
                id="gemma2:9b",
                name="Gemma 2 9B",
                description="Google's Gemma 2 9B model optimized for instruction following",
            ),
        ]

        return cls(models={m.id: m for m in items})

    def list(self) -> list[EvaluatorModelSpec]:
        """Return all registered evaluator models as a list."""
        return list(self.models.values())

    def get(self, model_id: str) -> EvaluatorModelSpec:
        """Get a specific evaluator model by its Ollama model ID."""
        if model_id not in self.models:
            available = ", ".join(self.models.keys())
            raise KeyError(
                f"Evaluator model '{model_id}' not found in registry. Available: {available}"
            )
        return self.models[model_id]
