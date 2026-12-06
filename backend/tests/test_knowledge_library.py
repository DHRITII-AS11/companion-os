import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from app.main import app


def test_knowledge_upload_search_grounded_ask_and_path_generation():
    source = b"""# Database Indexing\n\nA database index is an auxiliary data structure that improves read performance by reducing the number of rows scanned.\n\n## B-tree Indexes\n\nA B-tree keeps keys sorted and supports efficient equality and range lookups. Insertions and deletions maintain a balanced tree.\n\n## Query Planning\n\nThe query planner compares candidate execution plans using statistics and estimated costs. An index can make a query faster but adds storage and write overhead.\n"""
    with TestClient(app) as client:
        uploaded = client.post("/api/v1/academy/knowledge", data={"title":"Database Engineering Notes"}, files={"file":("database-notes.md",source,"text/markdown")})
        assert uploaded.status_code == 200
        doc = uploaded.json()
        assert doc["chunk_count"] >= 1 and doc["file_type"] == "md"
        detail = client.get(f"/api/v1/academy/knowledge/{doc['id']}")
        assert detail.status_code == 200 and "B-tree" in detail.json()["text"]
        search = client.get("/api/v1/academy/knowledge/search", params={"q":"B-tree range lookup"})
        assert search.status_code == 200 and search.json()
        assert search.json()[0]["document_id"] == doc["id"]
        answer = client.post("/api/v1/academy/knowledge/ask", json={"question":"How do B-tree indexes support range lookups?"})
        assert answer.status_code == 200 and answer.json()["grounded"] is True
        assert answer.json()["citations"] and answer.json()["source"] == "extractive-library-retrieval"
        path = client.post(f"/api/v1/academy/knowledge/{doc['id']}/learning-path", json={})
        assert path.status_code == 200 and len(path.json()["node_ids"]) >= 3
        duplicate_path = client.post(f"/api/v1/academy/knowledge/{doc['id']}/learning-path", json={})
        assert duplicate_path.json()["already_created"] is True
        tree = client.get(f"/api/v1/academy/paths/{path.json()['path_id']}")
        assert tree.status_code == 200 and tree.json()["progress"]["total"] >= 3
        assert tree.json()["nodes"][0]["stages"]["understand"] is False
        node = client.get(f"/api/v1/academy/skills/{path.json()['node_ids'][0]}").json()
        assert node["stage_content"]["understand"]["prompt"]
        deleted = client.delete(f"/api/v1/academy/knowledge/{doc['id']}")
        assert deleted.status_code == 200
        retained_path = client.get(f"/api/v1/academy/paths/{path.json()['path_id']}")
        assert retained_path.status_code == 200  # deleting source material never destroys earned progress


def test_knowledge_library_rejects_unsupported_and_oversized_uploads():
    with TestClient(app) as client:
        unsupported = client.post("/api/v1/academy/knowledge", files={"file":("script.exe",b"MZ","application/octet-stream")})
        oversized = client.post("/api/v1/academy/knowledge", files={"file":("large.txt",b"a"*(10*1024*1024+1),"text/plain")})
        assert unsupported.status_code == 415
        assert oversized.status_code == 413


def test_knowledge_library_generates_quiz_without_exposing_answer_key_and_scores_attempt():
    text = b"A database transaction groups multiple operations into one atomic unit. Atomicity ensures all operations commit together or none are applied. Consistency preserves database invariants. Isolation controls concurrent transactions. Durability preserves committed changes after failures."
    with TestClient(app) as client:
        document = client.post("/api/v1/academy/knowledge", files={"file":("transactions.txt",text,"text/plain")}).json()
        quiz = client.post(f"/api/v1/academy/knowledge/{document['id']}/quiz", json={"question_count":3,"difficulty":"easy"})
        assert quiz.status_code == 200 and len(quiz.json()["questions"]) == 3
        assert "expected_answer" not in quiz.json()["questions"][0]
        answers = ["A transaction groups operations atomically so they commit together or none are applied."] * 3
        submitted = client.post(f"/api/v1/academy/knowledge/quizzes/{quiz.json()['id']}/submit", json={"answers":answers})
        assert submitted.status_code == 200
        assert 0 <= submitted.json()["score"] <= 100
        assert "not establish full conceptual correctness" in submitted.json()["limitation"]
        history = client.get(f"/api/v1/academy/knowledge/quizzes/{quiz.json()['id']}").json()
        assert history["attempts"][0]["score"] == submitted.json()["score"]


