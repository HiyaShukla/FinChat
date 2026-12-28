import pytest
from fastapi.testclient import TestClient

from app.faq_loader import FAQValidationError
from app.llm_client import FakeLLMClient, LLMError
from app.main import create_app


class RecordingLLMClient:
    """Remembers what the API sent to the LLM."""

    def __init__(self):
        self.calls = []

    def answer(self, question, faqs):
        self.calls.append((question, [faq.id for faq in faqs]))
        return "recorded"


class BrokenLLMClient:
    def answer(self, question, faqs):
        raise LLMError("secret provider details")


@pytest.fixture
def client():
    return TestClient(create_app(FakeLLMClient()))


def ask(client, message):
    return client.post("/chat", json={"message": message})


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_chat_returns_answer_sources_and_context(client):
    response = ask(client, "How long does a refund take?")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"answer", "sources", "retrieved_context"}
    assert "5 to 7 working days" in body["answer"]
    assert body["sources"][0] == "REF-01"
    assert len(body["sources"]) == len(body["retrieved_context"]) == 3
    assert "5 to 7 working days" in body["retrieved_context"][0]


def test_unrelated_question_gets_no_sources_and_says_it_does_not_know(client):
    body = ask(client, "Tell me a joke").json()

    assert "don't know" in body["answer"]
    assert body["sources"] == []
    assert body["retrieved_context"] == []


@pytest.mark.parametrize("message", ["", "   ", "\n\t"])
def test_empty_message_is_rejected(client, message):
    assert ask(client, message).status_code == 422


@pytest.mark.parametrize("length, status", [(1, 200), (500, 200), (501, 422)])
def test_message_length_limits(client, length, status):
    assert ask(client, "a" * length).status_code == status


@pytest.mark.parametrize("body", [{}, {"message": None}, {"message": 42}, {"text": "hi"}, []])
def test_malformed_body_is_rejected(client, body):
    assert client.post("/chat", json=body).status_code == 422


def test_invalid_json_is_rejected(client):
    response = client.post(
        "/chat", content="{not json", headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 422


def test_get_chat_is_not_allowed(client):
    assert client.get("/chat").status_code == 405


def test_llm_receives_trimmed_question_and_retrieved_faqs():
    llm = RecordingLLMClient()

    body = ask(TestClient(create_app(llm)), "  How long does a refund take?  ").json()

    assert llm.calls == [("How long does a refund take?", body["sources"])]


def test_llm_is_not_called_for_an_invalid_message():
    llm = RecordingLLMClient()

    ask(TestClient(create_app(llm)), "   ")

    assert llm.calls == []


def test_llm_failure_returns_502_without_leaking_details():
    response = ask(TestClient(create_app(BrokenLLMClient())), "How long does a refund take?")

    assert response.status_code == 502
    assert "try again" in response.json()["detail"]
    assert "secret" not in response.text


def test_app_does_not_start_with_an_invalid_faq_file(tmp_path):
    bad_file = tmp_path / "faqs.json"
    bad_file.write_text("[]")

    with pytest.raises(FAQValidationError):
        create_app(FakeLLMClient(), bad_file)


def test_chat_page_and_its_files_are_served(client):
    page = client.get("/")

    assert page.status_code == 200
    assert "text/html" in page.headers["content-type"]
    assert 'id="message-input"' in page.text
    for path in ("/static/chat.js", "/static/style.css"):
        assert path in page.text
        assert client.get(path).status_code == 200
