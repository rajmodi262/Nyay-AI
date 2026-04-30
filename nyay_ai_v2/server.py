"""
server.py — Flask API Server for Nyay AI v2
Features:
  - SSE streaming endpoint for typewriter answers
  - File upload + ingestion
  - Knowledge graph API
  - Quality evaluation API
  - Simplification endpoint
  - Document drafting API
  - Conversation memory
  - PDF export
"""

import os, json, time, tempfile, re
from flask import Flask, request, jsonify, Response, send_from_directory, send_file

from rag_engine import NyayRAG, groq_generate, is_model_ready, get_model
from knowledge_graph import LegalKnowledgeGraph
from evaluator import compute_quality_scores, highlight_claims
from translator import detect_language, ensure_english, translate_back
from pdf_export import (
    export_conversation, get_template_list,
    generate_document, document_to_pdf
)

# ══════════════════════════════════════════════════════════════
# APP INITIALIZATION
# ══════════════════════════════════════════════════════════════

app = Flask(__name__, static_folder="static", static_url_path="/static")

# Core engine instances
rag = NyayRAG()
kg = LegalKnowledgeGraph()

# Conversation memory (in-memory, per-session for simplicity)
conversations = {}  # session_id → [{ query, answer, sources, timestamp }]


# ══════════════════════════════════════════════════════════════
# WOW NLP STUDIO HELPERS
# ══════════════════════════════════════════════════════════════

def _clean_text(text, limit=320):
    text = re.sub(r"\s+", " ", text or "").strip()
    return text[:limit].rstrip() + ("..." if len(text) > limit else "")


def _source_payload(source, idx):
    return {
        "id": idx + 1,
        "doc_name": source.get("doc_name", "Uploaded document"),
        "chunk_id": source.get("chunk_id", idx),
        "score": round(float(source.get("score", 0.5)), 3),
        "excerpt": _clean_text(source.get("text", ""), 360),
    }


def _fallback_sources(limit=5):
    return [_source_payload(c, i) for i, c in enumerate(rag.chunks[:limit])]


def _retrieve_sources(query, limit=5):
    if not rag.is_ready:
        return []
    try:
        if rag.embeddings is not None and is_model_ready():
            sources = rag._hybrid_retrieve(query or "legal issue rights obligations risk judgment", top_k=limit, use_hyde=False)
        else:
            sources = rag.chunks[:limit]
    except Exception:
        sources = rag.chunks[:limit]
    return [_source_payload(s, i) for i, s in enumerate(sources[:limit])]


def _document_text(limit_chunks=18, char_limit=9000):
    if not rag.chunks:
        return ""
    text = "\n".join(c.get("text", "") for c in rag.chunks[:limit_chunks])
    return text[:char_limit]


def _sentences(text, max_sentences=80):
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [_clean_text(p, 420) for p in parts if len(p.strip()) > 28][:max_sentences]


def _contains_any(text, words):
    lower = text.lower()
    return any(w in lower for w in words)


def _risk_level(score):
    if score >= 78:
        return "high"
    if score >= 52:
        return "medium"
    return "low"