def test_quiz_is_preserved_but_locked_when_source_document_is_deleted():
    with TestClient(app) as client:
        document = client.post("/api/v1/academy/knowledge", files={"file":("source.txt",b"A queue is a FIFO data structure. Elements are inserted at the rear and removed from the front. A stack is LIFO.","text/plain")}).json()
        quiz = client.post(f"/api/v1/academy/knowledge/{document['id']}/quiz", json={"question_count":3}).json()
        client.delete(f"/api/v1/academy/knowledge/{document['id']}")
        retained = client.get(f"/api/v1/academy/knowledge/quizzes/{quiz['id']}")
        assert retained.status_code == 200
        attempt = client.post(f"/api/v1/academy/knowledge/quizzes/{quiz['id']}/submit", json={"answers":["queue fifo","queue fifo","queue fifo"]})
        assert attempt.status_code == 409


def test_knowledge_library_ingests_pdf_and_docx_with_source_pages():
    from io import BytesIO
    from reportlab.pdfgen import canvas
    from docx import Document
    with TestClient(app) as client:
        pdf_stream = BytesIO(); pdf = canvas.Canvas(pdf_stream); pdf.drawString(72, 720, "Distributed systems use replication to improve availability."); pdf.save()
        pdf_response = client.post("/api/v1/academy/knowledge", files={"file":("systems.pdf",pdf_stream.getvalue(),"application/pdf")})
        assert pdf_response.status_code == 200 and pdf_response.json()["file_type"] == "pdf"
        docx_stream = BytesIO(); document = Document(); document.add_heading("Testing Strategy", level=1); document.add_paragraph("Unit tests validate isolated functions while integration tests verify component boundaries."); document.save(docx_stream)
        docx_response = client.post("/api/v1/academy/knowledge", files={"file":("testing.docx",docx_stream.getvalue(),"application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
        assert docx_response.status_code == 200 and docx_response.json()["file_type"] == "docx"
        results = client.get("/api/v1/academy/knowledge/search", params={"q":"unit integration tests"}).json()
        assert any(item["document_id"] == docx_response.json()["id"] for item in results)


def test_knowledge_rag_rejects_model_citations_not_present_in_retrieved_chunks(monkeypatch):
    import app.llm as llm
    with TestClient(app) as client:
        document = client.post("/api/v1/academy/knowledge", files={"file":("citations.txt",b"A balanced tree maintains height by restructuring nodes after updates. Rotations preserve search ordering.","text/plain")}).json()
        monkeypatch.setattr(llm,"model_is_configured",lambda:True)
        monkeypatch.setattr(llm,"complete_json",lambda *args,**kwargs:{"answer":"Unsupported model answer.","citations":[{"document_id":99999,"chunk_id":"invented","page":9}]})
        response=client.post("/api/v1/academy/knowledge/ask",json={"question":"How do rotations preserve ordering?","document_ids":[document["id"]]})
        assert response.status_code==200
        assert response.json()["source"]=="extractive-library-retrieval"
        assert response.json()["citations"] and response.json()["citations"][0]["document_id"]==document["id"]


def test_rag_hybrid_retrieval_can_rank_semantic_matches_without_lexical_overlap(monkeypatch):
    import app.knowledge_library as library
    docs=[{"id":"chunk-1","document_id":1,"text":"The concept uses token budgeting and context windows."},
          {"id":"chunk-2","document_id":2,"text":"This excerpt describes an unrelated database index."}]
    monkeypatch.setenv("COMPANION_EMBEDDING_MODEL","/local/test-embedding-model")
    monkeypatch.setattr(library,"_semantic_chunk_scores",lambda _query,_docs:{"1/chunk-1":0.95,"2/chunk-2":-0.4})
    ranked=library._rank("context capacity planning",docs,limit=2)
    assert ranked[0]["document_id"]==1
    assert ranked[0]["retrieval_mode"]=="hybrid-local-embeddings"


def test_knowledge_upload_uses_separate_large_body_limit():
    from io import BytesIO
    import zipfile
    from docx import Document
    doc_stream=BytesIO();doc=Document();doc.add_paragraph("This document contains a small amount of searchable text.");doc.save(doc_stream)
    original=doc_stream.getvalue();large=BytesIO()
    with zipfile.ZipFile(BytesIO(original),"r") as source, zipfile.ZipFile(large,"w",compression=zipfile.ZIP_STORED) as target:
        for name in source.namelist(): target.writestr(name,source.read(name))
        target.writestr("word/media/auxiliary.bin",b"x"*(1_200_000))
    raw=large.getvalue()
    assert len(raw)>1_000_000
    with TestClient(app) as client:
        response=client.post("/api/v1/academy/knowledge",files={"file":("large-but-valid.docx",raw,"application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
        assert response.status_code==200


def test_scanned_pdf_ocr_fallback_preserves_page_and_chunk_provenance(monkeypatch):
    import pypdf
    import app.knowledge_library as library

    class ScannedPage:
        def extract_text(self):
            return ""
        @property
        def images(self):
            return [object()]

    class FakeReader:
        pages = [ScannedPage()]

    monkeypatch.setattr(pypdf, "PdfReader", lambda *_args, **_kwargs: FakeReader())
    monkeypatch.setattr(library, "_ocr_pdf_pages", lambda _raw, indexes: {
        index: "A scanned page contains extracted OCR text about database normalization and functional dependencies."
        for index in indexes
    })
    extracted, pages = library._extract("scanned-notes.pdf", b"test-pdf-bytes")
    assert "functional dependencies" in extracted
    assert pages[0]["extraction_method"] == "tesseract-ocr"
    chunks = library._chunks(pages)
    assert chunks and chunks[0]["extraction_method"] == "tesseract-ocr"


def test_scanned_pdf_ocr_missing_runtime_is_reported_as_optional_dependency(monkeypatch):
    import pypdf
    import app.knowledge_library as library

    class ScannedPage:
        def extract_text(self):
            return ""
        @property
        def images(self):
            return [object()]

    class FakeReader:
        pages = [ScannedPage()]

    monkeypatch.setattr(pypdf, "PdfReader", lambda *_args, **_kwargs: FakeReader())
    def missing_ocr(_raw, _indexes):
        raise HTTPException(503, "Tesseract OCR binary is not installed")
    monkeypatch.setattr(library, "_ocr_pdf_pages", missing_ocr)
    with pytest.raises(HTTPException) as error:
        library._extract("scanned-notes.pdf", b"test-pdf-bytes")
    assert error.value.status_code == 503
    assert "Tesseract" in error.value.detail


def test_scanned_pdf_ocr_page_limit_fails_before_running_ocr(monkeypatch):
    import pypdf
    import app.knowledge_library as library

    class ScannedPage:
        def extract_text(self):
            return ""
        @property
        def images(self):
            return [object()]

    class FakeReader:
        pages = [ScannedPage() for _ in range(library.MAX_OCR_PAGES + 1)]

    monkeypatch.setattr(pypdf, "PdfReader", lambda *_args, **_kwargs: FakeReader())
    monkeypatch.setattr(library, "_ocr_pdf_pages", lambda *_args: pytest.fail("OCR must not run over the page budget"))
    with pytest.raises(HTTPException) as error:
        library._extract("large-scanned-notes.pdf", b"test-pdf-bytes")
    assert error.value.status_code == 413


def test_scanned_pdf_ocr_supplements_short_selectable_text_without_losing_it(monkeypatch):
    import pypdf
    import app.knowledge_library as library

    class MixedPage:
        def extract_text(self):
            return "Cover heading"
        @property
        def images(self):
            return [object()]

    class FakeReader:
        pages = [MixedPage()]

    monkeypatch.setattr(pypdf, "PdfReader", lambda *_args, **_kwargs: FakeReader())
    monkeypatch.setattr(library, "_ocr_pdf_pages", lambda _raw, indexes: {
        index: "Scanned page body explains database normalization and dependencies."
        for index in indexes
    })
    extracted, pages = library._extract("mixed-notes.pdf", b"test-pdf-bytes")
    assert "Cover heading" in extracted
    assert "database normalization" in extracted
    assert pages[0]["extraction_method"] == "mixed-pdf-ocr"


def test_rag_semantic_retrieval_returns_no_unrelated_chunks_when_all_cosine_scores_are_negative(monkeypatch):
    import app.knowledge_library as library
    docs = [
        {"id": "chunk-1", "document_id": 1, "text": "The database index stores sorted keys for fast range lookup."},
        {"id": "chunk-2", "document_id": 2, "text": "A network socket provides an endpoint for communication."},
    ]
    monkeypatch.setenv("COMPANION_EMBEDDING_MODEL", "/local/test-embedding-model")
    monkeypatch.setattr(library, "_semantic_chunk_scores", lambda _query, _docs: {
        "1/chunk-1": -0.55, "2/chunk-2": -0.82,
    })
    assert library._rank("quantum chromodynamics", docs, limit=5) == []


def test_timed_mock_test_requires_start_and_records_completion():
    source = b"A database index improves lookup performance by reducing scanned rows. B-tree indexes maintain sorted keys and support range scans. Indexes consume storage and add write overhead."
    with TestClient(app) as client:
        document = client.post("/api/v1/academy/knowledge", files={"file": ("mock-source.txt", source, "text/plain")}).json()
        quiz = client.post(f"/api/v1/academy/knowledge/{document['id']}/quiz", json={
            "question_count": 3, "difficulty": "mixed", "mode": "mock_test", "time_limit_minutes": 5,
        })
        assert quiz.status_code == 200
        assert quiz.json()["mode"] == "mock_test"
        assert quiz.json()["time_limit_minutes"] == 5
        answers = ["An index improves lookup by reducing scanned rows."] * 3
        assert client.post(f"/api/v1/academy/knowledge/quizzes/{quiz.json()['id']}/submit", json={"answers": answers}).status_code == 409
        started = client.post(f"/api/v1/academy/knowledge/quizzes/{quiz.json()['id']}/start", json={})
        assert started.status_code == 200
        assert started.json()["active_attempt"]["status"] == "started"
        assert started.json()["active_attempt"]["deadline_at"]
        submitted = client.post(f"/api/v1/academy/knowledge/quizzes/{quiz.json()['id']}/submit", json={"answers": answers})
        assert submitted.status_code == 200
        history = client.get(f"/api/v1/academy/knowledge/quizzes/{quiz.json()['id']}").json()
        assert history["active_attempt"]["status"] == "completed"
        assert history["attempts"][-1]["mode"] == "mock_test"


def test_timed_mock_test_rejects_submission_after_server_deadline(monkeypatch):
    from datetime import datetime as RealDateTime, timedelta, timezone
    import app.knowledge_library as library

    class FutureDateTime(RealDateTime):
        @classmethod
        def now(cls, tz=None):
            return RealDateTime.now(tz) + timedelta(minutes=10)

    with TestClient(app) as client:
        document = client.post("/api/v1/academy/knowledge", files={
            "file": ("deadline-source.txt", b"A stack uses last-in first-out ordering. A queue uses first-in first-out ordering. Both are linear data structures.", "text/plain")
        }).json()
        quiz = client.post(f"/api/v1/academy/knowledge/{document['id']}/quiz", json={
            "question_count": 3, "mode": "mock_test", "time_limit_minutes": 5,
        }).json()
        started = client.post(f"/api/v1/academy/knowledge/quizzes/{quiz['id']}/start", json={})
        assert started.status_code == 200
        monkeypatch.setattr(library, "datetime", FutureDateTime)
        late = client.post(f"/api/v1/academy/knowledge/quizzes/{quiz['id']}/submit", json={"answers": ["queue", "stack", "linear"]})
        assert late.status_code == 409
        assert "time limit has expired" in late.json()["detail"]
