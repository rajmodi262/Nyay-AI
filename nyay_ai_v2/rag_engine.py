"""
rag_engine.py -- Advanced RAG Engine for Nyay AI v2
Features:
  - HyDE (Hypothetical Document Embeddings)
  - Corrective RAG (CRAG) with self-assessment
  - Hybrid retrieval: Dense (55%) + Sparse/BM25 (30%) + Entity (15%)
  - LLM-powered query expansion
  - Coreference resolution (6-turn memory)
  - Multi-signal confidence scoring
"""

import os, re, json, threading, time
import numpy as np
import fitz  # PyMuPDF
from duckduckgo_search import DDGS

from sentence_transformers import SentenceTransformer
from groq import Groq
from nlp_utils import (
    legal_tokenize, extract_legal_entities, semantic_chunk,
    LegalBM25, flesch_kincaid_grade, reading_level_label
)

# ══════════════════════════════════════════════════════════════
# MODEL LOADING — background preload
# ══════════════════════════════════════════════════════════════

_embedding_model = None
_model_lock = threading.Lock()
_model_ready = threading.Event()


def _load_model():
    global _embedding_model
    print("[Nyay AI] Loading embedding model in background...")
    _embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    _model_ready.set()
    print("[Nyay AI] Embedding model ready.")


_loader = threading.Thread(target=_load_model, daemon=True)
_loader.start()


def get_model():
    _model_ready.wait()
    return _embedding_model


def is_model_ready():
    return _model_ready.is_set()


# ══════════════════════════════════════════════════════════════
# GROQ CLIENT
# ══════════════════════════════════════════════════════════════

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "your_groq_api_key_here")
LLM_MODEL = "llama-3.3-70b-versatile"


def get_groq():
    if not GROQ_API_KEY:
        return None
    return Groq(api_key=GROQ_API_KEY)


