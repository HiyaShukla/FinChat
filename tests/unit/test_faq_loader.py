import json
from collections import Counter

import pytest

from app.config import FAQ_PATH
from app.faq_loader import FAQValidationError, load_faqs


def valid_entry(**changes):
    entry = {
        "id": "REF-01",
        "category": "refunds",
        "question": "How long does a refund take?",
        "answer": "5 to 7 working days.",
        "keywords": ["refund time"],
    }
    return {**entry, **changes}


@pytest.fixture
def write_faqs(tmp_path):
    """Writes test data to a temporary FAQ file and returns its path."""

    def write(content):
        path = tmp_path / "faqs.json"
        path.write_text(content if isinstance(content, str) else json.dumps(content))
        return path

    return write


def test_real_file_has_three_faqs_in_each_of_six_categories():
    counts = Counter(faq.category for faq in load_faqs(FAQ_PATH))

    assert counts == {
        "refunds": 3,
        "failed_upi": 3,
        "kyc": 3,
        "wallet_limits": 3,
        "chargebacks": 3,
        "account_security": 3,
    }


def test_valid_entry_is_loaded(write_faqs):
    [faq] = load_faqs(write_faqs([valid_entry()]))

    assert faq.id == "REF-01"
    assert faq.answer == "5 to 7 working days."
    assert faq.keywords == ("refund time",)


@pytest.mark.parametrize("field", ["id", "category", "question", "answer", "keywords"])
def test_missing_field_is_rejected(write_faqs, field):
    entry = valid_entry()
    del entry[field]

    with pytest.raises(FAQValidationError, match=f"missing field '{field}'"):
        load_faqs(write_faqs([entry]))


@pytest.mark.parametrize("field", ["id", "category", "question", "answer"])
@pytest.mark.parametrize("bad_value", ["", "   ", None, 42])
def test_blank_or_non_text_field_is_rejected(write_faqs, field, bad_value):
    with pytest.raises(FAQValidationError, match=f"'{field}' must be non-empty text"):
        load_faqs(write_faqs([valid_entry(**{field: bad_value})]))


@pytest.mark.parametrize("bad_value", [[], "refund", [""], [42]])
def test_bad_keywords_are_rejected(write_faqs, bad_value):
    with pytest.raises(FAQValidationError, match="'keywords' must be"):
        load_faqs(write_faqs([valid_entry(keywords=bad_value)]))


def test_duplicate_id_is_rejected(write_faqs):
    with pytest.raises(FAQValidationError, match="Duplicate id: REF-01"):
        load_faqs(write_faqs([valid_entry(), valid_entry()]))


@pytest.mark.parametrize("content", [[], {}, {"faqs": []}])
def test_wrong_top_level_structure_is_rejected(write_faqs, content):
    with pytest.raises(FAQValidationError, match="non-empty list"):
        load_faqs(write_faqs(content))


def test_entry_that_is_not_an_object_is_rejected(write_faqs):
    with pytest.raises(FAQValidationError, match="Entry 2: must be an object"):
        load_faqs(write_faqs([valid_entry(), "not an object"]))


def test_invalid_json_is_rejected(write_faqs):
    with pytest.raises(FAQValidationError, match="not valid JSON"):
        load_faqs(write_faqs("[{"))


def test_missing_file_is_rejected(tmp_path):
    with pytest.raises(FAQValidationError, match="not found"):
        load_faqs(tmp_path / "nope.json")
