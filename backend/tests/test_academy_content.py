from fastapi.testclient import TestClient
from app.main import app



def _seed_catalog_as_master(client, monkeypatch):
    """Exercise the production master-only seed boundary without weakening learner auth."""
    from app.config import settings
    monkeypatch.setattr(settings, "api_token", "M" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "S" * 48)
    response = client.post("/api/v1/academy/courses/catalog/seed",
                           headers={"Authorization": "Bearer " + "M" * 48}, json={})
    assert response.status_code == 200, response.text
    # Continue the legacy-local learner assertions in the test environment.
    monkeypatch.setattr(settings, "api_token", "")


def _lesson(title="Binary search foundations", order=0):
    return {
        "title": title,
        "objectives": ["Explain the invariant", "Trace each search interval"],
        "prerequisites": ["Arrays", "Comparison operators"],
        "explanation": "Binary search repeatedly reduces a sorted search interval while maintaining a precise invariant about where the target can still exist.",
        "examples": [{"input": "[1, 3, 5, 7], target=5", "output": "index 2", "steps": ["mid=1", "mid=2", "found"]}],
        "practice_questions": [{"question": "Why must the input be sorted?", "hint": "Consider the direction of the discarded half."}],
        "hints": ["State the interval invariant before changing the bounds."],
        "references": [{"label": "Algorithm reference", "url": "https://cp-algorithms.com/num_methods/binary_search.html"}],
        "difficulty": "beginner", "estimated_minutes": 25, "order": order,
    }


def test_academy_course_lesson_crud_ordering_and_progress_lifecycle():
    with TestClient(app) as client:
        course = client.post("/api/v1/academy/courses", json={"title": "Algorithm Engineering", "description": "Core search and sorting techniques.", "level": "beginner-to-advanced", "tags": ["DSA", "algorithms"]})
        assert course.status_code == 200
        course_id = course.json()["id"]
        lesson = client.post(f"/api/v1/academy/courses/{course_id}/lessons", json=_lesson())
        assert lesson.status_code == 200
        lesson_id = lesson.json()["id"]
        duplicate_order = client.post(f"/api/v1/academy/courses/{course_id}/lessons", json=_lesson("Linear search", 0))
        assert duplicate_order.status_code == 409
        duplicate_title = client.post(f"/api/v1/academy/courses/{course_id}/lessons", json=_lesson("Binary search foundations", 1))
        assert duplicate_title.status_code == 409
        completed = client.post(f"/api/v1/academy/courses/{course_id}/lessons/{lesson_id}/complete", json={"reflection": "I traced the interval invariant on an even-sized array and verified the boundary updates on an absent target.", "confidence": 4})
        assert completed.status_code == 200
        assert completed.json()["course"]["progress_percent"] == 100
        progress = client.get(f"/api/v1/academy/courses/{course_id}/progress").json()
        assert progress["completed_lessons"] == 1
        edited = client.patch(f"/api/v1/academy/courses/{course_id}/lessons/{lesson_id}", json={"explanation": "Binary search repeatedly reduces a sorted interval while maintaining an invariant. This revised explanation introduces an additional edge-case discussion."})
        assert edited.status_code == 200 and edited.json()["version"] == 2
        assert client.get(f"/api/v1/academy/courses/{course_id}/progress").json()["completed_lessons"] == 0
        assert client.get(f"/api/v1/academy/courses/{course_id}/lessons/{lesson_id}").json()["progress"]["status"] == "needs_refresh"
        deleted = client.delete(f"/api/v1/academy/courses/{course_id}/lessons/{lesson_id}")
        assert deleted.status_code == 200
        assert client.get(f"/api/v1/academy/courses/{course_id}").json()["lesson_count"] == 0
        removed = client.delete(f"/api/v1/academy/courses/{course_id}")
        assert removed.status_code == 200
        assert client.get(f"/api/v1/academy/courses/{course_id}").status_code == 404


def test_academy_lesson_cross_course_access_and_generic_mutation_are_blocked():
    with TestClient(app) as client:
        first = client.post("/api/v1/academy/courses", json={"title": "Course One"}).json()
        second = client.post("/api/v1/academy/courses", json={"title": "Course Two"}).json()
        lesson = client.post(f"/api/v1/academy/courses/{first['id']}/lessons", json=_lesson()).json()
        assert client.get(f"/api/v1/academy/courses/{second['id']}/lessons/{lesson['id']}").status_code == 404
        assert client.post("/api/v1/resources/course", json={"title": "Bypass course rules", "payload": {}}).status_code == 409
        assert client.post("/api/v1/resources/lesson", json={"title": "Bypass lesson rules", "payload": {}}).status_code == 409


def test_legacy_generate_lesson_route_creates_a_linked_course_lesson():
    with TestClient(app) as client:
        generated = client.post("/api/v1/academy/generate-lesson", params={"course_title": "Generated Systems Course", "lesson_title": "Concurrency Basics"})
        assert generated.status_code == 200
        lesson = generated.json()
        assert lesson["payload"]["course_id"]
        course = client.get(f"/api/v1/academy/courses/{lesson['payload']['course_id']}")
        assert course.status_code == 200
        assert course.json()["lessons"][0]["title"] == "Concurrency Basics"