def groq_generate(prompt: str, system: str = "", max_tokens: int = 2048) -> str:
    """Generate text using Groq LLM."""
    client = get_groq()
    if not client:
        return "[Error: GROQ_API_KEY not set]"
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    try:
        resp = client.chat.completions.create(
            model=LLM_MODEL, messages=messages, max_tokens=max_tokens, temperature=0.3
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"[LLM Error: {e}]"


def groq_stream(messages: list, max_tokens: int = 2048):
    """Stream tokens from Groq LLM."""
    client = get_groq()
    if not client:
        yield "[Error: GROQ_API_KEY not set]"
        return
    try:
        stream = client.chat.completions.create(
            model=LLM_MODEL, messages=messages, max_tokens=max_tokens,
            temperature=0.3, stream=True
        )
        for chunk in stream:
            token = chunk.choices[0].delta.content or ""
            if token:
                yield token
    except Exception as e:
        yield f"[LLM Error: {e}]"


# ══════════════════════════════════════════════════════════════
# HYDE — Hypothetical Document Embeddings
# ══════════════════════════════════════════════════════════════

def hyde_expand(query: str) -> str:
    """Generate a hypothetical document that would answer the query."""
    prompt = f"""Write a short passage (3-4 sentences) that would answer this 
legal question. Write as if you are an Indian legal textbook. Include relevant 
section numbers and act names if possible.

Question: {query}

Passage:"""
    return groq_generate(prompt, system="You are an Indian legal expert.")


# ══════════════════════════════════════════════════════════════
# MAIN RAG ENGINE CLASS
# ══════════════════════════════════════════════════════════════

class NyayRAG:
    """Advanced RAG engine with HyDE + CRAG + hybrid retrieval."""

    def __init__(self):
        self.chunks = []
        self.embeddings = None
        self.bm25 = LegalBM25()
        self.documents = []
        self.doc_names = []
        self.all_entities = []
        self.is_ready = False

        # Retrieval weights
        self.w_dense = 0.55
        self.w_sparse = 0.30
        self.w_entity = 0.15

    def ingest(self, file_path: str, file_name: str = "") -> dict:
        """Ingest a PDF/TXT document into the knowledge base."""
        model = get_model()

        # Extract text
        if file_path.lower().endswith(".pdf"):
            doc = fitz.open(file_path)
            text = ""
            for page in doc:
                text += page.get_text() + "\n"
            doc.close()
        else:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                text = f.read()

        if not text.strip():
            return {"error": "No text extracted from document"}

        # Semantic chunking
        new_chunks = semantic_chunk(text, model)
        if not new_chunks:
            return {"error": "No chunks generated"}

        # Collect entities
        all_ents = []
        for chunk in new_chunks:
            all_ents.extend(chunk.get("entities", []))

        # Compute embeddings
        chunk_texts = [c["text"] for c in new_chunks]
        new_embeddings = model.encode(chunk_texts, show_progress_bar=False)

        # Add to knowledge base
        start_idx = len(self.chunks)
        for i, chunk in enumerate(new_chunks):
            chunk["doc_name"] = file_name or os.path.basename(file_path)
            chunk["chunk_id"] = start_idx + i
        self.chunks.extend(new_chunks)

        if self.embeddings is not None:
            self.embeddings = np.vstack([self.embeddings, new_embeddings])
        else:
            self.embeddings = new_embeddings

        # Rebuild BM25 index
        self.bm25.index([c["text"] for c in self.chunks])

        # Track document
        self.doc_names.append(file_name or os.path.basename(file_path))
        self.all_entities = []
        for c in self.chunks:
            self.all_entities.extend(c.get("entities", []))

        self.is_ready = True

        return {
            "chunks": len(new_chunks),
            "total_chunks": len(self.chunks),
            "entities": len(all_ents),
            "documents": len(self.doc_names),
            "doc_name": file_name or os.path.basename(file_path),
        }

    def _hybrid_retrieve(self, query: str, top_k: int = 5,
                         use_hyde: bool = True) -> list:
        """
        Three-signal hybrid retrieval:
          - Dense cosine similarity (55%)
          - BM25 sparse retrieval (30%)
          - Legal NER entity overlap (15%)
        Optionally uses HyDE for dense retrieval.
        """
        if not self.chunks or self.embeddings is None:
            return []

        model = get_model()

        # Dense retrieval — optionally use HyDE
        if use_hyde:
            hyde_doc = hyde_expand(query)
            query_emb = model.encode(hyde_doc, show_progress_bar=False)
        else:
            query_emb = model.encode(query, show_progress_bar=False)

        # Also encode original query for entity matching
        orig_query_emb = model.encode(query, show_progress_bar=False)

        # Cosine similarities
        norms = np.linalg.norm(self.embeddings, axis=1) * np.linalg.norm(query_emb)
        norms = np.maximum(norms, 1e-8)
        dense_scores = self.embeddings @ query_emb / norms

        # Normalize dense scores
        d_min, d_max = dense_scores.min(), dense_scores.max()
        if d_max > d_min:
            dense_norm = (dense_scores - d_min) / (d_max - d_min)
        else:
            dense_norm = np.zeros_like(dense_scores)

        # BM25 sparse scores
        bm25_scores = np.array(self.bm25.score(query))
        b_max = bm25_scores.max() if bm25_scores.max() > 0 else 1.0
        bm25_norm = bm25_scores / b_max

        # Entity overlap scores
        query_entities = extract_legal_entities(query)
        query_ent_texts = {e["text"].lower() for e in query_entities}

        entity_scores = []
        for chunk in self.chunks:
            if not query_ent_texts:
                entity_scores.append(0.0)
            else:
                chunk_ent_texts = {e["text"].lower() for e in chunk.get("entities", [])}
                overlap = len(query_ent_texts & chunk_ent_texts)
                entity_scores.append(overlap / len(query_ent_texts))
        entity_scores = np.array(entity_scores)

        # Weighted fusion
        if query_ent_texts:
            combined = (self.w_dense * dense_norm +
                       self.w_sparse * bm25_norm +
                       self.w_entity * entity_scores)
        else:
            # Redistribute entity weight to dense
            combined = (0.65 * dense_norm + 0.35 * bm25_norm)

        # Get top-K
        top_indices = np.argsort(combined)[::-1][:top_k * 3]  # Get extra for dedup

        results = []
        seen_texts = set()
        for idx in top_indices:
            text_key = self.chunks[idx]["text"][:100]
            if text_key in seen_texts:
                continue
            seen_texts.add(text_key)

            results.append({
                "text": self.chunks[idx]["text"],
                "doc_name": self.chunks[idx].get("doc_name", ""),
                "chunk_id": int(idx),
                "score": float(combined[idx]),
                "dense_score": float(dense_norm[idx]),
                "bm25_score": float(bm25_norm[idx]),
                "entity_score": float(entity_scores[idx]),
                "entities": self.chunks[idx].get("entities", []),
            })

            if len(results) >= top_k:
                break

        return results

    def _crag_evaluate(self, query: str, chunks: list) -> tuple:
        """
        Corrective RAG — evaluate retrieval quality and self-correct.
        Returns: (source_type, chunks_to_use)
          source_type: "documents", "web_enhanced", "combined"
        """
        if not chunks:
            return "web_enhanced", self._web_search(query)

        avg_score = np.mean([c["score"] for c in chunks])
        top_score = chunks[0]["score"] if chunks else 0

        if top_score >= 0.7 and avg_score >= 0.5:
            return "documents", chunks
        elif top_score < 0.3:
            web_results = self._web_search(query)
            if web_results:
                return "web_enhanced", web_results
            return "documents", chunks  # fallback
        else:
            web_results = self._web_search(query)
            if web_results:
                combined = chunks + web_results
                return "combined", combined
            return "documents", chunks

    def _web_search(self, query: str) -> list:
        """DuckDuckGo web search fallback."""
        try:
            from duckduckgo_search import DDGS
            with DDGS() as ddgs:
                results = list(ddgs.text(f"Indian law {query}", max_results=3))
            return [{
                "text": f"{r.get('title', '')}: {r.get('body', '')}",
                "doc_name": "Web Search",
                "chunk_id": -1,
                "score": 0.5,
                "dense_score": 0.0,
                "bm25_score": 0.0,
                "entity_score": 0.0,
                "entities": [],
                "url": r.get("href", ""),
            } for r in results]
        except Exception:
            return []

    def query(self, user_query: str, top_k: int = 5,
              conversation_memory: list = None,
              use_hyde: bool = True) -> dict:
        """
        Full RAG query pipeline:
          1. Coreference resolution
          2. HyDE expansion
          3. Hybrid retrieval
          4. CRAG self-correction
          5. LLM answer generation (non-streaming)
          6. Follow-up suggestion generation
        """
        if not self.is_ready:
            return {"error": "No documents loaded. Please upload a PDF first."}

        # Coreference resolution
        resolved_query = user_query
        if conversation_memory and len(conversation_memory) > 0:
            resolved_query = self._resolve_coreference(user_query, conversation_memory)

        # Hybrid retrieval with HyDE
        chunks = self._hybrid_retrieve(resolved_query, top_k=top_k, use_hyde=use_hyde)

        # CRAG evaluation
        source_type, final_chunks = self._crag_evaluate(resolved_query, chunks)

        # Build context — use more chunks for better coverage
        num_chunks = min(top_k + 3, len(final_chunks))
        context = "\n\n".join([
            f"[Source {i+1}] ({c.get('doc_name', 'Unknown')}): {c['text']}"
            for i, c in enumerate(final_chunks[:num_chunks])
        ])

        # Generate answer
        system_prompt = """You are Nyay AI, an expert Indian legal intelligence assistant.
Your job is to provide detailed, accurate, and well-structured answers based on the provided source documents.

Rules:
- Synthesize information from ALL provided sources into a comprehensive answer.
- Cite specific sources as [Source N] when referencing particular facts or clauses.
- Use clear markdown headings (##) to organize your response.
- Extract and present specific details: names, dates, amounts, clause numbers, obligations, rights.
- If the question is broad (e.g., "what is this document about?"), provide a thorough overview covering key parties, purpose, major terms, and important clauses found in the sources.
- Be confident and direct. Do NOT say "the content is not fully disclosed" or "I cannot determine" — instead, present what IS available in the sources.
- If certain details are genuinely not in the provided chunks, briefly note it and move on — don't dwell on limitations."""

        user_prompt = f"""Context from the uploaded document:
{context}

Question: {resolved_query}

Provide a detailed, well-structured answer with specific facts and citations."""

        answer = groq_generate(user_prompt, system=system_prompt)

        # Generate follow-up suggestions
        followups = self._generate_followups(user_query, answer)

        # Reading level
        grade = flesch_kincaid_grade(answer)

        return {
            "answer": answer,
            "sources": final_chunks[:top_k],
            "source_type": source_type,
            "query_used": resolved_query,
            "hyde_used": use_hyde,
            "followups": followups,
            "reading_level": reading_level_label(grade),
            "reading_grade": grade,
        }

    def query_stream(self, user_query: str, top_k: int = 5,
                     conversation_memory: list = None,
                     use_hyde: bool = True):
        """
        Streaming version of query — yields tokens for SSE.
        Returns metadata first, then streams tokens.
        """
        if not self.is_ready:
            yield {"type": "error", "content": "No documents loaded."}
            return

        # Coreference resolution
        resolved_query = user_query
        if conversation_memory and len(conversation_memory) > 0:
            resolved_query = self._resolve_coreference(user_query, conversation_memory)

        # Retrieval
        chunks = self._hybrid_retrieve(resolved_query, top_k=top_k, use_hyde=use_hyde)
        source_type, final_chunks = self._crag_evaluate(resolved_query, chunks)

        # Send metadata first
        yield {
            "type": "meta",
            "sources": [{
                "text": c["text"][:200] + "...",
                "doc_name": c.get("doc_name", ""),
                "score": round(c["score"], 3),
                "entities": c.get("entities", [])[:5],
            } for c in final_chunks[:top_k]],
            "source_type": source_type,
            "query_used": resolved_query,
            "hyde_used": use_hyde,
        }

        # Build context — use more chunks for better coverage
        num_chunks = min(top_k + 3, len(final_chunks))  # Use up to 8 chunks
        context = "\n\n".join([
            f"[Source {i+1}] ({c.get('doc_name', 'Unknown')}): {c['text']}"
            for i, c in enumerate(final_chunks[:num_chunks])
        ])

        system_prompt = """You are Nyay AI, an expert Indian legal intelligence assistant.
Your job is to provide detailed, accurate, and well-structured answers based on the provided source documents.

Rules:
- Synthesize information from ALL provided sources into a comprehensive answer.
- Cite specific sources as [Source N] when referencing particular facts or clauses.
- Use clear markdown headings (##) to organize your response.
- Extract and present specific details: names, dates, amounts, clause numbers, obligations, rights.
- If the question is broad (e.g., "what is this document about?"), provide a thorough overview covering key parties, purpose, major terms, and important clauses found in the sources.
- Be confident and direct. Do NOT say "the content is not fully disclosed" or "I cannot determine" — instead, present what IS available in the sources.
- If certain details are genuinely not in the provided chunks, briefly note it and move on — don't dwell on limitations."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Context from the uploaded document:\n{context}\n\nQuestion: {resolved_query}\n\nProvide a detailed, well-structured answer with specific facts and citations."}
        ]

        # Stream answer tokens
        full_answer = ""
        for token in groq_stream(messages):
            full_answer += token
            yield {"type": "token", "content": token}

        # After streaming, send final metadata
        grade = flesch_kincaid_grade(full_answer)
        followups = self._generate_followups(user_query, full_answer)

        yield {
            "type": "done",
            "reading_level": reading_level_label(grade),
            "reading_grade": grade,
            "followups": followups,
            "full_answer": full_answer,
        }

    def _resolve_coreference(self, query: str, memory: list) -> str:
        """Resolve pronouns and references using conversation context."""
        coref_indicators = re.compile(
            r"\b(this|that|it|they|them|these|those|the same|above|"
            r"said|such|his|her|its|their|previous|mentioned)\b", re.I
        )
        if not coref_indicators.search(query):
            return query

        context = "\n".join([
            f"Q: {m.get('query', '')}\nA: {m.get('answer', '')[:200]}"
            for m in memory[-4:]
        ])

        prompt = f"""Given this conversation history:
{context}

The user now asks: "{query}"

Rewrite the user's question to be self-contained (replace pronouns like 
"this", "it", "that" with the actual legal terms they refer to).
Return ONLY the rewritten question, nothing else."""

        resolved = groq_generate(prompt)
        if resolved and not resolved.startswith("["):
            return resolved
        return query

    def _generate_followups(self, query: str, answer: str) -> list:
        """Generate smart follow-up question suggestions."""
        prompt = f"""Based on this legal Q&A, suggest exactly 4 natural follow-up 
