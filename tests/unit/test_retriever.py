import pytest

from app.config import FAQ_PATH, TOP_K
from app.faq_loader import load_faqs
from app.retriever import Retriever

FAQS = load_faqs(FAQ_PATH)


@pytest.fixture(scope="module")
def retriever():
    return Retriever(FAQS)


def ids(matches):
    return [match.faq.id for match in matches]


@pytest.mark.parametrize("faq", FAQS, ids=lambda faq: faq.id)
def test_exact_question_ranks_its_own_faq_first(retriever, faq):
    assert ids(retriever.retrieve(faq.question))[0] == faq.id


@pytest.mark.parametrize(
    "question, expected_id",
    [
        # Reworded
        ("when will i get my money back", "REF-01"),
        ("which account does my refund go to", "REF-02"),
        ("upi failed but money got deducted", "UPI-01"),
        ("my payment is stuck", "UPI-02"),
        ("how to dispute a payment", "CHB-02"),
        ("what does chargeback mean", "CHB-01"),
        ("someone asked me for my otp", "SEC-01"),
        ("my account was hacked", "SEC-02"),
        # Typos
        ("paymnt faild money deductd", "UPI-01"),
        # Hinglish
        ("refnd kab milega", "REF-01"),
        ("wallet limit kitna hai", "WAL-01"),
    ],
)
def test_right_faq_is_in_the_results(retriever, question, expected_id):
    assert expected_id in ids(retriever.retrieve(question))


@pytest.mark.parametrize(
    "question, expected_id",
    [
        ("how long does a refund take", "REF-01"),
        ("how long does kyc take", "KYC-02"),
        ("how long does a chargeback take", "CHB-03"),
    ],
)
def test_similar_how_long_questions_are_not_mixed_up(retriever, question, expected_id):
    assert ids(retriever.retrieve(question))[0] == expected_id


@pytest.mark.parametrize("question", ["Write me a poem", "Tell me a joke", "xyzzy", "", "   "])
def test_unrelated_question_returns_nothing(retriever, question):
    assert retriever.retrieve(question) == []


def test_known_limit_unknown_topic_can_pass_the_threshold(retriever):
    """International transfers are not in the FAQs, but the wording overlaps with
    WAL-02, so context is still returned. The threshold cannot catch this: the
    LLM must say it doesn't know. The "unknown" evaluation cases will check that.
    """
    assert ids(retriever.retrieve("Can I send money to the USA?"))[0] == "WAL-02"


def test_results_are_limited_and_sorted_best_first(retriever):
    scores = [match.score for match in retriever.retrieve("refund")]

    assert len(scores) == TOP_K
    assert scores == sorted(scores, reverse=True)


def test_threshold_and_top_k_are_configurable():
    assert Retriever(FAQS, min_score=0.99).retrieve("refund status") == []
    assert len(Retriever(FAQS, top_k=1).retrieve("refund status")) == 1
