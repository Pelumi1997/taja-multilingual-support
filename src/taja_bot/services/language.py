from __future__ import annotations

import re
import unicodedata

from taja_bot.models import LanguageCode, LanguageOption


LANGUAGE_OPTIONS = [
    LanguageOption(code=LanguageCode.ENGLISH, name="English", native_name="English", menu_number=1),
    LanguageOption(code=LanguageCode.HAUSA, name="Hausa", native_name="Hausa", menu_number=2),
    LanguageOption(code=LanguageCode.IGBO, name="Igbo", native_name="Igbo", menu_number=3),
    LanguageOption(code=LanguageCode.PIDGIN, name="Nigerian Pidgin", native_name="Naija Pidgin", menu_number=4),
    LanguageOption(code=LanguageCode.YORUBA, name="Yoruba", native_name="Yorùbá", menu_number=5),
]

MENU_SELECTIONS = {str(option.menu_number): option.code for option in LANGUAGE_OPTIONS}
ALIASES: dict[str, LanguageCode] = {
    "english": LanguageCode.ENGLISH,
    "en": LanguageCode.ENGLISH,
    "hausa": LanguageCode.HAUSA,
    "ha": LanguageCode.HAUSA,
    "igbo": LanguageCode.IGBO,
    "ig": LanguageCode.IGBO,
    "pidgin": LanguageCode.PIDGIN,
    "nigerian pidgin": LanguageCode.PIDGIN,
    "naija pidgin": LanguageCode.PIDGIN,
    "pcm": LanguageCode.PIDGIN,
    "yoruba": LanguageCode.YORUBA,
    "yorùbá": LanguageCode.YORUBA,
    "yo": LanguageCode.YORUBA,
}

LANGUAGE_HINTS: dict[LanguageCode, dict[str, int]] = {
    LanguageCode.ENGLISH: {
        "what is": 3, "how long": 1, "how do i": 3, "where can i": 3,
        "why is": 3, "can i": 2, "could you": 3, "does taja": 3,
        "i want to": 3, "please": 1, "transfer": 1, "account": 1,
        "money": 1, "send": 1, "receive": 1,
    },
    LanguageCode.PIDGIN: {
        "wetin": 4, "abeg": 4, "una": 3, "wahala": 3, "dey": 2,
        "no be": 3, "how far": 3, "make we": 3, "make i": 3,
        "abi": 2, "sef": 2, "fit": 1, "go take": 4, "i wan": 3, "e dey": 3,
    },
    LanguageCode.HAUSA: {
        "sannu": 4, "nagode": 4, "kudi": 4, "don allah": 4,
        "ta yaya": 4, "ina so": 3, "ina jin": 3, "aika": 3,
        "asusun": 3, "nawa": 3, "yaya": 2, "zan": 2, "ake": 1,
        "ina": 1, "me ka ce": 4, "me kake nufi": 4,
        "sake fada": 4, "ban gane ba": 4,
    },
    LanguageCode.IGBO: {
        "kedu": 4, "biko": 4, "zipu": 4, "akauntu": 4, "kwuo": 4,
        "gwa m": 3, "anyi": 3, "oru": 3, "otutu": 3, "gini": 2,
        "ego": 2, "gini ka kwuru": 4, "gini ka na-ekwu": 4,
        "kwuo ya ozo": 4,
    },
    LanguageCode.YORUBA: {
        "bawo": 4, "jowo": 4, "mo fe": 4, "fi ranse": 4,
        "akoole": 3, "lati": 2, "owo": 2, "se": 1,
        "kini o so": 4, "kini o tumo si": 4,
        "so e lekan si": 4, "ko ye mi": 4,
    },
}

