"""Deterministic, versioned practice sheets and assessment scoring for Academy lessons.

This is a transparent assessment generator, not a trained model. It creates a
repeatable baseline sheet from lesson metadata; provider-authored items can be
added later behind the same schema and validation contract.
"""
from __future__ import annotations

from app.teaching_strategy import teaching_profile

PRACTICE_SHEET_VERSION = "1.1"

_DOMAIN_CASES = {
    "backend_api": {
        "scenario": "A payment API times out after writing an order. The client retries and duplicate orders appear.",
        "first": "Define an idempotency key and make the write path safe to retry; verify it with concurrent retry tests.",
        "failure": "Two identical requests arrive concurrently and both create a payment.",
        "diagnose": "Trace request identity and transaction boundaries, then test concurrent duplicate requests.",
    },
    "algorithms": {
        "scenario": "A binary-search implementation works for most arrays but fails when the target is at the final index.",
        "first": "Trace low, high and mid on boundary-sized arrays; verify the loop invariant and interval update.",
        "failure": "The search interval becomes empty one step too early.",
        "diagnose": "Reproduce the smallest failing input and inspect the invariant and inclusive/exclusive bounds.",
    },
    "database": {
        "scenario": "A product listing query becomes slow after data grows, while writes are also frequent.",
        "first": "Inspect the query plan, data distribution and read/write workload before choosing an index.",
        "failure": "A new index speeds reads but makes inserts and updates much slower.",
        "diagnose": "Measure selectivity, index maintenance cost and representative query plans before changing the schema.",
    },
    "system_design": {
        "scenario": "A growing service experiences traffic spikes, stale cache entries and a queue backlog.",
        "first": "Define load, consistency and latency requirements; measure the bottleneck before adding components.",
        "failure": "A downstream dependency slows down and retries amplify the traffic spike.",
        "diagnose": "Trace the dependency failure, retry policy, queue depth and backpressure behaviour.",
    },
    "deep_learning": {
        "scenario": "A neural network reaches excellent training accuracy but performs poorly on unseen validation data.",
        "first": "Inspect data splits, leakage, model capacity and regularisation; use held-out error analysis.",
        "failure": "Training loss falls while validation loss rises across epochs.",
        "diagnose": "Check generalisation, data leakage and overfitting before changing the architecture blindly.",
    },
    "operating_systems": {
        "scenario": "A multithreaded application occasionally corrupts shared state under load.",
        "first": "Identify shared mutable state and reproduce the race; choose synchronization based on the required invariant.",
        "failure": "Two threads update the same counter and one update disappears.",
        "diagnose": "Trace the interleaving and protect the critical state transition with an appropriate synchronization primitive.",
    },
    "security": {
        "scenario": "A signed-in user changes a resource ID in an API request and can view another customer's record.",
        "first": "Enforce server-side object-level authorization for the authenticated principal on every resource access.",
        "failure": "The UI hides a button but a direct API request still performs the protected action.",
        "diagnose": "Test the trust boundary directly and verify authorization in the backend handler, not only in the UI.",
    },
    "networking": {
        "scenario": "A hostname resolves correctly, but clients cannot establish a TCP connection to the service.",
        "first": "Test each layer independently: route, destination port, firewall, listener and connection state.",
        "failure": "DNS succeeds but the TCP handshake never completes.",
        "diagnose": "Capture the exchange and locate the first missing or rejected step instead of changing DNS blindly.",
    },
    "automation": {
        "scenario": "A deployment workflow retries after a timeout and creates duplicate cloud resources.",
        "first": "Make the operation idempotent, record its state and define safe retry and rollback behaviour.",
        "failure": "A job partially succeeds, then a retry repeats the completed side effects.",
        "diagnose": "Inspect the execution checkpoint and side effects; make reruns safe before increasing retries.",
    },
    "reverse_engineering": {
        "scenario": "You receive an authorised sample binary with no source code and need to explain one function's behaviour.",
        "first": "Record the sample hash and environment, inspect metadata and control flow, then test a safe hypothesis in isolation.",
        "failure": "A disassembly suggests a function purpose but runtime behaviour contradicts the guess.",
        "diagnose": "Cross-check the static hypothesis with controlled observations and preserve reproducible evidence.",
    },
    "web": {
        "scenario": "A browser submits a checkout form twice after a slow response and the user sees duplicate orders.",
        "first": "Make the server-side operation idempotent, validate the request and show a clear pending state to the user.",
        "failure": "The UI disables the button, but a replayed request still creates a second order.",
        "diagnose": "Trace the browser request and backend write path; enforce duplicate protection at the server boundary.",
    },
    "programming": {
        "scenario": "A reusable function passes normal tests but returns an incorrect result for empty input.",
        "first": "Specify the function contract and boundary cases, then write a minimal failing test before changing the code.",
        "failure": "A function mutates a list that the caller expected to remain unchanged.",
        "diagnose": "Trace object ownership and side effects, then test the contract with shared and empty inputs.",
    },
}


