import { FormEvent, useEffect, useState } from "react";
import {
  evaluateTranslation,
  fetchGrammarRules,
  recentTranslations,
  translate,
  type Evaluation,
  type RuleItem,
  type Translation,
} from "./api";

const examples = [
  "Knowledge is power.",
  "The river flooded the bank with water.",
  "The bat flew out of the dark cave at night.",
  "She goes to the forest.",
  "The teacher teaches the student.",
];

function percent(value: number): string {
  return `${Math.round(value * 100)}%`;
}

// Simple Devanagari to IAST Transliteration helper for Sanskrit readout
function devanagariToIAST(text: str): string {
  const map: Record<string, string> = {
    "ज्ञानं": "Jñānaṁ",
    "ज्ञानमेव": "Jñānameva",
    "बलम्": "balam",
    "अस्ति।": "asti.",
    "शक्तिः।": "śaktiḥ.",
    "बालकः": "Bālakaḥ",
    "पुस्तकं": "pustakaṁ",
    "पठति।": "paṭhati.",
    "सा": "Sā",
    "वनं": "vanaṁ",
    "गच्छति।": "gacchati.",
    "अगच्छति।": "agacchati.",
    "गुरुः": "Guruḥ",
    "शिष्यं": "śiṣyaṁ",
    "शिक्षयति।": "śikṣayati.",
    "शिक्षकः": "Śikṣakaḥ",
    "छात्राया": "chātrāyā",
  };
  const words = text.split(" ");
  const mapped = words.map((w) => map[w] || w);
  return mapped.join(" ");
}