NATIVE_SWITCH_PATTERNS: dict[LanguageCode, tuple[str, ...]] = {
    LanguageCode.ENGLISH: (
        r"(?<!\w)english\s+(?:please|pls|abeg)(?!\w)",
        r"(?<!\w)i\s+(?:only\s+)?(?:understand|speak|prefer|want)\s+english(?:\s+only)?(?!\w)",
    ),
    LanguageCode.PIDGIN: (
        r"(?<!\w)na\s+(?:nigerian\s+)?pidgin(?:\s+i\s+(?:understand|sabi))?(?!\w)",
        r"(?<!\w)abeg\s+(?:make\s+we\s+)?(?:talk|yarn|speak)\s+(?:for\s+)?(?:nigerian\s+)?pidgin(?!\w)",
        r"(?<!\w)make\s+we\s+(?:talk|yarn)\s+(?:for\s+)?(?:nigerian\s+)?pidgin(?!\w)",
    ),
    LanguageCode.HAUSA: (
        r"(?<!\w)ina\s+jin\s+hausa(?!\w)",
        r"(?<!\w)yi\s+magana\s+da\s+hausa(?!\w)",
        r"(?<!\w)hausa\s+nake\s+so(?!\w)",
        r"(?<!\w)ina\s+so\s+hausa(?!\w)",
    ),
    LanguageCode.IGBO: (
        r"(?<!\w)biko\s+(?:gwa|kwuo)(?:\s+m)?\s+(?:na|n')?\s*igbo(?!\w)",
        r"(?<!\w)(?:gwa|kwuo)(?:\s+m)?\s+(?:na|n')?\s*igbo(?!\w)",
        r"(?<!\w)igbo\s+ka\s+m\s+choro(?!\w)",
    ),
    LanguageCode.YORUBA: (
        r"(?<!\w)ba\s*mi\s+soro\s+ni\s+yoruba(?!\w)",
        r"(?<!\w)mo\s+ye\s+yoruba(?!\w)",
        r"(?<!\w)lo\s+ede\s+yoruba(?!\w)",
        r"(?<!\w)yoruba\s+ni\s+mo\s+fe(?!\w)",
    ),
}

CLARIFICATION_PATTERNS: tuple[str, ...] = (
    r"(?<!\w)what\s+did\s+you\s+say(?!\w)",
    r"(?<!\w)what\s+do\s+you\s+mean(?!\w)",
    r"(?<!\w)say\s+that\s+again(?!\w)",
    r"(?<!\w)repeat\s+that(?!\w)",
    r"(?<!\w)i\s+don'?t\s+understand(?!\w)",
    r"(?<!\w)wetin\s+(?:you\s+)?talk(?!\w)",
    r"(?<!\w)wetin\s+(?:you\s+)?mean(?!\w)",
    r"(?<!\w)abeg\s+repeat(?!\w)",
    r"(?<!\w)talk\s+am\s+again(?!\w)",
    r"(?<!\w)i\s+no\s+understand(?!\w)",
    r"(?<!\w)me\s+ka\s+ce(?!\w)",
    r"(?<!\w)me\s+kake\s+nufi(?!\w)",
    r"(?<!\w)sake\s+fada(?!\w)",
    r"(?<!\w)ban\s+gane\s+ba(?!\w)",
    r"(?<!\w)gini\s+ka\s+kwuru(?!\w)",
    r"(?<!\w)gini\s+ka\s+na\s+ekwu(?!\w)",
    r"(?<!\w)kwuo\s+ya\s+ozo(?!\w)",
    r"(?<!\w)kini\s+o\s+so(?!\w)",
    r"(?<!\w)kini\s+o\s+tumo\s+si(?!\w)",
    r"(?<!\w)so\s+e\s+lekan\s+si(?!\w)",
    r"(?<!\w)ko\s+ye\s+mi(?!\w)",
)


