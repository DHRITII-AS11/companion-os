"""Language and modality policy seams for Landing intelligence.

Speech capture, STT, VAD, TTS and audio retention remain Chat 04 responsibilities.
This module validates metadata and routes only already-transcribed text; it does
not process raw media or claim that a modality provider is configured.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Literal

Language = Literal["en", "hi", "hinglish", "und"]
Modality = Literal["text", "image", "document", "audio", "video", "structured_data", "code"]
SUPPORTED_LANGUAGES = frozenset({"en", "hi", "hinglish"})
SUPPORTED_MODALITIES = frozenset({"text", "image", "document", "audio", "video", "structured_data", "code"})
MAX_TEXT_CHARS = 12_000
MAX_MEDIA_ITEMS = 6

class ModalityPolicyError(ValueError):
    pass

@dataclass(frozen=True)
class ModalityPolicy:
    allowed: frozenset[str] = frozenset({"text", "image", "document", "structured_data", "code"})
    max_items: int = MAX_MEDIA_ITEMS
    max_text_chars: int = MAX_TEXT_CHARS

@dataclass(frozen=True)
class NormalizedInput:
    text: str
    language: Language
    modality: Modality
    language_source: Literal["explicit", "script_heuristic", "unknown"]

def detect_language(text: str) -> Language:
    """Conservative script heuristic; Hinglish is explicit/preference-driven only."""
    if not isinstance(text, str) or not text.strip():
        return "und"
    devanagari = sum("\u0900" <= char <= "\u097f" for char in text)
    latin = sum(char.isascii() and char.isalpha() for char in text)
    letters = devanagari + latin
    if not letters:
        return "und"
    if devanagari / letters >= 0.35:
        return "hi"
    if latin / letters >= 0.70:
        return "en"
    return "und"

def normalize_text_input(text: str, *, preferred_language: str | None = None,
                         modality: str = "text", policy: ModalityPolicy = ModalityPolicy()) -> NormalizedInput:
    if not isinstance(text, str) or not text.strip() or len(text) > policy.max_text_chars:
        raise ModalityPolicyError("Text input is empty or exceeds the configured bound")
    if modality not in policy.allowed or modality not in SUPPORTED_MODALITIES:
        raise ModalityPolicyError("Requested modality is not enabled for this actor")
    if preferred_language is not None:
        if preferred_language not in SUPPORTED_LANGUAGES:
            raise ModalityPolicyError("Preferred language is not supported")
        language: Language = preferred_language
        source = "explicit"
    else:
        language = detect_language(text)
        source = "script_heuristic" if language != "und" else "unknown"
    return NormalizedInput(text=text.strip(), language=language, modality=modality, language_source=source)

def validate_modality_manifest(modalities: list[str], *, policy: ModalityPolicy = ModalityPolicy()) -> tuple[str, ...]:
    if not isinstance(modalities, list) or not 1 <= len(modalities) <= policy.max_items:
        raise ModalityPolicyError("Modality manifest exceeds the configured item bound")
    if any(not isinstance(item, str) or item not in policy.allowed for item in modalities):
        raise ModalityPolicyError("One or more requested modalities are not enabled")
    return tuple(dict.fromkeys(modalities))
