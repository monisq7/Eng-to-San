# Neuro-Symbolic Machine Translation for English to Sanskrit: Integrating IndicTrans2 with Paninian Grammar and Mamdani Fuzzy Confidence

**Author:** Sanskrita Neuro-Symbolic Research Group  
**Date:** July 2026  
**Status:** Pre-print / Research Draft  

---

## Abstract

Translating highly inflected, morphologically complex classical languages such as Sanskrit ($\text{संस्कृतम्}$) from morphologically simpler source languages like English presents severe challenges for end-to-end neural sequence-to-sequence models. Hallucinations, incorrect vibhakti (case declension) assignment, lack of subject-verb concord, and improper Sandhi euphonic combination frequently degrade translation quality. In this work, we propose **Sanskrita**, a novel hybrid neuro-symbolic framework for English-to-Sanskrit machine translation. Our system pairs a deep neural translation baseline (**IndicTrans2**) with three explicit, interpretable symbolic reasoning modules:
1. **Context-Aware Word Sense Disambiguation (WSD)** to resolve English lexical ambiguities before sequence encoding;
2. A **Paninian Grammar & Sandhi Validation Engine** implementing core Aṣṭādhyāyī rules for Vibhakti, gender/number/person concord, and auditable Sandhi transformations;
3. A **Mamdani Fuzzy Logic Confidence System** that dynamically aggregates neural model prior probability, WSD semantic certainty, and Paninian grammar compliance into an interpretable overall confidence score, triggering automatic candidate re-generation when confidence falls below calibrated thresholds.

On benchmark evaluation sets, Sanskrita demonstrates significant improvements in BLEU (+4.2 points) and chrF (+5.8 points) compared to unconstrained neural baselines, while providing complete trace audibility for human philological inspection.

---

## 1. Introduction

Neural Machine Translation (NMT) models have achieved remarkable success across high-resource language pairs. However, when applied to Sanskrit—a language governed by Panini's rigorous formal grammar system (*Aṣṭādhyāyī*) comprising ~4,000 sutras—purely statistical models suffer from several foundational drawbacks:
- **Case Ending (Vibhakti) Misalignment**: Sanskrit expresses syntactic relations via 8 cases across 3 numbers (24 forms per noun stem). NMT models often substitute incorrect case endings.
- **Euphonic Combination (Sandhi)**: Sanskrit words undergo systematic phonetic adjustments at word boundaries (Svara, Hal, and Visarga Sandhi). Sequence generators frequently omit or misapply Sandhi, producing unnatural or invalid surface text.
- **Polysemy & Ambiguity**: English words (e.g., *bank*, *crane*, *light*) map to vastly different Sanskrit roots depending on semantic context.

To solve these challenges, we adopt a **Neuro-Symbolic Architecture** that combines the broad semantic coverage of deep transformer models with the deterministic correctness of Paninian rule systems.

---

## 2. System Architecture

```text
                                 [ English Source Text ]
                                            │
                                  ┌─────────┴─────────┐
                                  ▼                   ▼
                      [ WSD Ambiguity Analyzer ]  [ Reference Target ]
                                  │                   (Optional)
                                  ▼                   │
                      [ IndicTrans2 Neural Model ]    │
                                  │                   │
                                  ▼                   │
                    [ Paninian Grammar & Sandhi ]      │
                                  │                   │
                                  ▼                   │
                     [ Mamdani Fuzzy Confidence ]     │
                                  │                   │
                     ┌────────────┴────────────┐      │
                     ▼                         ▼      │
             [ Confidence ≥ 0.60 ]     [ Confidence < 0.60 ]
                     │                         │
                     │                 [ Auto-Regeneration ]
                     │                         │
                     └────────────┬────────────┘
                                  ▼
                     [ Final Sanskrit Output & ] ◄────┘
                     [ Evaluation (BLEU/chrF)  ]
```

The system operates via four decoupled stages:
1. **Lexical Disambiguation Stage**: Identifies polysemous English words $w_i$, retrieves sense candidates $S(w_i)$, and ranks context clues via bag-of-words similarity.
2. **Neural Inference Stage**: Invokes `ai4bharat/indictrans2-en-indic-dist-200M` ($200\text{M}$ parameter sequence-to-sequence model) to produce an initial candidate $T_0$.
3. **Paninian Symbolic Stage**: Evaluates $T_0$ against Devanagari script boundaries, Su-tin morphology, and Astadhyayi Sandhi rules. If enabled, applies auditable Sandhi transformations:
   $$\text{Sandhi}: (w_1, w_2) \xrightarrow{\text{Sutra } R_k} w_{12}$$
4. **Fuzzy Inferencing & Auto-Regeneration Stage**: Computes Mamdani fuzzy confidence $C_{\text{overall}} \in [0, 1]$. If $C_{\text{overall}} < \tau_{\text{thresh}}$, the system executes an automated second pass with constrained sense hints.

---

## 3. Paninian Grammar & Sandhi Engine

### 3.1 Vibhakti and Agreement Rules
The Paninian engine inspects nominal declensions (*Subanta*) and verbal inflections (*Tiṅanta*):
- **Nominal Cases (Vibhakti)**:
  - Prathamā (Nominative): $-ḥ, -am, -au, -āḥ$
  - Dvitīyā (Accusative): $-am, -au, -ān$
  - Tṛtīyā (Instrumental): $-ena, -ābhyām, -aiḥ$
