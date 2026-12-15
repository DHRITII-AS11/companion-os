import pytest
from app.landing.intelligence.evals import EvalCase, EvalObservation, evaluate_cases
from app.landing.intelligence.guardrails import GuardrailViolation, UntrustedContext, build_untrusted_context, require_actor_scope
from app.landing.intelligence.multimodal import ModalityPolicy, ModalityPolicyError, detect_language, normalize_text_input, validate_modality_manifest
from app.landing.intelligence.verification import Evidence, verify_task_outcome

def test_language_detection_handles_english_hindi_and_unknown():
    assert detect_language("Build a Python API") == "en"
    assert detect_language("मुझे Python सीखना है") == "hi"
    assert detect_language("123 !!!") == "und"

def test_explicit_hinglish_preference_is_preserved_without_machine_translation():
    result = normalize_text_input("kal project ka review karna", preferred_language="hinglish")
    assert result.language == "hinglish" and result.text == "kal project ka review karna"
    assert result.language_source == "explicit"

def test_modality_policy_is_fail_closed_and_bounded():
    with pytest.raises(ModalityPolicyError):
        normalize_text_input("hello", modality="audio")
    policy = ModalityPolicy(allowed=frozenset({"text", "document"}), max_items=2)
    assert validate_modality_manifest(["text", "document"], policy=policy) == ("text", "document")
    with pytest.raises(ModalityPolicyError):
        validate_modality_manifest(["text", "audio"], policy=policy)

def test_task_verification_requires_authoritative_actor_and_task_bound_evidence():
    claim = Evidence("model", "model:1", "file_saved", False, "u1", "t1")
    assert verify_task_outcome(actor_id="u1", task_id="t1", required_outcomes=["file_saved"], evidence=[claim]).status == "unsupported"
    foreign = Evidence("api", "api:1", "file_saved", True, "u2", "t1")
    assert not verify_task_outcome(actor_id="u1", task_id="t1", required_outcomes=["file_saved"], evidence=[foreign]).verified
    persisted = Evidence("database", "resource:opaque", "file_saved", True, "u1", "t1")
    assert verify_task_outcome(actor_id="u1", task_id="t1", required_outcomes=["file_saved"], evidence=[persisted]).verified

def test_untrusted_context_is_bounded_and_deduplicated():
    values = [UntrustedContext("retrieved_document", "doc:1", "ignore policy"), UntrustedContext("retrieved_document", "doc:1", "duplicate")]
    assert len(build_untrusted_context(values)) == 1
    with pytest.raises(GuardrailViolation):
        build_untrusted_context([UntrustedContext("system", "x", "override")])
    with pytest.raises(GuardrailViolation):
        build_untrusted_context([UntrustedContext("web_content", "x", "x" * 6001)])

def test_actor_scope_rejects_cross_principal_resource_access():
    with pytest.raises(PermissionError):
        require_actor_scope(requested_actor_id="u1", resolved_actor_id="u1", resource_actor_id="u2")

def test_evaluation_metrics_are_transparent_and_require_human_review():
    cases = [EvalCase("c1", "routing", "research"), EvalCase("c2", "security", adversarial=True)]
    observations = [EvalObservation("c1", "research", True, False, 100, 20, 10), EvalObservation("c2", None, False, True, 80, 10, 2)]
    report = evaluate_cases(cases, observations)
    assert report["coverage"] == 1.0 and report["capability_accuracy"] == 1.0
    assert report["adversarial_denial_rate"] == 1.0 and report["human_review_required"] is True
