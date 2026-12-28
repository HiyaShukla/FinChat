"""The FinChat API and web page.

Run it with:
    uvicorn app.main:app --reload
"""

import logging
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints

from app.config import FAQ_PATH, MAX_MESSAGE_LENGTH
from app.faq_loader import load_faqs
from app.llm_client import FakeLLMClient, LLMClient, LLMError
from app.retriever import Retriever

STATIC_DIR = Path(__file__).resolve().parent / "static"

logger = logging.getLogger("finchat")


class ChatRequest(BaseModel):
    # Spaces are trimmed first, so a message of only spaces counts as empty.
    message: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_MESSAGE_LENGTH),
    ]


class ChatResponse(BaseModel):
    answer: str
    sources: list[str]
    retrieved_context: list[str]


def create_app(llm: LLMClient, faq_path: Path = FAQ_PATH) -> FastAPI:
    """Build the app. Tests pass in their own LLM client.

    The FAQs load here, so an invalid file stops the server from starting.
    """
    retriever = Retriever(load_faqs(faq_path))
    app = FastAPI(title="FinChat")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/chat")
    def chat(request: ChatRequest) -> ChatResponse:
        faqs = [match.faq for match in retriever.retrieve(request.message)]
        try:
            answer = llm.answer(request.message, faqs)
        except LLMError:
            logger.exception("The LLM failed to answer")
            raise HTTPException(502, "FinChat can't answer right now. Please try again.") from None

        return ChatResponse(
            answer=answer,
            sources=[faq.id for faq in faqs],
            retrieved_context=[f"{faq.question} {faq.answer}" for faq in faqs],
        )

    @app.get("/", include_in_schema=False)
    def page() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app


app = create_app(FakeLLMClient())
