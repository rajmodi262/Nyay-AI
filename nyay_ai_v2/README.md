<div align="center">

# ⚖️ Nyay AI

### Unified Legal Intelligence Platform

**Advanced NLP-powered legal analysis with Hybrid RAG, Knowledge Graphs, and 8 specialized AI tools.**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-2.x-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com)
[![LLaMA](https://img.shields.io/badge/LLaMA_3.3-70B-FF6F00?style=for-the-badge&logo=meta&logoColor=white)](https://groq.com)
[![D3.js](https://img.shields.io/badge/D3.js-v7-F9A03C?style=for-the-badge&logo=d3.js&logoColor=white)](https://d3js.org)

</div>

---

## 🎯 What is Nyay AI?

Nyay AI is a full-stack legal intelligence platform that lets users upload any legal document (contracts, judgments, FIRs, agreements) and interact with it using natural language in **22+ Indian languages**. It combines cutting-edge NLP techniques to provide accurate, source-cited legal answers with real-time streaming.

> **Built as an NLP course project demonstrating advanced RAG, semantic retrieval, and legal NER techniques.**

---

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                        NYAY AI v2                                │
├──────────────┬──────────────┬──────────────┬────────────────────┤
│   Frontend   │  Flask API   │  RAG Engine  │   NLP Pipeline     │
├──────────────┼──────────────┼──────────────┼────────────────────┤
│ • HTML/CSS   │ • SSE Stream │ • HyDE       │ • Legal BM25       │
│ • Vanilla JS │ • REST APIs  │ • CRAG       │ • Legal NER (7)    │
│ • D3.js      │ • PDF Export │ • Hybrid     │ • Semantic Chunk   │
│ • Web Speech │ • Auto-Ingest│   Retrieval  │ • Flesch-Kincaid   │
└──────────────┴──────────────┴──────────────┴────────────────────┘
```

---

## 🤖 NLP Models & Techniques

| Model / Technique | Type | Details |
|---|---|---|
| **LLaMA 3.3 70B** | LLM (via Groq) | Answer generation, analysis, extraction |
| **all-MiniLM-L6-v2** | Embeddings | 384-dim dense vectors, 22.7M params |
| **Custom Legal BM25** | Sparse Retrieval | 120+ legal stopwords, 25-rule Latin-preserving stemmer |
| **Legal NER** | Entity Extraction | 7 types: Section, Article, Act, Court, Case, Citation, Abbreviation |
| **HyDE** | Query Expansion | Hypothetical Document Embeddings for better retrieval |
| **CRAG** | Self-Correction | Corrective RAG with automatic web fallback |
| **Hybrid Fusion** | Retrieval | Dense (55%) + BM25 (30%) + Entity (15%) reciprocal rank fusion |
| **Semantic Chunking** | Text Splitting | Embedding-similarity topic boundary detection (threshold: 0.45) |
| **Coreference Resolution** | Context | LLM-based pronoun resolution over 4-turn memory |
| **Flesch-Kincaid** | Readability | Grade-level scoring with simplification support |

---

## ✨ Features

### Core Intelligence
- 🔍 **Hybrid RAG Q&A** — Ask questions with SSE-streamed, source-cited answers
- 🌐 **22+ Language Support** — Hindi, Tamil, Telugu, Marathi, Bengali + more via Unicode detection
- 📊 **Claim Highlighting** — Green (verified), Orange (partial), Red (unsupported) per sentence
- 🎯 **Quality Gauges** — Faithfulness, Relevancy, Precision scoring
- 📖 **Reading Level** — Flesch-Kincaid grading with one-click simplification

### 8 Specialized AI Tools
| Tool | Description |
|---|---|
| ⚔️ **AI Courtroom** | Adversarial debate — Advocate vs. Opposing Counsel vs. Judge |
| 🔥 **Risk Heatmap** | Auto-scan clauses for penalties, deadlines, termination triggers |
| 📋 **Contract Intel** | Extract structured fields — parties, dates, jurisdiction, liability caps |
| 🎯 **Cross-Examination** | Generate deposition questions with contradiction traps |
| ✅ **SmartCite Lite** | Live precedent verification via web search |
| 📝 **Adversarial Drafter** | Clause redlining with negotiation strategy |
| 🧑‍⚖️ **Legal Twin** | Situation-to-legal-pathway simulator |
| 🎬 **Judgment Movie** | Document-to-visual case storyboard |

### Visualization & UI
- 🕸️ **Knowledge Graph** — Interactive D3.js force-directed entity graph (fullscreen mode)
- 🏛️ **AI Observatory** — Real-time model registry, pipeline flow, embedding PCA, entity distribution
- 🗣️ **Animated Avatar** — SVG avatar with mouth sync, head nod, and speech bubble
- 📄 **Vault Library** — Legal document templates (Legal Notice, RTI, FIR, Rent Agreement)
- 📥 **PDF Export** — Download conversation history as formatted PDF

---

## 📂 Project Structure

```
nyay_ai_v2/
├── server.py              # Flask application (routes, SSE streaming, studio endpoints)
├── rag_engine.py          # Hybrid RAG engine (HyDE, CRAG, retrieval, LLM orchestration)
├── nlp_utils.py           # Legal NLP toolkit (BM25, NER, tokenizer, semantic chunking)
├── knowledge_graph.py     # NetworkX-based legal entity graph builder
├── evaluator.py           # Answer quality scoring (faithfulness, relevancy, precision)
├── translator.py          # Multilingual detection & translation (22 languages)
├── pdf_export.py          # PDF generation for chat export
├── requirements.txt       # Python dependencies
│
├── static/
│   ├── index.html         # Dashboard UI (avatar, tabs, panels)
│   ├── style.css          # Cinematic dark theme design system
│   ├── app.js             # Core app logic (SSE, voice I/O, studio modes)
│   ├── graph.js           # D3.js knowledge graph + fullscreen overlay
│   ├── observatory.js     # AI Observatory charts and model registry
│   └── ui3d.js            # Avatar animations and 3D effects
│
└── samples/               # Sample legal documents for testing
    └── sample_contract.txt
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Groq API key ([get one free](https://console.groq.com))

### Installation

```bash
# Clone the repository
git clone https://github.com/RajModi713/Nyay-AI.git
cd Nyay-AI

# Install dependencies
pip install -r requirements.txt

# Set your Groq API key
set GROQ_API_KEY=your_api_key_here   # Windows
export GROQ_API_KEY=your_api_key_here # Linux/Mac

# Run the server
python server.py
```

### Usage

1. Open **http://localhost:5000** in your browser
2. Click **"Click to Start"** on the avatar to enable voice
3. **Upload** a legal document (PDF/TXT) via the upload zone
4. **Ask questions** — answers stream in real-time with source citations
5. Try the **Analysis Lab** tools: Courtroom, Risk Audit, Contract Intel, etc.

---

## 🔬 How the RAG Pipeline Works

```
User Query
    │
    ▼
┌─────────────────┐
│ 1. Multilingual  │ ── Detect language (Unicode script analysis)
│    Detection     │    Translate to English if needed
└────────┬────────┘
         ▼
┌─────────────────┐
│ 2. HyDE          │ ── LLM generates hypothetical answer
│    Expansion     │    Use its embedding for retrieval
└────────┬────────┘
         ▼
┌─────────────────┐
│ 3. Hybrid        │ ── Dense: cosine similarity (55%)
│    Retrieval     │    BM25: keyword scoring (30%)
│                  │    Entity: NER overlap (15%)
└────────┬────────┘
         ▼
┌─────────────────┐
│ 4. CRAG          │ ── Score > 0.7: trust documents
│    Self-Correct  │    Score < 0.3: fallback to web
│                  │    In between: combine both
└────────┬────────┘
         ▼
┌─────────────────┐
│ 5. LLM Generate  │ ── LLaMA 3.3 70B via Groq
│    + SSE Stream  │    Token-by-token streaming
└────────┬────────┘
         ▼
┌─────────────────┐
│ 6. Post-Process  │ ── Claim grounding, Flesch-Kincaid
│                  │    Follow-ups, translate back
└─────────────────┘
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python, Flask, Threading |
| **LLM** | LLaMA 3.3 70B (Groq Cloud) |
| **Embeddings** | SentenceTransformers (all-MiniLM-L6-v2) |
| **Knowledge Graph** | NetworkX |
| **Search** | Custom BM25 + Cosine Similarity |
| **Frontend** | HTML5, Vanilla CSS, JavaScript |
| **Visualization** | D3.js v7 |
| **Speech** | Web Speech API (STT + TTS) |
| **PDF** | ReportLab |
| **Web Search** | DuckDuckGo Search API |

---

## 📜 License

This project was built as an academic NLP project at **MIT-WPU, Pune** (2026).

---

<div align="center">

**Built with ⚖️ by Raj Modi**

*Making Indian law accessible through Natural Language Processing*

</div>
