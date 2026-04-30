"""
nlp_utils.py — Legal NLP Utilities for Nyay AI v2
Features:
  - Legal-aware tokenization with 120+ stopwords
  - Lightweight legal stemmer (25 rules, Latin-preserving)
  - Legal NER (6 Indian entity types via regex)
  - Semantic chunking (embedding-based topic boundaries)
  - Flesch-Kincaid readability scoring
"""

import re
import math
from typing import List, Dict, Tuple

# ══════════════════════════════════════════════════════════════
# LEGAL STOPWORDS — 120+ terms (standard English + legal filler)
# ══════════════════════════════════════════════════════════════

LEGAL_STOPWORDS = {
    # Standard English
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "shall", "can", "need", "must", "ought",
    "i", "me", "my", "we", "our", "you", "your", "he", "him", "his",
    "she", "her", "it", "its", "they", "them", "their", "this", "that",
    "these", "those", "what", "which", "who", "whom", "when", "where",
    "how", "why", "if", "then", "else", "so", "but", "or", "and", "nor",
    "not", "no", "yes", "all", "each", "every", "both", "few", "more",
    "most", "other", "some", "such", "any", "only", "own", "same", "than",
    "too", "very", "just", "also", "about", "above", "after", "before",
    "below", "between", "during", "from", "in", "into", "of", "on", "to",
    "up", "down", "out", "off", "over", "under", "again", "further",
    "once", "here", "there", "with", "without", "through", "for", "at",
    "by", "as", "until", "while", "because", "although", "since",
    # Legal filler words (PRESERVE: section, article, court, act)
    "herein", "hereof", "hereto", "hereby", "hereinafter", "hereunder",
    "thereof", "therein", "thereto", "thereby", "thereunder", "thereon",
    "whereas", "whereby", "wherein", "whereof", "notwithstanding",
    "aforesaid", "aforementioned", "pursuant", "forthwith", "henceforth",
    "inasmuch", "insofar", "whatsoever", "whosoever", "whomsoever",
    "howsoever", "whatsoever", "provided", "duly", "namely", "viz",
    "etc", "ibid", "supra", "infra", "inter", "alia", "per", "vide",
    "said", "such", "same", "above", "below", "foregoing", "following",
    "upon", "within", "respect", "regard", "reference", "concerning",
}

# ══════════════════════════════════════════════════════════════
# LATIN LEGAL TERMS — never stem these
# ══════════════════════════════════════════════════════════════

LATIN_TERMS = {
    "habeas", "corpus", "certiorari", "mandamus", "prima", "facie",
    "res", "judicata", "stare", "decisis", "amicus", "curiae",
    "suo", "motu", "locus", "standi", "ultra", "vires", "bona",
    "fide", "ratio", "decidendi", "obiter", "dictum", "dicta",
    "mens", "rea", "actus", "reus", "de", "facto", "de", "jure",
    "ex", "parte", "in", "personam", "in", "rem", "mutatis",
    "mutandis", "nemo", "judex", "causa", "sua", "audi", "alteram",
    "partem", "sub", "judice", "caveat", "emptor", "void", "voidable",
}

LEGAL_ABBREVIATIONS = {
    "ipc", "crpc", "cpc", "bns", "bnss", "bsa", "fir", "pil",
    "ngo", "nri", "pio", "oci", "rti", "nclat", "nclt", "ngt",
    "cci", "sebi", "rbi", "rera", "gst", "tds", "pan", "uid",
    "aadhar", "aadhaar", "pocso", "ndps", "pmla", "uapa", "tada",
}

# ══════════════════════════════════════════════════════════════
# STEMMER — 25 suffix rules, Latin-preserving
# ══════════════════════════════════════════════════════════════

STEM_RULES = [
    ("ational", "ate"), ("tional", "tion"), ("enci", "ence"),
    ("anci", "ance"), ("izer", "ize"), ("alli", "al"),
    ("entli", "ent"), ("ousli", "ous"), ("ization", "ize"),
    ("ation", "ate"), ("ator", "ate"), ("alism", "al"),
    ("iveness", "ive"), ("fulness", "ful"), ("ousness", "ous"),
    ("ment", ""), ("ement", ""), ("ness", ""),
    ("ities", "ity"), ("ies", "y"), ("ive", ""),
    ("ing", ""), ("tion", ""), ("able", ""),
    ("ment", ""),
]


