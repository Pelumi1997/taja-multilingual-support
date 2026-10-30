"""Regression tests for Yoruba language-selection inputs.

Run from the Taja repository root: python -m pytest
"""

import asyncio

import pytest

from taja_bot.models import ChatRequest, Intent, LanguageCode
from taja_bot.services.chat import ChatService
from taja_bot.services.language import LanguageService


@pytest.mark.parametrize(
    "message, expected",
    [
        ("bami soro ni yoruba", LanguageCode.YORUBA),
        ("ba mi soro ni yoruba", LanguageCode.YORUBA),
        ("BÁ MI SỌ̀RỌ̀ NÍ YORÙBÁ", LanguageCode.YORUBA),
        ("please answer in Yoruba", LanguageCode.YORUBA),
        ("abeg make we yarn pidgin", LanguageCode.PIDGIN),
        ("biko gwa m na Igbo", LanguageCode.IGBO),
        ("yi magana da Hausa", LanguageCode.HAUSA),
        ("please answer in English", LanguageCode.ENGLISH),
    ],
)
def test_language_selection(message, expected):
    assert LanguageService().parse_selection(message) == expected


def test_fraud_message_not_misread_as_language_instruction():
    assert LanguageService().parse_selection("I see a transaction that is not mine") is None


class _FakeSessions:
    def __init__(self, initial_language=None):
        self.language = initial_language

    async def get_language(self, session_id):
        return self.language

    async def set_language(self, session_id, language):
        self.language = language

    async def clear(self, session_id):
        self.language = None


class _FakeFAQs:
    def text(self, key, language):
        assert key == "language_confirmed"
        return "Language selected"

    def menu(self, language):
        return "Available FAQs"


class _ForbiddenSafety:
    def classify(self, *_args, **_kwargs):
        raise AssertionError("Language request must not reach safety classification")


@pytest.mark.parametrize("previous_language", [None, LanguageCode.YORUBA])
def test_yoruba_request_does_not_escalate(previous_language):
    session = _FakeSessions(previous_language)
    service = ChatService(
        settings=None,
        faq_service=_FakeFAQs(),
        language_service=LanguageService(),
        safety_service=_ForbiddenSafety(),
        session_store=session,
        answer_generator=None,
    )
    result = asyncio.run(service.process(ChatRequest(
        session_id="regression-yoruba",
        message="bami soro ni yoruba",
    )))
    assert result.language == LanguageCode.YORUBA
    assert result.intent == Intent.MENU
    assert result.requires_human is False
    assert session.language == LanguageCode.YORUBA
