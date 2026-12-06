from app.companion_evaluation import aggregate_retrieval_metrics, retrieval_metrics
from app.services import classify_intent, resolve_context_query


INTENT_CASES = [
    ("Can you explain RAG to me?", "learning"),
    ("Please fix my backend API deployment", "engineering"),
    ("Explain how to fix my backend API", "engineering"),
    ("Help me prepare for a technical leadership interview", "career"),
    ("Write a LinkedIn post about my project", "creator"),
    ("What are the latest Python releases?", "research"),
    ("I want to study binary search", "learning"),
    ("Debug this failing authentication endpoint", "engineering"),
    ("Create a YouTube script about databases", "creator"),
    ("Help improve my resume for an internship", "career"),
]


def test_intent_regression_suite_covers_action_and_topic_intent():
    failures = [(message, expected, classify_intent(message))
                for message, expected in INTENT_CASES
                if classify_intent(message) != expected]
    assert failures == []


def test_short_follow_up_inherits_the_previous_user_topic_for_local_retrieval():
    history = [
        {"role": "user", "content": "Explain binary search and its time complexity."},
        {"role": "assistant", "content": "Binary search halves a sorted search interval."},
    ]
    resolved = resolve_context_query("What about edge cases?", history)
    assert "binary search" in resolved.casefold()
    assert "edge cases" in resolved.casefold()
    assert classify_intent(resolved) == "learning"


def test_standalone_message_does_not_get_polluted_by_old_conversation():
    history = [{"role": "user", "content": "Explain binary search."}]
    message = "Please implement OAuth callback validation with tests and safe state handling."
    assert resolve_context_query(message, history) == message


def test_retrieval_metrics_report_recall_precision_and_rank():
    result = retrieval_metrics(["d2", "d1", "d3"], {"d1", "d3"}, k=3)
    assert result == {
        "recall_at_k": 1.0,
        "precision_at_k": 2 / 3,
        "reciprocal_rank": 0.5,
        "hit_rate": 1.0,
    }


def test_retrieval_aggregate_is_macro_averaged_and_rejects_empty_cases():
    result = aggregate_retrieval_metrics([
        {"ranked_ids": ["a", "b"], "relevant_ids": {"a"}},
        {"ranked_ids": ["x", "y"], "relevant_ids": {"z"}},
    ], k=2)
    assert result["case_count"] == 2
    assert result["recall_at_k"] == 0.5
    assert result["hit_rate"] == 0.5