def legal_stem(word: str) -> str:
    """Lightweight legal stemmer — preserves Latin terms and abbreviations."""
    w = word.lower()
    if w in LATIN_TERMS or w in LEGAL_ABBREVIATIONS or len(w) <= 3:
        return w
    for suffix, replacement in STEM_RULES:
        if w.endswith(suffix) and len(w) - len(suffix) + len(replacement) > 2:
            return w[:-len(suffix)] + replacement
    if w.endswith("s") and not w.endswith("ss") and len(w) > 3:
        return w[:-1]
    return w


# ══════════════════════════════════════════════════════════════
# TOKENIZER — regex-based, legal-aware
# ══════════════════════════════════════════════════════════════

TOKEN_PATTERN = re.compile(r"[a-zA-Z0-9]+(?:[-/.][a-zA-Z0-9]+)*")


def legal_tokenize(text: str, remove_stopwords: bool = True, stem: bool = True) -> List[str]:
    """Tokenize text with legal awareness."""
    tokens = TOKEN_PATTERN.findall(text.lower())
    if remove_stopwords:
        tokens = [t for t in tokens if t not in LEGAL_STOPWORDS]
    if stem:
        tokens = [legal_stem(t) for t in tokens]
    return tokens


# ══════════════════════════════════════════════════════════════
# LEGAL NER — regex-based, 6 Indian entity types
# ══════════════════════════════════════════════════════════════

NER_PATTERNS = {
    "SECTION": [
        re.compile(r"(?:Section|Sec\.?|S\.?)\s*(\d+[A-Za-z]?(?:[-/]\d*[A-Za-z]?)?)", re.I),
    ],
    "ARTICLE": [
        re.compile(r"(?:Article|Art\.?)\s*(\d+[A-Za-z]?(?:\(\d+\))?(?:\([a-z]\))?)", re.I),
    ],
    "ACT": [
        re.compile(r"(Indian Penal Code|Bharatiya Nyaya Sanhita|Code of Criminal Procedure|"
                   r"Bharatiya Nagarik Suraksha Sanhita|Indian Evidence Act|"
                   r"Bharatiya Sakshya Adhiniyam|Constitution of India|"
                   r"Information Technology Act|Right to Information Act|"
                   r"Protection of Women from Domestic Violence Act|"
                   r"Hindu Marriage Act|Muslim Personal Law|"
                   r"Consumer Protection Act|Motor Vehicles Act|"
                   r"Negotiable Instruments Act|Companies Act|"
                   r"Arbitration and Conciliation Act|"
                   r"Prevention of Corruption Act|POCSO Act|"
                   r"Narcotic Drugs and Psychotropic Substances Act|"
                   r"Dowry Prohibition Act|"
                   r"Scheduled Castes and Scheduled Tribes.*?Act|"
                   r"Arms Act|Factories Act|Mines Act|"
                   r"Industrial Disputes Act|Payment of Wages Act|"
                   r"Minimum Wages Act|Employees.*?Act|"
                   r"Transfer of Property Act|Registration Act|"
                   r"Limitation Act|Specific Relief Act|"
                   r"Indian Contract Act|Sale of Goods Act|"
                   r"Partnership Act|LLP Act|Insolvency.*?Code)", re.I),
        re.compile(r"\b(IPC|BNS|CrPC|BNSS|CPC|BSA|POCSO|NDPS|PMLA|UAPA|TADA|RERA|GST)\b"),
    ],
    "COURT": [
        re.compile(r"(Supreme Court of India|Supreme Court|High Court of [\w\s]+|"
                   r"High Court|District Court|Sessions Court|Magistrate Court|"
                   r"NCLT|NCLAT|NGT|NCDRC|SCDRC|DCDRC|"
                   r"Family Court|Labour Court|Tribunal|"
                   r"Consumer Forum|Lok Adalat)", re.I),
    ],
    "CASE": [
        re.compile(r"([A-Z][a-z]+(?:\s[A-Z][a-z]+)*\s+(?:v\.?|vs\.?|versus)\s+"
                   r"(?:State of\s+)?[A-Z][a-z]+(?:\s[A-Z][a-z]+)*(?:\s+(?:&|and)\s+"
                   r"(?:Ors\.?|Others|Anr\.?))?)", re.I),
    ],
    "CITATION": [
        re.compile(r"(\d{4}\s+[a-zA-Z]{2,5}\s+\d+)"),           # e.g., 2000 AIR 123
        re.compile(r"(\(\d{4}\)\s*\d+\s+[a-zA-Z]{2,5}\s+\d+)"), # e.g., (2000) 1 SCC 123
        re.compile(r"(AIR\s+\d{4}\s+[A-Z]+\s+\d+)"),            # e.g., AIR 1973 SC 1461
    ],
    "ABBREVIATION": [
        re.compile(r"\b(FIR|PIL|SLP|WP|CRL\.?\s*A|CRL\.?\s*MC|"
                   r"RTI|NPA|MOU|MOA|AOA|AGM|EGM|IPO|SEBI|RBI)\b"),
    ],
}


