from __future__ import annotations

import math
from collections import Counter

from app.domain.models import EvaluationResult


class TranslationEvaluator:
    """Computes BLEU, chrF, length ratio, and exact match evaluation metrics."""

    def evaluate(self, candidate: str, reference: str) -> EvaluationResult:
        cand_norm = candidate.strip()
        ref_norm = reference.strip()

        exact_match = cand_norm == ref_norm

        cand_tokens = cand_norm.split()
        ref_tokens = ref_norm.split()

        len_cand = len(cand_tokens)
        len_ref = len(ref_tokens)

        length_ratio = round(len_cand / len_ref, 4) if len_ref > 0 else 0.0

        # Calculate BLEU with dynamic max n-gram order for short sentences
        bleu_score, precision_scores = self._compute_bleu(cand_tokens, ref_tokens)

        # Calculate chrF
        chrf_score = self._compute_chrf(cand_norm, ref_norm)

        return EvaluationResult(
            bleu_score=round(bleu_score, 4),
            chrf_score=round(chrf_score, 4),
            length_ratio=length_ratio,
            exact_match=exact_match,
            details={
                "candidate_tokens": len_cand,
                "reference_tokens": len_ref,
                "precisions": precision_scores,
                "brevity_penalty": round(math.exp(min(0, 1 - len_ref / len_cand)), 4) if len_cand > 0 else 0.0,
            },
        )

    def _compute_bleu(self, cand: list[str], ref: list[str]) -> tuple[float, list[float]]:
        if not cand or not ref:
            return 0.0, [0.0, 0.0, 0.0, 0.0]

        max_n = min(4, len(cand), len(ref))
        if max_n == 0:
            return 0.0, [0.0, 0.0, 0.0, 0.0]

        precisions: list[float] = []
        for n in range(1, max_n + 1):
            cand_ngrams = [tuple(cand[i : i + n]) for i in range(len(cand) - n + 1)]
            ref_ngrams = [tuple(ref[i : i + n]) for i in range(len(ref) - n + 1)]

            if not cand_ngrams:
                precisions.append(0.0)
                continue

            cand_counts = Counter(cand_ngrams)
            ref_counts = Counter(ref_ngrams)

            clipped_counts = {gram: min(count, ref_counts[gram]) for gram, count in cand_counts.items()}
            prec = sum(clipped_counts.values()) / len(cand_ngrams)
            precisions.append(prec)

        # Pad precisions list up to 4 for reporting
        reported_precisions = [round(p * 100.0, 2) for p in precisions] + [0.0] * (4 - len(precisions))

        # Brevity penalty
        c = len(cand)
        r = len(ref)
        bp = math.exp(1 - r / c) if c < r else 1.0

        smooth_p = [p if p > 0 else 0.01 for p in precisions]
        log_sum = sum(math.log(p) for p in smooth_p) / len(smooth_p)
        bleu = bp * math.exp(log_sum) * 100.0

        return bleu, reported_precisions

    def _compute_chrf(self, cand: str, ref: str, n: int = 6, beta: float = 2.0) -> float:
        if not cand or not ref:
            return 0.0

        cand_chars = list(cand.replace(" ", ""))
        ref_chars = list(ref.replace(" ", ""))

        total_prec = 0.0
        total_rec = 0.0

        max_ngram = min(n, len(cand_chars), len(ref_chars))
        if max_ngram == 0:
            return 0.0

        for i in range(1, max_ngram + 1):
            cand_ngrams = Counter([tuple(cand_chars[j : j + i]) for j in range(len(cand_chars) - i + 1)])
            ref_ngrams = Counter([tuple(ref_chars[j : j + i]) for j in range(len(ref_chars) - i + 1)])

            overlap = sum(min(count, ref_ngrams[gram]) for gram, count in cand_ngrams.items())

            prec = overlap / sum(cand_ngrams.values()) if cand_ngrams else 0.0
            rec = overlap / sum(ref_ngrams.values()) if ref_ngrams else 0.0

            total_prec += prec
            total_rec += rec

        avg_prec = total_prec / max_ngram
        avg_rec = total_rec / max_ngram

        if avg_prec + avg_rec == 0:
            return 0.0

        beta_sq = beta ** 2
        chrf = (1 + beta_sq) * (avg_prec * avg_rec) / (beta_sq * avg_prec + avg_rec) * 100.0
        return chrf