def build_practice_sheet(lesson: dict, course_title: str) -> dict:
    title = str(lesson.get("title") or "this lesson")
    requested_domain = str(lesson.get("teaching_domain") or "").casefold()
    resolved_domain = teaching_profile(course_title, title).get("domain")
    domain = requested_domain if requested_domain in _DOMAIN_CASES else resolved_domain if resolved_domain in _DOMAIN_CASES else "programming"
    explanation = str(lesson.get("precise_explanation") or lesson.get("explanation") or "").strip()
    misconceptions = [str(x).strip() for x in lesson.get("common_misconceptions", []) if str(x).strip()]
    misconception = misconceptions[0] if misconceptions else f"Knowing the name of {title} is the same as understanding when it applies."
    misconception_fix = explanation or f"Explain the mechanism behind {title}, state its assumptions, and test its boundaries."
    scenario = str(lesson.get("engineering_scenario") or f"A small product team needs to apply {title} in {course_title}.")
    transfer = str(lesson.get("transfer_example") or f"Apply {title} after changing one important input, constraint or failure condition.")
    lab = lesson.get("engineering_lab") or {}
    project_tasks = lesson.get("project_ladder") or []
    case = _DOMAIN_CASES.get(domain, _DOMAIN_CASES["programming"])
    mcqs = [
        {
            "id": "mcq-01", "type": "mcq", "difficulty": "intermediate",
            "prompt": f"🧠 A teammate claims: “{misconception}” Which response is the strongest engineering correction?",
            "options": [
                {"id": "a", "text": misconception_fix},
                {"id": "b", "text": "Accept the claim if the happy-path demo works once."},
                {"id": "c", "text": "Memorise the terminology; implementation details are secondary."},
                {"id": "d", "text": "Ignore assumptions and choose whichever tool is most popular."},
            ],
            "correct_option": "a",
            "option_rationales": {"a": "Correct: explains the mechanism and its assumptions.", "b": "A single happy-path demo does not test boundaries or reliability.", "c": "Terminology alone cannot explain behaviour or justify a design.", "d": "Popularity is not evidence that a choice fits the constraints."},
            "explanation": "The best answer explains the mechanism and its assumptions rather than relying on a slogan or one successful demo.",
            "skill": domain, "concept_id": str(lesson.get("concept_id") or title.casefold().replace(" ", "-")), "misconception_id": "terminology-vs-mechanism",
        },
        {
            "id": "mcq-02", "type": "mcq", "difficulty": "intermediate",
            "prompt": f"🔍 In this domain-specific case — {case['scenario']} — what should an engineer do FIRST?",
            "options": [
                {"id": "a", "text": "Start coding immediately and investigate failures only after release."},
                {"id": "b", "text": case["first"]},
                {"id": "c", "text": "Choose the most complex architecture to avoid future redesign."},
                {"id": "d", "text": "Skip tests because the concept was covered in the lesson."},
            ],
            "correct_option": "b",
            "option_rationales": {"a": "Coding before understanding constraints creates avoidable rework and release risk.", "b": "Correct: " + case["first"], "c": "Complexity without a requirement adds cost and failure modes.", "d": "Lesson exposure does not replace tests of actual behaviour."},
            "explanation": f"Domain reasoning: {case['first']} Engineering starts with constraints and observable behaviour; implementation follows a testable model.",
            "skill": domain,
        },
        {
            "id": "mcq-03", "type": "mcq", "difficulty": "advanced",
            "prompt": f"⚙️ Boundary incident: {case['failure']} What is the best engineering response?",
            "options": [
                {"id": "a", "text": "Remove the failing test because the normal case already passed."},
                {"id": "b", "text": "Increase complexity until the failure disappears."},
                {"id": "c", "text": case["diagnose"]},
                {"id": "d", "text": "Assume the platform is unreliable without collecting evidence."},
            ],
            "correct_option": "c",
            "option_rationales": {"a": "Removing a failing test hides evidence rather than fixing the defect.", "b": "Adding complexity without diagnosis may hide the cause and worsen maintainability.", "c": "Correct: " + case["diagnose"], "d": "Blaming the platform without evidence is not a diagnosis."},
            "explanation": f"A boundary failure is evidence about the model's assumptions. {case['diagnose']}",
            "skill": domain,
        },
        {
            "id": "mcq-04", "type": "mcq", "difficulty": "advanced",
            "prompt": f"🔄 Which task best proves that you can transfer {title} beyond the exact example shown in the lesson?",
            "options": [
                {"id": "a", "text": "Repeat the same example with identical inputs."},
                {"id": "b", "text": "Copy the worked solution without explaining it."},
                {"id": "c", "text": "Recite the definition from memory."},
                {"id": "d", "text": transfer},
            ],
            "correct_option": "d",
            "option_rationales": {"a": "Repeating identical inputs measures repetition, not transfer.", "b": "Copying without explanation provides no evidence of independent reasoning.", "c": "Recalling a definition does not show application in a new context.", "d": "Correct: a changed constraint tests whether the concept generalises."},
            "explanation": "Transfer requires applying the idea after a meaningful condition changes and explaining why the result changes.",
            "skill": domain,
        },
    ]
    short_answers = [
        {"id": "written-01", "type": "short_answer", "difficulty": "intermediate",
         "prompt": f"✍️ Explain {title} in your own words. Include the problem it solves, its mechanism, one assumption and one limitation.",
         "min_words": 45, "rubric": ["conceptual accuracy", "causal reasoning", "assumptions", "limitations"]},
        {"id": "written-02", "type": "short_answer", "difficulty": "advanced",
         "prompt": f"🧩 Transfer challenge: {transfer} Describe your approach and explain what you would test.",
         "min_words": 60, "rubric": ["transfer", "trade-off reasoning", "test strategy", "clarity"]},
    ]
    homework = [
        {"id": "homework-01", "type": "homework", "title": "🔧 Build a small, testable implementation",
         "brief": str(lab.get("objective") or f"Build a small implementation or experiment demonstrating {title}."),
         "acceptance_criteria": ["works for a normal case", "handles at least two edge/failure cases", "includes reproducible tests or experiment steps", "explains one design trade-off"],
         "deliverable": str(lab.get("deliverable") or "Source/notebook, tests, and a short README with setup and results."),
         "estimated_hours": 2},
        {"id": "homework-02", "type": "homework", "title": "🏢 Industry case study",
         "brief": f"{scenario} Prepare a practical solution for a resource-constrained startup or a growing engineering organisation. State the users, constraints, expected load or scale, risks, and why your design is appropriate.",
         "acceptance_criteria": ["problem and users are explicit", "constraints and assumptions are stated", "solution is technically plausible", "failure modes and operational costs are discussed", "success metrics are measurable"],
         "deliverable": "A concise engineering proposal, architecture/flow diagram, and risk/metric table.",
         "context_mode": "source-informed hypothetical scenario" if lesson.get("references") or lesson.get("source_excerpt") else "hypothetical industry scenario",
         "source_references": lesson.get("references", [])[:5] if isinstance(lesson.get("references"), list) else [],
         "source_excerpt": str(lesson.get("source_excerpt", ""))[:1200],
         "provenance_notice": "The assignment scenario is hypothetical. Source references support the underlying technical concepts; they do not prove that a named company used this exact design.",
         "estimated_hours": 3},
        {"id": "homework-03", "type": "homework", "title": "🚀 Improve an existing solution",
         "brief": f"Find or create a deliberately limited implementation of {title}. Improve it for reliability, performance, security or maintainability; justify the change with evidence.",
         "acceptance_criteria": ["baseline behaviour is recorded", "change is justified by evidence", "before/after comparison is included", "regressions are tested", "limitations are documented"],
         "deliverable": "A pull request or patch, test evidence, and an engineering decision note.",
         "estimated_hours": 4},
    ]
    misconception_map = {
        "mcq-01": "mechanism-vs-terminology",
        "mcq-02": "requirements-before-implementation",
        "mcq-03": "boundary-condition-reasoning",
        "mcq-04": "transfer-not-recall",
    }
    concept_id = str(lesson.get("concept_id") or title.casefold().replace(" ", "-"))
    for question in mcqs:
        question["concept_id"] = concept_id
        question["misconception_id"] = misconception_map.get(question["id"], "conceptual-reasoning")

    return {
        "version": PRACTICE_SHEET_VERSION,
        "title": f"Practice sheet: {title}",
        "welcome": "🌱 You do not need to get everything right first time. Think aloud, test your assumptions, and use the hints from the lesson when you get stuck.",
        "lesson_title": title,
        "course_title": course_title,
        "mcqs": mcqs,
        "written_questions": short_answers,
        "homework": homework,
        "submission_note": "Submit your answers after the lesson. MCQs are auto-scored; written answers and homework remain pending review until a reviewer or a separately configured evaluator checks them.",
        "source_notice": "Generated from the lesson's current structured content. Review technical correctness before treating it as authoritative.",
    }


