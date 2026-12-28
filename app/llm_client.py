"""The interface every LLM client follows, plus a fake one for tests."""

from typing import Protocol

from app.faq_loader import FAQ


class LLMError(Exception):
    """The LLM could not produce an answer (timeout, bad key, provider down)."""


class LLMClient(Protocol):
    def answer(self, question: str, faqs: list[FAQ]) -> str:
        """Answer the question using only the given FAQs. Raises LLMError on failure."""
        ...


class FakeLLMClient:
    """Predictable replies with no API key, network or cost.

    It repeats the best-matching FAQ, so it tests our code, not answer quality.
    """

    def answer(self, question: str, faqs: list[FAQ]) -> str:
        if not faqs:
            return "[Demo reply] I don't know the answer to that. Please contact FinPay support."
        return f"[Demo reply] {faqs[0].answer}"
