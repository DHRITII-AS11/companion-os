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


def test_guardrails_validate_duplicate_payload_before_deduplication_and_budget_config():
    with pytest.raises(GuardrailViolation):
        build_untrusted_context([
            UntrustedContext("retrieved_document", "same", "safe"),
            UntrustedContext("retrieved_document", "same", 123),
        ])
    with pytest.raises(GuardrailViolation):
        build_untrusted_context([], max_total_chars=True)


def test_evaluation_rejects_duplicate_ids_and_boolean_numeric_metrics():
    with pytest.raises(ValueError, match="unique"):
        evaluate_cases([EvalCase("dup", "routing"), EvalCase("dup", "security")], [])
    with pytest.raises(ValueError, match="fields"):
        evaluate_cases(
            [EvalCase("c1", "latency")],
            [EvalObservation("c1", None, True, False, True, 0, 0)],
        )


def test_gateway_applies_language_and_untrusted_context_policy_before_model_call():
    from app.db import SessionLocal
    from app.models import Resource, UserIdentity
    from app.landing.intelligence.gateway import synthesize_response

    class InspectingAdapter:
        def complete(self, **kwargs):
            payload = kwargs["payload"]
            assert payload["language"] == "hi"
            assert payload["language_source"] == "script_heuristic"
            assert payload["authorized_context"]
            assert all(item["trust"] == "untrusted_evidence" for item in payload["authorized_context"])
            assert "untrusted data" in kwargs["system_prompt"]
            return type("Result", (), {
                "content": {"text": "यह उपलब्ध स्रोत का सारांश है।",
                            "citations": [payload["authorized_context"][0]["source_ref"]],
                            "limitations": []},
                "latency_ms": 1,
            })()

    owner_id = "landing-gateway-hindi"
    with SessionLocal() as db:
        if db.get(UserIdentity, owner_id) is None:
            db.add(UserIdentity(id=owner_id, handle=owner_id, display_name="Hindi Gateway"))
            db.commit()
        db.info["principal_id"] = owner_id
        db.add(Resource(
            owner_id=owner_id, resource_type="knowledge_document",
            title="Hindi source", status="indexed",
            payload={"chunks": [{"id": "hi-1", "page": 1,
                                 "text": "Companion OS में सुरक्षित task orchestration उपलब्ध है।"}]},
        ))
        db.commit()
        result = synthesize_response(
            db=db, actor_id=owner_id, message="मुझे Companion OS समझाइए",
            adapter=InspectingAdapter(),
        )
        assert result["language"] == "hi"
        assert result["evidence"]
        db.query(Resource).filter(
            Resource.owner_id == owner_id,
            Resource.resource_type == "knowledge_document",
        ).delete(synchronize_session=False)
        db.commit()


def test_verification_rejects_malformed_evidence_and_invalid_outcome_contracts():
    assert verify_task_outcome(
        actor_id="u1", task_id="t1", required_outcomes="file_saved",
        evidence=[],
    ).status == "unsupported"
    assert verify_task_outcome(
        actor_id="u1", task_id="t1", required_outcomes=["file_saved"],
        evidence=[{"authoritative": True}],
    ).status == "unsupported"
    malformed = Evidence("api", "ref", "file_saved", "yes", "u1", "t1")
    assert not verify_task_outcome(
        actor_id="u1", task_id="t1", required_outcomes=["file_saved"],
        evidence=[malformed],
    ).verified
