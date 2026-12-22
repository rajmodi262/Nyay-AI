# Nyay AI

A tenant gets a long rent agreement and one clause looks wrong. Nyay AI lets them upload it and ask in their own words.

![Nyay AI analysis screen](ieee/screenshots_nyay/3_analysis_lab.png)

> **This is not legal advice.** It is a student project. A lawyer should check anything important.

## What it does

- Answers questions from the uploaded document and shows the source passage.
- Points out clauses that may carry risk.
- Draws the people, laws and sections in the document as a graph.
- Plays both sides of a short courtroom debate.
- Detects and translates 22 Indian languages.

## How it finds an answer

It searches the document twice: once by meaning and once by exact words. It then merges both lists and gives the best passages to a Llama 3.3 model through Groq.

![Map of people, laws and sections](ieee/screenshots_nyay/4_knowledge_graph.png)

## Run it

You need Python 3.10 and a free Groq key.

```bash
git clone https://github.com/rajmodi262/Nyay-AI.git
cd Nyay-AI/nyay_ai_v2
pip install -r requirements.txt
set GROQ_API_KEY=your key
python server.py
```

## How it works inside

```mermaid
flowchart LR
  F["Your document"] --> C["Pieces of text"]
  C --> S["Search by meaning"] & K["Search by words"] & G["Graph of people and laws"]
  Q["Your question"] --> S & K
  S & K --> M["Merge the lists"] --> L["Llama 3.3 on Groq"] --> A["Answer with source"]
```

## Limits

- The project report gives a 94.2% retrieval score. The test questions are not in this repository, so nobody else can check it yet.
- The only automatic test checks that testing works. Real tests are missing.
- Text goes to Groq. Do not upload private documents.

Made by a team of four at MIT-WPU.