questions a curious user would want to ask next. Keep each under 10 words.
Return ONLY a JSON array of 4 strings.

Question: {query}
Answer: {answer[:500]}

JSON array:"""

        try:
            result = groq_generate(prompt)
            # Extract JSON array
            match = re.search(r'\[.*\]', result, re.DOTALL)
            if match:
                suggestions = json.loads(match.group())
                return suggestions[:4]
        except Exception:
            pass
        return [
            "What are the penalties for this?",
            "Are there any exceptions?",
            "Which court handles this?",
            "What are recent amendments?",
        ]

    def simplify_text(self, text: str) -> dict:
        """Simplify legal text to plain language."""
        prompt = f"""Rewrite this legal text in very simple, plain language that 
a 13-year-old student would understand. Keep ALL the legal meaning but use 
everyday words. No jargon. No Latin terms. Short sentences.

Legal text: {text}

Simple version:"""

        simplified = groq_generate(prompt)
        orig_grade = flesch_kincaid_grade(text)
        simple_grade = flesch_kincaid_grade(simplified)

        return {
            "simplified": simplified,
            "original_grade": orig_grade,
            "original_level": reading_level_label(orig_grade),
            "simplified_grade": simple_grade,
            "simplified_level": reading_level_label(simple_grade),
        }

    def summarize(self) -> str:
        """Summarize all loaded documents."""
        if not self.chunks:
            return "No documents loaded."

        sample = "\n\n".join([c["text"] for c in self.chunks[:10]])
        prompt = f"""Summarize this legal document comprehensively. Include:
