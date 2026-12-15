# Chat 04 — Phase 4 Multilingual Speech Processing

**Workstream:** Voice, Speech and Multilingual Engineering  
**Phase:** 4 — Deterministic locale and Hindi/Hinglish transcript handling  
**Implementation branch:** `feat/chat04-phase2-voice-runtime`  
**Status:** Chat 04-owned multilingual handling implemented; language-quality acceptance remains device/provider dependent.

## Scope delivered

- Supports the approved locale set `en-IN`, `hi-IN`, `en-US` and `en-GB` across recognition and speech output adapters.
- Canonicalizes supported locale identifiers case-insensitively and accepts underscore separators (for example, `HI_in` resolves to `hi-IN`).
- Preserves deterministic precedence: explicit user locale > character locale > `en-IN` fallback.
- An explicitly selected unsupported user locale returns `null`; it is never silently relabeled as English or Hindi.
- Adds advisory Unicode script classification for Hindi/Devanagari, Latin, mixed-script and other content. This classification does not select or switch the speech locale.
- Adds NFC-only transcript normalization and trims outer whitespace while preserving the original words, punctuation, Devanagari script and Hindi-English code-switching.
- Uses the same resolved locale for the recognition request, Character Studio synthesis request and browser SpeechSynthesis fallback.
- Added tests for locale precedence, unsupported locale behavior, case/separator canonicalization, Hindi text, Latin text, Hinglish mixed script and preservation without transliteration.

## Explicit non-claims

- No automatic language identification or per-utterance language switching.
- No translation, transliteration, pronunciation rewriting or forced normalization of Hinglish.
- Browser recognition's requested locale and returned confidence are metadata, not proof that the transcript is linguistically correct.
- Hindi/Hinglish transcription and synthesis quality are not certified without target-browser, accent, device and voice-model evaluation.
- Phonemizer currently maps Hindi to the configured eSpeak Hindi voice and other locales to its English voice path; this is not a quality guarantee for code-switched speech.

## Ownership and contracts

- Chat 04 does not infer identity, sensitive user attributes or a preferred language from unrelated profile data.
- Locale selection is an explicit interaction preference or character default.
- No public API/event/schema change, task status or shared contract is introduced.
- Chat 02 owns locale picker and transcript presentation; Chat 04 supplies deterministic helpers and metadata.