class LanguageService:
    """Resolve explicit selections and perform conservative language detection."""

    @staticmethod
    def normalise(value: str) -> str:
        value = unicodedata.normalize("NFKC", value).casefold().strip()
        value = value.replace("’", "'").replace("`", "'")
        return re.sub(r"\s+", " ", value)

    @classmethod
    def _fold(cls, value: str) -> str:
        value = unicodedata.normalize("NFKD", cls.normalise(value))
        return "".join(ch for ch in value if not unicodedata.combining(ch))

    @classmethod
    def _contains_phrase(cls, text: str, phrase: str) -> bool:
        text = cls._fold(text)
        phrase = cls._fold(phrase)
        escaped = re.escape(phrase).replace(r"\ ", r"\s+")
        return re.search(rf"(?<!\w){escaped}(?!\w)", text) is not None

    def parse_selection(
        self,
        value: str,
        *,
        allow_menu_numbers: bool = True,
    ) -> LanguageCode | None:
        normalised = self.normalise(value)
        folded = self._fold(value)

        if allow_menu_numbers:
            direct = MENU_SELECTIONS.get(normalised)
            if direct is not None:
                return direct

        direct = ALIASES.get(normalised) or ALIASES.get(folded)
        if direct is not None:
            return direct

        for alias, language in ALIASES.items():
            alias_pattern = re.escape(self._fold(alias))
            patterns = (
                rf"(?<!\w)(?:switch|change|go|move)(?:\s+(?:the\s+)?language)?\s+(?:back\s+)?to\s+{alias_pattern}(?!\w)",
                rf"(?<!\w)(?:use|speak|talk|reply|answer|respond|continue)(?:\s+to\s+me)?(?:\s+in)?\s+{alias_pattern}(?!\w)",
                rf"(?<!\w)(?:i|we)\s+(?:only\s+)?(?:understand|speak|prefer|want)\s+{alias_pattern}(?:\s+only)?(?!\w)",
                rf"(?<!\w)na\s+{alias_pattern}\s+i\s+(?:understand|sabi)(?!\w)",
                rf"(?<!\w){alias_pattern}\s+(?:please|pls|abeg)(?!\w)",
            )
            if any(re.search(pattern, folded) for pattern in patterns):
                return language

        for language, patterns in NATIVE_SWITCH_PATTERNS.items():
            if any(re.search(pattern, folded) for pattern in patterns):
                return language

        return None

    def _scores(self, message: str) -> dict[LanguageCode, int]:
        scores = {language: 0 for language in LANGUAGE_HINTS}
        for language, hints in LANGUAGE_HINTS.items():
            for hint, weight in hints.items():
                if self._contains_phrase(message, hint):
                    scores[language] += weight
        return scores

    def detect_with_score(self, message: str) -> tuple[LanguageCode | None, int]:
        ranked = sorted(
            self._scores(message).items(),
            key=lambda item: item[1],
            reverse=True,
        )
        best_language, best_score = ranked[0]
        second_score = ranked[1][1] if len(ranked) > 1 else 0

        if best_score < 3 or best_score == second_score:
            return None, best_score

        return best_language, best_score

    def detect(self, message: str) -> LanguageCode:
        detected, _ = self.detect_with_score(message)
        return detected or LanguageCode.ENGLISH

    def resolve(
        self,
        *,
        explicit: LanguageCode | None,
        message: str,
        stored: LanguageCode | None,
    ) -> LanguageCode:
        if explicit is not None:
            return explicit

        selected = self.parse_selection(
            message,
            allow_menu_numbers=stored is None,
        )
        if selected is not None:
            return selected

        detected, score = self.detect_with_score(message)

        if stored is not None:
            if detected is not None and detected != stored and score >= 4:
                return detected
            return stored

        return detected or LanguageCode.ENGLISH

    def is_clarification_request(self, message: str) -> bool:
        folded = self._fold(message)
        return any(
            re.search(pattern, folded)
            for pattern in CLARIFICATION_PATTERNS
        )

    @staticmethod
    def options() -> list[LanguageOption]:
        return LANGUAGE_OPTIONS.copy()
