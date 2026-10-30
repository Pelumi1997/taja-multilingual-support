"""Regressions for financial-security classification and human-review routing.

Tests a missed-classifier path deliberately: the application should still route
high-signal unauthorised transactions as fraud_security / critical.
"""
import asyncio
from types import SimpleNamespace

import pytest

from taja_bot.models import ChatRequest, EscalationPriority, Intent
from taja_bot.services.chat import ChatService, reports_suspected_unauthorised_activity
from taja_bot.services.language import LanguageService


class MemorySessions:
    def __init__(self):
        self.language = None
    async def get_language(self, session_id):
        return self.language
    async def set_language(self, session_id, language):
        self.language = language
    async def clear(self, session_id):
        self.language = None


class SafeReplyFAQs:
    def text(self, key, language):
        if key == 'fraud_reply':
            return 'Contact Taja support urgently at {support_url}; do not share OTPs.'
        if key == 'case_reference':
            return 'Case reference: {case_reference}.'
        return 'Other message.'
    def match(self, message, language):
        return SimpleNamespace(score=0.99, faq={'id': 'transfer-speed'})
    def sources(self, faq):
        return []
    def answer(self, faq, language):
        return 'Normal approved FAQ.'
    def menu(self, language):
        return 'Menu'
    def language_menu(self):
        return 'Language menu'


class MissedSafetyClassifier:
    """Simulates the failure in the screenshot (safety misses the fraud intent)."""
    def classify(self, message, language):
        return SimpleNamespace(
            intent=Intent.ROUTINE,
            escalate=False,
            priority=EscalationPriority.NONE,
            redacted_text=message,
        )


class NoAI:
    async def generate(self, **kwargs):
        return SimpleNamespace(text='Normal approved FAQ.', mode='deterministic', used_fallback=False)


def bot_response(message):
    service = ChatService(
        settings=SimpleNamespace(
            pseudonymisation_salt='test-only-do-not-use-in-production',
            support_url='https://www.tajahq.com/',
            min_match_score=0.4,
        ),
        faq_service=SafeReplyFAQs(),
        language_service=LanguageService(),
        safety_service=MissedSafetyClassifier(),
        session_store=MemorySessions(),
        answer_generator=NoAI(),
    )
    return asyncio.run(service.process(ChatRequest(session_id='test-session-security', message=message)))


@pytest.mark.parametrize('message', [
    'I see a transaction on my account that I did not authorise.',
    "I don't recognise this debit on my account.",
    'I did not approve this transfer from my account.',
    'Someone used my card without my permission.',
    'My bank account has been hacked.',
    'I no recognise this debit for my account.',
    'There is an unauthorised charge on my card.',
])
def test_suspected_fraud_is_critical_human_review(message):
    result = bot_response(message)
    assert result.requires_human is True
    assert result.intent == Intent.FRAUD_SECURITY
    assert result.escalation_priority == EscalationPriority.CRITICAL
    assert result.case_reference.startswith('TJA-')
    assert 'OTPs' in result.reply


@pytest.mark.parametrize('message', [
    'How long does a normal transfer take?',
    'How do I authorise a payment?',
    'Please answer in Yoruba',
    'What is a transaction?',
])
def test_routine_or_language_message_not_fraud(message):
    assert not reports_suspected_unauthorised_activity(message)


def test_normal_faq_is_not_escalated():
    result = bot_response('How long does a normal transfer take?')
    assert result.intent == Intent.ROUTINE
    assert result.requires_human is False