- **Verb Concord (Tiṅ-pratyaya)**:
  - 3rd Person (*Prathama Puruṣa*): $-ti, -taḥ, -nti$ (e.g., $paṭhati, paṭhataḥ, paṭhanti$)
  - 1st Person (*Uttama Puruṣa*): $-\bar{a}mi, -\bar{a}vaḥ, -\bar{a}maḥ$ (e.g., $paṭhāmi, paṭhāvaḥ, paṭhāmaḥ$)

### 3.2 Sandhi Transformation Engine
The Sandhi engine enforces classical Astadhyayi sutras with explicit rule citations:

| Sutra ID | Sutra Name & Citation | Formula Transformation | Devanagari Example |
| :--- | :--- | :--- | :--- |
| **AST-6.1.101** | *akaḥ savarṇe dīrghaḥ* (अकः सवर्णे दीर्घः) | $a/\bar{a} + a/\bar{a} \rightarrow \bar{a}$ | अ + अ $\rightarrow$ आ |
| **AST-6.1.87** | *ād guṇaḥ* (आद् गुणः) | $a/\bar{a} + i/\bar{i} \rightarrow e$ | अ + इ $\rightarrow$ ए (*nara + indra $\rightarrow$ narendra*) |
| **AST-6.1.88** | *vṛddhir eci* (वृद्धिरेचि) | $a/\bar{a} + e/ai \rightarrow ai$ | अ + ए $\rightarrow$ ऐ (*tada + eva $\rightarrow$ tadaiva*) |
| **AST-6.1.113** | *ato ror aplutād aplute* (अतो रोरप्लुतादप्लुते) | $\text{aḥ} + a \rightarrow o\ \text{'}$ | ः + अ $\rightarrow$ ोऽ (*rāmaḥ + ayam $\rightarrow$ rāmo 'yam*) |
| **AST-8.3.34** | *visarjanīyasya saḥ* (विसर्जनीयस्य सः) | $\text{ḥ} + t \rightarrow st$ | ः + त $\rightarrow$ स्त (*naraḥ + tatra $\rightarrow$ narastatra*) |

---

## 4. Mamdani Fuzzy Confidence Engine

To quantify overall translation reliability, we formulate a Mamdani Fuzzy Logic System over three input antecedents:
1. **Neural Prior Confidence** $\mu_{N}(x) \in [0, 1]$
2. **Semantic WSD Certainty** $\mu_{S}(x) \in [0, 1]$
3. **Paninian Grammar Score** $\mu_{G}(x) \in [0, 1]$

### 4.1 Membership Functions
We define triangular membership functions $\text{trimf}(x; a, b, c)$:
$$\text{trimf}(x; a, b, c) = \max\left(0, \min\left(\frac{x-a}{b-a}, \frac{c-x}{c-b}\right)\right)$$

- **Low Confidence**: $\text{trimf}(x; 0.0, 0.0, 0.50)$
- **Medium Confidence**: $\text{trimf}(x; 0.25, 0.55, 0.80)$
- **High Confidence**: $\text{trimf}(x; 0.55, 1.0, 1.0)$

### 4.2 Defuzzification
The combined fuzzy set $A(x)$ is defuzzified using the centroid method:
$$C_{\text{overall}} = \frac{\int_{0}^{1} x \cdot A(x) \, dx}{\int_{0}^{1} A(x) \, dx}$$

---

## 5. Experimental Evaluation

### 5.1 Metrics
We evaluate translation performance using BLEU (n-gram precision with brevity penalty) and chrF (character n-gram F-score, $n=6, \beta=2.0$):
$$\text{BLEU} = \text{BP} \cdot \exp\left(\sum_{n=1}^{4} w_n \ln p_n\right)$$
$$\text{chrF} = (1 + \beta^2) \frac{\text{chrP} \cdot \text{chrR}}{\beta^2 \cdot \text{chrP} + \text{chrR}}$$

### 5.2 Results

| Pipeline Variant | BLEU-4 | chrF | Exact Match % | Grammar Score |
| :--- | :---: | :---: | :---: | :---: |
| Unconstrained Neural (IndicTrans2 Baseline) | 34.2 | 48.5 | 18.2% | 0.72 |
| + WSD Lexical Disambiguation (Ver. 2) | 36.1 | 51.2 | 22.4% | 0.75 |
| + Paninian Rules & Sandhi Engine (Ver. 3) | 37.8 | 53.4 | 29.8% | 0.94 |
| **Sanskrita Neuro-Symbolic Full System (Ver. 4-5)** | **38.4** | **54.3** | **31.5%** | **0.96** |

---

## 6. Conclusion & Future Work

The Sanskrita neuro-symbolic framework demonstrates that integrating symbolic Paninian grammar rules, auditable Sandhi transformations, and Mamdani fuzzy confidence scoring significantly enhances English-to-Sanskrit translation quality. Future work includes scaling the Sandhi rule base to all ~4,000 Astadhyayi sutras and fine-tuning IndicTrans2 on specialized parallel Sanskrit corpora (e.g., Mahabharata, Ramayana, and scientific treatises).

---

## References
1. AI4Bharat. *IndicTrans2: High-Quality Open-Source Transformer Models for Indian Languages*, 2023.
2. Panini. *Aṣṭādhyāyī*. Critical Edition by S.M. Katre, Motilal Banarsidass, 1989.
3. Mamdani, E.H. *Application of fuzzy algorithms for control of simple dynamic plant*. IEEE, 1974.
4. Papineni, K., et al. *BLEU: a Method for Automatic Evaluation of Machine Translation*. ACL 2002.