def test_academy_lesson_reordering_is_atomic_and_requires_complete_permutation():
    with TestClient(app) as client:
        course = client.post("/api/v1/academy/courses", json={"title": "Reorder Course"}).json()
        first = client.post(f"/api/v1/academy/courses/{course['id']}/lessons", json=_lesson("First lesson", 0)).json()
        second = client.post(f"/api/v1/academy/courses/{course['id']}/lessons", json=_lesson("Second lesson", 1)).json()
        invalid = client.post(f"/api/v1/academy/courses/{course['id']}/lessons/reorder", json={"lesson_ids": [first["id"], first["id"]]})
        assert invalid.status_code == 422
        reordered = client.post(f"/api/v1/academy/courses/{course['id']}/lessons/reorder", json={"lesson_ids": [second["id"], first["id"]]})
        assert reordered.status_code == 200
        assert [(item["id"], item["order"]) for item in reordered.json()["lessons"]] == [(second["id"], 0), (first["id"], 1)]


def test_goal_based_course_generation_creates_full_practical_curriculum(monkeypatch):
    import app.llm as llm
    monkeypatch.setattr(llm, "model_is_configured", lambda: False)
    with TestClient(app) as client:
        response = client.post("/api/v1/academy/courses/generate", json={
            "goal": "Become capable of building secure REST APIs",
            "target_outcome": "Build and test an authenticated API backed by a database",
            "learner_level": "beginner",
            "lesson_count": 6,
        })
        assert response.status_code == 200, response.text
        course = response.json()
        assert course["generation_mode"] == "deterministic-scaffold"
        assert course["generated_by"] == "academy-course-generator"
        assert course["lesson_count"] == 6
        assert course["curriculum"]["concept_graph"]["validation"]["valid"] is True
        assert course["curriculum"]["concept_graph"]["entry_requirements"]
        assert all(lesson["concept_id"] for lesson in course["lessons"])
        readiness = client.get(f"/api/v1/academy/courses/{course['id']}/curriculum/readiness")
        assert readiness.status_code == 200, readiness.text
        assert course["chapter_count"] == 3
        assert [chapter["title"] for chapter in course["chapters"]] == ["Foundations", "Applied Engineering", "Capstone & Production"]
        assert len(course["lessons"]) == 6
        first = course["lessons"][0]
        assert len(first["objectives"]) >= 2
        assert len(first["stage_content"]) == 7
        assert first["engineering_scenario"]
        assert first["solution_approach"]
        assert first["practice_questions"]
        assert first["progress"] is None
        assert course["progress_percent"] == 0
        assert course["learning_path"]["id"]
        path = client.get(f"/api/v1/academy/paths/{course['learning_path']['id']}")
        assert path.status_code == 200
        assert len(path.json()["nodes"]) == 6
        assert path.json()["nodes"][0]["unlocked"] is True
        assert all(node["status"] == "locked" for node in path.json()["nodes"][1:])


def test_goal_based_course_generation_uses_configured_model_and_validates_shape(monkeypatch):
    import app.llm as llm
    generated_lessons = []
    for index in range(4):
        generated_lessons.append({
            "title": f"Practical API level {index + 1}",
            "objectives": ["Explain the mechanism", "Implement and test a practical feature"],
            "prerequisites": [],
            "explanation": "This lesson explains the engineering mechanism, the constraints, the implementation trade-offs and how to validate the result with realistic and boundary-focused tests. It walks through the mechanism, shows why the design works, and compares a realistic alternative under the same constraints.",
            "teaching_method": "Trace one request from input validation to the persisted result.",
            "teaching_domain": "web",
            "mental_model": "Treat the endpoint as a contract boundary between an untrusted client and trusted application state.",
            "precise_explanation": "The API validates the request shape and values before invoking business logic, then persists only validated state and returns a defined response.",
            "step_by_step": ["Inspect the request contract.", "Validate required fields and constraints.", "Apply the operation and persist state.", "Return a response and test invalid cases."],
            "worked_example": {"scenario": "A client submits an invalid identifier", "reasoning": "Reject it before any database mutation."},
            "common_misconceptions": ["A valid JSON body is not necessarily a valid business request."],
            "when_to_use": "Apply this boundary whenever external input can change application state.",
            "tradeoffs": "Strict validation improves reliability but must be aligned with the public API contract.",
            "transfer_example": "Apply the same validation boundary to an update endpoint with optional fields.",
            "concept_check": "Explain why validation must happen before persistence.",
            "recap": "Validate the contract, enforce business rules, persist safe state and test failures.",
            "examples": [{"scenario": "A client sends a request", "approach": "Validate input and return a safe response"}],
            "practice_questions": [{"question": "How would you test invalid input?", "difficulty": "intermediate"}],
            "hints": ["Start with the request contract."],
            "difficulty": "intermediate",
            "estimated_minutes": 45,
            "engineering_scenario": "An API endpoint must reject malformed input without exposing internal details.",
            "solution_approach": "Define contract, validate, implement, test, review.",
        })
    monkeypatch.setattr(llm, "model_is_configured", lambda: True)
    monkeypatch.setattr(llm, "complete_json", lambda *args, **kwargs: {
        "title": "Secure API Engineering",
        "description": "A practical secure API curriculum.",
        "tags": ["backend", "security"],
        "lessons": generated_lessons,
    })
    with TestClient(app) as client:
        response = client.post("/api/v1/academy/courses/generate", json={
            "goal": "Learn secure API engineering",
            "learner_level": "intermediate",
            "lesson_count": 4,
        })
        assert response.status_code == 200, response.text
        course = response.json()
        assert course["generation_mode"] == "configured-model-structured-generation"
        assert course["title"] == "Secure API Engineering"
        assert len(course["lessons"]) == 4
        assert course["lessons"][0]["mental_model"]
        assert course["lessons"][0]["vocabulary"]
        assert all(item["plain_language"] and item["technical_definition"] for item in course["lessons"][0]["vocabulary"])
        assert len(course["lessons"][0]["step_by_step"]) >= 3
        assert course["lessons"][0]["worked_example"]
        assert course["lessons"][0]["concept_check"]
        assert set(course["lessons"][0]["stage_content"]) == {
            "understand", "visualize", "explore", "investigate", "solve", "practice", "demonstrate"
        }