def _detect_risks():
    text = _document_text(limit_chunks=28, char_limit=14000)
    items = []
    patterns = [
        ("Penalty / Liability", "high", 86, ["penalty", "fine", "imprisonment", "liable", "damages", "compensation", "punishable"]),
        ("Deadline / Limitation", "medium", 68, ["within", "days", "months", "limitation", "not later than", "deadline", "notice period"]),
        ("Mandatory Duty", "medium", 62, ["shall", "must", "required to", "obliged", "responsible", "duty"]),
        ("Termination / Breach", "high", 82, ["terminate", "termination", "breach", "default", "cancel", "rescission"]),
        ("Indemnity / Waiver", "high", 80, ["indemnify", "indemnity", "waiver", "waive", "hold harmless"]),
        ("Dispute Forum", "medium", 58, ["arbitration", "jurisdiction", "tribunal", "court", "dispute"]),
        ("Exception / Escape Clause", "low", 42, ["provided that", "unless", "except", "exception", "subject to"]),
    ]
    seen = set()
    for sentence in _sentences(text):
        lower = sentence.lower()
        for label, severity, base_score, terms in patterns:
            if any(t in lower for t in terms):
                key = (label, sentence[:90])
                if key in seen:
                    continue
                seen.add(key)
                items.append({
                    "label": label,
                    "severity": severity,
                    "score": min(98, base_score + min(10, len(sentence) // 80)),
                    "reason": f"Detected legal language connected to {label.lower()}.",
                    "excerpt": sentence,
                })
                break
        if len(items) >= 12:
            break

    full_lower = text.lower()
    missing_checks = []
    for label, terms in {
        "clear jurisdiction clause": ["jurisdiction", "court"],
        "notice period": ["notice period", "prior notice"],
        "termination procedure": ["termination", "terminate"],
        "dispute resolution path": ["arbitration", "mediation", "dispute resolution"],
        "signature/date block": ["signature", "signed", "date"],
        "liability cap": ["liability cap", "maximum liability", "limit of liability"],
    }.items():
        if not any(t in full_lower for t in terms):
            missing_checks.append(label)

    if not items and text:
        for i, sentence in enumerate(_sentences(text, 5)):
            items.append({
                "label": "Important Legal Clause",
                "severity": "low",
                "score": 38 + i * 4,
                "reason": "Highlighted as a legally relevant passage for review.",
                "excerpt": sentence,
            })

    return items, missing_checks[:6]


def _simulate_paths(situation):
    lower = situation.lower()
    presets = [
        {
            "name": "Settlement / Legal Notice",
            "icon": "handshake",
            "time": "3-21 days",
            "difficulty": "Low",
            "risk": "Low",
            "docs": ["identity proof", "written facts", "messages/emails", "payment records"],
            "best_when": "You want pressure and resolution before formal litigation.",
            "keywords": ["deposit", "rent", "refund", "notice", "salary", "payment", "contract"],
        },
        {
            "name": "Police Complaint Path",
            "icon": "shield-alert",
            "time": "Same day to 2 weeks",
            "difficulty": "Medium",
            "risk": "Medium",
            "docs": ["incident timeline", "witness details", "screenshots", "medical/report proof if any"],
            "best_when": "The situation involves threat, cheating, violence, theft, harassment, or criminal intimidation.",
            "keywords": ["theft", "threat", "fraud", "cheating", "harassment", "assault", "police", "fir"],
        },
        {
            "name": "Civil / Court Path",
            "icon": "landmark",
            "time": "3 months to 2+ years",
            "difficulty": "High",
            "risk": "High",
            "docs": ["contract/agreement", "notices", "proof of breach", "loss calculation"],
            "best_when": "You need enforceable relief, injunction, recovery, or court-backed remedy.",
            "keywords": ["property", "injunction", "breach", "recovery", "suit", "court", "agreement"],
        },
        {
            "name": "Consumer Complaint Path",
            "icon": "receipt-text",
            "time": "1-6 months",
            "difficulty": "Medium",
            "risk": "Low",
            "docs": ["invoice", "warranty", "complaint emails", "photos/videos", "service records"],
            "best_when": "A product/service provider caused deficiency, unfair trade practice, or refund dispute.",
            "keywords": ["product", "service", "refund", "warranty", "consumer", "defective", "delivery"],
        },
        {
            "name": "RTI / Information Path",
            "icon": "file-search",
            "time": "30-45 days",
            "difficulty": "Low",
            "risk": "Low",
            "docs": ["department name", "information requested", "applicant details", "fee proof"],
            "best_when": "You need records or status from a public authority before taking action.",
            "keywords": ["government", "record", "information", "rti", "public authority", "status"],
        },
    ]
    for path in presets:
        hits = sum(1 for k in path["keywords"] if k in lower)
        path["match"] = min(98, 34 + hits * 18 + (10 if hits else 0))
        path["recommended"] = hits > 0
    if not any(p["recommended"] for p in presets):
        presets[0]["recommended"] = True
        presets[0]["match"] = 62
    has_non_settlement = any(p["recommended"] for p in presets[1:])
    for path in presets:
        if path["name"].startswith("Settlement") and not has_non_settlement:
            path["next_step"] = "Begin with a structured legal notice and evidence checklist."
        else:
            path["next_step"] = "Prepare evidence before choosing this route."
    return sorted(presets, key=lambda p: (not p["recommended"], -p["match"]))


def _movie_scenes():
    text = _document_text(limit_chunks=24, char_limit=12000)
    sentences = _sentences(text, 100)
    if not text:
        return []

    dates = re.findall(r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{4}|(?:19|20)\d{2})\b", text, flags=re.I)
    court_sentence = next((s for s in sentences if _contains_any(s, ["court", "tribunal", "bench", "judge", "supreme", "high court"])), sentences[0] if sentences else "")
    issue_sentence = next((s for s in sentences if _contains_any(s, ["issue", "question", "whether", "dispute", "case"])), sentences[min(1, len(sentences)-1)] if sentences else "")
    law_sentence = next((s for s in sentences if _contains_any(s, ["section", "article", "act", "rule", "provision"])), sentences[min(2, len(sentences)-1)] if sentences else "")
    reasoning_sentence = next((s for s in sentences if _contains_any(s, ["held", "observed", "reason", "therefore", "because", "evidence"])), sentences[min(3, len(sentences)-1)] if sentences else "")
    verdict_sentence = next((s for s in sentences if _contains_any(s, ["allowed", "dismissed", "convicted", "acquitted", "disposed", "ordered", "granted"])), sentences[-1] if sentences else "")
    principle_sentence = next((s for s in sentences if _contains_any(s, ["principle", "right", "liability", "duty", "entitled", "cannot"])), law_sentence)

    timeline = dates[:5] if dates else ["Document opening", "Facts emerge", "Legal issue framed", "Reasoning applied", "Decision point"]
    return [
        {"title": "Opening Shot", "visual": "The document becomes a case file on the Nyay AI bench.", "narration": court_sentence, "beat": "Context"},
        {"title": "The Conflict", "visual": "Facts arrange themselves into a timeline.", "narration": issue_sentence, "beat": ", ".join(timeline[:3])},
        {"title": "Law Lens", "visual": "Relevant provisions glow as legal anchors.", "narration": law_sentence, "beat": "Statute / provision detection"},
        {"title": "Reasoning Montage", "visual": "Arguments connect evidence to the legal issue.", "narration": reasoning_sentence, "beat": "Reasoning"},
        {"title": "Verdict Reveal", "visual": "The final order lands on the courtroom table.", "narration": verdict_sentence, "beat": "Outcome"},
        {"title": "Takeaway", "visual": "A final legal principle is extracted for the user.", "narration": principle_sentence, "beat": "Key principle"},
    ]


# ══════════════════════════════════════════════════════════════
# STATIC FILE SERVING
# ══════════════════════════════════════════════════════════════

@app.route("/")
def index():
    return send_from_directory("static", "index.html")


# ══════════════════════════════════════════════════════════════
# STATUS & HEALTH
# ══════════════════════════════════════════════════════════════

@app.route("/api/status")
def status():
    return jsonify({
        "model_ready": is_model_ready(),
        "documents_loaded": rag.is_ready,
        "stats": rag.get_stats(),
        "graph_stats": kg.get_stats(),
    })


# ══════════════════════════════════════════════════════════════
# DOCUMENT UPLOAD
# ══════════════════════════════════════════════════════════════

@app.route("/api/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "Empty filename"}), 400

    # Save temp file
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in (".pdf", ".txt"):
        return jsonify({"error": "Only PDF and TXT files are supported"}), 400

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
    file.save(tmp.name)
    tmp.close()

    try:
        result = rag.ingest(tmp.name, file.filename)

        # Build knowledge graph
        kg.build_from_chunks(rag.chunks)

        return jsonify({
            "success": True,
            **result,
            "graph_stats": kg.get_stats(),
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        try:
            os.unlink(tmp.name)
        except Exception:
            pass


# ══════════════════════════════════════════════════════════════
# STREAMING Q&A (SSE) — The star feature
# ══════════════════════════════════════════════════════════════

@app.route("/api/ask-stream")
def ask_stream():
    """SSE streaming endpoint — typewriter effect."""
    query = request.args.get("q", "").strip()
    session_id = request.args.get("session", "default")

    if not query:
        def err_no_query():
            yield f"data: {json.dumps({'type': 'error', 'content': 'No query provided'})}\n\n"
        return Response(err_no_query(), mimetype="text/event-stream",
                        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    if not rag.is_ready:
        def err_no_docs():
            yield f"data: {json.dumps({'type': 'error', 'content': 'No documents loaded. Please upload a PDF or TXT file first.'})}\n\n"
        return Response(err_no_docs(), mimetype="text/event-stream",
                        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    # Language detection
    english_query, src_lang, src_lang_name = ensure_english(query)

    # Get conversation memory
    memory = conversations.get(session_id, [])

    def generate():
        full_answer = ""
        sources = []
        source_type = ""
        followups = []
        reading_level = ""
        reading_grade = 0

        try:
            for event in rag.query_stream(english_query, top_k=5,
                                           conversation_memory=memory,
                                           use_hyde=True):
                if event["type"] == "meta":
                    sources = event.get("sources", [])
                    source_type = event.get("source_type", "documents")
                    yield f"data: {json.dumps({'type': 'meta', 'sources': sources, 'source_type': source_type, 'language': src_lang_name})}\n\n"

                elif event["type"] == "token":
                    token = event["content"]
                    # If non-English, we'll translate the full answer at the end
                    if src_lang == "en":
                        yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"
                    full_answer += token

                elif event["type"] == "done":
                    followups = event.get("followups", [])
                    reading_level = event.get("reading_level", "")
                    reading_grade = event.get("reading_grade", 0)
                    full_answer_final = event.get("full_answer", full_answer)

                    # Translate back if needed
                    display_answer = full_answer_final
                    if src_lang != "en":
                        display_answer = translate_back(full_answer_final, src_lang)
                        yield f"data: {json.dumps({'type': 'translated_answer', 'content': display_answer})}\n\n"

                        # Translate followups too
                        translated_followups = []
                        for f in followups:
                            try:
                                translated_followups.append(translate_back(f, src_lang))
                            except Exception:
                                translated_followups.append(f)
                        followups = translated_followups

                    # Quality scores
                    model = get_model() if is_model_ready() else None
                    quality = compute_quality_scores(
                        english_query, full_answer_final,
                        sources, model
                    )

                    # Claim highlighting
                    claims = highlight_claims(
                        display_answer, sources, model
                    )

                    # Save to memory
                    if session_id not in conversations:
                        conversations[session_id] = []
                    conversations[session_id].append({
                        "query": query,
                        "answer": display_answer,
                        "sources": sources,
                        "timestamp": time.time(),
                    })
                    # Keep only last 10 turns
                    conversations[session_id] = conversations[session_id][-10:]

                    yield f"data: {json.dumps({'type': 'done', 'reading_level': reading_level, 'reading_grade': reading_grade, 'followups': followups, 'quality': quality, 'claims': claims, 'source_type': source_type})}\n\n"

                elif event["type"] == "error":
                    yield f"data: {json.dumps({'type': 'error', 'content': event['content']})}\n\n"

        except Exception as exc:
            import traceback
            traceback.print_exc()
            yield f"data: {json.dumps({'type': 'error', 'content': f'Server error: {exc}'})}\n\n"

    return Response(generate(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ══════════════════════════════════════════════════════════════
# NON-STREAMING Q&A (fallback)
# ══════════════════════════════════════════════════════════════

@app.route("/api/ask", methods=["POST"])
def ask():
    data = request.json or {}
    query = data.get("query", "").strip()
    session_id = data.get("session", "default")

    if not query:
        return jsonify({"error": "No query provided"}), 400

    english_query, src_lang, src_lang_name = ensure_english(query)
    memory = conversations.get(session_id, [])

    result = rag.query(english_query, top_k=5,
                       conversation_memory=memory, use_hyde=True)

    if "error" in result:
        return jsonify(result), 400

    # Translate if needed
    answer = result["answer"]
    if src_lang != "en":
        answer = translate_back(answer, src_lang)

    # Quality scores
    model = get_model() if is_model_ready() else None
    quality = compute_quality_scores(english_query, result["answer"],
                                     result["sources"], model)
    claims = highlight_claims(answer, result["sources"], model)

    # Save to memory
    if session_id not in conversations:
        conversations[session_id] = []
    conversations[session_id].append({
        "query": query,
        "answer": answer,
        "sources": result["sources"],
        "timestamp": time.time(),
    })

    return jsonify({
        "answer": answer,
        "sources": result["sources"],
        "source_type": result["source_type"],
        "language": src_lang_name,
        "followups": result["followups"],
        "reading_level": result["reading_level"],
        "quality": quality,
        "claims": claims,
    })


# ══════════════════════════════════════════════════════════════
# SIMPLIFY TEXT
# ══════════════════════════════════════════════════════════════

@app.route("/api/simplify", methods=["POST"])
def simplify():
    data = request.json or {}
    text = data.get("text", "").strip()
    if not text:
        return jsonify({"error": "No text provided"}), 400

    result = rag.simplify_text(text)
    return jsonify(result)


# ══════════════════════════════════════════════════════════════
# WOW NLP STUDIO
# ══════════════════════════════════════════════════════════════

@app.route("/api/studio/courtroom", methods=["POST"])
def studio_courtroom():
    data = request.json or {}
    query = data.get("query", "").strip() or "What is the strongest legal issue in this document?"
    sources = _retrieve_sources(query, limit=5)
    if not sources:
        return jsonify({"error": "Upload a legal document first so the AI Courtroom can cite evidence."}), 400

    primary = sources[0]["excerpt"] if sources else ""
    secondary = sources[1]["excerpt"] if len(sources) > 1 else primary
    third = sources[2]["excerpt"] if len(sources) > 2 else primary
    evidence_strength = min(95, 48 + int((sources[0].get("score", 0.4) or 0.4) * 45) + min(len(sources), 5) * 3)

    return jsonify({
        "mode": "courtroom",
        "query": query,
        "issue": f"Whether the available legal material supports the user's position on: {query}",
        "bench": [
            {
                "role": "User Advocate",
                "stance": "For the user",
                "icon": "user-round-check",
                "argument": "The strongest user-side reading is that the uploaded material contains concrete legal language that can be connected to the question. This side emphasizes the most favorable clause, entity, or factual passage.",
                "evidence": primary,
            },
            {
                "role": "Opposing Counsel",
                "stance": "Against / caution",
                "icon": "shield-alert",
                "argument": "The counter-position tests whether the cited passage actually answers every element of the issue. It highlights exceptions, missing facts, procedural limits, or ambiguity in the source text.",
                "evidence": secondary,
            },
            {
                "role": "Judge AI",
                "stance": "Neutral conclusion",
                "icon": "scale",
                "argument": "The provisional conclusion depends on how directly the retrieved evidence maps to the user's facts. Stronger documents, dates, proof, and source citations would improve the final position.",
                "evidence": third,
            },
        ],
        "rounds": [
            {"speaker": "Opening", "argument": "Frame the legal issue and identify the document passages most relevant to it.", "strength": evidence_strength},
            {"speaker": "For", "argument": _clean_text(primary, 260), "strength": min(96, evidence_strength + 5)},
            {"speaker": "Against", "argument": "Challenge applicability, missing facts, limitation periods, exceptions, and whether the passage is binding or merely contextual.", "strength": max(34, 100 - evidence_strength + 30)},
            {"speaker": "Judge", "argument": "Treat this as a preliminary legal view, not a final legal opinion. The answer is strongest where claims are tied to source text.", "strength": evidence_strength},
        ],
        "evidence_strength": evidence_strength,
        "sources": sources,
    })


@app.route("/api/studio/risk-heatmap", methods=["POST"])
def studio_risk_heatmap():
    if not rag.is_ready:
        return jsonify({"error": "Upload a contract, notice, FIR, agreement, or judgment to generate the risk heatmap."}), 400

    items, missing = _detect_risks()
    high = sum(1 for i in items if i["severity"] == "high")
    medium = sum(1 for i in items if i["severity"] == "medium")
    score = min(98, 22 + high * 18 + medium * 9 + len(missing) * 4)
    return jsonify({
        "mode": "risk",
        "risk_score": score,
        "risk_level": _risk_level(score),
        "items": items,
        "missing": missing,
        "summary": {
            "high": high,
            "medium": medium,
            "low": sum(1 for i in items if i["severity"] == "low"),
            "documents": rag.get_stats().get("document_names", []),
        },
    })


@app.route("/api/studio/legal-twin", methods=["POST"])
def studio_legal_twin():
    data = request.json or {}
    situation = data.get("situation", "").strip()
    if not situation:
        return jsonify({"error": "Describe the user's legal situation to simulate possible paths."}), 400

    sources = _retrieve_sources(situation, limit=3) if rag.is_ready else []
    return jsonify({
        "mode": "twin",
        "situation": situation,
        "detected_signals": {
            "criminal": _contains_any(situation, ["police", "fir", "threat", "fraud", "theft", "assault", "harassment"]),
            "consumer": _contains_any(situation, ["refund", "product", "service", "warranty", "consumer", "defective"]),
            "civil": _contains_any(situation, ["property", "contract", "agreement", "rent", "deposit", "breach"]),
            "public_authority": _contains_any(situation, ["government", "rti", "public", "record", "department"]),
        },
        "paths": _simulate_paths(situation),
        "questions": [
            "What exact date did the dispute begin?",
            "What written proof do you have?",
            "Was any notice, message, invoice, or complaint already sent?",
            "What outcome do you want: refund, apology, compensation, protection, or information?",
        ],
        "sources": sources,
    })


@app.route("/api/studio/judgment-movie", methods=["POST"])
def studio_judgment_movie():
    if not rag.is_ready:
        return jsonify({"error": "Upload a judgment or legal document first to generate the Judgment Movie."}), 400

    scenes = _movie_scenes()
    if not scenes:
        return jsonify({"error": "Could not extract enough text to create a movie storyboard."}), 400

    return jsonify({
        "mode": "movie",
        "title": "Judgment Movie",
        "runtime": "30-second legal story",
        "scenes": scenes,
        "sources": _fallback_sources(4),
    })


# ══════════════════════════════════════════════════════════════
# NEW FUNCTIONAL PILLARS
# ══════════════════════════════════════════════════════════════

@app.route("/api/studio/contract-intel", methods=["POST"])
def api_contract_intel():
    if not rag.is_ready:
        return jsonify({"error": "Upload a contract or document first."}), 400
    
    result = rag.extract_contract_intelligence()
    if "error" in result:
        return jsonify(result), 400
    return jsonify(result)


@app.route("/api/studio/adversarial-draft", methods=["POST"])
def api_adversarial_draft():
    data = request.json or {}
    clause = data.get("clause", "").strip()
    if not clause:
        return jsonify({"error": "No clause provided."}), 400
    
    result = rag.adversarial_draft(clause)
    if "error" in result:
        return jsonify(result), 400
    return jsonify(result)


@app.route("/api/studio/deposition-builder", methods=["POST"])
def api_deposition_builder():
    if not rag.is_ready:
        return jsonify({"error": "Upload a factual document (FIR, Affidavit) first."}), 400
    
    result = rag.build_deposition_outline()
    if "error" in result:
        return jsonify(result), 400
    return jsonify(result)


@app.route("/api/cite-check", methods=["POST"])
def api_cite_check():
    data = request.json or {}
    citation = data.get("citation", "").strip()
    if not citation:
        return jsonify({"error": "No citation provided."}), 400
        
    result = rag.check_live_citation(citation)
    if "error" in result:
        return jsonify(result), 400
    return jsonify(result)

# ══════════════════════════════════════════════════════════════
# AI OBSERVATORY
# ══════════════════════════════════════════════════════════════

@app.route("/api/observatory")
def api_observatory():
    import numpy as np
    stats = rag.get_stats()

    # ── Model Registry ──
    models = [
        {"name": "LLaMA 3.3 70B", "type": "LLM", "provider": "Groq Cloud", "params": "70B", "purpose": "Generation, Analysis, Extraction", "status": "active"},
        {"name": "all-MiniLM-L6-v2", "type": "Embeddings", "provider": "SentenceTransformers", "params": "22.7M", "purpose": "Dense Retrieval, Semantic Similarity", "status": "active" if is_model_ready() else "loading"},
        {"name": "Legal BM25", "type": "Sparse Retrieval", "provider": "Custom", "params": "N/A", "purpose": "Keyword Matching, TF-IDF Scoring", "status": "active" if rag.is_ready else "idle"},
        {"name": "Legal NER", "type": "Entity Extraction", "provider": "Regex Pipeline", "params": "7 types", "purpose": "Section, Act, Court, Case, Citation Detection", "status": "active"},
        {"name": "DuckDuckGo Search", "type": "Web Retrieval", "provider": "DuckDuckGo API", "params": "N/A", "purpose": "Live Citation Verification, Web Fallback", "status": "active"},
    ]

    # ── Embedding PCA (2D projection) ──
    embedding_scatter = []
    if rag.embeddings is not None and len(rag.embeddings) > 2:
        try:
            emb = np.array(rag.embeddings)
            # Simple PCA via SVD
            mean = emb.mean(axis=0)
            centered = emb - mean
            U, S, Vt = np.linalg.svd(centered, full_matrices=False)
            proj = centered @ Vt[:2].T
            # Normalize to 0-100 range
            for dim in range(2):
                mn, mx = proj[:, dim].min(), proj[:, dim].max()
                if mx - mn > 0:
                    proj[:, dim] = (proj[:, dim] - mn) / (mx - mn) * 100
            for i, chunk in enumerate(rag.chunks):
                embedding_scatter.append({
                    "x": round(float(proj[i][0]), 2),
                    "y": round(float(proj[i][1]), 2),
                    "label": _clean_text(chunk.get("text", ""), 60),
                    "doc": chunk.get("doc_name", "Unknown"),
                })
        except Exception:
            pass

    # ── Entity Breakdown ──
    entity_breakdown = stats.get("entity_breakdown", {})

    # ── BM25 Top Keywords ──
    keywords = stats.get("bm25_keywords", [])

    # ── Chunk Length Distribution ──
    chunk_lengths = []
    for c in rag.chunks:
        length = len(c.get("text", ""))
        bucket = "Short (<200)" if length < 200 else "Medium (200-500)" if length < 500 else "Long (500+)"
        chunk_lengths.append({"length": length, "bucket": bucket})

    # ── Retrieval Fusion Weights ──
    fusion = {"dense": rag.w_dense * 100, "sparse": rag.w_sparse * 100, "entity": rag.w_entity * 100}

    # ── Query Log ──
    query_log = []
    for sid, convos in conversations.items():
        for c in convos[-10:]:
            query_log.append({
                "query": _clean_text(c.get("query", ""), 80),
                "source_count": len(c.get("sources", [])),
                "timestamp": c.get("timestamp", 0),
            })
    query_log = sorted(query_log, key=lambda x: x["timestamp"], reverse=True)[:15]

    # ── Graph Stats ──
    try:
        graph_data = kg.get_d3_data(100)
        graph_stats = {"nodes": len(graph_data.get("nodes", [])), "edges": len(graph_data.get("links", []))}
    except Exception:
        graph_stats = {"nodes": 0, "edges": 0}

    # ── Pipeline Config ──
    pipeline = [
        {"step": "Query Input", "detail": "Multilingual detection + English translation", "icon": "message-square"},
        {"step": "HyDE Expansion", "detail": "Hypothetical Document Embeddings via LLaMA 70B", "icon": "wand-sparkles"},
        {"step": "Hybrid Retrieval", "detail": f"Dense ({rag.w_dense:.0%}) + BM25 ({rag.w_sparse:.0%}) + Entity ({rag.w_entity:.0%})", "icon": "layers-3"},
        {"step": "CRAG Assessment", "detail": "Corrective RAG self-grading: Correct / Ambiguous / Incorrect", "icon": "shield-check"},
        {"step": "SSE Streaming", "detail": "Token-by-token delivery with live quality gauges", "icon": "radio"},
        {"step": "Post-Processing", "detail": "Claim grounding, follow-ups, reading level, translation", "icon": "sparkles"},
    ]

    return jsonify({
        "models": models,
        "embedding_scatter": embedding_scatter,
        "entity_breakdown": entity_breakdown,
        "keywords": keywords,
        "chunk_lengths": chunk_lengths,
        "fusion": fusion,
        "query_log": query_log,
        "graph_stats": graph_stats,
        "pipeline": pipeline,
        "total_chunks": stats.get("total_chunks", 0),
        "total_entities": stats.get("total_entities", 0),
        "total_documents": stats.get("total_documents", 0),
        "doc_names": stats.get("document_names", []),
    })

# ══════════════════════════════════════════════════════════════
# KNOWLEDGE GRAPH
# ══════════════════════════════════════════════════════════════

@app.route("/api/knowledge-graph")
def knowledge_graph():
    max_nodes = request.args.get("max", 150, type=int)
    return jsonify(kg.get_d3_data(max_nodes))


@app.route("/api/entity/<entity_name>")
def entity_detail(entity_name):
    return jsonify(kg.get_entity_context(entity_name))


@app.route("/api/entity-search")
def entity_search():
    q = request.args.get("q", "")
    return jsonify(kg.search_entities(q))


# ══════════════════════════════════════════════════════════════
# DOCUMENT DRAFTING
# ══════════════════════════════════════════════════════════════

@app.route("/api/templates")
def templates():
    return jsonify(get_template_list())


@app.route("/api/draft", methods=["POST"])
def draft():
    data = request.json or {}
    template_id = data.get("template_id", "")
    fields = data.get("fields", {})

    if not template_id:
        return jsonify({"error": "No template selected"}), 400

    result = generate_document(template_id, fields, groq_generate)
    return jsonify(result)


@app.route("/api/draft-pdf", methods=["POST"])
def draft_pdf():
    data = request.json or {}
    document = data.get("document", {})

    if not document:
        return jsonify({"error": "No document provided"}), 400

    filename = os.path.join(tempfile.gettempdir(), "nyay_draft.pdf")
    document_to_pdf(document, filename)
    return send_file(filename, as_attachment=True,
                     download_name=f"nyay_ai_{document.get('template', 'document').lower().replace(' ', '_')}.pdf")


# ══════════════════════════════════════════════════════════════
# EXPORT CONVERSATION
# ══════════════════════════════════════════════════════════════

@app.route("/api/export-pdf", methods=["POST"])
def export_pdf():
    data = request.json or {}
    session_id = data.get("session", "default")
    memory = conversations.get(session_id, [])

    if not memory:
        return jsonify({"error": "No conversation to export"}), 400

    filename = os.path.join(tempfile.gettempdir(), "nyay_report.pdf")
    export_conversation(memory, filename)
    return send_file(filename, as_attachment=True,
                     download_name="nyay_ai_report.pdf")


# ══════════════════════════════════════════════════════════════
# SUMMARIZE
# ══════════════════════════════════════════════════════════════

@app.route("/api/summarize")
def summarize():
    if not rag.is_ready:
        return jsonify({"error": "No documents loaded"}), 400
    summary = rag.summarize()
    return jsonify({"summary": summary})


# ══════════════════════════════════════════════════════════════
# AUTO-INGEST LOCAL FILES
# ══════════════════════════════════════════════════════════════

@app.route("/api/ingest-local", methods=["POST"])
def ingest_local():
    """Ingest a local file by path (for development convenience)."""
    data = request.json or {}
    file_path = data.get("path", "").strip()
    if not file_path or not os.path.isfile(file_path):
        return jsonify({"error": "Invalid file path"}), 400

    try:
        result = rag.ingest(file_path, os.path.basename(file_path))
        kg.build_from_chunks(rag.chunks)
        return jsonify({"success": True, **result, "graph_stats": kg.get_stats()})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def auto_ingest_local_files():
    """Auto-ingest TXT/PDF files found in the samples/ directory on startup."""
    project_dir = os.path.dirname(os.path.abspath(__file__))
    samples_dir = os.path.join(project_dir, "samples")
    local_files = []

    if not os.path.isdir(samples_dir):
        print("[Nyay AI] No samples/ directory found. Skipping auto-ingest.")
        return

    for fname in os.listdir(samples_dir):
        ext = os.path.splitext(fname)[1].lower()
        if ext in (".txt", ".pdf") and not fname.startswith("."):
            local_files.append(os.path.join(samples_dir, fname))

    if not local_files:
        print("[Nyay AI] No local documents found for auto-ingest.")
        return

    def _ingest_worker():
        """Background worker to ingest files after model is ready."""
        from rag_engine import get_model
        get_model()  # Wait for embedding model
        for fpath in local_files:
            fname = os.path.basename(fpath)
            print(f"[Nyay AI] Auto-ingesting: {fname}")
            try:
                result = rag.ingest(fpath, fname)
                print(f"[Nyay AI]   -> {result.get('chunks', 0)} chunks, {result.get('entities', 0)} entities")
            except Exception as e:
                print(f"[Nyay AI]   -> Failed: {e}")

        # Build knowledge graph after all files are loaded
        if rag.is_ready:
            kg.build_from_chunks(rag.chunks)
            print(f"[Nyay AI] Knowledge graph built: {kg.get_stats()}")

        print(f"[Nyay AI] Auto-ingest complete. {len(rag.chunks)} total chunks across {len(rag.doc_names)} documents.")

    import threading
    t = threading.Thread(target=_ingest_worker, daemon=True)
    t.start()


# ══════════════════════════════════════════════════════════════
# RUN
# ══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  NYAY AI v2 — Legal Intelligence System")
    print("  http://localhost:5000")
    print("=" * 60 + "\n")

    # Auto-ingest local files on startup
    auto_ingest_local_files()

    app.run(debug=True, port=5000, threaded=True, use_reloader=False)
