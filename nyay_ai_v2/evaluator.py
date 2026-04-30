"""
evaluator.py — Answer Quality Evaluation for Nyay AI v2
Features:
  - Faithfulness scoring (keyword overlap between answer and sources)
  - Relevancy scoring (embedding similarity between query and answer)
  - Context precision (average retrieval score)
  - Claim-level grounding (per-sentence trust highlighting)
"""

import re
import numpy as np
from typing import List, Dict
from nlp_utils import legal_tokenize


def compute_quality_scores(query: str, answer: str, sources: List[Dict],
                           model=None) -> Dict:
    """
    Compute RAGAS-style quality scores WITHOUT extra LLM calls.
    Uses embedding similarity and keyword overlap — fast and free.
    """
    # ── Faithfulness: keyword overlap between answer and source text ──
    answer_tokens = set(legal_tokenize(answer, remove_stopwords=True, stem=True))
    source_text = ' '.join(s.get("text", "") for s in sources)
    source_tokens = set(legal_tokenize(source_text, remove_stopwords=True, stem=True))

    if answer_tokens:
        faithfulness = len(answer_tokens & source_tokens) / len(answer_tokens)
    else:
        faithfulness = 0.0

    # ── Relevancy: embedding similarity between query and answer ──
    relevancy = 0.0
    if model is not None:
        try:
            q_emb = model.encode(query, show_progress_bar=False)
            a_emb = model.encode(answer[:500], show_progress_bar=False)
            relevancy = float(q_emb @ a_emb / (
                max(1e-8, np.linalg.norm(q_emb) * np.linalg.norm(a_emb))
            ))
        except Exception:
            relevancy = 0.5

    # ── Context Precision: average retrieval score ──
    if sources:
        precision = np.mean([s.get("score", 0.0) for s in sources])
    else:
        precision = 0.0

    # Clamp to 0-1
    faithfulness = max(0.0, min(1.0, faithfulness))
    relevancy = max(0.0, min(1.0, relevancy))
    precision = max(0.0, min(1.0, precision))

    return {
        "faithfulness": round(faithfulness * 100),
        "relevancy": round(relevancy * 100),
        "precision": round(precision * 100),
        "overall": round(((faithfulness + relevancy + precision) / 3) * 100),
    }


def highlight_claims(answer: str, sources: List[Dict],
                     model=None) -> List[Dict]:
    """
    Claim-level grounding — check each sentence against sources.
    Returns list of sentences with grounding status and color.
    """
    # Split answer into sentences
    sentences = re.split(r'(?<=[.!?])\s+', answer)
    sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 5]

    if not sentences:
        return [{"text": answer, "status": "grounded", "color": "#00ff88", "score": 100}]

    source_text = ' '.join(s.get("text", "") for s in sources)

    results = []
    for sentence in sentences:
        # Method 1: Keyword overlap
        sent_tokens = set(legal_tokenize(sentence, remove_stopwords=True, stem=True))
        src_tokens = set(legal_tokenize(source_text, remove_stopwords=True, stem=True))

        if sent_tokens:
            keyword_score = len(sent_tokens & src_tokens) / len(sent_tokens)
        else:
            keyword_score = 0.0

        # Method 2: Embedding similarity (if model available)
        emb_score = 0.5
        if model is not None:
            try:
                sent_emb = model.encode(sentence, show_progress_bar=False)
                src_emb = model.encode(source_text[:2000], show_progress_bar=False)
                emb_score = float(sent_emb @ src_emb / (
                    max(1e-8, np.linalg.norm(sent_emb) * np.linalg.norm(src_emb))
                ))
            except Exception:
                emb_score = 0.5

        # Combined score (70% keyword, 30% embedding)
        combined = 0.7 * keyword_score + 0.3 * emb_score

        if combined >= 0.6:
            status = "grounded"
            color = "#00ff88"  # Green
        elif combined >= 0.35:
            status = "partial"
            color = "#ff9f43"  # Orange
        else:
            status = "ungrounded"
            color = "#ff6b6b"  # Red

        results.append({
            "text": sentence,
            "status": status,
            "color": color,
            "score": round(combined * 100),
        })

    return results