def test_goal_based_course_generation_can_ground_lessons_in_uploaded_material(monkeypatch):
    import app.llm as llm
    monkeypatch.setattr(llm, "model_is_configured", lambda: False)
    with TestClient(app) as client:
        uploaded = client.post(
            "/api/v1/academy/knowledge",
            files={"file": ("database.txt", b"A database index improves lookup performance. A B-tree supports ordered range scans while maintaining balanced height.", "text/plain")},
        )
        assert uploaded.status_code == 200
        source_id = uploaded.json()["id"]
        response = client.post("/api/v1/academy/courses/generate", json={
            "goal": "Become capable of designing database indexes",
            "source_document_id": source_id,
            "lesson_count": 4,
        })
        assert response.status_code == 200, response.text
        course = response.json()
        assert course["source_document"]["id"] == source_id
        generated_path = client.get(f"/api/v1/academy/paths/{course['learning_path']['id']}").json()
        assert generated_path["source_document_id"] == source_id
        assert course["source_references"]
        assert all(lesson["references"] for lesson in course["lessons"])
        assert all("document_id" in lesson["references"][0] for lesson in course["lessons"])
        assert all("B-tree" in lesson["source_excerpt"] for lesson in course["lessons"])


def test_platform_course_catalog_materializes_shared_lessons_idempotently(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "api_token", "M" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "S" * 48)
    master = {"Authorization": f"Bearer {'M' * 48}"}
    with TestClient(app) as client:
        # Ordinary learner access cannot invoke a global shared-catalogue write.
        denied = client.post("/api/v1/academy/courses/catalog/seed", json={})
        assert denied.status_code == 403
        first = client.post("/api/v1/academy/courses/catalog/seed", headers=master, json={})
        assert first.status_code == 200, first.text
        result = first.json()
        assert len(result["catalog"]) >= 11
        assert result["lessons_seeded"] >= 15
        second = client.post("/api/v1/academy/courses/catalog/seed", headers=master, json={})
        assert second.status_code == 200
        assert second.json()["lessons_seeded"] == 0
        # The remaining assertions exercise the ordinary local learner session.
        monkeypatch.setattr(settings, "api_token", "")
        courses = client.get("/api/v1/academy/courses")
        assert courses.status_code == 200
        curated = next(item for item in courses.json() if item["title"] == "Data Structures, Algorithms & Problem Solving")
        detail = client.get(f"/api/v1/academy/courses/{curated['id']}")
        assert detail.status_code == 200
        assert len(detail.json()["lessons"]) >= 4
        assert detail.json()["chapter_count"] >= 2
        assert detail.json()["lessons"][0]["generated_by"] == "platform-course-catalog"
        assert detail.json()["curriculum"]["curriculum_status"] == "structured-blueprint"
        assert detail.json()["curriculum"]["prerequisites"]
        assert detail.json()["curriculum"]["chapters"]
        assert len(detail.json()["curriculum"]["labs"]) == len(detail.json()["lessons"])
        assert len(detail.json()["curriculum"]["project_ladder"]) >= 3
        assert detail.json()["lessons"][0]["engineering_lab"]["test_cases"]
        assert detail.json()["lessons"][0]["assessment_evidence"]
        assert client.patch(f"/api/v1/academy/courses/{curated['id']}", json={"description": "tamper"}).status_code == 409
        lesson_id = detail.json()["lessons"][0]["id"]
        assert client.patch(f"/api/v1/academy/courses/{curated['id']}/lessons/{lesson_id}", json={"explanation": "This should not mutate shared catalogue content."}).status_code == 409



def test_teaching_strategy_selects_a_method_for_the_concept_family():
    from app.teaching_strategy import teaching_profile, fallback_teaching_plan, teaching_contract_prompt

    algorithms = teaching_profile("Learn data structures and algorithms", "Binary Search")
    mathematics = teaching_profile("Study calculus and mathematics")
    systems = teaching_profile("Understand operating systems and processes")
    security = teaching_profile("Learn cybersecurity and authentication")

    assert algorithms["domain"] == "algorithms"
    assert "Trace" in algorithms["method"]
    assert mathematics["domain"] == "mathematics"
    assert "derive" in mathematics["method"]
    assert systems["domain"] == "systems"
    assert security["domain"] == "security"

    plan = fallback_teaching_plan("Learn database indexing", "Index trade-offs", "intermediate")
    assert plan["teaching_domain"] == "databases"
    assert plan["step_by_step"]
    assert plan["concept_check"]
    assert "scaffold" in plan["scaffold_notice"].lower()

    prompt = teaching_contract_prompt("Learn machine learning", "beginner")
    assert "worked example" in prompt.lower()
    assert "misconception" in prompt.lower()
    assert "certification" in prompt.lower()


def test_starter_catalog_covers_backend_systems_and_advanced_technical_subjects():
    from app.catalog import STARTER_COURSES

    titles = {title for title, _ in STARTER_COURSES}
    required = {
        "Backend Development Foundations",
        "Backend Engineering & API Development",
        "API Design & Integration Engineering",
        "Machine Learning Foundations & Applied ML",
        "Advanced Backend & Distributed Services",
        "System Design & Architecture",
        "Automation & Scripting Engineering",
        "Deep Learning & Neural Networks",
        "Linux, Windows, macOS and BSD Systems",
        "Android OS & Mobile Platform Engineering",
        "Reverse Engineering & Program Analysis",
    }
    assert required.issubset(titles)


