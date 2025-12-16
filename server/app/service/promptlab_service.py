"""Prompt Lab service using Ollama for contract analysis."""

from app.ai.agents import AgentRegistry
from app.ai.promptlab_models import PromptLabModelRegistry
from app.ai.prompts import PromptRegistry
from app.service.ollama_client import OllamaClient


class PromptLabValidator:
    @staticmethod
    def validate_agent_model_compatibility(agent, model, model_registry=None):
        """Validate that a model is allowed for the given agent."""
        allowed_models = [spec.id for spec in agent.allowed_models(model_registry)]

        if allowed_models and model.id not in allowed_models:
            return False, (
                f"Model {model.id} is not permitted for agent {agent.id}. "
                f"Allowed: {', '.join(sorted(allowed_models))}"
            )
        return True, None


class PromptLabService:
    """Service for single-sentence Prompt Lab analysis using Ollama."""

    def __init__(
        self,
        ollama_client: OllamaClient,
        model_registry: PromptLabModelRegistry,
        prompt_registry: PromptRegistry,
        agent_registry: AgentRegistry,
    ):
        self.ollama_client = ollama_client
        self.model_registry = model_registry
        self.prompt_registry = prompt_registry
        self.agent_registry = agent_registry

    def evaluate_single_sentence(
        self,
        agent,
        model,
        sentence: str,
        contract_name: str | None = None,
        custom_prompt: str | None = None,
    ) -> str:
        """
        Evaluate a single sentence using Ollama.

        Args:
            agent: Agent spec with prompt template (can be None if custom_prompt provided)
            model: Model spec with Ollama model ID
            sentence: Sentence to analyze
            contract_name: Optional contract name
            custom_prompt: Optional custom instruction (no placeholders needed)

        Returns:
            Analysis text from the model
        """

        if custom_prompt is not None:
            system_content = (
                "You are an expert contract analyst. Analyze the provided contract text "
                "according to the user's instructions. Be thorough, precise, and clear "
                "in your analysis."
            )

            user_content = f'{custom_prompt}\n\nSentence to analyze: "{sentence}"'
            if contract_name:
                user_content = (
                    f"{custom_prompt}\n\n"
                    f"Contract: {contract_name}\n"
                    f'Sentence to analyze: "{sentence}"'
                )
        else:
            # Get prompt template from agent
            template = agent.prompt(self.prompt_registry)
            rendered = template.render(sentence=sentence, contract=contract_name)
            system_content = rendered["system"]
            user_content = rendered["user"]

        # Generate response using Ollama
        messages = [
            {"role": "system", "content": system_content},
            {"role": "user", "content": user_content},
        ]

        analysis = self.ollama_client.chat(
            model=model.id, messages=messages, temperature=0.7, max_tokens=1024
        )

        return analysis.strip()
