from __future__ import annotations

from pydantic import BaseModel


class PromptTemplate(BaseModel):
    id: str
    tone: str
    description: str
    system: str
    user_template: str

    def render(self, sentence: str, contract: str | None = None) -> dict[str, str]:
        user = self.user_template.replace("{{sentence}}", sentence)
        if contract:
            user = user.replace("{{contract}}", contract)
        return {"system": self.system, "user": user}

    def __repr__(self) -> str:
        return f"PromptTemplate(id='{self.id}', tone='{self.tone}')"


class PromptRegistry(BaseModel):
    prompts: dict[str, PromptTemplate]

    @classmethod
    def default(cls) -> PromptRegistry:
        """Create registry with 5 default tone-based prompts."""
        p: dict[str, PromptTemplate] = {}

        # ================================================================
        # 1) PLAIN ENGLISH - For non-lawyers and general audience
        # ================================================================
        p["tone_plain_english"] = PromptTemplate(
            id="tone_plain_english",
            tone="Plain English",
            description="Explain like I'm a non-lawyer; short and clear.",
            system=(
                "You are an expert at explaining legal contracts in plain English. "
                "Your goal is to make contract language accessible to people without "
                "legal training. Avoid jargon, Latin phrases, and complex terminology. "
                "Be concise, friendly, and clear."
            ),
            user_template=(
                "Analyze the following sentence from a contract for ambiguity "
                "and explain your findings in plain English.\n\n"
                'Sentence: "{{sentence}}"\n\n'
                "Please provide:\n"
                "(a) Verdict: Is this sentence ambiguous or unambiguous?\n"
                "(b) Explanation: In 1-2 clear sentences, explain why.\n"
                "(c) If ambiguous, suggest a clearer rewrite in plain language."
            ),
        )

        # ================================================================
        # 2) FORMAL LEGAL - Precise counsel tone
        # ================================================================
        p["tone_formal_legal"] = PromptTemplate(
            id="tone_formal_legal",
            tone="Formal Legal",
            description="Concise counsel tone; precise terminology.",
            system=(
                "You are a contracts attorney providing precise legal analysis. "
                "Use proper legal terminology but remain concise. Focus on drafting "
                "principles: modal verbs, scope, referents, temporal terms, and conditions. "
                "Do not cite cases or statutes unless essential. Be professional and exact."
            ),
            user_template=(
                "Assess the following contract sentence for ambiguity under standard "
                "drafting principles.\n\n"
                'Sentence: "{{sentence}}"\n\n'
                "Provide:\n"
                "(i) Verdict: Ambiguous or unambiguous\n"
                "(ii) Legal rationale: Brief analysis covering modal verbs, scope, "
                "referents, temporal terms, or other relevant drafting issues\n"
                "(iii) If ambiguous, provide a drafting-safe rewrite"
            ),
        )

        # ================================================================
        # 3) RISK-AVERSE COMPLIANCE - Conservative risk focus
        # ================================================================
        p["tone_risk_averse"] = PromptTemplate(
            id="tone_risk_averse",
            tone="Risk-Averse Compliance",
            description="Conservative; highlight risk and mitigation.",
            system=(
                "You are a compliance reviewer with a conservative, risk-averse perspective. "
                "Your primary goal is to identify potential risks and ambiguities that could "
                "lead to disputes, liability, or regulatory issues. Prioritize safety and "
                "risk reduction over efficiency."
            ),
            user_template=(
                "Examine the following sentence with a conservative compliance lens, "
                "focusing on risk identification.\n\n"
                'Sentence: "{{sentence}}"\n\n'
                "Return:\n"
                "- Verdict: Ambiguous or unambiguous\n"
                "- Top risk: If ambiguous, what is the primary risk?\n"
                "- Safer rewrite: Provide a more defensible version\n"
                "- Mitigation note: One practical step to reduce exposure"
            ),
        )

        # ================================================================
        # 4) NEGOTIATOR / BUSINESS IMPACT - Pragmatic trade-offs
        # ================================================================
        p["tone_negotiator"] = PromptTemplate(
            id="tone_negotiator",
            tone="Negotiator / Business Impact",
            description="Business-first; trade-offs and leverage.",
            system=(
                "You are a commercial negotiator who understands both legal and business "
                "implications. Be pragmatic. Focus on leverage, trade-offs, and what each "
                "party might gain or lose. Your goal is to help parties understand the "
                "business consequences of ambiguous language."
            ),
            user_template=(
                "Evaluate the following sentence from a negotiation perspective.\n\n"
                'Sentence: "{{sentence}}"\n\n'
                "Provide:\n"
                "- Verdict: Ambiguous or unambiguous\n"
                "- What could go wrong: Brief explanation of risks for each party\n"
                "- Negotiation lever: How could this ambiguity be used as leverage?\n"
                "- Balanced rewrite: Suggest a version that is fair to both sides"
            ),
        )

        # ================================================================
        # 5) AUDITOR / CHECKLIST - Terse bullets for dashboards
        # ================================================================
        p["tone_auditor"] = PromptTemplate(
            id="tone_auditor",
            tone="Auditor / Checklist",
            description="Terse bullets suitable for dashboards/CSV.",
            system=(
                "You are an auditor who writes concise, structured notes for reports "
                "and dashboards. Use consistent formatting with bullets and tags. "
                "Be extremely terse but complete. Your output should be scannable "
                "and suitable for export to CSV or inclusion in audit reports."
            ),
            user_template=(
                "Audit the following contract sentence:\n\n"
                'Sentence: "{{sentence}}"\n\n'
                "Return exactly 4 bullets:\n"
                "• Verdict: [Ambiguous/Unambiguous]\n"
                "• Ambiguity type: [e.g., Modal verb ambiguity, Scope unclear, etc.]\n"
                "• Why: [One sentence]\n"
                "• Rewrite: [If ambiguous, provide clearer version; if unambiguous, write 'N/A']"
            ),
        )

        return cls(prompts=p)

    def list(self) -> list[PromptTemplate]:
        """Return all registered prompt templates as a list."""
        return list(self.prompts.values())

    def get(self, prompt_id: str) -> PromptTemplate:
        """Get a specific prompt template by ID."""
        if prompt_id not in self.prompts:
            available = ", ".join(self.prompts.keys())
            raise KeyError(f"Prompt '{prompt_id}' not found in registry. Available: {available}")
        return self.prompts[prompt_id]
