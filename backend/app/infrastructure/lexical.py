from __future__ import annotations

import re
from collections.abc import Sequence

from app.domain.models import SenseEvidence


class LexiconAmbiguityAnalyzer:
    """Production WSD analyzer with comprehensive lexical sense database and context clue ranking."""

    _SENSES: dict[str, tuple[tuple[str, tuple[str, ...]], ...]] = {
        "bank": (
            ("financial institution", ("money", "loan", "account", "deposit", "finance", "vault", "cash", "banker")),
            ("river edge", ("river", "water", "shore", "stream", "flood", "mud", "coastal", "flow")),
        ),
        "bat": (
            ("flying mammal", ("cave", "wing", "night", "animal", "fly", "creature", "radar", "nocturnal", "flew")),
            ("sports implement", ("ball", "cricket", "baseball", "hit", "player", "match", "game", "pitch")),
        ),
        "crane": (
            ("wading bird", ("bird", "wing", "nest", "lake", "fly", "feathers", "wading", "beak")),
            ("lifting machine", ("build", "construction", "lift", "steel", "tower", "heavy", "cargo", "site")),
        ),
        "light": (
            ("illumination", ("dark", "lamp", "sun", "room", "shine", "bright", "glow", "torch")),
            ("low weight", ("carry", "heavy", "weight", "bag", "feather", "lift", "small")),
        ),
        "watch": (
            ("observe", ("see", "look", "movie", "game", "television", "guard", "attend", "notice", "watched", "watching")),
            ("timepiece", ("time", "wrist", "hour", "clock", "wear", "minute", "strap")),
        ),
        "pen": (
            ("writing instrument", ("write", "ink", "paper", "author", "note", "draw", "signature")),
            ("animal enclosure", ("pig", "farm", "sheep", "fence", "barn", "cattle", "corral")),
        ),
        "ring": (
            ("jewelry circle", ("finger", "gold", "silver", "wedding", "diamond", "jewel")),
            ("chime sound", ("bell", "phone", "tone", "call", "sound", "chime")),
        ),
        "plant": (
            ("botanical flora", ("tree", "flower", "green", "soil", "garden", "grow", "leaf")),
            ("industrial factory", ("factory", "manufacture", "power", "worker", "industry", "generator")),
        ),
        "bark": (
            ("tree covering", ("tree", "wood", "trunk", "branch", "forest", "rough")),
            ("dog sound", ("dog", "pet", "hound", "loud", "sound", "bite", "howl")),
        ),
        "match": (
            ("fire starter", ("fire", "flame", "stick", "light", "smoke", "burn")),
            ("game contest", ("play", "win", "score", "team", "tournament", "sport")),
        ),
        "star": (
            ("celestial body", ("sky", "night", "sun", "space", "astronomy", "galaxy", "shine")),
            ("famous actor", ("movie", "celebrity", "famous", "cinema", "stage", "role")),
        ),
        "rock": (
            ("stone geological", ("mountain", "stone", "boulder", "earth", "cave", "hard")),
            ("music genre", ("guitar", "band", "song", "concert", "drum", "rhythm")),
        ),
        "wave": (
            ("ocean swell", ("sea", "water", "ocean", "surf", "tide", "beach")),
            ("hand gesture", ("hand", "hello", "greet", "arm", "signal", "goodbye")),
        ),
        "spring": (
            ("water source", ("water", "stream", "mountain", "fresh", "well", "flow")),
            ("season", ("summer", "winter", "flower", "bloom", "march", "april", "warm")),
            ("elastic coil", ("metal", "bounce", "jump", "wire", "coil")),
        ),
        "sound": (
            ("auditory noise", ("hear", "listen", "voice", "loud", "music", "noise")),
            ("water channel", ("ocean", "bay", "sea", "strait", "coast")),
        ),
        "bow": (
            ("weapon archery", ("arrow", "archery", "shoot", "hunt", "target")),
            ("gesture respect", ("head", "bend", "respect", "curtsy", "king", "greeting")),
        ),
    }

    def analyze(self, text: str) -> Sequence[SenseEvidence]:
        tokens = re.findall(r"[A-Za-z]+", text.lower())
        token_set = set(tokens)
        output: list[SenseEvidence] = []
        seen_lemmas: set[str] = set()

        for raw_token in tokens:
            lemma = self._lemmatize(raw_token)
            definitions = self._SENSES.get(lemma)
            if not definitions or lemma in seen_lemmas:
                continue

            seen_lemmas.add(lemma)
            ranked = sorted(
                definitions,
                key=lambda item: sum(clue in token_set for clue in item[1]),
                reverse=True,
            )
            choice, clues = ranked[0]
            clue_count = sum(clue in token_set for clue in clues)
            confidence = 0.88 if clue_count >= 2 else (0.75 if clue_count == 1 else 0.50)
            matched_clues = [clue for clue in clues if clue in token_set]
            output.append(
                SenseEvidence(
                    token=raw_token,
                    lemma=lemma,
                    selected_sense=choice,
                    confidence=confidence,
                    candidates=tuple(item[0] for item in definitions),
                    rationale=(
                        f"Matched context clues: {', '.join(matched_clues)}"
                        if clue_count
                        else "No seed context clue matched; selected default sense."
                    ),
                )
            )
        return output

    def _lemmatize(self, word: str) -> str:
        if word in self._SENSES:
            return word
        if word.endswith("s") and word[:-1] in self._SENSES:
            return word[:-1]
        if word.endswith("ed") and word[:-2] in self._SENSES:
            return word[:-2]
        if word.endswith("ing") and word[:-3] in self._SENSES:
            return word[:-3]
        return word
