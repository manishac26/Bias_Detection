"""Knowledge base access with lightweight TF-IDF retrieval."""

from __future__ import annotations

import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class KnowledgeService:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.entries: list[dict] = json.loads(self.path.read_text(encoding="utf-8"))
        self.by_label = {entry["label"]: entry for entry in self.entries}
        self._documents = [
            " ".join(
                [
                    entry.get("name", ""),
                    entry.get("definition", ""),
                    entry.get("typical_pattern", ""),
                    " ".join(entry.get("counterexamples", [])),
                    " ".join(entry.get("corrective_questions", [])),
                ]
            )
            for entry in self.entries
        ]
        self._vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        self._matrix = self._vectorizer.fit_transform(self._documents)

    def all(self) -> list[dict]:
        return list(self.entries)

    def get(self, label: str) -> dict | None:
        return self.by_label.get(label)

    def get_many(self, labels: list[str]) -> dict[str, dict]:
        return {
            label: self.by_label[label]
            for label in labels
            if label in self.by_label
        }

    def search(self, query: str, top_k: int = 4) -> list[dict]:
        """Semantic-ish keyword retrieval over the knowledge base."""
        if not query.strip():
            return []
        query_vector = self._vectorizer.transform([query])
        scores = cosine_similarity(query_vector, self._matrix).ravel()
        ranked = scores.argsort()[::-1]
        results = []
        for index in ranked[:top_k]:
            if scores[index] <= 0:
                continue
            entry = dict(self.entries[int(index)])
            entry["retrieval_score"] = float(scores[index])
            results.append(entry)
        return results
