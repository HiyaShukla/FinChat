"""Finds the FAQs most similar to a user's question, using TF-IDF.

Try it from the command line:
    python -m app.retriever "how long does a refund take"
"""

import sys
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import FeatureUnion

from app.config import FAQ_PATH, MIN_SCORE, TOP_K
from app.faq_loader import FAQ, load_faqs


@dataclass(frozen=True)
class Match:
    faq: FAQ
    score: float  # 0 = nothing in common, 1 = identical


class Retriever:
    def __init__(self, faqs: list[FAQ], top_k: int = TOP_K, min_score: float = MIN_SCORE):
        self._faqs = faqs
        self._top_k = top_k
        self._min_score = min_score
        # Whole words catch the topic. Pieces of words catch typos ("refnd").
        self._vectorizer = FeatureUnion(
            [
                ("words", TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)),
                ("chars", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)),
            ]
        )
        self._full_vectors = self._vectorizer.fit_transform([_full_text(faq) for faq in faqs])
        self._question_vectors = self._vectorizer.transform([_question_text(faq) for faq in faqs])

    def rank(self, question: str) -> list[Match]:
        """Score every FAQ against the question, best first. No threshold.

        The score averages two similarities: one with the whole FAQ, and one
        without the answer. Using the whole FAQ alone let long answers drown out
        the question: "What is a chargeback?" ranked CHB-03 above CHB-01.
        """
        query = self._vectorizer.transform([question])
        full_scores = cosine_similarity(query, self._full_vectors)[0]
        question_scores = cosine_similarity(query, self._question_vectors)[0]
        scores = (full_scores + question_scores) / 2
        matches = [Match(faq, float(score)) for faq, score in zip(self._faqs, scores)]
        return sorted(matches, key=lambda match: match.score, reverse=True)

    def retrieve(self, question: str) -> list[Match]:
        """Return the top matches, or an empty list if even the best is too weak."""
        matches = self.rank(question)[: self._top_k]
        if not matches or matches[0].score < self._min_score:
            return []
        return matches


def _full_text(faq: FAQ) -> str:
    return " ".join([faq.question, faq.answer, *faq.keywords])


def _question_text(faq: FAQ) -> str:
    return " ".join([faq.question, *faq.keywords])


def main() -> None:
    question = " ".join(sys.argv[1:])
    if not question:
        sys.exit('Usage: python -m app.retriever "your question"')

    retriever = Retriever(load_faqs(FAQ_PATH))
    for match in retriever.rank(question)[:TOP_K]:
        print(f"{match.score:.3f}  {match.faq.id}  {match.faq.question}")
    if not retriever.retrieve(question):
        print(f"Best score is below {MIN_SCORE}, so the bot gets no context.")


if __name__ == "__main__":
    main()