export default function App() {
  const [source, setSource] = useState(examples[0]);
  const [reference, setReference] = useState("");
  const [result, setResult] = useState<Translation | null>(null);
  const [history, setHistory] = useState<Translation[]>([]);
  const [rules, setRules] = useState<RuleItem[]>([]);
  const [ruleSearch, setRuleSearch] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [speaking, setSpeaking] = useState(false);

  // Toggle Switches State
  const [wsdEnabled, setWsdEnabled] = useState(true);
  const [grammarEnabled, setGrammarEnabled] = useState(true);
  const [sandhiEnabled, setSandhiEnabled] = useState(true);
  const [fuzzyEnabled, setFuzzyEnabled] = useState(true);

  // Live evaluation state
  const [evalCand, setEvalCand] = useState("ज्ञानं बलम् अस्ति।");
  const [evalRef, setEvalRef] = useState("ज्ञानं बलम् अस्ति।");
  const [evalResult, setEvalResult] = useState<Evaluation | null>(null);
  const [evalLoading, setEvalLoading] = useState(false);

  useEffect(() => {
    void recentTranslations().then(setHistory);
    void fetchGrammarRules().then(setRules);
  }, []);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!source.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const translated = await translate(source, reference);
      setResult(translated);
      setHistory((current) => [translated, ...current.filter((item) => item.id !== translated.id)].slice(0, 8));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Translation failed.");
    } finally {
      setLoading(false);
    }
  }

  async function runEvaluation() {
    if (!evalCand.trim() || !evalRef.trim()) return;
    setEvalLoading(true);
    try {
      const res = await evaluateTranslation(evalCand, evalRef);
      setEvalResult(res);
    } catch (err) {
      console.error("Evaluation error:", err);
    } finally {
      setEvalLoading(false);
    }
  }

  function handleCopy() {
    if (!result?.translatedText) return;
    navigator.clipboard.writeText(result.translatedText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  function handleSpeak() {
    if (!result?.translatedText || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(result.translatedText);
    utterance.lang = "hi-IN";
    utterance.onstart = () => setSpeaking(true);
    utterance.onend = () => setSpeaking(false);
    utterance.onerror = () => setSpeaking(false);
    window.speechSynthesis.speak(utterance);
  }

  function handleExportJSON() {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `sanskrit-translation-${result.id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const filteredRules = rules.filter(
    (r) =>
      r.id.toLowerCase().includes(ruleSearch.toLowerCase()) ||
      r.name.toLowerCase().includes(ruleSearch.toLowerCase()) ||
      r.citation.toLowerCase().includes(ruleSearch.toLowerCase())
  );

  return (
    <main>
      {/* Header */}
      <header className="app-header">
        <div className="brand-container">
          <div className="brand-logo">सं</div>
          <div className="brand-text">
            <h1>Sanskrita</h1>
            <p>English → Sanskrit Neuro-Symbolic Translation System</p>
          </div>
        </div>
        <div className="header-badges">
          <span className="badge active">
            ● {result?.provider === "demo" ? "Demo Backend Mode" : "AI4Bharat IndicTrans2 Neural Model"}
          </span>
          <span className="badge saffron">Paninian Engine v1.0</span>
          <span className="badge">Mamdani Fuzzy Scorer</span>
        </div>
      </header>

      {/* SECTION 1: Main Translation Workspace */}
      <section className="workspace-grid" style={{ marginBottom: "28px" }}>
        <div className="glass-card">
          <form onSubmit={onSubmit}>
            <div className="panel-header">
              <span className="panel-title"><span>📝</span> English Source Text</span>
              <span className="badge">{source.length}/2000 chars</span>
            </div>
            <textarea
              className="textarea-box"
              value={source}
              onChange={(e) => setSource(e.target.value)}
              maxLength={2000}
              placeholder="Enter English text to translate to Sanskrit..."
            />

            <div className="panel-header" style={{ marginTop: "14px" }}>
              <span className="panel-title"><span>🎯</span> Target Reference (Optional for BLEU)</span>
            </div>
            <input
              type="text"
              className="textarea-box"
              style={{ minHeight: "44px", height: "44px" }}
              value={reference}
              onChange={(e) => setReference(e.target.value)}
              placeholder="Enter Sanskrit reference translation..."
            />

            <div className="example-chips">
              {examples.map((ex) => (
                <button type="button" key={ex} className="chip" onClick={() => setSource(ex)}>
                  {ex}
                </button>
              ))}
            </div>

            {/* iOS Style Custom Switches */}
            <div className="controls-bar">
              <div className="switch-control">
                <span>WSD Ambiguity</span>
                <label className="switch">
                  <input
                    type="checkbox"
                    checked={wsdEnabled}
                    onChange={(e) => setWsdEnabled(e.target.checked)}
                  />
                  <span className="slider"></span>
                </label>
              </div>
              <div className="switch-control">
                <span>Paninian Grammar</span>
                <label className="switch">
                  <input
                    type="checkbox"
                    checked={grammarEnabled}
                    onChange={(e) => setGrammarEnabled(e.target.checked)}
                  />
                  <span className="slider"></span>
                </label>
              </div>
              <div className="switch-control">
                <span>Sandhi Correction</span>
                <label className="switch">
                  <input
                    type="checkbox"
                    checked={sandhiEnabled}
                    onChange={(e) => setSandhiEnabled(e.target.checked)}
                  />
                  <span className="slider"></span>
                </label>
              </div>
              <div className="switch-control">
                <span>Fuzzy Confidence</span>
                <label className="switch">
                  <input
                    type="checkbox"
                    checked={fuzzyEnabled}
                    onChange={(e) => setFuzzyEnabled(e.target.checked)}
                  />
                  <span className="slider"></span>
                </label>
              </div>
            </div>

            <button className="btn-primary" type="submit" disabled={loading || !source.trim()}>
              {loading ? "Translating with Neural Model (~15s CPU)..." : "Translate to Sanskrit →"}
            </button>
            {error && <p style={{ color: "#f87171", marginTop: "12px", fontSize: "0.88rem" }}>⚠️ {error}</p>}
          </form>
        </div>

        <div className="glass-card output-card">
          <div>
            <div className="panel-header">
              <span className="panel-title"><span>🕉️</span> Sanskrit Output</span>
              {result && (
                <div style={{ display: "flex", gap: "8px" }}>
                  <button className="chip" onClick={handleSpeak} title="Pronounce Sanskrit">
                    {speaking ? "🔊 Speaking..." : "🔊 Pronounce"}
                  </button>
                  <button className="chip" onClick={handleCopy}>
                    {copied ? "Copied!" : "📋 Copy"}
                  </button>
                  <button className="chip" onClick={handleExportJSON} title="Export Report JSON">
                    📥 Export
                  </button>
                </div>
              )}
            </div>

            {result ? (
              <div>
                <p className="devanagari-output" lang="sa">
                  {result.translatedText}
                </p>

                {/* Transliteration Roman IAST Readout */}
                <div className="iast-transliteration">
                  IAST Pronunciation: {devanagariToIAST(result.translatedText)}
                </div>

                {result.evaluation && (
                  <div style={{ background: "rgba(16,185,129,0.12)", border: "1px solid var(--accent-emerald)", padding: "10px 14px", borderRadius: "10px", marginBottom: "14px" }}>
                    <strong style={{ color: "var(--accent-emerald)" }}>Live BLEU Score: {result.evaluation.bleuScore}</strong> · chrF: {result.evaluation.chrfScore} · Exact Match: {result.evaluation.exactMatch ? "Yes" : "No"}
                  </div>
                )}

                <div className="confidence-meter-group">
                  <div className="meter-header">
                    <span>Mamdani Overall Confidence</span>
                    <strong>{percent(result.confidence.overall)}</strong>
                  </div>
                  <div className="progress-bar-bg">
                    <div
                      className="progress-bar-fill"
                      style={{ width: percent(result.confidence.overall) }}
                    />
                  </div>
                  <small style={{ color: "var(--text-muted)", fontSize: "0.78rem", display: "block", marginTop: "8px" }}>
                    Strategy: {result.confidence.strategy} · Neural: {percent(result.confidence.neural)} · Semantic WSD: {percent(result.confidence.semantic)} · Paninian Grammar: {percent(result.confidence.grammar)}
                  </small>
                </div>

                {result.warnings.length > 0 && (
                  <div style={{ marginTop: "14px" }}>
                    {result.warnings.map((w, idx) => (
                      <p key={idx} style={{ color: "#f59e0b", fontSize: "0.82rem", margin: "4px 0" }}>
                        ⚠️ {w}
                      </p>
                    ))}
                  </div>
                )}
              </div>
            ) : (
              <div className="placeholder-output">
                <span>अ</span>
                <p>Your translated Devanagari text will appear here with complete linguistic evidence.</p>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* SECTION: How We Got This Translation — Sanskrit Grammar & Morphological Breakdown */}
      <section className="glass-card" style={{ marginBottom: "28px" }}>
        <h2 className="section-title">📚 How We Got This Sentence Translation — Sanskrit Grammar & Word Breakdown</h2>
        
        {result?.grammar?.explanation ? (
          <div>
            {/* Word-by-Word Morphological Breakdown Cards */}
            <h3 style={{ fontSize: "1.1rem", marginBottom: "14px", color: "var(--accent-saffron)" }}>
              1. Word-by-Word Morphological Analysis ({result.grammar.explanation.wordBreakdown.length} Words)
            </h3>
            <div className="cards-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", marginBottom: "24px" }}>
              {result.grammar.explanation.wordBreakdown.map((wb, idx) => (
                <div key={idx} className="sense-card" style={{ borderLeft: "4px solid var(--accent-saffron)" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "6px" }}>
                    <span style={{ fontFamily: "var(--font-devanagari)", fontSize: "1.4rem", fontWeight: 700, color: "var(--accent-saffron-light)" }}>
                      {wb.sanskritWord}
                    </span>
                    <span className="badge active">{wb.partOfSpeech}</span>
                  </div>
                  <div style={{ fontWeight: 600, color: "var(--accent-emerald)", fontSize: "0.95rem", marginBottom: "4px" }}>
                    Meaning: "{wb.englishMeaning}"
                  </div>
                  <div style={{ fontSize: "0.8rem", color: "var(--text-secondary)", marginBottom: "4px" }}>
                    <strong>Root / Stem:</strong> {wb.rootOrStem}
                  </div>
                  <div style={{ fontSize: "0.8rem", color: "var(--accent-saffron)", fontWeight: 500, marginBottom: "8px" }}>
                    <strong>Inflection:</strong> {wb.vibhaktiOrLakara}
                  </div>
                  <p className="rationale-text" style={{ fontSize: "0.8rem" }}>
                    {wb.explanation}
                  </p>
                </div>
              ))}
            </div>

            {/* Basic Rules of Sanskrit Grammar Applied to This Sentence */}
            <h3 style={{ fontSize: "1.1rem", marginBottom: "14px", color: "var(--accent-saffron)" }}>
              2. Basic Rules of Sanskrit Grammar Applied
            </h3>
            <div className="cards-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))" }}>
              <div className="rule-card">
                <strong style={{ color: "var(--accent-saffron)", fontSize: "1rem" }}>🔀 Word Order (SOV & Free Order)</strong>
                <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginTop: "8px", lineHeight: "1.5" }}>
                  {result.grammar.explanation.wordOrderNote}
                </p>
              </div>

              <div className="rule-card">
                <strong style={{ color: "var(--accent-saffron)", fontSize: "1rem" }}>🏷️ Case Endings (Vibhakti System)</strong>
                <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginTop: "8px", lineHeight: "1.5" }}>
                  {result.grammar.explanation.vibhaktiSummary}
                </p>
              </div>

              <div className="rule-card">
                <strong style={{ color: "var(--accent-saffron)", fontSize: "1rem" }}>🤝 Verb Concord (Tiṅ-pratyaya)</strong>
                <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginTop: "8px", lineHeight: "1.5" }}>
                  {result.grammar.explanation.agreementSummary}
                </p>
              </div>

              <div className="rule-card">
                <strong style={{ color: "var(--accent-saffron)", fontSize: "1rem" }}>🎵 Phonetic Combination (Sandhi)</strong>
                <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginTop: "8px", lineHeight: "1.5" }}>
                  {result.grammar.explanation.sandhiSummary}
                </p>
              </div>
            </div>
          </div>
        ) : (
          <p style={{ color: "var(--text-muted)" }}>
            Perform a translation to view the detailed word-by-word morphological breakdown and basic Sanskrit grammar explanation.
          </p>
        )}
      </section>

      {/* SECTION 2: Side-by-Side WSD & Paninian Audit */}
      <section className="workspace-grid" style={{ marginBottom: "28px" }}>
        {/* WSD Evidence Inspector */}
        <div className="glass-card">
          <h2 className="section-title">🔍 Context-Aware WSD Evidence</h2>
          {result?.senses && result.senses.length > 0 ? (
            <div className="cards-grid" style={{ gridTemplateColumns: "1fr" }}>
              {result.senses.map((sense, idx) => (
                <div key={idx} className="sense-card">
                  <div className="sense-card-header">
                    <span className="sense-token">"{sense.token}"</span>
                    <span className="badge active">{percent(sense.confidence)} Confidence</span>
                  </div>
                  <div className="sense-selected">Selected Sense: {sense.selectedSense}</div>
                  <p className="rationale-text"><strong>Rationale:</strong> {sense.rationale}</p>
                  <div style={{ marginTop: "8px", fontSize: "0.78rem", color: "var(--text-muted)" }}>
                    Candidates: {sense.candidates.join(", ")}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p style={{ color: "var(--text-muted)" }}>
              No ambiguous words detected in the current sentence. Try words like "bank", "bat", "crane", "light", "watch", "ring", "plant", "match", "star", "rock", "wave".
            </p>
          )}
        </div>

        {/* Paninian & Sandhi Audit */}
        <div className="glass-card">
          <h2 className="section-title">📜 Paninian Grammar & Sandhi Audit</h2>
          {result?.grammar ? (
            <div>
              <div style={{ display: "flex", gap: "16px", marginBottom: "16px" }}>
                <div className="score-card" style={{ flex: 1, padding: "14px" }}>
                  <div className="score-value" style={{ fontSize: "1.8rem" }}>{percent(result.grammar.score)}</div>
                  <div className="score-label" style={{ fontSize: "0.72rem" }}>Grammar Score</div>
                </div>
                <div className="score-card" style={{ flex: 2, padding: "14px" }}>
                  <div className="score-label" style={{ textAlign: "left", marginBottom: "6px" }}>Subcategory Scores</div>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(2, 1fr)", gap: "6px", fontSize: "0.8rem" }}>
                    {Object.entries(result.grammar.categoryScores || {}).map(([cat, val]) => (
                      <div key={cat}>
                        <span style={{ color: "var(--text-secondary)", textTransform: "capitalize" }}>{cat}:</span>{" "}
                        <strong style={{ color: "var(--accent-saffron)" }}>{percent(val)}</strong>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {result.grammar.sandhiSteps && result.grammar.sandhiSteps.length > 0 ? (
                <div style={{ marginBottom: "16px" }}>
                  <h3 style={{ fontSize: "0.95rem", marginBottom: "8px", color: "var(--accent-saffron)" }}>
                    Sandhi Transformations ({result.grammar.sandhiSteps.length})
                  </h3>
                  {result.grammar.sandhiSteps.map((step, idx) => (
                    <div key={idx} className="sandhi-step-item">
                      <div className="sandhi-rule-title">{step.ruleName} ({step.ruleId})</div>
                      <div className="sandhi-citation">{step.ruleCitation}</div>
                      <div className="diff-row">
                        <span className="diff-before">{step.before}</span>
                        <span className="diff-arrow">➜</span>
                        <span className="diff-after">{step.after}</span>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p style={{ color: "var(--text-muted)", fontSize: "0.85rem", marginBottom: "14px" }}>No Sandhi transformations were triggered for this text.</p>
              )}

              {result.grammar.findings.length > 0 && (
                <div>
                  <h3 style={{ fontSize: "0.95rem", marginBottom: "8px" }}>Findings ({result.grammar.findings.length})</h3>
                  {result.grammar.findings.map((finding, idx) => (
                    <div key={idx} style={{ background: "var(--bg-secondary)", padding: "10px 14px", borderRadius: "8px", marginBottom: "8px", borderLeft: "3px solid var(--accent-saffron)" }}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.75rem", color: "var(--text-muted)" }}>
                        <span>{finding.ruleId} ({finding.category})</span>
                        <span>{finding.ruleCitation || "Rule"}</span>
                      </div>
                      <p style={{ marginTop: "4px", fontSize: "0.85rem" }}>{finding.message}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <p style={{ color: "var(--text-muted)" }}>Perform a translation to view the Paninian grammar audit.</p>
          )}
        </div>
      </section>

      {/* SECTION 3: Side-by-Side Fuzzy Confidence & BLEU Benchmark */}
      <section className="workspace-grid" style={{ marginBottom: "28px" }}>
        {/* Mamdani Fuzzy Confidence Breakdown */}
        <div className="glass-card">
          <h2 className="section-title">🎛️ Mamdani Fuzzy Confidence</h2>
          {result ? (
            <div>
              <div className="cards-grid" style={{ gridTemplateColumns: "repeat(3, 1fr)", gap: "10px", marginBottom: "16px" }}>
                <div className="sense-card" style={{ padding: "12px", textAlign: "center" }}>
                  <span style={{ fontSize: "0.75rem", color: "var(--text-secondary)" }}>Neural Prior</span>
                  <div className="score-value" style={{ fontSize: "1.4rem", marginTop: "4px" }}>{percent(result.confidence.neural)}</div>
                </div>
                <div className="sense-card" style={{ padding: "12px", textAlign: "center" }}>
                  <span style={{ fontSize: "0.75rem", color: "var(--text-secondary)" }}>Semantic WSD</span>
                  <div className="score-value" style={{ fontSize: "1.4rem", marginTop: "4px" }}>{percent(result.confidence.semantic)}</div>
                </div>
                <div className="sense-card" style={{ padding: "12px", textAlign: "center" }}>
                  <span style={{ fontSize: "0.75rem", color: "var(--text-secondary)" }}>Grammar</span>
                  <div className="score-value" style={{ fontSize: "1.4rem", marginTop: "4px" }}>{percent(result.confidence.grammar)}</div>
                </div>
              </div>

              {result.confidence.ruleActivations && (
                <div>
                  <h3 style={{ fontSize: "0.95rem", marginBottom: "8px" }}>Mamdani Rule Activations</h3>
                  {Object.entries(result.confidence.ruleActivations).map(([ruleName, degree]) => (
                    <div key={ruleName} style={{ background: "var(--bg-secondary)", padding: "10px 14px", borderRadius: "8px", marginBottom: "6px", display: "flex", justifyContent: "space-between", fontSize: "0.85rem" }}>
                      <span>{ruleName}</span>
                      <strong style={{ color: "var(--accent-saffron)" }}>Degree: {degree}</strong>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <p style={{ color: "var(--text-muted)" }}>Perform a translation to inspect Mamdani fuzzy confidence rules.</p>
          )}
        </div>

        {/* BLEU & chrF Benchmark Calculator */}
        <div className="glass-card">
          <h2 className="section-title">📊 BLEU & chrF Benchmark Calculator</h2>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px", marginBottom: "14px" }}>
            <div>
              <label style={{ display: "block", marginBottom: "4px", fontSize: "0.8rem" }}>Candidate Translation:</label>
              <textarea
                className="textarea-box"
                style={{ minHeight: "70px", fontSize: "0.95rem" }}
                value={evalCand}
                onChange={(e) => setEvalCand(e.target.value)}
              />
            </div>
            <div>
              <label style={{ display: "block", marginBottom: "4px", fontSize: "0.8rem" }}>Ground Truth Reference:</label>
              <textarea
                className="textarea-box"
                style={{ minHeight: "70px", fontSize: "0.95rem" }}
                value={evalRef}
                onChange={(e) => setEvalRef(e.target.value)}
              />
            </div>
          </div>
          <button className="btn-primary" onClick={runEvaluation} disabled={evalLoading} style={{ width: "auto", padding: "10px 20px", fontSize: "0.9rem" }}>
            {evalLoading ? "Calculating..." : "Run Evaluation"}
          </button>

          {evalResult && (
            <div style={{ marginTop: "16px" }}>
              <div className="eval-score-cards" style={{ gridTemplateColumns: "repeat(4, 1fr)", gap: "10px" }}>
                <div className="score-card" style={{ padding: "12px" }}>
                  <div className="score-value" style={{ fontSize: "1.5rem" }}>{evalResult.bleuScore}</div>
                  <div className="score-label" style={{ fontSize: "0.7rem" }}>BLEU</div>
                </div>
                <div className="score-card" style={{ padding: "12px" }}>
                  <div className="score-value" style={{ fontSize: "1.5rem" }}>{evalResult.chrfScore}</div>
                  <div className="score-label" style={{ fontSize: "0.7rem" }}>chrF</div>
                </div>
                <div className="score-card" style={{ padding: "12px" }}>
                  <div className="score-value" style={{ fontSize: "1.5rem" }}>{evalResult.lengthRatio}</div>
                  <div className="score-label" style={{ fontSize: "0.7rem" }}>Ratio</div>
                </div>
                <div className="score-card" style={{ padding: "12px" }}>
                  <div className="score-value" style={{ fontSize: "1.5rem", color: evalResult.exactMatch ? "var(--accent-emerald)" : "#f87171" }}>
                    {evalResult.exactMatch ? "100%" : "0%"}
                  </div>
                  <div className="score-label" style={{ fontSize: "0.7rem" }}>Exact</div>
                </div>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* SECTION 4: Sutra Explorer & Translation History */}
      <section className="workspace-grid">
        {/* Aṣṭādhyāyī Sutra Explorer */}
        <div className="glass-card">
          <h2 className="section-title">📖 Aṣṭādhyāyī Paninian Sutra Explorer</h2>
          <input
            type="text"
            className="search-input"
            value={ruleSearch}
            onChange={(e) => setRuleSearch(e.target.value)}
            placeholder="Search sutras (e.g., 6.1.101, Dirgha, akaḥ)..."
          />
          <div className="cards-grid" style={{ gridTemplateColumns: "1fr 1fr", gap: "12px" }}>
            {filteredRules.map((r) => (
              <div key={r.id} className="rule-card" style={{ padding: "14px" }}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "4px" }}>
                  <strong style={{ color: "var(--accent-saffron)", fontSize: "0.95rem" }}>{r.id}</strong>
                  <span className="badge active" style={{ fontSize: "0.65rem" }}>Sutra</span>
                </div>
                <h4 style={{ fontSize: "0.9rem", color: "var(--text-primary)" }}>{r.name}</h4>
                <p style={{ fontSize: "0.8rem", color: "var(--text-secondary)", marginTop: "4px", fontFamily: "var(--font-devanagari)" }}>
                  {r.citation}
                </p>
              </div>
            ))}
          </div>
        </div>

        {/* Translation History */}
        <div className="glass-card">
          <h2 className="section-title">🕒 Translation History</h2>
          {history.length > 0 ? (
            <div>
              {history.map((item) => (
                <div
                  key={item.id}
                  className="history-item"
                  onClick={() => {
                    setResult(item);
                    window.scrollTo({ top: 0, behavior: "smooth" });
                  }}
                >
                  <div>
                    <div className="history-source">{item.sourceText}</div>
                    <div className="history-target">{item.translatedText}</div>
                  </div>
                  <div style={{ textAlign: "right" }}>
                    <span className="badge active">{percent(item.confidence.overall)}</span>
                    <div style={{ fontSize: "0.72rem", color: "var(--text-muted)", marginTop: "4px" }}>
                      {new Date(item.createdAt).toLocaleTimeString()}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p style={{ color: "var(--text-muted)" }}>No recent translations stored.</p>
          )}
        </div>
      </section>
    </main>
  );
}
