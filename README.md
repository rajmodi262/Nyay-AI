<div align="center">

<img src="ieee/screenshots_nyay/1_dashboard_landing.png" width="800" alt="Nyay AI Dashboard" style="border-radius: 10px; box-shadow: 0 4px 8px rgba(0,0,0,0.2);">

# ⚖️ Nyay AI
### Unified Legal Intelligence Platform

**Advanced NLP-powered legal analysis with Hybrid RAG, Knowledge Graphs, and 8 specialized AI agents.**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-2.x-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com)
[![LLaMA](https://img.shields.io/badge/LLaMA_3.3-70B-FF6F00?style=for-the-badge&logo=meta&logoColor=white)](https://groq.com)
[![D3.js](https://img.shields.io/badge/D3.js-v7-F9A03C?style=for-the-badge&logo=d3.js&logoColor=white)](https://d3js.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)

</div>

---

## 🧠 System Intelligence Mindmap

```mermaid
mindmap
  root((⚖️ Nyay AI))
    🧠 Retrieval Engine
      Dense Vector Search
      Legal BM25
      Named Entity Recognition
      Reciprocal Rank Fusion
    ⚡ Advanced RAG
      HyDE Query Expansion
      CRAG Self-Correction
      Web Search Fallback
    🤖 Multi-Agent Studio
      AI Courtroom
      Adversarial Drafter
      Risk Heatmap
      Legal Twin
    📊 Analytics Lab
      Entity Knowledge Graph
      Pipeline Observatory
      Flesch-Kincaid Readability
```

---

## 🎯 What is Nyay AI?

For most people in India, reading through a lengthy contract or a court judgment is genuinely difficult—the language is dense, the terminology is unfamiliar, and important details are easy to miss. 

**Nyay AI** is a full-stack legal intelligence platform that lets users upload any legal document (contracts, judgments, FIRs, agreements) and interact with it using natural language in **22+ Indian languages**. It combines cutting-edge NLP techniques to provide accurate, source-cited legal answers with real-time streaming.

---

## 🏗️ Architecture & RAG Pipeline

```mermaid
graph TD
    A[User Query & Doc Upload] --> B[Multilingual Detection & Translation]
    B --> C[HyDE Query Expansion]
    
    C --> D{Hybrid Retrieval}
    D -->|55%| E[Dense Embeddings]
    D -->|30%| F[Custom Legal BM25]
    D -->|15%| G[Entity Overlap NER]
    
    E --> H[RRF Aggregation]
    F --> H
    G --> H
    
    H --> I{CRAG Evaluation}
    I -->|Low Confidence < 0.3| J[DuckDuckGo Web Fallback]
    I -->|High Confidence > 0.7| K[LLaMA 3.3 70B Generation]
    J --> K
    
    K --> L[SSE Streamed Response]
```

---

## ✨ Core Features & AI Agents

### 1. Hybrid RAG Q&A
Ask complex legal questions and receive answers strictly grounded in the uploaded document. The pipeline uses **Reciprocal Rank Fusion** combining dense embeddings (`all-MiniLM-L6-v2`), a custom sparse legal BM25 scorer, and a rule-based Named Entity Recognition (NER) module.

### 2. Multi-Agent Studio
Beyond simple Q&A, Nyay AI features 8 highly specialized AI tools:
- ⚔️ **AI Courtroom:** Simulates an adversarial debate between an Advocate (Pro-User), Opposing Counsel, and a Neutral Judge.
- 📝 **Adversarial Drafter:** Takes a specific clause and redlines it to shift the terms in favor of the user's negotiating position.
- 🔥 **Risk Heatmap:** Auto-scans clauses for penalty triggers, deadlines, and termination conditions.
- 🧑‍⚖️ **Legal Twin:** Analyzes the document to create an interactive persona representing a specific entity (like a landlord or a company).

<div align="center">
  <img src="ieee/screenshots_nyay/5_courtroom_debate.png" width="48%">
  <img src="ieee/screenshots_nyay/7_adversarial_draft.png" width="48%">
</div>

### 3. Visual Analytics Lab
The system provides deep observability into the document structure and the AI's internal reasoning.
- 🕸️ **Knowledge Graph:** Interactive D3.js force-directed entity graph linking Acts, Sections, Courts, and Cases.
- 🏛️ **Pipeline Observatory:** Real-time visualization of the RAG flow, from language detection to token streaming.

<div align="center">
  <img src="ieee/screenshots_nyay/4_knowledge_graph.png" width="800" alt="Knowledge Graph">
</div>

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Groq API key ([Get one for free](https://console.groq.com))

### Installation

```bash
# Clone the repository
git clone https://github.com/rajmodi262/Nyay-AI.git
cd Nyay-AI/nyay_ai_v2

# Install dependencies
pip install -r requirements.txt

# Set your Groq API key
set GROQ_API_KEY=your_api_key_here   # Windows
# OR
export GROQ_API_KEY=your_api_key_here # Linux/Mac

# Run the server
python server.py
```

### Usage Instructions
1. Open **http://localhost:5000** in your web browser.
2. Click **"Click to Start"** on the 3D avatar to initialize the voice interface.
3. **Upload** a legal document (PDF or TXT) via the document zone.
4. **Ask questions** in the chat interface—answers will stream in real-time with precise source citations.
5. Explore the **Analysis Lab** tools for structured insights like Risk Heatmaps and AI Courtroom simulations.

---

## 🛠️ Tech Stack Overview

| Component | Technology | Details |
|---|---|---|
| **Backend Framework** | Python & Flask | Event-driven architecture with Server-Sent Events (SSE) |
| **Large Language Model** | LLaMA 3.3 70B | via Groq Cloud API for ultra-fast inference |
| **Embedding Model** | `all-MiniLM-L6-v2` | 384-dimensional dense vectors |
| **Knowledge Graph** | NetworkX & D3.js | Extraction and force-directed visualization of legal entities |
| **Frontend** | HTML5, CSS, Vanilla JS | No heavy frameworks, purely responsive cinematic dark theme |
| **Fallback Search** | DuckDuckGo | CRAG-triggered live web search for external validation |

---

<div align="center">
  <i>"Making Indian law accessible through natural language processing."</i><br>
  <b>Built for academic research at MIT-WPU, Pune (2026).</b>
</div>