1. What type of document it is
2. Key provisions and sections covered
3. Important definitions
4. Rights and obligations mentioned

Document excerpts:
{sample[:3000]}

Summary:"""

        return groq_generate(prompt, system="You are a legal document analyst.")

    def get_stats(self) -> dict:
        """Get knowledge base statistics."""
        entity_types = {}
        for ent in self.all_entities:
            t = ent["type"]
            entity_types[t] = entity_types.get(t, 0) + 1

        return {
            "total_chunks": len(self.chunks),
            "total_documents": len(self.doc_names),
            "document_names": self.doc_names,
            "total_entities": len(self.all_entities),
            "entity_breakdown": entity_types,
            "bm25_keywords": self.bm25.get_top_keywords(15),
            "is_ready": self.is_ready,
        }

    # ══════════════════════════════════════════════════════════════
    # ADVANCED FUNCTIONAL PILLARS
    # ══════════════════════════════════════════════════════════════

    def extract_contract_intelligence(self) -> dict:
        """Extract structured Smart Fields from the uploaded contract."""
        if not self.chunks:
            return {"error": "No documents loaded for extraction."}

        text = "\n\n".join([c["text"] for c in self.chunks[:20]])[:8000]
        prompt = f"""Extract the following Smart Fields from this legal document. 
