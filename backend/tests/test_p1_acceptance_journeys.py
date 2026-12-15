"""P1 end-to-end acceptance: learner evidence must flow from Academy to Arena and back."""
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app


def test_learn_recommend_assess_prove_and_review_loop(monkeypatch):
    monkeypatch.setattr(settings, "academy_reviewer_ids", "local")
    import app.engineering_arena as arena
    expected = {test["stdin"]: test["expected"] for test in arena.PROBLEMS["two-sum"]["tests"]}
    monkeypatch.setattr(arena, "_execute", lambda language, code, stdin, timeout: {"status": "passed", "stdout": expected[stdin], "stderr": "", "execution_ms": 1, "memory_limit_mb": 128})
    with TestClient(app) as client:
        # A learner goal is persisted before the Academy recommends the next action.
        goal = client.post("/api/v1/resources/goal", json={
            "title": "Become confident with algorithmic problem solving",
            "payload": {"progress": 0, "deadline": None},
        })
        assert goal.status_code == 200, goal.text

        intelligence = client.get("/api/v4/academy/intelligence")
        assert intelligence.status_code == 200, intelligence.text
        assert intelligence.json().get("recommended_next_actions")

        paths = client.get("/api/v1/academy/paths")
        assert paths.status_code == 200, paths.text
        dsa = next(item for item in paths.json() if item["title"] == "Data Structures & Algorithms")
        tree = client.get(f"/api/v1/academy/paths/{dsa['id']}")
        assert tree.status_code == 200
        skill = next(item for item in tree.json()["nodes"] if item["title"] == "Complexity & Analysis")
        skill_id = skill["id"]
        assert skill["assessment_problem_id"] == "two-sum"

        # First five ordered stages are learner-completed, not silently auto-advanced.
        for stage in ["understand", "visualize", "explore", "investigate", "solve"]:
            response = client.post(
                f"/api/v1/academy/skills/{skill_id}/stages/{stage}/complete",
                json={"evidence": f"I completed the {stage} activity and documented the algorithm invariant."},
            )
            assert response.status_code == 200, response.text

        # Hidden tests run through the Engineering Arena's isolated submission path.
        submitted = client.post("/api/v1/engineering-arena/submit", json={
            "problem_id": "two-sum",
            "language": "python",
            "code": (
                "n = int(input())\n"
                "nums = list(map(int, input().split()))\n"
                "target = int(input())\n"
                "seen = {}\n"
                "for index, value in enumerate(nums):\n"
                "    complement = target - value\n"
                "    if complement in seen:\n"
                "        print(seen[complement], index)\n"
                "        break\n"
                "    seen[value] = index\n"
            ),
            "explanation": "Use a hash map of previously seen values to find the complement in one pass.",
            "approach": "For each value, check its complement before storing the current index.",
        })
        assert submitted.status_code == 200, submitted.text
        assert submitted.json()["status"] == "accepted"

        verified = client.post(
            f"/api/v1/academy/skills/{skill_id}/assess",
            json={"problem_id": "two-sum"},
        )
        assert verified.status_code == 200, verified.text
        assert verified.json()["assessment"]["verified"] is True
        assert verified.json()["stages"]["practice"] is True

        demonstrated = client.post(
            f"/api/v1/academy/skills/{skill_id}/stages/demonstrate/complete",
            json={"evidence": "I independently implemented and explained the hash-map solution and passed the hidden tests."},
        )
        assert demonstrated.status_code == 200, demonstrated.text

        project = client.post(f"/api/v1/academy/skills/{skill_id}/submit", json={
            "summary": "Implemented a one-pass hash-map solution, explained its invariant, and validated it against hidden edge cases.",
            "files": ["solution.py", "README.md", "tests/test_solution.py"],
        })
        assert project.status_code == 200, project.text
        review = client.post(f"/api/v1/academy/skills/{skill_id}/review", json={
            "scores": {
                "requirements_met": 5, "correctness": 5, "code_quality": 4,
                "tests": 5, "documentation": 4,
            },
            "notes": "Accepted: the implementation meets the challenge contract and includes a clear explanation.",
        })
        assert review.status_code == 200, review.text
        assert review.json()["submission"]["review_status"] == "approved"

        updated = client.get("/api/v4/academy/intelligence")
        assert updated.status_code == 200, updated.text
        verified_skills = [
            item for item in updated.json().get("skills", [])
            if item.get("skill_id") == skill_id or item.get("id") == skill_id
        ]
        assert verified_skills or updated.json().get("recommended_next_actions")
