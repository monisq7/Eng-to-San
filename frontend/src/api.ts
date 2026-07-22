export type Sense = {
  token: string;
  lemma: string;
  selectedSense: string;
  confidence: number;
  candidates: string[];
  rationale: string;
};

export type SandhiStep = {
  ruleId: string;
  ruleName: string;
  ruleCitation: string;
  before: string;
  after: string;
};

export type GrammarFinding = {
  ruleId: string;
  severity: "info" | "warning" | "error";
  message: string;
  category?: string;
  ruleCitation?: string | null;
  span: string | null;
};

export type WordAnalysis = {
  sanskritWord: string;
  englishMeaning: string;
  rootOrStem: str;
  partOfSpeech: string;
  vibhaktiOrLakara: string;
  explanation: string;
};

export type SentenceGrammarExplanation = {
  wordBreakdown: WordAnalysis[];
  wordOrderNote: string;
  vibhaktiSummary: string;
  agreementSummary: string;
  sandhiSummary: string;
};

export type Grammar = {
  score: number;
  findings: GrammarFinding[];
  correctedText: string | null;
  sandhiSteps?: SandhiStep[];
  categoryScores?: Record<string, number>;
  explanation?: SentenceGrammarExplanation | null;
};

export type Confidence = {
  overall: number;
  neural: number;
  semantic: number;
  grammar: number;
  strategy: string;
  ruleActivations?: Record<string, number>;
};

export type Evaluation = {
  bleuScore: number;
  chrfScore: number;
  lengthRatio: number;
  exactMatch: boolean;
  details?: {
    candidate_tokens?: number;
    reference_tokens?: number;
    precisions?: number[];
    brevity_penalty?: number;
  };
};

export type RegenerationStep = {
  attempt: number;
  strategy: string;
  confidenceScore: number;
  translatedText: string;
  improved: boolean;
};

export type Translation = {
  id: string;
  sourceText: string;
  translatedText: string;
  provider: string;
  confidence: Confidence;
  senses: Sense[];
  grammar: Grammar | null;
  evaluation?: Evaluation | null;
  regenerationTrace?: RegenerationStep[];
  warnings: string[];
  createdAt: string;
};

export type RuleItem = {
  id: string;
  name: string;
  citation: string;
};

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export async function translate(text: string, referenceText?: string): Promise<Translation> {
  const response = await fetch(`${apiBaseUrl}/api/v1/translate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, referenceText: referenceText || undefined }),
  });
  if (!response.ok) {
    const payload = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new Error(payload?.detail ?? `Translation failed (${response.status}).`);
  }
  return (await response.json()) as Translation;
}

export async function recentTranslations(): Promise<Translation[]> {
  const response = await fetch(`${apiBaseUrl}/api/v1/translations?limit=10`);
  if (!response.ok) return [];
  return (await response.json()) as Translation[];
}

export async function evaluateTranslation(candidate: string, reference: string): Promise<Evaluation> {
  const response = await fetch(`${apiBaseUrl}/api/v1/evaluate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ candidate, reference }),
  });
  if (!response.ok) {
    throw new Error(`Evaluation failed (${response.status})`);
  }
  return (await response.json()) as Evaluation;
}

export async function fetchGrammarRules(): Promise<RuleItem[]> {
  const response = await fetch(`${apiBaseUrl}/api/v1/rules`);
  if (!response.ok) return [];
  const data = (await response.json()) as { rules: RuleItem[] };
  return data.rules || [];
}