Return ONLY a valid JSON object with these exact keys:
"Document_Type" (string),
"Parties" (list of strings),
"Effective_Date" (string),
"Jurisdiction" (string),
"Governing_Law" (string),
"Liability_Cap" (string),
"Termination_Notice_Period" (string)

If a field is not found, use "Not explicitly stated".

Document Text:
{text}

JSON:"""
        try:
            result = groq_generate(prompt, system="You are an expert contract intelligence AI. Output only strict JSON.")
            match = re.search(r'\{.*\}', result, re.DOTALL)
            if match:
                return json.loads(match.group())
            return {"error": "Failed to parse JSON", "raw": result}
        except Exception as e:
            return {"error": str(e)}

    def adversarial_draft(self, clause_text: str) -> dict:
        """Analyze a clause from opposing counsel and generate a user-favorable redline."""
        prompt = f"""You are a shrewd corporate lawyer representing your client (the User).
Analyze the following clause proposed by Opposing Counsel. 
1. Identify hidden traps or one-sided liabilities.
2. Generate a 'Redlined' revised version of the clause that heavily protects your client.
3. Provide a brief 'Negotiation Strategy' note justifying your changes.

Return ONLY a valid JSON object with keys:
"Traps_Identified" (list of strings),
"Redlined_Clause" (string),
"Negotiation_Strategy" (string)

