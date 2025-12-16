// config/agentsModels.ts
export const AVAILABLE_AGENTS = [
  {
    id: "agent_plain",
    name: "Plain English",
    description: "Explain contract language to non-lawyers in simple terms.",
  },
  {
    id: "agent_legal",
    name: "Formal Legal",
    description:
      "Provide concise attorney-style analysis with precise terminology.",
  },
  {
    id: "agent_compliance",
    name: "Risk-Averse Compliance",
    description:
      "Identify risks and provide conservative mitigation strategies.",
  },
  {
    id: "agent_negotiator",
    name: "Negotiator / Business Impact",
    description:
      "Analyse leverage points and business trade-offs in contract language.",
  },
  {
    id: "agent_auditor",
    name: "Auditor / Checklist",
    description: "Generate terse, structured audit notes suitable for reports.",
  },
] as const;

export const AVAILABLE_MODELS = [
  {
    id: "llama3.2:latest",
    name: "Llama 3.2 8B",
  },
  {
    id: "qwen2.5:7b",
    name: "Qwen 2.5 7B",
  },
  {
    id: "openchat:7b",
    name: "OpenChat 7B",
  },
  {
    id: "starling-lm:7b",
    name: "Starling 7B",
  },
  {
    id: "solar:10.7b",
    name: "Solar 10.7B",
  },
] as const;

export const DEFAULT_AGENT = AVAILABLE_AGENTS[0].id;
export const DEFAULT_MODEL = AVAILABLE_MODELS[0].id;
