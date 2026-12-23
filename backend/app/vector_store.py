from __future__ import annotations

import hashlib
import math
import re
import threading
from collections import Counter
from typing import Dict, List, Set, Tuple
import numpy as np

from .models import Chunk

STOPWORDS: Set[str] = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "did", "do",
    "does", "for", "from", "had", "has", "have", "how", "in", "is", "it", "its",
    "of", "on", "or", "that", "the", "this", "to", "was", "were", "what", "when",
    "where", "which", "who", "why", "with", "about", "into", "their", "there",
    "they", "we", "you", "your", "our", "professor", "lecturer", "lecture",
    "slide", "slides", "explain", "explained", "tell", "me", "give", "show",
    "mean", "means", "happens", "happen", "used", "use", "using", "please",
}

SYNONYMS: Dict[str, List[str]] = {
    "backprop": ["backpropagation", "gradient", "chain"],
    "backpropagation": ["backprop", "gradient", "chain"],
    "vanishing": ["sigmoid", "decay", "gradient", "relu"],
    "relu": ["vanishing", "activation", "gradient"],
    "sigmoid": ["vanishing", "activation", "derivative"],
    "loss": ["mse", "entropy", "cost", "error", "softmax"],
    "bst": ["binary", "search", "tree", "invariant"],
    "invariant": ["bst", "rule", "left", "right", "subtree"],
    "sorted": ["inorder", "traversal", "degenerate", "ascending"],
    "traversal": ["inorder", "preorder", "postorder", "sorted"],
    "degenerate": ["skewed", "worst", "linked", "avl"],
    "balance": ["avl", "rotation", "height", "degenerate"],
    "complexity": ["runtime", "time", "big", "linear"],
}


def _normalize_word(word: str) -> str:
    w = word.lower().strip()
    if w in {"in-order", "inorder"}:
        return "inorder"
    if len(w) > 4 and w.endswith("ing"):
        return w[:-3]
    if len(w) > 4 and w.endswith("ed"):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def tokenize_terms(text: str, include_bigrams: bool = False, expand_synonyms: bool = False) -> List[str]:
    raw_words = re.findall(r"[a-zA-Z0-9]+(?:-[a-zA-Z0-9]+)?", text.lower())
    filtered: List[str] = []
    for raw in raw_words:
        if len(raw) < 2 or raw in STOPWORDS:
            continue
        norm = _normalize_word(raw)
        if norm and norm not in STOPWORDS:
            filtered.append(norm)
            if expand_synonyms:
                for syn in SYNONYMS.get(raw, SYNONYMS.get(norm, [])):
                    filtered.append(_normalize_word(syn))

    if include_bigrams and len(filtered) >= 2:
        bigrams = [f"{filtered[i]}_{filtered[i+1]}" for i in range(len(filtered) - 1)]
        return filtered + bigrams
    return filtered


def _stable_hash(token: str) -> int:
    digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, byteorder="big", signed=False)


class DeterministicVectorStore:
    """
    Thread-safe, deterministic in-memory vector store backed by signed feature hashing
    (BLAKE2b — stable across restarts) combined with IDF-weighted cosine similarity
    and lexical overlap scoring.
    """

    def __init__(self, dim: int = 512):
        self.dim = dim
        self._lock = threading.RLock()
        self._stores: Dict[str, List[Tuple[Chunk, np.ndarray, Set[str]]]] = {}
        self._idf: Dict[str, Dict[str, float]] = {}

    def _embed(self, tokens: List[str], idf: Dict[str, float]) -> np.ndarray:
        vec = np.zeros(self.dim, dtype=np.float32)
        if not tokens:
            return vec

        counts = Counter(tokens)
        for token, tf in counts.items():
            weight = (1.0 + math.log(tf)) * idf.get(token, 1.0)
            h = _stable_hash(token)
            idx1 = h % self.dim
            idx2 = (h >> 16) % self.dim
            sign1 = 1.0 if (h & 1) else -1.0
            sign2 = 1.0 if (h & 2) else -1.0
            vec[idx1] += sign1 * weight
            vec[idx2] += sign2 * (weight * 0.5)

        norm = float(np.linalg.norm(vec))
        if norm > 0.0:
            vec /= norm
        return vec

    def index_chunks(self, lecture_id: str, chunks: List[Chunk]) -> None:
        """Replaces the lecture's index completely (prevents duplicates on re-save)."""
        with self._lock:
            if not chunks:
                self._stores.pop(lecture_id, None)
                self._idf.pop(lecture_id, None)
                return

            tokenized_docs = [tokenize_terms(c.text, include_bigrams=True) for c in chunks]
            n_docs = len(tokenized_docs)
            df: Counter[str] = Counter()
            for doc in tokenized_docs:
                df.update(set(doc))

            idf = {tok: math.log((1 + n_docs) / (1 + count)) + 1.0 for tok, count in df.items()}
            entries: List[Tuple[Chunk, np.ndarray, Set[str]]] = []
            for chunk, doc_tokens in zip(chunks, tokenized_docs):
                emb = self._embed(doc_tokens, idf)
                lex_terms = set(tokenize_terms(chunk.text, include_bigrams=False))
                entries.append((chunk, emb, lex_terms))

            self._stores[lecture_id] = entries
            self._idf[lecture_id] = idf

    def remove_lecture(self, lecture_id: str) -> None:
        with self._lock:
            self._stores.pop(lecture_id, None)
            self._idf.pop(lecture_id, None)

    def total_indexed_chunks(self) -> int:
        with self._lock:
            return sum(len(items) for items in self._stores.values())

    def search(self, lecture_id: str, query: str, top_k: int = 4) -> List[Tuple[Chunk, float]]:
        with self._lock:
            entries = self._stores.get(lecture_id)
            if not entries:
                return []
            idf = self._idf.get(lecture_id, {})

        q_raw_terms = set(tokenize_terms(query, include_bigrams=False, expand_synonyms=False))
        q_expanded_list = tokenize_terms(query, include_bigrams=True, expand_synonyms=True)
        q_expanded_terms = set(tokenize_terms(query, include_bigrams=False, expand_synonyms=True))

        if not q_expanded_list:
            return []

        q_vec = self._embed(q_expanded_list, idf)
        scored: List[Tuple[Chunk, float]] = []

        for chunk, chunk_vec, lex_terms in entries:
            cosine = max(0.0, float(np.dot(q_vec, chunk_vec)))
            exact_hits = len(q_raw_terms & lex_terms)
            expanded_hits = len(q_expanded_terms & lex_terms)

            exact_ratio = exact_hits / max(1, len(q_raw_terms)) if q_raw_terms else 0.0
            expanded_ratio = expanded_hits / max(1, len(q_expanded_terms)) if q_expanded_terms else 0.0

            phrase_bonus = 0.15 if query.strip().lower() in chunk.text.lower() and len(query.strip()) > 3 else 0.0

            score = (cosine * 0.45) + (exact_ratio * 0.40) + (expanded_ratio * 0.15) + phrase_bonus
            # Boost when at least one exact keyword matches so short focused queries rank clearly
            if exact_hits > 0:
                score = max(score, 0.28 + (exact_ratio * 0.35))
            score = round(min(1.0, max(0.0, score)), 3)
            scored.append((chunk, score))

        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:top_k]


vector_store = DeterministicVectorStore()
