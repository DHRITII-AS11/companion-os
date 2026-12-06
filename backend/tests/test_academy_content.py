from fastapi.testclient import TestClient
from app.main import app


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