def test_curated_lessons_include_concept_specific_teaching_fields():
    from app.academy_content import _curated_lesson

    cases = [
        ("Backend Engineering & API Development", "HTTP, REST, JSON and API Contracts", "backend_api"),
        ("System Design & Architecture", "Capacity Estimation and Bottleneck Analysis", "system_design"),
        ("Automation & Scripting Engineering", "CI/CD Pipeline Automation", "automation"),
        ("Deep Learning & Neural Networks", "Forward Propagation, Loss and Backpropagation", "deep_learning"),
        ("Android OS & Mobile Platform Engineering", "Binder IPC, Services and System APIs", "operating_systems"),
        ("Reverse Engineering & Program Analysis", "Static Analysis, Disassembly and Decompilation", "reverse_engineering"),
    ]
    for course, module, expected_domain in cases:
        lesson = _curated_lesson(course, module, 1)
        assert lesson["teaching_domain"] == expected_domain
        assert lesson["mental_model"]
        assert len(lesson["step_by_step"]) >= 3
        assert lesson["worked_example"]
        assert lesson["common_misconceptions"]
        assert lesson["concept_check"]


def test_practice_sheet_generates_twisted_mcqs_written_work_and_industry_homework():
    from app.academy_practice import build_practice_sheet, score_mcqs

    lesson = {
        "title": "API rate limiting",
        "teaching_domain": "backend_api",
        "precise_explanation": "Rate limiting constrains request volume per identity or resource over a defined interval to protect availability and fairness.",
        "common_misconceptions": ["Rate limiting is only needed after a service is attacked."],
        "transfer_example": "Choose limits for a multi-tenant SaaS API where premium and free customers have different quotas.",
        "engineering_scenario": "A startup's public API is overloaded by one integration partner.",
        "engineering_lab": {"objective": "Implement a token bucket limiter.", "deliverable": "Code, tests and load observations."},
    }
    sheet = build_practice_sheet(lesson, "Backend API Engineering")
    assert len(sheet["mcqs"]) >= 4
    assert all(question["type"] == "mcq" and len(question["options"]) == 4 for question in sheet["mcqs"])
    assert len(sheet["written_questions"]) >= 2
    assert len(sheet["homework"]) >= 3
    assert any("startup" in task["brief"].lower() for task in sheet["homework"])
    assert sheet["homework"][1]["context_mode"] == "hypothetical industry scenario"
    grounded = build_practice_sheet({**lesson, "references": [{"label": "Internal course source"}],
                                     "source_excerpt": "An index can improve selected lookup paths."}, "Backend API Engineering")
    assert grounded["homework"][1]["context_mode"] == "source-informed hypothetical scenario"
    assert grounded["homework"][1]["source_references"]
    answers = {question["id"]: question["correct_option"] for question in sheet["mcqs"]}
    result = score_mcqs(sheet, answers)
    assert result["score"] == result["total"]
    assert result["percentage"] == 100


def test_practice_sheet_is_repeatable_and_scores_wrong_answers():
    from app.academy_practice import build_practice_sheet, score_mcqs

    lesson = {"title": "Binary search", "teaching_domain": "algorithms", "explanation": "A search method."}
    first = build_practice_sheet(lesson, "Algorithms")
    second = build_practice_sheet(lesson, "Algorithms")
    assert first == second
    answers = {question["id"]: "z" for question in first["mcqs"]}
    assert score_mcqs(first, answers)["score"] == 0



def test_curriculum_graph_orders_prerequisites_and_rejects_cycles():
    from app.academy_graph import validate_concept_graph, prerequisite_status

    concepts = [{"id": "programming"}, {"id": "data-structures"}, {"id": "algorithms"}]
    edges = [
        {"prerequisite": "programming", "dependent": "data-structures"},
        {"prerequisite": "data-structures", "dependent": "algorithms"},
    ]
    result = validate_concept_graph(concepts, edges)
    assert result["valid"] is True
    assert result["topological_order"] == ["programming", "data-structures", "algorithms"]
    assert prerequisite_status("algorithms", edges, {"programming"})["missing"] == ["data-structures"]

    cyclic = validate_concept_graph(concepts, edges + [
        {"prerequisite": "algorithms", "dependent": "programming"}
    ])
    assert cyclic["valid"] is False
    assert any("cycle" in error.lower() for error in cyclic["errors"])


def test_curriculum_blueprint_exposes_provisional_graph_and_validation():
    from app.academy_curriculum import course_blueprint

    blueprint = course_blueprint("Backend Engineering & API Development", [
        "Intro", "Core", "Applied", "Capstone"
    ])
    graph = blueprint["concept_graph"]
    assert graph["validation"]["valid"] is True
    assert len([item for item in graph["concepts"] if item["kind"] == "course_concept"]) == 4
    assert len(graph["entry_requirements"]) == 3
    sequence_dependencies = [edge for edge in graph["dependencies"] if edge["source"] == "catalogue-sequence-default"]
    assert len(sequence_dependencies) == 3
    assert all(edge["confidence"] == "provisional" for edge in sequence_dependencies)
    assert len([edge for edge in graph["dependencies"] if edge["source"] == "domain-entry-requirement"]) == 3



