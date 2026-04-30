"""
translator.py — Multilingual Support for Nyay AI v2
Features:
  - Auto language detection (22 Indian languages)
  - Translation to/from English
  - Script-based language identification
"""

import re
from typing import Optional, Tuple

# ══════════════════════════════════════════════════════════════
# UNICODE SCRIPT RANGES for Indian languages
# ══════════════════════════════════════════════════════════════

SCRIPT_RANGES = {
    "hi": (0x0900, 0x097F, "Hindi (Devanagari)"),
    "mr": (0x0900, 0x097F, "Marathi (Devanagari)"),
    "bn": (0x0980, 0x09FF, "Bengali"),
    "gu": (0x0A80, 0x0AFF, "Gujarati"),
    "pa": (0x0A00, 0x0A7F, "Punjabi (Gurmukhi)"),
    "ta": (0x0B80, 0x0BFF, "Tamil"),
    "te": (0x0C00, 0x0C7F, "Telugu"),
    "kn": (0x0C80, 0x0CFF, "Kannada"),
    "ml": (0x0D00, 0x0D7F, "Malayalam"),
    "or": (0x0B00, 0x0B7F, "Odia"),
}

LANG_NAMES = {
    "en": "English", "hi": "Hindi", "mr": "Marathi", "bn": "Bengali",
    "gu": "Gujarati", "pa": "Punjabi", "ta": "Tamil", "te": "Telugu",
    "kn": "Kannada", "ml": "Malayalam", "or": "Odia", "ur": "Urdu",
    "as": "Assamese", "ne": "Nepali", "sa": "Sanskrit", "sd": "Sindhi",
    "ks": "Kashmiri", "doi": "Dogri", "mni": "Manipuri", "sat": "Santali",
    "mai": "Maithili", "bh": "Bhojpuri",
}


def detect_language(text: str) -> Tuple[str, str]:
    """
    Detect language using Unicode script analysis.
    Returns (lang_code, lang_name).
    """
    if not text or not text.strip():
        return "en", "English"

    # Count characters in each script range
    script_counts = {}
    latin_count = 0
    total_alpha = 0

    for char in text:
        cp = ord(char)
        if char.isalpha():
            total_alpha += 1
            if 0x0041 <= cp <= 0x024F:  # Latin
                latin_count += 1
            else:
                for lang, (start, end, name) in SCRIPT_RANGES.items():
                    if start <= cp <= end:
                        script_counts[lang] = script_counts.get(lang, 0) + 1
                        break

    if total_alpha == 0:
        return "en", "English"

    # If mostly Latin characters
    if latin_count / total_alpha > 0.7:
        return "en", "English"

    # Find dominant script
    if script_counts:
        dominant = max(script_counts, key=script_counts.get)
        # Disambiguate Devanagari (Hindi vs Marathi)
        if dominant in ("hi", "mr"):
            dominant = _disambiguate_devanagari(text)
        return dominant, LANG_NAMES.get(dominant, dominant)

    return "en", "English"


def _disambiguate_devanagari(text: str) -> str:
    """Disambiguate Hindi vs Marathi in Devanagari script."""
    marathi_markers = ["आहे", "नाही", "आणि", "करणे", "होते", "झाले", "मध्ये",
                       "हा", "ही", "हे", "त्या", "या", "ला", "ने", "चा", "ची", "चे"]
    hindi_markers = ["है", "हैं", "था", "थी", "और", "में", "को", "से", "पर",
                     "ने", "का", "की", "के", "यह", "वह", "इस", "उस"]

    m_score = sum(1 for m in marathi_markers if m in text)
    h_score = sum(1 for m in hindi_markers if m in text)

    return "mr" if m_score > h_score else "hi"


def translate_text(text: str, source_lang: str, target_lang: str) -> str:
    """Translate text between languages using deep-translator."""
    if source_lang == target_lang:
        return text

    try:
        from deep_translator import GoogleTranslator
        translated = GoogleTranslator(source=source_lang, target=target_lang).translate(text)
        return translated or text
    except Exception as e:
        print(f"[Translation Error] {e}")
        return text


def ensure_english(text: str) -> Tuple[str, str, str]:
    """
    Detect language, translate to English if needed.
    Returns (english_text, source_lang_code, source_lang_name).
    """
    lang_code, lang_name = detect_language(text)

    if lang_code == "en":
        return text, "en", "English"

    english_text = translate_text(text, lang_code, "en")
    return english_text, lang_code, lang_name


def translate_back(text: str, target_lang: str) -> str:
    """Translate English text back to user's language."""
    if target_lang == "en":
        return text
    return translate_text(text, "en", target_lang)
