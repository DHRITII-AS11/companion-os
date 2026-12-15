from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.db import Base
from app.academy import seed_academy, tree, get_node, complete_stage, submit_project, review_project, STAGES


def session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False)()


def test_skill_tree_seeds_and_locks_prerequisites():
    db = session(); seed_academy(db)
    paths = db.query(__import__('app.models', fromlist=['Resource']).Resource).filter_by(resource_type="learning_path").all()
    assert len(paths) >= 11
    result = tree(db, paths[0].id)
    assert result["progress"]["total"] >= 10
    assert result["nodes"][0]["unlocked"] is True
    assert result["nodes"][1]["unlocked"] is False


def test_stage_gating_project_review_and_unlock():
    db = session(); seed_academy(db)
    from app.models import Resource
    path = db.query(Resource).filter_by(resource_type="learning_path").first()
    first = get_node(db, path.payload["node_ids"][0])
    second = get_node(db, path.payload["node_ids"][1])
    try:
        complete_stage(db, second, "understand", "evidence")
        assert False, "locked node must reject stage completion"
    except PermissionError:
        pass
    for stage in STAGES:
        complete_stage(db, first, stage, f"Completed {stage} with evidence")
    assert first.status == "awaiting_review"
    submit_project(db, first, "https://github.com/example/project", "A completed practical project with implementation, tests, documentation and a clear explanation.", ["README.md", "src/main.py"])
    result = review_project(db, first, {k: 5 for k in ["requirements_met", "correctness", "code_quality", "tests", "documentation"]}, "All acceptance criteria met.")
    assert result["passed"] is True
    assert first.status == "completed"
    assert second.status == "available"


def test_academy_requires_ordered_evidence_and_valid_submission():
    db = session(); seed_academy(db)
    from app.models import Resource
    path = db.query(Resource).filter_by(resource_type="learning_path").first()
    node = get_node(db, path.payload["node_ids"][0])

    try:
        complete_stage(db, node, "visualize", "I skipped the first stage")
        assert False, "stages must be completed in order"
    except PermissionError as exc:
        assert "understand" in str(exc)

    try:
        complete_stage(db, node, "understand", "short")
        assert False, "evidence must be substantive"
    except ValueError:
        pass

    for stage in STAGES:
        complete_stage(db, node, stage, f"Completed {stage} with a written explanation and evidence.")
    try:
        submit_project(db, node, "http://github.com/example/repo", "This is a sufficiently detailed project summary with implementation and tests.", [])
        assert False, "repository must use HTTPS"
    except ValueError:
        pass

    submit_project(db, node, "https://github.com/example/repo", "This is a sufficiently detailed project summary with implementation and tests.", ["README.md"])
    try:
        submit_project(db, node, "https://github.com/example/repo", "This is a second sufficiently detailed project summary with implementation and tests.", [])
        assert False, "pending submissions must not be overwritten"
    except PermissionError:
        pass


def test_seed_repairs_missing_skill_nodes_without_resetting_progress():
    db = session(); seed_academy(db)
    from app.models import Resource
    path = db.query(Resource).filter_by(resource_type="learning_path").first()
    first = get_node(db, path.payload["node_ids"][0])
    first.payload = {**first.payload, "stages": {**first.payload["stages"], "understand": True}}
    db.delete(get_node(db, path.payload["node_ids"][1])); db.commit()
    seed_academy(db)
    repaired = tree(db, path.id)
    assert repaired["progress"]["total"] == len(path.payload["node_ids"])
    assert get_node(db, first.id).payload["stages"]["understand"] is True
    assert len({node["order"] for node in repaired["nodes"]}) == len(repaired["nodes"])


def test_linked_engineering_assessment_gates_academy_practice_and_project():
    from app.academy import verify_engineering_assessment
    from app.models import Resource
    db=session();seed_academy(db)
    path=db.query(Resource).filter_by(resource_type="learning_path",title="Data Structures & Algorithms").first()
    node=get_node(db,path.payload["node_ids"][0])
    assert node.payload["assessment_problem_id"]=="two-sum"
    try:
        for stage in STAGES[:5]: complete_stage(db,node,stage,f"Completed the {stage} stage with detailed reasoning and evidence.")
        try:
            complete_stage(db,node,"practice","I wrote a solution and tested a simple example.")
            assert False,"linked assessment must gate practice"
        except PermissionError: pass
        try:
            verify_engineering_assessment(db,node,"two-sum")
            assert False,"an accepted engineering attempt is required"
        except PermissionError: pass
        db.add(Resource(owner_id="local",resource_type="engineering_attempt",title="Two Sum accepted",status="accepted",payload={"problem_id":"two-sum","result":{"score":92,"functional_score":100}}));db.commit()
        verified=verify_engineering_assessment(db,node,"two-sum")
        assert verified["assessment"]["verified"] is True and verified["stages"]["practice"] is True
        complete_stage(db,node,"practice","The automated assessment was verified.")
        complete_stage(db,node,"demonstrate","I completed the linked project with tests and documentation.")
        assert node.status=="awaiting_review"
        submission=submit_project(db,node,"https://github.com/example/dsa-toolkit","This project implements the required algorithm toolkit, includes tests, documents trade-offs and records the engineering decisions.",["README.md","src/main.py","tests/test_main.py"])
        assert submission["submission"]["review_status"]=="pending"
    finally: db.close()


def test_every_track_skill_assessment_maps_to_a_real_engineering_problem():
    from app.academy import ASSESSMENT_PROBLEMS, PATHS
    from app.engineering_arena import PROBLEMS
    assert len(PATHS)>=11
    mapped={problem_id for _,problem_id in ASSESSMENT_PROBLEMS.items()}
    assert mapped and mapped.issubset(PROBLEMS.keys())
    assert {path["title"] for path in PATHS}>={"Frontend Engineering","Backend Engineering","API Engineering","Machine Learning Engineering","LLM Engineering","RAG & Knowledge Systems","AI Agent Engineering","System Design & Infrastructure"}