def extract_legal_entities(text: str) -> List[Dict]:
    """Extract legal named entities from text."""
    entities = []
    seen = set()
    for entity_type, patterns in NER_PATTERNS.items():
        for pattern in patterns:
            for match in pattern.finditer(text):
                value = match.group(0).strip()
                key = (entity_type, value.lower())
                if key not in seen:
                    seen.add(key)
                    entities.append({
                        "type": entity_type,
                        "text": value,
                        "start": match.start(),
                        "end": match.end(),
                    })
    return entities


# ══════════════════════════════════════════════════════════════
# SEMANTIC CHUNKING — embedding-based topic boundaries
# ══════════════════════════════════════════════════════════════

SECTION_BOUNDARY = re.compile(
    r"(?:^|\n)\s*(?:Section|Article|Chapter|Part|Schedule|Clause|Rule|Order)\s+\d+",
    re.I | re.M
)

SENTENCE_SPLIT = re.compile(r'(?<=[.!?])\s+(?=[A-Z])')


def split_sentences(text: str) -> List[str]:
    """Split text into sentences."""
    sentences = SENTENCE_SPLIT.split(text)
    return [s.strip() for s in sentences if s.strip() and len(s.strip()) > 10]


def semantic_chunk(text: str, model, max_chunk_words: int = 400,
                   similarity_threshold: float = 0.45) -> List[Dict]:
    """
    Semantic chunking using embedding similarity to detect topic boundaries.
    Falls back to sliding window if model is unavailable.
    """
    # First split on legal section boundaries
    sections = SECTION_BOUNDARY.split(text)
    if len(sections) <= 1:
        sections = [text]

    chunks = []
    for section in sections:
        sentences = split_sentences(section)
        if not sentences:
            if section.strip():
                chunks.append({"text": section.strip(), "entities": extract_legal_entities(section)})
            continue

        if len(sentences) <= 2:
            chunk_text = ' '.join(sentences)
            chunks.append({"text": chunk_text, "entities": extract_legal_entities(chunk_text)})
            continue

        try:
            embeddings = model.encode(sentences, show_progress_bar=False)
            current_chunk_sents = [sentences[0]]

            for i in range(1, len(sentences)):
                # Cosine similarity between consecutive sentences
                sim = float(embeddings[i-1] @ embeddings[i] /
                           (max(1e-8, (embeddings[i-1] @ embeddings[i-1]) ** 0.5 *
                            (embeddings[i] @ embeddings[i]) ** 0.5)))

                word_count = sum(len(s.split()) for s in current_chunk_sents)

                if sim < similarity_threshold or word_count > max_chunk_words:
                    chunk_text = ' '.join(current_chunk_sents)
                    chunks.append({
                        "text": chunk_text,
                        "entities": extract_legal_entities(chunk_text),
                    })
                    current_chunk_sents = [sentences[i]]
                else:
                    current_chunk_sents.append(sentences[i])

            if current_chunk_sents:
                chunk_text = ' '.join(current_chunk_sents)
                chunks.append({
                    "text": chunk_text,
                    "entities": extract_legal_entities(chunk_text),
                })
        except Exception:
            # Fallback to fixed-size sliding window
            words = section.split()
            for start in range(0, len(words), 340):
                chunk_text = ' '.join(words[start:start + 400])
                chunks.append({
                    "text": chunk_text,
                    "entities": extract_legal_entities(chunk_text),
                })

    return chunks


