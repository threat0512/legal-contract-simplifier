from __future__ import annotations

from pydantic import BaseModel


class EvaluationPromptTemplate(BaseModel):
    """Template for generating evaluation prompts."""

    id: str
    name: str
    description: str
    system: str
    user_template: str

    def render(
        self,
        contract_name: str,
        sentence: str,
        predicted_label: str,
        predicted_rationale: str,
        custom_criteria: list[str] | None = None,
    ) -> dict[str, str]:
        """
        Render the evaluation prompt with the provided data.

        Args:
            contract_name: Name of the contract
            sentence: The original contract sentence
            predicted_label: 'Ambiguous' or 'Unambiguous'
            predicted_rationale: The model's explanation for its classification
            custom_criteria: Optional list of custom evaluation criteria
        """
        user = self.user_template.replace("{{contract_name}}", contract_name)
        user = user.replace("{{sentence}}", sentence)
        user = user.replace("{{predicted_label}}", predicted_label)
        user = user.replace("{{predicted_rationale}}", predicted_rationale)

        # Add custom criteria if provided
        if custom_criteria:
            criteria_text = "\n".join(f"- {c}" for c in custom_criteria)
            user = user.replace("{{custom_criteria}}", criteria_text)
        else:
            user = user.replace("{{custom_criteria}}", "None")

        return {"system": self.system, "user": user}

    def __repr__(self) -> str:
        return f"EvaluationPromptTemplate(id='{self.id}', name='{self.name}')"


class EvaluationPromptRegistry(BaseModel):
    """Registry of evaluation prompt templates."""

    prompts: dict[str, EvaluationPromptTemplate]

    @classmethod
    def default(cls) -> EvaluationPromptRegistry:
        """Create registry with default evaluation prompt."""
        p: dict[str, EvaluationPromptTemplate] = {}

        p["default_evaluator"] = EvaluationPromptTemplate(
            id="default_evaluator",
            name="Default Classification Evaluator",
            description="Comprehensive evaluation of ambiguity classifications",
            system=(
                "You are an expert legal language evaluator. Your task is to assess "
                "whether a classification of contract language as 'Ambiguous' or 'Unambiguous' "
                "is justified based on the provided reasoning.\n\n"
                "You must evaluate against these STANDARD criteria:\n"
                "1. GRAMMAR: Is the sentence grammatically correct and well-formed?\n"
                "2. WORD_CHOICE: Are words precise, appropriate, and unambiguous?\n"
                "3. COHESION: Does the sentence flow logically and connect ideas clearly?\n"
                "4. CONCISENESS: Is the sentence concise without unnecessary verbosity?\n"
                "5. COMPLETENESS: Are all necessary elements and context present?\n"
                "6. CORRECTNESS: Is the legal reasoning sound and accurate?\n"
                "7. CLARITY: Is the overall meaning clear and unambiguous?\n\n"
                "Additionally, you may be asked to evaluate against CUSTOM criteria.\n\n"
                "Be objective, thorough, and precise in your evaluation."
            ),
            user_template=(
                "Please evaluate the following classification:\n\n"
                "=== CONTRACT NAME ===\n"
                "{{contract_name}}\n\n"
                "=== EXTRACTED SENTENCE ===\n"
                "{{sentence}}\n\n"
                "=== PREDICTED LABEL ===\n"
                "{{predicted_label}}\n\n"
                "=== PREDICTED RATIONALE ===\n"
                "{{predicted_rationale}}\n\n"
                "=== CUSTOM CRITERIA (if any) ===\n"
                "{{custom_criteria}}\n\n"
                "Please respond in the following JSON format:\n"
                "{\n"
                '  "predicted_class_evaluation": true/false,\n'
                '  "standard_criteria": {\n'
                '    "grammar": true/false,\n'
                '    "word_choice": true/false,\n'
                '    "cohesion": true/false,\n'
                '    "conciseness": true/false,\n'
                '    "completeness": true/false,\n'
                '    "correctness": true/false,\n'
                '    "clarity": true/false\n'
                "  },\n"
                '  "custom_criteria": {\n'
                '    "Custom Criterion Name": true/false,\n'
                "    ...\n"
                "  }\n"
                "}\n\n"
                "IMPORTANT:\n"
                "- predicted_class_evaluation: true if you AGREE with the classification, false if you DISAGREE\n"  # noqa: E501
                "- For standard_criteria: true means the criterion is SATISFIED (good), false means NOT satisfied\n"  # noqa: E501
                "- For custom_criteria: use the EXACT names provided, true means satisfied, false means not satisfied\n"  # noqa: E501
                "- Respond ONLY with valid JSON, no additional text"
            ),
        )

        return cls(prompts=p)

    def list(self) -> list[EvaluationPromptTemplate]:
        """Return all registered evaluation prompt templates as a list."""
        return list(self.prompts.values())

    def get(self, prompt_id: str) -> EvaluationPromptTemplate:
        """Get a specific evaluation prompt template by ID."""
        if prompt_id not in self.prompts:
            available = ", ".join(self.prompts.keys())
            raise KeyError(
                f"Evaluation prompt '{prompt_id}' not found in registry. Available: {available}"
            )
        return self.prompts[prompt_id]