def test_practice_sheet_endpoint_does_not_leak_answer_keys_before_submission(monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as client:
        _seed_catalog_as_master(client, monkeypatch)
        courses = client.get("/api/v1/academy/courses")
        course = next(item for item in courses.json() if item["title"] == "Backend Engineering & API Development")
        detail = client.get(f"/api/v1/academy/courses/{course['id']}")
        lesson = detail.json()["lessons"][0]
        sheet = client.get(f"/api/v1/academy/courses/{course['id']}/lessons/{lesson['id']}/practice-sheet")
        assert sheet.status_code == 200, sheet.text
        assert sheet.json()["mcqs"]
        assert all("correct_option" not in question and "explanation" not in question and "option_rationales" not in question for question in sheet.json()["mcqs"])



def test_security_teaching_profile_precedes_generic_authentication_api_keywords():
    from app.teaching_strategy import teaching_profile

    profile = teaching_profile("Learn cybersecurity and authentication")
    assert profile["domain"] == "security"
    assert "trust boundary" in profile["method"].lower()



def test_academy_file_evidence_upload_is_owner_scoped_and_records_analysis(monkeypatch):
    import app.llm as llm
    monkeypatch.setattr(llm, "model_is_configured", lambda: False)
    with TestClient(app) as client:
        _seed_catalog_as_master(client, monkeypatch)
        courses = client.get("/api/v1/academy/courses").json()
        course = next(item for item in courses if item["title"] == "Backend Engineering & API Development")
        lessons = client.get(f"/api/v1/academy/courses/{course['id']}").json()["lessons"]
        from app.academy_practice import build_practice_sheet
        sheet = build_practice_sheet(lessons[0], course["title"])
        task_id = sheet["homework"][0]["id"]
        response = client.post("/api/v1/academy/evidence/submit",
            data={"course_id": str(course["id"]), "lesson_id": str(lessons[0]["id"]), "homework_id": task_id},
            files={"file": ("solution.txt", b"Here is my implementation reasoning and evidence for the assignment.", "text/plain")})
        assert response.status_code == 200, response.text
        payload = response.json()
        assert payload["review_status"] == "pending"
        assert payload["filename"] == "solution.txt"
        assert payload["analysis"]["status"] == "awaiting_model"
        mine = client.get("/api/v1/academy/evidence/mine")
        assert mine.status_code == 200
        assert any(item["id"] == payload["id"] for item in mine.json())


def test_academy_reviewer_queue_is_disabled_without_allowlist(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "academy_reviewer_ids", "")
    with TestClient(app) as client:
        response = client.get("/api/v1/academy/evidence/review-queue")
        assert response.status_code == 403



def test_academy_instructor_can_download_and_review_submitted_evidence(monkeypatch):
    import app.llm as llm
    from app.config import settings
    monkeypatch.setattr(llm, "model_is_configured", lambda: False)
    monkeypatch.setattr(settings, "academy_reviewer_ids", "local")
    with TestClient(app) as client:
        _seed_catalog_as_master(client, monkeypatch)
        course = next(item for item in client.get("/api/v1/academy/courses").json()
                      if item["title"] == "Backend Engineering & API Development")
        lesson = client.get(f"/api/v1/academy/courses/{course['id']}").json()["lessons"][0]
        from app.academy_practice import build_practice_sheet
        task_id = build_practice_sheet(lesson, course["title"])["homework"][0]["id"]
        submitted = client.post("/api/v1/academy/evidence/submit",
            data={"course_id": str(course["id"]), "lesson_id": str(lesson["id"]), "homework_id": task_id},
            files={"file": ("work.txt", b"Evidence explaining the approach, implementation, tests and limitations.", "text/plain")})
        assert submitted.status_code == 200, submitted.text
        evidence_id = submitted.json()["id"]
        queue = client.get("/api/v1/academy/evidence/review-queue")
        assert queue.status_code == 200
        assert any(item["id"] == evidence_id for item in queue.json())
        download = client.get(f"/api/v1/academy/evidence/{evidence_id}/file")
        assert download.status_code == 200
        assert b"implementation" in download.content
        reviewed = client.post(f"/api/v1/academy/evidence/{evidence_id}/review", json={
            "judgement": "partially_meets", "dimension_scores": {"correctness": 2},
            "feedback": "The approach is clear, but add reproducible tests and discuss edge cases.",
            "next_steps": ["Add boundary tests"],
        })
        assert reviewed.status_code == 200, reviewed.text
        assert reviewed.json()["status"] == "reviewed"


def test_academy_evidence_rejects_mime_extension_mismatch():
    with TestClient(app) as client:
        response = client.post("/api/v1/academy/evidence/submit",
            data={"course_id": "1", "lesson_id": "1", "homework_id": "unknown"},
            files={"file": ("notes.txt", b"not an image", "image/png")})
        assert response.status_code in {404, 415}



def test_practice_quality_gates_and_adaptive_remediation_identify_missed_concept():
    from app.academy_practice import build_practice_sheet, score_mcqs, validate_practice_sheet, adaptive_remediation

    lesson = {"title": "Database indexing", "teaching_domain": "databases",
              "precise_explanation": "An index is an auxiliary data structure that speeds selected lookups.",
              "common_misconceptions": ["An index makes every query faster."]}
    sheet = build_practice_sheet(lesson, "Database Engineering")
    quality = validate_practice_sheet(sheet)
    assert quality["valid"] is True
    answers = {question["id"]: question["correct_option"] for question in sheet["mcqs"]}
    answers["mcq-01"] = "b"
    scored = score_mcqs(sheet, answers)
    assert scored["results"][0]["misconception_id"] == "mechanism-vs-terminology"
    plan = adaptive_remediation(sheet, scored)
    assert plan["status"] == "targeted_revision_recommended"
    assert plan["mastery_claim"] is False
    assert plan["weak_concepts"]



def test_curated_and_fallback_lessons_define_domain_vocabulary_for_beginners():
    from app.academy_content import _curated_lesson, _course_fallback_lessons

    curated = _curated_lesson("Backend Engineering & API Development", "HTTP, REST, JSON and API Contracts", 1)
    assert curated["vocabulary"]
    assert all(item["plain_language"] and item["technical_definition"] for item in curated["vocabulary"])
    assert any(item["term"] == "HTTP" for item in curated["vocabulary"])

    fallback = _course_fallback_lessons("Learn operating systems internals", "beginner", 4)
    assert fallback[0]["vocabulary"]
    assert any(item["term"] == "Kernel" for item in fallback[0]["vocabulary"])



def test_academy_performance_endpoint_compares_repeated_attempts(monkeypatch):
    with TestClient(app) as client:
        _seed_catalog_as_master(client, monkeypatch)
        course = next(item for item in client.get("/api/v1/academy/courses").json()
                      if item["title"] == "Backend Engineering & API Development")
        lesson = client.get(f"/api/v1/academy/courses/{course['id']}").json()["lessons"][0]
        sheet = client.get(f"/api/v1/academy/courses/{course['id']}/lessons/{lesson['id']}/practice-sheet").json()
        correct = {item["id"]: item["correct_option"] for item in __import__("app.academy_practice", fromlist=["build_practice_sheet"]).build_practice_sheet(lesson, course["title"])["mcqs"]}
        first = client.post(f"/api/v1/academy/courses/{course['id']}/lessons/{lesson['id']}/assessments",
            json={"mcq_answers": correct})
        assert first.status_code == 200, first.text
        full_sheet = __import__("app.academy_practice", fromlist=["build_practice_sheet"]).build_practice_sheet(lesson, course["title"])
        wrong = {question["id"]: next(option["id"] for option in question["options"] if option["id"] != question["correct_option"]) for question in full_sheet["mcqs"]}
        second = client.post(f"/api/v1/academy/courses/{course['id']}/lessons/{lesson['id']}/assessments",
            json={"mcq_answers": wrong, "written_answers": {"written-01": "The concept works by tracing the mechanism and checking assumptions."}})
        assert second.status_code == 200, second.text
        assert second.json()["performance_comparison"]["direction"] == "declined"
        assert second.json()["review_status"] == "pending"
        from app.config import settings
        monkeypatch.setattr(settings, "academy_reviewer_ids", "local")
        review = client.post(f"/api/v1/academy/evidence/{second.json()['submission_id']}/review",
            json={"judgement": "partially_meets", "dimension_scores": {"reasoning": 2},
                  "feedback": "Your answer identifies the mechanism but needs a clearer boundary case and a testable example.",
                  "next_steps": ["Add a worked example", "Test one edge case"]})
        assert review.status_code == 200, review.text
        assert review.json()["submission_type"] == "academy_assessment_submission"
        assert second.json()["adaptive_plan"]["status"] == "targeted_revision_recommended"
        trend = client.get("/api/v1/academy/performance")
        assert trend.status_code == 200, trend.text
        payload = trend.json()
        assert payload["overall"]["assessment_count"] >= 2
        assert payload["lessons"][0]["comparison"]["delta"] == -100
        evidence_trend = next(item for item in payload["skill_evidence"] if item["course_id"] == course["id"] and item["lesson_id"] == lesson["id"])
        assert evidence_trend["reviewed_work_comparison"]["direction"] == "baseline"
        readiness = client.get(f"/api/v1/academy/courses/{course['id']}/curriculum/readiness")
        assert readiness.status_code == 200, readiness.text
        assert readiness.json()["graph_valid"] is True
        assert readiness.json()["policy"].startswith("Free exploration is always allowed.")



def test_instructor_queue_includes_written_lesson_assessment_submissions(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "academy_reviewer_ids", "local")
    monkeypatch.setattr(settings, "api_token", "M" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    from app.security import issue_principal_token
    user_headers = {"Authorization": f"Bearer {issue_principal_token('local')}"}
    with TestClient(app) as client:
        seeded = client.post("/api/v1/academy/courses/catalog/seed",
                             headers={"Authorization": f"Bearer {'M' * 48}"}, json={})
        assert seeded.status_code == 200, seeded.text
        course = next(item for item in client.get("/api/v1/academy/courses", headers=user_headers).json()
                      if item["title"] == "Backend Engineering & API Development")
        lesson = client.get(f"/api/v1/academy/courses/{course['id']}", headers=user_headers).json()["lessons"][0]
        from app.academy_practice import build_practice_sheet
        sheet = build_practice_sheet(lesson, course["title"])
        answers = {item["id"]: item["correct_option"] for item in sheet["mcqs"]}
        written = {item["id"]: "I explain the mechanism, assumptions, constraints and expected behaviour with a concrete example." for item in sheet["written_questions"]}
        response = client.post(f"/api/v1/academy/courses/{course['id']}/lessons/{lesson['id']}/assessments",
            headers=user_headers, json={"mcq_answers": answers, "written_answers": written})
        assert response.status_code == 200, response.text
        queue = client.get("/api/v1/academy/evidence/review-queue", headers=user_headers)
        assert queue.status_code == 200
        item = next(row for row in queue.json() if row["id"] == response.json()["submission_id"])
        assert item["submission_type"] == "academy_assessment_submission"
        assert item["written_answers"]
        reviewed = client.post(f"/api/v1/academy/evidence/{item['id']}/review", headers=user_headers, json={
            "judgement": "meets", "dimension_scores": {"reasoning": 3},
            "feedback": "Your explanation identifies the mechanism and assumptions. Add a boundary case to deepen the analysis.",
        })
        assert reviewed.status_code == 200, reviewed.text
        performance = client.get("/api/v1/academy/performance", headers=user_headers)
        assert performance.status_code == 200
        skill = next(item for item in performance.json()["skill_evidence"] if item["lesson_id"] == lesson["id"])
        assert skill["evidence_status"] == "demonstrated_with_reviewed_evidence"
        assert skill["mastery_claim"] is False



def test_curriculum_infers_curated_http_api_authentication_dependencies():
    from app.academy_graph import derive_concept_dependencies, validate_concept_graph

    modules = ["HTTP fundamentals", "REST API design", "Authentication and tokens"]
    concepts = [{"id": item.casefold().replace(" ", "-"), "title": item} for item in modules]
    edges = derive_concept_dependencies(modules)
    assert any(edge["prerequisite"] == "http-fundamentals" and edge["dependent"] == "rest-api-design" for edge in edges)
    assert any(edge["prerequisite"] == "rest-api-design" and edge["dependent"] == "authentication-and-tokens" for edge in edges)
    assert all(edge["confidence"] == "inferred" for edge in edges)
    assert validate_concept_graph(concepts, edges)["valid"] is True



def test_vocabulary_cards_cover_system_design_machine_learning_and_mathematics():
    from app.teaching_strategy import vocabulary_cards

    design = vocabulary_cards("System Design & Architecture", "Latency and throughput")
    ml = vocabulary_cards("Machine Learning Foundations", "Training and inference")
    math = vocabulary_cards("Calculus and Mathematics", "Derivatives")

    assert any(item["term"] == "Latency" for item in design)
    assert any(item["term"] == "Inference" for item in ml)
    assert any(item["term"] == "Derivative" for item in math)
    assert all(item["plain_language"] and item["technical_definition"] for item in design + ml + math)



def test_vocabulary_audit_flags_known_domain_terms_without_definitions():
    from app.teaching_strategy import audit_vocabulary_coverage

    lesson = {"title": "HTTP API basics", "teaching_domain": "backend_api",
              "explanation": "HTTP requests use an API and JSON payloads.",
              "vocabulary": [{"term": "API", "plain_language": "A program-to-program interface.",
                             "technical_definition": "A software interface contract."}]}
    audit = audit_vocabulary_coverage(lesson)
    assert audit["complete"] is False
    assert "HTTP" in audit["missing_known_terms"]
    assert "JSON" in audit["missing_known_terms"]



def test_course_blueprint_graph_includes_explicit_entry_requirements_and_topological_order():
    from app.academy_curriculum import course_blueprint

    blueprint = course_blueprint("Backend Engineering & API Development",
        ["HTTP fundamentals", "REST API design", "Authentication", "Authorization"])
    graph = blueprint["concept_graph"]
    assert graph["validation"]["valid"] is True
    assert graph["entry_requirements"]
    assert graph["topological_order"]
    assert all(item["kind"] == "external_entry_requirement" for item in graph["concepts"] if item["id"] in graph["entry_requirements"])
    assert blueprint["domain_id"] == "backend_api"
    positions = {node_id: index for index, node_id in enumerate(graph["topological_order"])}
    assert all(positions[edge["prerequisite"]] < positions[edge["dependent"]] for edge in graph["dependencies"])


def test_course_graph_rejects_cycles_and_unknown_dependencies():
    from app.academy_graph import validate_concept_graph

    concepts = [{"id": "a"}, {"id": "b"}]
    cycle = validate_concept_graph(concepts, [
        {"prerequisite": "a", "dependent": "b"},
        {"prerequisite": "b", "dependent": "a"},
    ])
    unknown = validate_concept_graph(concepts, [
        {"prerequisite": "missing", "dependent": "a"},
    ])
    assert not cycle["valid"] and any("cycle" in error.lower() for error in cycle["errors"])
    assert not unknown["valid"] and any("unknown" in error.lower() for error in unknown["errors"])


def test_vocabulary_cards_include_plain_language_prerequisite_explanations():
    from app.teaching_strategy import vocabulary_cards, audit_vocabulary_coverage

    cards = vocabulary_cards("Backend Engineering", "HTTP and API")
    http = next(item for item in cards if item["term"] == "HTTP")
    assert http["plain_language"]
    assert http["technical_definition"]
    assert http["prerequisite_explanations"]
    assert all(item["plain_language"] for item in http["prerequisite_explanations"])
    audit = audit_vocabulary_coverage({"title": "HTTP API", "explanation": "HTTP and API help clients talk to servers."})
    assert audit["unresolved_acronyms"] == []



def test_curriculum_domain_resolution_prefers_specific_subject_phrases():
    from app.academy_curriculum import course_blueprint

    assert course_blueprint("Advanced Backend & Distributed Services", ["Consensus"]).get("domain_id") == "system_design"
    assert course_blueprint("Android OS & Mobile Platform Engineering", ["Binder IPC"]).get("domain_id") == "operating_systems"
    assert course_blueprint("Backend Engineering & API Development", ["HTTP"]).get("domain_id") == "backend_api"



def test_model_authored_vocabulary_prerequisites_are_explained():
    from app.teaching_strategy import enrich_vocabulary_cards

    cards = enrich_vocabulary_cards([{"term": "Backpropagation",
        "plain_language": "Work backward through a network to calculate gradients.",
        "technical_definition": "Apply the chain rule through a computational graph.",
        "prerequisite_terms": ["derivative", "chain rule", "gradient"]}])
    explanations = cards[0]["prerequisite_explanations"]
    assert len(explanations) == 3
    assert all(item["plain_language"] for item in explanations)



def test_text_evidence_analyzer_supports_transcript_and_document_rubric_evaluation(monkeypatch):
    from app import academy_evidence

    monkeypatch.setattr(academy_evidence, "model_is_configured", lambda: True)
    monkeypatch.setattr(academy_evidence, "complete_json", lambda system, user, max_tokens=900: {
        "judgement": "partially_meets", "dimension_scores": {"reasoning": 2},
        "evidence_quotes": ["The submitted explanation"], "strengths": ["Identifies the concept"],
        "gaps": ["Needs an edge case"], "confidence": 0.8, "next_steps": ["Add a test"]})
    result = academy_evidence._text_analysis("A learner's explanation.", "Assess this task.")
    assert result["status"] == "analysed"
    assert result["result"]["judgement"] == "partially_meets"


def test_homework_evidence_signature_checks_include_gif_and_audio_video_containers():
    from app.academy_evidence import valid_signature

    assert valid_signature(".gif", b"GIF89a" + b"payload")
    assert valid_signature(".ogg", b"OggS" + b"payload")
    assert valid_signature(".flac", b"fLaC" + b"payload")
    assert valid_signature(".mkv", bytes([26, 69, 223, 163]) + b"payload")
    assert not valid_signature(".gif", b"not-a-gif")



def test_evidence_ai_judgement_schema_rejects_invalid_scores_and_confidence():
    from app.academy_evidence import normalize_analysis_result

    valid = normalize_analysis_result({"judgement": "meets", "dimension_scores": {"accuracy": 4},
        "confidence": 0.9, "strengths": ["Clear explanation"], "gaps": [], "next_steps": []})
    invalid_score = normalize_analysis_result({"judgement": "meets", "dimension_scores": {"accuracy": 8},
        "confidence": 0.9})
    invalid_confidence = normalize_analysis_result({"judgement": "meets", "dimension_scores": {},
        "confidence": 4})
    assert valid["status"] == "analysed"
    assert invalid_score["status"] == "analysis_unavailable"
    assert invalid_confidence["status"] == "analysis_unavailable"



def test_homework_extracts_notebook_and_office_document_text():
    import io, json, zipfile
    from app.academy_evidence import _extract_office_or_notebook

    notebook = json.dumps({"cells": [
        {"cell_type": "markdown", "source": ["Explain the model."]},
        {"cell_type": "code", "source": ["print(2 + 2)"]},
    ]}).encode()
    extracted_notebook = _extract_office_or_notebook(".ipynb", notebook)
    assert "Explain the model." in extracted_notebook
    assert "print(2 + 2)" in extracted_notebook

    presentation = io.BytesIO()
    with zipfile.ZipFile(presentation, "w") as archive:
        archive.writestr("ppt/slides/slide1.xml",
            '<p:sld xmlns:p="p" xmlns:a="a"><a:t>Architecture overview</a:t><a:t>Failure recovery</a:t></p:sld>')
    extracted_presentation = _extract_office_or_notebook(".pptx", presentation.getvalue())
    assert "Architecture overview" in extracted_presentation
    assert "Failure recovery" in extracted_presentation



def test_practice_questions_use_domain_specific_incidents_and_corrective_actions():
    from app.academy_practice import build_practice_sheet, validate_practice_sheet

    lesson = {"title": "API idempotency", "teaching_domain": "backend_api",
              "common_misconceptions": ["Retries are always harmless."],
              "precise_explanation": "Idempotency prevents duplicate effects when the same request is retried."}
    sheet = build_practice_sheet(lesson, "Backend API Engineering")
    assert "duplicate orders" in sheet["mcqs"][1]["prompt"]
    assert "idempotency key" in sheet["mcqs"][1]["options"][1]["text"]
    assert "concurrent" in sheet["mcqs"][2]["prompt"]
    assert validate_practice_sheet(sheet)["valid"] is True



def test_performance_coach_uses_real_score_change_and_weak_concepts():
    from app.academy_intelligence import performance_coach

    praise = performance_coach({"current": 90, "previous": 70, "delta": 20, "direction": "improved"})
    firm = performance_coach({"current": 40, "previous": 80, "delta": -40, "direction": "declined"},
                             ["database indexing", "query planning"])
    assert "70%" in praise["message"] and "+20 points" in praise["message"]
    assert "80%" in firm["message"] and "-40 points" in firm["message"]
    assert "database indexing" in firm["next_step"]


def test_non_reviewer_principal_cannot_access_any_instructor_review_surface(monkeypatch):
    from app.config import settings
    # The test client authenticates as the legacy local principal; deliberately
    # allowlist a different identity to prove the reviewer check is principal-bound.
    monkeypatch.setattr(settings, "academy_reviewer_ids", "designated-instructor-only")
    with TestClient(app) as client:
        assert client.get("/api/v1/academy/evidence/review-queue").status_code == 403
        assert client.get("/api/v1/academy/evidence/999999/file").status_code == 403
        response = client.post("/api/v1/academy/evidence/999999/review", json={
            "judgement": "insufficient_evidence",
            "dimension_scores": {},
            "feedback": "This review must be rejected before submission lookup.",
            "next_steps": [],
        })
        assert response.status_code == 403
