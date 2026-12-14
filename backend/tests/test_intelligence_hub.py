from fastapi.testclient import TestClient
from app.main import app


def test_context_and_operations_health():
    with TestClient(app) as client:
        client.post('/api/v1/memory', json={'category':'project','content':'Building Companion OS intelligence','importance':5,'tags':['companion']})
        context = client.get('/api/v1/intelligence/context')
        assert context.status_code == 200
        assert any('Companion OS' in m['content'] for m in context.json()['memories'])
        health = client.get('/api/v1/intelligence/operations/health')
        assert health.status_code == 200 and health.json()['database'] == 'reachable'


def test_knowledge_graph_requires_existing_nodes_and_upserts():
    with TestClient(app) as client:
        missing = client.post('/api/v1/intelligence/knowledge-graph/edges', json={'source':'arrays','target':'search','relation':'prerequisite'})
        assert missing.status_code == 404
        for key, label in [('arrays','Arrays'), ('search','Searching')]:
            response = client.post('/api/v1/intelligence/knowledge-graph/nodes', json={'key':key,'label':label,'kind':'concept'})
            assert response.status_code == 200
        edge = client.post('/api/v1/intelligence/knowledge-graph/edges', json={'source':'arrays','target':'search','relation':'prerequisite','weight':0.9})
        assert edge.status_code == 200
        graph = client.get('/api/v1/intelligence/knowledge-graph').json()
        assert len(graph['nodes']) == 2 and len(graph['edges']) == 1


def test_adaptive_learning_plan_uses_recent_evidence():
    with TestClient(app) as client:
        for score in [45, 55, 50]:
            response = client.post('/api/v1/intelligence/learning/evidence', json={'skill':'Binary Trees','score':score,'evidence_type':'quiz'})
            assert response.status_code == 200
        plan = client.get('/api/v1/intelligence/learning/adaptive-plan?skill=Binary%20Trees')
        assert plan.status_code == 200
        item = plan.json()['plans'][0]
        assert item['priority'] == 'high' and item['recent_average'] == 50


def test_recommendations_are_non_mutating_and_project_artifacts_are_scoped():
    with TestClient(app) as client:
        project = client.post('/api/v1/resources/project', json={'title':'Demo project','payload':{'description':'test'}}).json()
        artifact = client.post(f"/api/v1/intelligence/projects/{project['id']}/artifacts", json={'artifact_type':'design','name':'Architecture','content':'API and data flow'})
        assert artifact.status_code == 200
        listed = client.get(f"/api/v1/intelligence/projects/{project['id']}/artifacts")
        assert listed.status_code == 200 and len(listed.json()) == 1
        recs = client.get('/api/v1/intelligence/recommendations')
        assert recs.status_code == 200 and recs.json()['side_effects'] is False


def test_memory_metadata_and_logical_backup_exclude_secret_resources():
    with TestClient(app) as client:
        memory = client.post('/api/v1/memory', json={'category':'fact','content':'Uses a local-first workflow','importance':4}).json()
        metadata = client.put(f"/api/v1/intelligence/memory/{memory['id']}/metadata", json={'confidence':0.95,'source':'user_confirmed','note':'Confirmed in conversation'})
        assert metadata.status_code == 200 and metadata.json()['confidence'] == 0.95
        client.post('/api/v1/resources/integration_secret', json={'title':'Private credential placeholder','payload':{'name':'should-not-export'}})
        backup = client.get('/api/v1/intelligence/operations/export')
        assert backup.status_code == 200
        assert backup.json()['format'] == 'companion-os-logical-backup-v1'
        assert all(r['type'] != 'integration_secret' for r in backup.json()['resources'])


def test_request_correlation_id_is_returned():
    with TestClient(app) as client:
        response = client.get('/health', headers={'X-Request-ID':'audit-123'})
        assert response.headers['X-Request-ID'] == 'audit-123'


def test_companion_chat_retrieves_relevant_cross_module_project_context():
    with TestClient(app) as client:
        client.post('/api/v1/resources/project', json={'title':'Python Notes Analyzer','payload':{'stack':['Python','FastAPI'],'status':'in_progress'}})
        chat = client.post('/api/v1/kernel/chat', json={'message':'Help me build the Python Notes Analyzer project'})
        assert chat.status_code == 200
        assert any(item['title'] == 'Python Notes Analyzer' for item in chat.json().get('workspace_context', []))
        assert 'Related workspace context' in chat.json()['reply']


def test_agent_operations_endpoint_is_read_only_and_available():
    with TestClient(app) as client:
        response = client.get('/api/v1/intelligence/agents/operations')
        assert response.status_code == 200
        assert 'execution_policy' in response.json()


def test_intelligence_hub_rejects_credentials_in_metadata_and_artifacts():
    with TestClient(app) as client:
        node = client.post("/api/v1/intelligence/knowledge-graph/nodes", json={
            "key": "credential-test-node",
            "label": "Credential test",
            "metadata": {"provider_api_key": "must-not-persist"},
        })
        assert node.status_code == 422

        project = client.post("/api/v1/resources/project", json={
            "title": "Credential metadata test",
            "payload": {"description": "private project"},
        })
        assert project.status_code == 200
        artifact = client.post(
            f"/api/v1/intelligence/projects/{project.json()['id']}/artifacts",
            json={
                "artifact_type": "design",
                "name": "Credential-bearing artifact",
                "metadata": {"client_secret": "must-not-persist"},
            },
        )
        assert artifact.status_code == 422