# ══════════════════════════════════════════════════════════════
# BM25 — custom implementation with legal tokenization
# ══════════════════════════════════════════════════════════════

class LegalBM25:
    """BM25 with legal-aware tokenization."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.doc_freqs = {}
        self.doc_lens = []
        self.avg_dl = 0
        self.corpus_size = 0
        self.tokenized_docs = []

    def index(self, documents: List[str]):
        """Index a corpus of documents."""
        self.tokenized_docs = [legal_tokenize(doc) for doc in documents]
        self.corpus_size = len(documents)
        self.doc_lens = [len(d) for d in self.tokenized_docs]
        self.avg_dl = sum(self.doc_lens) / max(self.corpus_size, 1)

        self.doc_freqs = {}
        for doc_tokens in self.tokenized_docs:
            unique = set(doc_tokens)
            for token in unique:
                self.doc_freqs[token] = self.doc_freqs.get(token, 0) + 1

    def score(self, query: str) -> List[float]:
        """Score all documents against a query."""
        query_tokens = legal_tokenize(query)
        scores = []

        for idx, doc_tokens in enumerate(self.tokenized_docs):
            score = 0.0
            dl = self.doc_lens[idx]
            tf_map = {}
            for t in doc_tokens:
                tf_map[t] = tf_map.get(t, 0) + 1

            for qt in query_tokens:
                if qt not in self.doc_freqs:
                    continue
                df = self.doc_freqs[qt]
                idf = math.log((self.corpus_size - df + 0.5) / (df + 0.5) + 1.0)
                tf = tf_map.get(qt, 0)
                tf_norm = (tf * (self.k1 + 1)) / (tf + self.k1 * (1 - self.b + self.b * dl / self.avg_dl))
                score += idf * tf_norm

            scores.append(score)
        return scores

    def get_top_keywords(self, n: int = 20) -> List:
        """Get top keywords by document frequency. Returns [keyword, count] pairs."""
        sorted_terms = sorted(self.doc_freqs.items(), key=lambda x: x[1], reverse=True)
        return [[t, c] for t, c in sorted_terms[:n]]


# ══════════════════════════════════════════════════════════════
# READABILITY — Flesch-Kincaid Grade Level
# ══════════════════════════════════════════════════════════════

def count_syllables(word: str) -> int:
    """Approximate syllable count."""
    word = word.lower().strip()
    if len(word) <= 3:
        return 1
    count = 0
    vowels = "aeiouy"
    prev_vowel = False
    for char in word:
        is_vowel = char in vowels
        if is_vowel and not prev_vowel:
            count += 1
        prev_vowel = is_vowel
    if word.endswith("e") and count > 1:
        count -= 1
    return max(count, 1)


def flesch_kincaid_grade(text: str) -> float:
    """Calculate Flesch-Kincaid Grade Level."""
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]
    words = re.findall(r'[a-zA-Z]+', text)

    if not sentences or not words:
        return 0.0

    avg_sentence_len = len(words) / len(sentences)
    avg_syllables = sum(count_syllables(w) for w in words) / len(words)

    grade = 0.39 * avg_sentence_len + 11.8 * avg_syllables - 15.59
    return round(max(0, min(grade, 20)), 1)


def reading_level_label(grade: float) -> str:
    """Convert grade level to human-readable label."""
    if grade <= 6:
        return "Easy (6th Grade)"
    elif grade <= 8:
        return "Standard (8th Grade)"
    elif grade <= 12:
        return "Advanced (12th Grade)"
    elif grade <= 16:
        return "College Level"
    else:
        return "Post-Graduate"