def score_mcqs(sheet: dict, answers: dict) -> dict:
    questions = sheet.get("mcqs", [])
    correct = 0
    results = []
    for question in questions:
        selected = str(answers.get(question["id"], "")).strip().lower()
        expected = question["correct_option"]
        is_correct = selected == expected
        correct += int(is_correct)
        results.append({
            "question_id": question["id"], "selected_option": selected or None,
            "correct_option": expected, "is_correct": is_correct,
            "skill": question.get("skill"), "concept_id": question.get("concept_id"),
            "misconception_id": None if is_correct else question.get("misconception_id"),
            "explanation": question["explanation"],
            "selected_rationale": question.get("option_rationales", {}).get(selected),
            "correct_rationale": question.get("option_rationales", {}).get(expected),
        })
    total = len(questions)
    return {"score": correct, "total": total, "percentage": round(correct / total * 100) if total else 0, "results": results}



def validate_practice_sheet(sheet: dict) -> dict:
    """Deterministic question-quality gates before a sheet is served."""
    errors = []
    warnings = []
    questions = sheet.get("mcqs", [])
    ids = [item.get("id") for item in questions]
    if len(ids) != len(set(ids)):
        errors.append("Question IDs must be unique.")
    if not questions:
        errors.append("A practice sheet must contain at least one MCQ.")
    for item in questions:
        if len(str(item.get("prompt", "")).strip()) < 20:
            errors.append(f"{item.get('id')}: question prompt is too short to establish a meaningful scenario.")
        if item.get("difficulty") not in {"beginner", "intermediate", "advanced"}:
            errors.append(f"{item.get('id')}: difficulty must be beginner, intermediate or advanced.")
        if not item.get("concept_id") or not item.get("misconception_id"):
            errors.append(f"{item.get('id')}: concept and misconception identifiers are required.")
        options = item.get("options", [])
        option_ids = [option.get("id") for option in options]
        if len(options) != 4 or len(option_ids) != len(set(option_ids)):
            errors.append(f"{item.get('id')}: exactly four uniquely identified options are required.")
        if sum(option == item.get("correct_option") for option in option_ids) != 1:
            errors.append(f"{item.get('id')}: exactly one defensible correct option is required.")
        if len({str(option.get("text", "")).strip().casefold() for option in options}) != len(options):
            errors.append(f"{item.get('id')}: duplicate option text detected.")
        if any(len(str(option.get("text", "")).strip()) < 8 for option in options):
            warnings.append(f"{item.get('id')}: an option may be too short to be a meaningful distractor.")
        if not str(item.get("explanation", "")).strip():
            errors.append(f"{item.get('id')}: answer explanation is required.")
        rationales = item.get("option_rationales", {})
        if not isinstance(rationales, dict) or set(rationales) != set(option_ids) or any(len(str(value).strip()) < 12 for value in rationales.values()):
            errors.append(f"{item.get('id')}: every option requires a meaningful rationale.")
    difficulties = sorted({str(item.get("difficulty", "unknown")) for item in questions})
    if len(difficulties) < 2:
        warnings.append("Question set has limited difficulty variation.")
    correct_positions = [item.get("correct_option") for item in questions]
    if correct_positions and max(correct_positions.count(value) for value in set(correct_positions)) > len(correct_positions) * 0.75:
        warnings.append("Correct-answer positions are unusually concentrated; review for answer-pattern bias.")
    prompts = [str(item.get("prompt", "")).strip().casefold() for item in questions]
    if len(prompts) != len(set(prompts)):
        errors.append("Question prompts must not be duplicated.")
    return {"valid": not errors, "errors": errors, "warnings": warnings,
            "question_count": len(questions), "difficulty_coverage": difficulties,
            "correct_answer_distribution": {value: sum(str(item.get("correct_option")) == value for item in questions) for value in sorted({str(value) for value in correct_positions})}}


def adaptive_remediation(sheet: dict, scored: dict) -> dict:
    """Turn wrong-answer evidence into targeted next steps, not a mastery claim."""
    wrong = [item for item in scored.get("results", []) if not item.get("is_correct")]
    missed = list(dict.fromkeys(item.get("concept_id") or item.get("skill") or "core concept" for item in wrong))
    misconception_ids = list(dict.fromkeys(item.get("misconception_id") for item in wrong if item.get("misconception_id")))
    if not wrong:
        return {"status": "no_missed_mcqs", "weak_concepts": [],
                "next_steps": ["Try a new transfer scenario with changed constraints."],
                "mastery_claim": False}
    return {"status": "targeted_revision_recommended", "weak_concepts": missed,
            "misconception_ids": misconception_ids,
            "next_steps": ["Re-read the lesson explanation for: " + ", ".join(missed),
                           "Explain the mechanism without using the original example.",
                           "Attempt a fresh question set with a changed scenario."],
            "mastery_claim": False}
