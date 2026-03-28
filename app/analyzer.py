from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from loader import AuthorData, collect_author_texts


SENTENCE_SPLIT_RE = re.compile(r"[。！？!?]+")
PUNCTUATION_RE = re.compile(r"[、。！？!?]")


@dataclass
class AnalysisResult:
    author_id: str
    display_name: str
    score: float
    avg_sentence_length: float
    punctuation_ratio: float


class StyleAnalyzer:
    def __init__(self, authors: list[AuthorData]) -> None:
        self.authors = authors
        self.author_ids = [a.author_id for a in authors]
        self.display_names = [a.display_name for a in authors]
        self.vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(2, 4), min_df=1)
        self.author_vectors = None

    def fit(self) -> None:
        corpus = [collect_author_texts(author) for author in self.authors]
        self.author_vectors = self.vectorizer.fit_transform(corpus)

    def _text_stats(self, text: str) -> tuple[float, float]:
        sentences = [s.strip() for s in SENTENCE_SPLIT_RE.split(text) if s.strip()]
        if not sentences:
            return 0.0, 0.0
        avg_sentence_length = float(sum(len(s) for s in sentences)) / len(sentences)
        punctuation_count = len(PUNCTUATION_RE.findall(text))
        punctuation_ratio = punctuation_count / max(len(text), 1)
        return avg_sentence_length, punctuation_ratio

    def predict_top_n(self, text: str, top_n: int = 3) -> list[AnalysisResult]:
        if self.author_vectors is None:
            raise RuntimeError("Analyzer not fitted. Call fit() first.")
        text_vector = self.vectorizer.transform([text])
        scores = cosine_similarity(text_vector, self.author_vectors)[0]
        top_idx = np.argsort(scores)[::-1][:top_n]
        avg_len, p_ratio = self._text_stats(text)
        results: list[AnalysisResult] = []
        for idx in top_idx:
            results.append(
                AnalysisResult(
                    author_id=self.author_ids[idx],
                    display_name=self.display_names[idx],
                    score=float(scores[idx]),
                    avg_sentence_length=avg_len,
                    punctuation_ratio=p_ratio,
                )
            )
        return results