Opposing Counsel Clause:
{clause_text}

JSON:"""
        try:
            result = groq_generate(prompt, system="You are a brilliant negotiator. Output only strict JSON.")
            match = re.search(r'\{.*\}', result, re.DOTALL)
            if match:
                return json.loads(match.group())
            return {"error": "Failed to parse JSON", "raw": result}
        except Exception as e:
            return {"error": str(e)}

    def build_deposition_outline(self) -> dict:
        """Build a cross-examination outline from factual documents."""
        if not self.chunks:
            return {"error": "No documents loaded."}

        text = "\n\n".join([c["text"] for c in self.chunks[:15]])[:7000]
        prompt = f"""You are an expert litigator preparing for cross-examination based on the provided document (e.g., FIR, affidavit, witness statement).
Generate exactly 4 critical lines of questioning. 

Return ONLY a valid JSON array of objects. Each object must have:
"Line_Of_Questioning" (string - the topic/goal),
"Question_To_Ask" (string - the exact question),
"Expected_Answer" (string),
"Contradiction_Trap" (string - how to trap them if they deviate)

Document:
{text}

JSON Array:"""
        try:
            result = groq_generate(prompt, system="You are a trial lawyer preparing for cross-examination. Output strict JSON array.")
            match = re.search(r'\[.*\]', result, re.DOTALL)
            if match:
                return {"questions": json.loads(match.group())}
            return {"error": "Failed to parse JSON", "raw": result}
        except Exception as e:
            return {"error": str(e)}

    def check_live_citation(self, citation: str) -> dict:
        """Search DuckDuckGo to verify a precedent and see if it's good law."""
        try:
            query = f'"{citation}" Supreme Court of India "overruled" OR "upheld" OR "judgment"'
            results = DDGS().text(query, region='in-en', max_results=3)
            
            if not results:
                return {"citation": citation, "status": "Unknown", "summary": "No recent web results found.", "sources": []}
            
            snippets = "\\n".join([f"- {r['title']}: {r['body']}" for r in results])
            prompt = f"""Based on these web search snippets for the citation "{citation}", determine if this case is generally considered 'Good Law' (upheld/valid) or if it has been 'Overruled', 'Distinguished', or 'Modified'. Provide a brief 2-sentence summary.
            
Snippets:
{snippets}

Return ONLY a JSON object with keys:
"Status" (string: 'Good Law', 'Overruled', 'Mixed', or 'Unknown'),
"Summary" (string)"""
            
            analysis = groq_generate(prompt, system="You are a precedent verification AI. Output strict JSON.")
            match = re.search(r'\{.*\}', analysis, re.DOTALL)
            
            if match:
                data = json.loads(match.group())
                data["citation"] = citation
                data["sources"] = [r['href'] for r in results]
                return data
            return {"citation": citation, "status": "Analyzed", "summary": analysis, "sources": [r['href'] for r in results]}
            
        except Exception as e:
            return {"error": str(e)}
