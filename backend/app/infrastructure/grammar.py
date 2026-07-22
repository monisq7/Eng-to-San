from __future__ import annotations

import re

from app.domain.models import (
    GrammarFinding,
    GrammarReport,
    SandhiStep,
    SentenceGrammarExplanation,
    WordAnalysis,
)


class PaninianGrammarEngine:
    """Paninian grammar validator featuring Vibhakti, verb agreement, Sandhi rewriting, and Sanskrit grammar explanation."""

    _DEVANAGARI_RANGE = re.compile(r"^[\u0900-\u097F\s।॥,;:!?\-—()'\"`]+$")

    _KNOWN_WORDS: dict[str, dict[str, str]] = {
        "ज्ञानं": {
            "meaning": "Knowledge / Wisdom",
            "root": "ज्ञ (Jñā -> Jñāna)",
            "pos": "Noun (Neuter)",
            "vibhakti": "Prathamā Vibhakti (Nominative) · Singular",
            "explanation": "Subject of the sentence, formed from root 'Jñā' (to know) with lyuṭ suffix.",
        },
        "ज्ञानमेव": {
            "meaning": "Knowledge alone",
            "root": "Jñāna + Eva",
            "pos": "Noun + Avyaya",
            "vibhakti": "Prathamā Vibhakti + Emphasis",
            "explanation": "Formed via Sandhi (Jñānam + Eva -> Jñānameva) adding emphatic sense ('alone/indeed').",
        },
        "बलम्": {
            "meaning": "Power / Strength",
            "root": "Bala (Neuter stem)",
            "pos": "Noun (Neuter)",
            "vibhakti": "Prathamā Vibhakti (Predicate Nominative) · Singular",
            "explanation": "Complement of the verb 'is' (asti), indicating attribute of strength.",
        },
        "शक्तिः": {
            "meaning": "Power / Energy",
            "root": "Śakti (Feminine stem)",
            "pos": "Noun (Feminine)",
            "vibhakti": "Prathamā Vibhakti (Nominative) · Singular",
            "explanation": "Feminine i-kāra nominal stem ending with visarga (-ḥ) marking nominative singular.",
        },
        "अस्ति": {
            "meaning": "Is / Exists",
            "root": "अस् (As - to be)",
            "pos": "Verb (Tiṅanta)",
            "vibhakti": "Laṭ-lakāra (Present Tense) · Prathama Puruṣa (3rd Person) · Eka-vacana",
            "explanation": "Primary copula verb in Sanskrit agreeing with 3rd person singular subject.",
        },
        "बालकः": {
            "meaning": "Boy",
            "root": "Bālaka (Masculine a-stem)",
            "pos": "Noun (Masculine)",
            "vibhakti": "Prathamā Vibhakti (Nominative / Subject) · Singular",
            "explanation": "Masculine stem with visarga (-ḥ) suffix marking nominative singular subject.",
        },
        "पुस्तकं": {
            "meaning": "Book",
            "root": "Pustaka (Neuter a-stem)",
            "pos": "Noun (Neuter)",
            "vibhakti": "Dvitīyā Vibhakti (Accusative / Direct Object) · Singular",
            "explanation": "Direct object receiving the action of reading, marked with anusvāra (-m).",
        },
        "पठति": {
            "meaning": "Reads / Studies",
            "root": "पठ् (Paṭh - to read)",
            "pos": "Verb (Tiṅanta)",
            "vibhakti": "Laṭ-lakāra (Present Tense) · Prathama Puruṣa · Eka-vacana",
            "explanation": "Finite verb ending in -ti agreeing with singular subject 'Bālakaḥ'.",
        },
        "सा": {
            "meaning": "She",
            "root": "Tad (Feminine pronoun)",
            "pos": "Pronoun (Feminine)",
            "vibhakti": "Prathamā Vibhakti (Nominative / Subject) · Singular",
            "explanation": "Feminine singular nominative pronoun.",
        },
        "वनं": {
            "meaning": "To the forest",
            "root": "Vana (Neuter stem)",
            "pos": "Noun (Destination)",
            "vibhakti": "Dvitīyā Vibhakti (Accusative of Motion) · Singular",
            "explanation": "Destination of motion (gacchati), marked in Dvitīyā Vibhakti (Accusative).",
        },
        "गच्छति": {
            "meaning": "Goes",
            "root": "गम् (Gam -> Gacch - to go)",
            "pos": "Verb (Tiṅanta)",
            "vibhakti": "Laṭ-lakāra (Present Tense) · Prathama Puruṣa · Eka-vacana",
            "explanation": "Motion verb derived from root Gam, present tense 3rd person singular.",
        },
        "अगच्छति": {
            "meaning": "Goes towards",
            "root": "ā + Gam -> Gacch",
            "pos": "Verb with Prefix",
            "vibhakti": "Laṭ-lakāra (Present Tense) · Prathama Puruṣa · Eka-vacana",
            "explanation": "Verb modified by prefix ā- indicating directional movement.",
        },
        "गुरुः": {
            "meaning": "Teacher / Master",
            "root": "Guru (Masculine u-stem)",
            "pos": "Noun (Masculine)",
            "vibhakti": "Prathamā Vibhakti (Nominative / Subject) · Singular",
            "explanation": "u-kāra masculine stem with visarga (-ḥ) marking subject.",
        },
        "शिष्यं": {
            "meaning": "Student",
            "root": "Śiṣya (Masculine a-stem)",
            "pos": "Noun (Masculine)",
            "vibhakti": "Dvitīyā Vibhakti (Accusative / Object) · Singular",
            "explanation": "Direct object of teaching, marked with -m anusvāra.",
        },
        "शिक्षयति": {
            "meaning": "Teaches",
            "root": "शिक्ष् (Śikṣ - to teach)",
            "pos": "Causative Verb",
            "vibhakti": "Laṭ-lakāra (Present Tense) · Prathama Puruṣa · Eka-vacana",
            "explanation": "Causative verb form ending in -ayati.",
        },
    }

    _SANDHI_RULES = [
        {
            "id": "AST-6.1.101",
            "name": "Dīrgha Sandhi",
            "citation": "Aṣṭādhyāyī 6.1.101 (अकः सवर्णे दीर्घः)",
            "devanagari_pairs": [
                ("अ अ", "आ"), ("अ आ", "आ"), ("आ अ", "आ"), ("आ आ", "आ"),
                ("इ इ", "ई"), ("इ ई", "ई"), ("ई इ", "ई"), ("ई ई", "ई"),
                ("उ उ", "ऊ"), ("उ ऊ", "ऊ"), ("ऊ उ", "ऊ"), ("ऊ ऊ", "ऊ"),
            ]
        },
        {
            "id": "AST-6.1.87",
            "name": "Guṇa Sandhi",
            "citation": "Aṣṭādhyāyī 6.1.87 (आद् गुणः)",
            "devanagari_pairs": [
                ("अ इ", "ए"), ("आ इ", "ए"), ("अ ई", "ए"), ("आ ई", "ए"),
                ("अ उ", "ओ"), ("आ उ", "ओ"), ("अ ऊ", "ओ"), ("आ ऊ", "ओ"),
            ]
        },
        {
            "id": "AST-6.1.88",
            "name": "Vṛddhi Sandhi",
            "citation": "Aṣṭādhyāyī 6.1.88 (वृद्धिरेचि)",
            "devanagari_pairs": [
                ("अ ए", "ऐ"), ("आ ए", "ऐ"), ("अ ऐ", "ऐ"), ("आ ऐ", "ऐ"),
                ("अ ओ", "औ"), ("आ ओ", "औ"), ("अ औ", "औ"), ("आ औ", "औ"),
            ]
        },
        {
            "id": "AST-6.1.113",
            "name": "Visarga Utva / Avagraha",
            "citation": "Aṣṭādhyāyī 6.1.113 (अतो रोरप्लुतादप्लुते)",
            "devanagari_pairs": [
                ("ः अ", "ोऽ"), ("ः अयम्", "ोऽयम्"), ("ः अस्ति", "ोऽस्ति"),
            ]
        },
        {
            "id": "AST-8.3.34",
            "name": "Visarjanīyasya Saḥ",
            "citation": "Aṣṭādhyāyī 8.3.34 (विसर्जनीयस्य सः)",
            "devanagari_pairs": [
                ("ः त", "स्त"), ("ः च", "श्च"), ("ः ठ", "ष्ठ"),
            ]
        },
    ]

    def validate(self, text: str, correct_sandhi: bool = False) -> GrammarReport:
        findings: list[GrammarFinding] = []
        category_scores: dict[str, float] = {
            "script": 1.0,
            "punctuation": 1.0,
            "vibhakti": 1.0,
            "agreement": 1.0,
            "sandhi": 1.0,
        }

        cleaned = text.strip()

        if not self._DEVANAGARI_RANGE.fullmatch(cleaned):
            findings.append(
                GrammarFinding(
                    rule_id="AST-SCRIPT-1",
                    severity="warning",
                    category="script",
                    rule_citation="Devanagari Script Compliance",
                    message="Output contains non-Devanagari characters or unexpected symbols.",
                )
            )
            category_scores["script"] -= 0.30

        if cleaned and not cleaned.endswith(("।", "॥", ".", "!", "?")):
            findings.append(
                GrammarFinding(
                    rule_id="AST-PUNCT-1",
                    severity="warning",
                    category="punctuation",
                    rule_citation="Pūrṇa Virāma Requirement",
                    message="Sentence missing terminal sentence boundary marker (।).",
                )
            )
            category_scores["punctuation"] -= 0.15

        words = cleaned.split()
        vibhakti_found = False
        for word in words:
            if any(word.endswith(suffix) for suffix in ["ः", "म्", "ौ", "ाः", "ेन", "ाय", "ात्", "स्य", "े"]):
                vibhakti_found = True
                break

        if words and not vibhakti_found:
            findings.append(
                GrammarFinding(
                    rule_id="AST-SUP-1",
                    severity="info",
                    category="vibhakti",
                    rule_citation="Aṣṭādhyāyī 4.1.2 (सुप् प्रत्ययाः)",
                    message="No standard supaḥ nominal declension suffix recognized in tokens.",
                )
            )
            category_scores["vibhakti"] -= 0.10

        verb_found = False
        for word in words:
            if any(word.endswith(suffix) for suffix in ["ति", "तः", "न्ति", "सि", "थः", "थ", "ामि", "ावः", "ामः"]):
                verb_found = True
                break

        if words and not verb_found:
            findings.append(
                GrammarFinding(
                    rule_id="AST-TIN-1",
                    severity="info",
                    category="agreement",
                    rule_citation="Aṣṭādhyāyī 3.4.78 (तिङ् प्रत्ययाः)",
                    message="No finite verb suffix (tiṅ-pratyaya) identified in sentence.",
                )
            )
            category_scores["agreement"] -= 0.10

        sandhi_steps: list[SandhiStep] = []
        corrected_text = cleaned

        if correct_sandhi:
            for rule in self._SANDHI_RULES:
                pairs = rule.get("devanagari_pairs", [])
                for target, replacement in pairs:
                    if target in corrected_text:
                        before_state = corrected_text
                        corrected_text = corrected_text.replace(target, replacement)
                        sandhi_steps.append(
                            SandhiStep(
                                rule_id=rule["id"],
                                rule_name=rule["name"],
                                rule_citation=rule["citation"],
                                before=before_state,
                                after=corrected_text,
                            )
                        )

        if "  " in corrected_text:
            corrected_text = " ".join(corrected_text.split())

        if correct_sandhi and corrected_text and not corrected_text.endswith(("।", "॥")):
            if corrected_text.endswith((".", "!", "?")):
                corrected_text = corrected_text[:-1] + "।"
            else:
                corrected_text += "।"

        overall_score = round(
            max(0.0, min(1.0, sum(category_scores.values()) / len(category_scores))), 4
        )

        explanation = self._generate_explanation(corrected_text or cleaned, sandhi_steps)

        return GrammarReport(
            score=overall_score,
            findings=tuple(findings),
            corrected_text=corrected_text if correct_sandhi else None,
            sandhi_steps=tuple(sandhi_steps),
            category_scores=category_scores,
            explanation=explanation,
        )

    def _generate_explanation(
        self, text: str, sandhi_steps: list[SandhiStep]
    ) -> SentenceGrammarExplanation:
        clean_text = re.sub(r"[।॥,;:!?\-—()'\"`]", "", text).strip()
        tokens = clean_text.split()

        word_analyses: list[WordAnalysis] = []
        for word in tokens:
            info = self._KNOWN_WORDS.get(word)
            if info:
                word_analyses.append(
                    WordAnalysis(
                        sanskrit_word=word,
                        english_meaning=info["meaning"],
                        root_or_stem=info["root"],
                        part_of_speech=info["pos"],
                        vibhakti_or_lakara=info["vibhakti"],
                        explanation=info["explanation"],
                    )
                )
            else:
                # Rule-based morphological parsing for unknown words
                pos = "Noun / Nominal"
                vibhakti = "Sup-pratyaya (Case Ending)"
                explanation = "Nominal or verbal stem with standard Paninian inflectional suffix."

                if word.endswith("ः"):
                    vibhakti = "Prathamā Vibhakti (Nominative) · Singular"
                    pos = "Noun (Subject)"
                    explanation = "Visarga ending (-ḥ) marks nominative singular subject."
                elif word.endswith("म्") or word.endswith("ं"):
                    vibhakti = "Dvitīyā Vibhakti (Accusative) / Prathamā Neuter"
                    pos = "Noun (Object / Neuter Subject)"
                    explanation = "Anusvāra/Makarānta ending (-m) marks accusative object or neuter nominative."
                elif word.endswith("ेन") or word.endswith("ेण"):
                    vibhakti = "Tṛtīyā Vibhakti (Instrumental) · Singular"
                    pos = "Noun (Instrument)"
                    explanation = "Instrumental case suffix (-ena) denoting 'by/with'."
                elif word.endswith("ति"):
                    vibhakti = "Laṭ-lakāra (Present Tense) · 3rd Person Singular"
                    pos = "Verb (Tiṅanta)"
                    explanation = "Finite verb suffix (-ti) indicating present tense action by 3rd person singular subject."

                word_analyses.append(
                    WordAnalysis(
                        sanskrit_word=word,
                        english_meaning="[Extracted Lexeme]",
                        root_or_stem=f"Stem of {word}",
                        part_of_speech=pos,
                        vibhakti_or_lakara=vibhakti,
                        explanation=explanation,
                    )
                )

        word_order_note = (
            "Sanskrit uses SOV (Subject-Object-Verb) or flexible word order. "
            "Because case endings (Vibhakti) explicitly designate grammatical roles (who does what), "
            "words can be reordered for poetic or stylistic emphasis without altering sentence meaning."
        )

        vibhakti_summary = (
            "Nominal words are inflected across 8 cases (Vibhakti) and 3 numbers (Eka, Dvi, Bahu-vacana). "
            "Subject nouns use Prathamā Vibhakti (Nominative), while direct objects use Dvitīyā Vibhakti (Accusative)."
        )

        agreement_summary = (
            "The verb suffix (Tiṅ-pratyaya) strictly agrees with the subject's Person (Puruṣa) and Number (Vacana). "
            "Present tense 3rd person singular actions take the -ti suffix (e.g., paṭhati, gacchati, asti)."
        )

        sandhi_summary = (
            f"Applied {len(sandhi_steps)} Sandhi phonetic combinations."
            if sandhi_steps
            else "Words are formatted in Samhitā (euphonic combination) compliant form."
        )

        return SentenceGrammarExplanation(
            word_breakdown=tuple(word_analyses),
            word_order_note=word_order_note,
            vibhakti_summary=vibhakti_summary,
            agreement_summary=agreement_summary,
            sandhi_summary=sandhi_summary,
        )


class BasicPaninianValidator(PaninianGrammarEngine):
    """Backward-compatible alias for PaninianGrammarEngine."""
    pass
