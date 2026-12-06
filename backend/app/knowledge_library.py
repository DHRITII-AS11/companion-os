"""Local document library, retrieval-grounded tutoring and document-derived skill paths."""
from __future__ import annotations
import io
import json
import re
import math
import hashlib
import os
from threading import Lock
from datetime import datetime, timezone, timedelta
from typing import Any, Literal
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import get_db
from app.config import settings
from app.models import Resource
from app.security import require_local_access
from app.daily_os_intelligence import emit_activity_event

router = APIRouter(prefix="/api/v1/academy/knowledge", tags=["Academy Knowledge Library"])
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_EXTRACTED_CHARS = 1_000_000
CHUNK_SIZE = 1100
CHUNK_OVERLAP = 140
MAX_SEARCH_CHUNKS = 5000
MAX_SEARCH_DOCUMENTS = 50
MAX_OCR_PAGES = 6
MAX_OCR_PIXELS = 3_000_000
MAX_OCR_PAGE_SECONDS = 3
_rag_embedding_model = None
_rag_embedding_model_name = None
_rag_embedding_cache: dict[tuple[str,str], object] = {}
_rag_embedding_lock = Lock()

def now() -> str: return datetime.now(timezone.utc).isoformat()

def _ocr_pdf_pages(raw: bytes, page_indexes: list[int]) -> dict[int, str]:
    """OCR selected scanned pages with strict page, pixel and per-page time bounds."""
    try:
        import fitz
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise HTTPException(
            503,
            "Scanned PDF OCR requires the optional PyMuPDF, Pillow and pytesseract packages plus the Tesseract OCR binary. Install backend/requirements-knowledge.txt and Tesseract.",
        ) from exc
    configured_binary = settings.tesseract_cmd.strip()
    if configured_binary:
        pytesseract.pytesseract.tesseract_cmd = configured_binary
    results: dict[int, str] = {}
    document = None
    try:
        document = fitz.open(stream=raw, filetype="pdf")
        if len(page_indexes) > MAX_OCR_PAGES:
            raise HTTPException(413, f"Scanned PDF OCR is limited to {MAX_OCR_PAGES} image pages per upload; split the document.")
        for page_index in page_indexes:
            if page_index < 0 or page_index >= len(document):
                raise HTTPException(422, "PDF OCR page index is invalid.")
            page = document[page_index]
            rect = page.rect
            scale = min(2.0, math.sqrt(MAX_OCR_PIXELS / max(1.0, rect.width * rect.height)))
            pixmap = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
            if pixmap.width * pixmap.height > MAX_OCR_PIXELS:
                raise HTTPException(413, f"PDF page {page_index + 1} exceeds the OCR pixel budget.")
            image = Image.open(io.BytesIO(pixmap.tobytes("png")))
            image.load()
            try:
                extracted = pytesseract.image_to_string(
                    image,
                    lang=settings.tesseract_lang.strip() or "eng",
                    config="--psm 6",
                    timeout=MAX_OCR_PAGE_SECONDS,
                )
            except pytesseract.TesseractNotFoundError as exc:
                raise HTTPException(503, "Tesseract OCR binary is not installed or TESSERACT_CMD is invalid.") from exc
            except RuntimeError as exc:
                if "timeout" in str(exc).lower():
                    raise HTTPException(422, f"OCR exceeded the {MAX_OCR_PAGE_SECONDS}-second page limit on page {page_index + 1}.") from exc
                raise HTTPException(422, f"OCR engine failed on page {page_index + 1}.") from exc
            results[page_index] = extracted or ""
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(422, f"Scanned PDF OCR failed: {type(exc).__name__}") from exc
    finally:
        if document is not None:
            document.close()
    return results


def _extract(filename: str, raw: bytes) -> tuple[str, list[dict[str, Any]]]:
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    pages: list[dict[str, Any]] = []
    if suffix in {"txt", "md", "csv"}:
        try: text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc: raise HTTPException(422, "Text documents must be UTF-8 encoded") from exc
        pages = [{"page": 1, "text": text, "extraction_method": "plain-text"}]
    elif suffix == "pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(raw), strict=True)
            if len(reader.pages) > 500: raise HTTPException(413, "PDF exceeds the 500-page limit")
            extracted_total=0
            ocr_targets=[]
            for index, page in enumerate(reader.pages, 1):
                page_text=page.extract_text() or ""
                extracted_total+=len(page_text)
                if extracted_total>MAX_EXTRACTED_CHARS: raise HTTPException(413,"Extracted document text exceeds one million characters")
                has_embedded_images=False
                if len(page_text.strip())<40:
                    try:
                        has_embedded_images=len(page.images)>0
                    except (AttributeError, TypeError, ValueError):
                        has_embedded_images=False
                if has_embedded_images:
                    ocr_targets.append(index-1)
                pages.append({"page": index, "text": page_text, "extraction_method": "pdf-text"})
            if len(ocr_targets)>MAX_OCR_PAGES:
                raise HTTPException(413, f"Scanned PDF OCR is limited to {MAX_OCR_PAGES} image pages per upload; split the document.")
            if ocr_targets:
                recognized=_ocr_pdf_pages(raw,ocr_targets)
                for page_index,recognized_text in recognized.items():
                    original_text=pages[page_index]["text"]
                    pages[page_index]["text"]="\n".join(value for value in (original_text,recognized_text) if value.strip())
                    pages[page_index]["extraction_method"]="mixed-pdf-ocr" if original_text.strip() else "tesseract-ocr"
            text = "\n\n".join(item["text"] for item in pages)
        except ImportError as exc: raise HTTPException(503, "Install backend/requirements-knowledge.txt to ingest PDF files") from exc
        except HTTPException: raise
        except Exception as exc: raise HTTPException(422, f"PDF extraction failed: {type(exc).__name__}") from exc
    elif suffix == "docx":
        try:
            import zipfile
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                entries=archive.infolist()
                if len(entries)>10000 or sum(item.file_size for item in entries)>50*1024*1024:
                    raise HTTPException(413,"DOCX archive expands beyond the 50 MB / 10,000-entry safety limit")
            from docx import Document
            document = Document(io.BytesIO(raw))
            paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
            tables = [" | ".join(cell.text.strip() for cell in row.cells) for table in document.tables for row in table.rows]
            text = "\n".join(paragraphs + tables)
            if len(text)>MAX_EXTRACTED_CHARS: raise HTTPException(413,"Extracted document text exceeds one million characters")
            pages = [{"page": 1, "text": text, "extraction_method": "docx-text"}]
        except ImportError as exc: raise HTTPException(503, "Install backend/requirements-knowledge.txt to ingest DOCX files") from exc
        except HTTPException: raise
        except Exception as exc: raise HTTPException(422, f"DOCX extraction failed: {type(exc).__name__}") from exc
    else:
        raise HTTPException(415, "Supported knowledge files: PDF, DOCX, TXT, Markdown and CSV")
    text = text.replace("\x00", "").strip()
    if not text: raise HTTPException(422, "No extractable text was found in this document")
    if len(text) > MAX_EXTRACTED_CHARS: raise HTTPException(413, "Extracted document text exceeds one million characters")
    return text, pages

def _chunks(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result=[]; index=0
    for page in pages:
        text=page["text"].strip()
        start=0
        while start < len(text):
            end=min(len(text),start+CHUNK_SIZE)
            if end < len(text):
                boundary=max(text.rfind("\n",start+CHUNK_SIZE//2,end),text.rfind(". ",start+CHUNK_SIZE//2,end))
                if boundary > start: end=boundary+1
            excerpt=text[start:end].strip()
            if excerpt:
                result.append({"id":f"chunk-{index+1}","index":index,"page":page["page"],"extraction_method":page.get("extraction_method","text"),"text":excerpt})
                index+=1
            if end>=len(text): break
            start=max(start+1,end-CHUNK_OVERLAP)
    return result

def _terms(text: str) -> list[str]: return re.findall(r"[a-z0-9+#.-]{2,}",text.lower())

def _semantic_chunk_scores(query: str, documents: list[dict[str, Any]]) -> dict[str, float] | None:
    global _rag_embedding_model, _rag_embedding_model_name
    model_name=os.getenv("COMPANION_EMBEDDING_MODEL", "").strip()
    if not model_name: return None
    try:
        import numpy as np
        from sentence_transformers import SentenceTransformer
        with _rag_embedding_lock:
            if _rag_embedding_model is None or _rag_embedding_model_name!=model_name:
                _rag_embedding_model=SentenceTransformer(model_name,local_files_only=True)
                _rag_embedding_model_name=model_name;_rag_embedding_cache.clear()
            model=_rag_embedding_model
        missing=[];keys={}
        for item in documents:
            key_id=f"{item.get('document_id','')}/{item.get('id','')}"
            digest=hashlib.sha256(item["text"].encode("utf-8")).hexdigest()[:16]
            key=(key_id,digest);keys[key_id]=key
            if key not in _rag_embedding_cache: missing.append((item,key))
        if missing:
            vectors=model.encode([item["text"][:5000] for item,_ in missing],normalize_embeddings=True,convert_to_numpy=True)
            with _rag_embedding_lock:
                for (_item,key),vector in zip(missing,vectors): _rag_embedding_cache[key]=vector
                while len(_rag_embedding_cache)>5000: _rag_embedding_cache.pop(next(iter(_rag_embedding_cache)))
        query_vector=model.encode([query[:2000]],normalize_embeddings=True,convert_to_numpy=True)[0]
        return {key_id:float(np.dot(query_vector,_rag_embedding_cache[key])) for key_id,key in keys.items() if key in _rag_embedding_cache}
    except Exception:
        return None

def _rank(query: str, documents: list[dict[str, Any]], limit: int=8) -> list[dict[str, Any]]:
    terms=list(dict.fromkeys(_terms(query)))
    if not documents: return []
    tokenized=[_terms(item["text"]) for item in documents]
    df={term:sum(1 for tokens in tokenized if term in tokens) for term in terms}
    avg=max(1,sum(map(len,tokenized))/max(1,len(tokenized))); count=max(1,len(tokenized)); lexical_scores=[]
    for item,tokens in zip(documents,tokenized):
        score=0.0
        for term in terms:
            frequency=tokens.count(term)
            if not frequency: continue
            inverse=math.log(1+(count-df[term]+0.5)/(df[term]+0.5))
            score+=inverse*(frequency*2.2)/(frequency+1.2*(0.25+0.75*len(tokens)/avg))
        lexical_scores.append(score)
    max_lexical=max(lexical_scores,default=1.0) or 1.0
    semantic=_semantic_chunk_scores(query,documents)
    ranked=[]
    for item,lexical in zip(documents,lexical_scores):
        if semantic is not None:
            key_id=f"{item.get('document_id','')}/{item.get('id','')}"
            # Keep positive cosine similarity only; unrelated excerpts must not
            # become apparently relevant merely because an embedding model exists.
            semantic_score=max(0.0,min(1.0,float(semantic.get(key_id,0.0))))
            score=semantic_score*0.65+(lexical/max_lexical)*0.35
            if score < 0.05:
                continue
        else:
            if lexical<=0: continue
            score=lexical/max_lexical
        ranked.append((score,item))
    ranked.sort(key=lambda pair:pair[0],reverse=True)
    return [{**item,"score":round(score,5),"retrieval_mode":"hybrid-local-embeddings" if semantic is not None else "bm25-lexical"} for score,item in ranked[:max(1,min(20,limit))]]

def _document_view(row: Resource, include_text: bool=False):
    result={"id":row.id,"title":row.title,"status":row.status,"filename":row.payload.get("filename"),"file_type":row.payload.get("file_type"),"character_count":row.payload.get("character_count"),"chunk_count":len(row.payload.get("chunks",[])),"ocr_pages_count":row.payload.get("ocr_pages_count",0),"extraction_methods":row.payload.get("extraction_methods",[]),"created_at":row.payload.get("created_at"),"updated_at":row.payload.get("updated_at"),"learning_path_id":row.payload.get("learning_path_id")}
    if include_text: result.update({"text":row.payload.get("text",""),"chunks":row.payload.get("chunks",[])})
    return result

def _quiz_view(row: Resource, include_attempts: bool=True):
    payload=row.payload
    result={"id":row.id,"title":row.title,"status":row.status,"document_id":payload.get("document_id"),"difficulty":payload.get("difficulty"),"mode":payload.get("mode","practice"),"time_limit_minutes":payload.get("time_limit_minutes"),"active_attempt":({k:v for k,v in payload.get("active_attempt",{}).items() if k in {"attempt","status","started_at","deadline_at","submitted_at","score"}} if payload.get("active_attempt") else None),"generated_by":payload.get("generated_by"),"created_at":payload.get("created_at"),"questions":[{"id":q["id"],"question":q["question"],"difficulty":q.get("difficulty"),"source_chunk_ids":q.get("source_chunk_ids",[])} for q in payload.get("questions",[])]}
    if include_attempts: result["attempts"]=[{k:v for k,v in attempt.items() if k!="answers"} for attempt in payload.get("attempts",[])]
    return result

class AskRequest(BaseModel):
    question: str = Field(min_length=4,max_length=4000)
    document_ids: list[int] | None = Field(default=None,max_length=30)

class LearningPathRequest(BaseModel):
    title: str | None = Field(default=None,max_length=180)

class QuizGenerateRequest(BaseModel):
    question_count: int = Field(default=5,ge=3,le=10)
    difficulty: str = Field(default="mixed",pattern=r"^(easy|medium|advanced|mixed)$")
    mode: Literal["practice", "mock_test"] = "practice"
    time_limit_minutes: int = Field(default=30,ge=5,le=180)

class QuizSubmitRequest(BaseModel):
    answers: list[str] = Field(min_length=3,max_length=10)

@router.get("")
def list_documents(db: Session=Depends(get_db), _=Depends(require_local_access)):
    rows=db.scalars(select(Resource).where(Resource.resource_type=="knowledge_document").order_by(Resource.updated_at.desc()).limit(200)).all()
    return [_document_view(row) for row in rows]

@router.post("")
async def upload_document(file: UploadFile=File(...), title: str=Form(default=""), db: Session=Depends(get_db), _=Depends(require_local_access)):
    raw=await file.read(MAX_UPLOAD_BYTES+1)
    if not raw: raise HTTPException(422,"Uploaded file is empty")
    if len(raw)>MAX_UPLOAD_BYTES: raise HTTPException(413,"Knowledge upload exceeds 10 MB")
    filename=(file.filename or "document").replace("\\","/").split("/")[-1][:180]
    text,pages=_extract(filename,raw); chunks=_chunks(pages)
    if not chunks: raise HTTPException(422,"No searchable text chunks were produced")
    safe_title=(title.strip() or filename.rsplit(".",1)[0])[:180]
    payload={"filename":filename,"file_type":filename.rsplit(".",1)[-1].lower(),"character_count":len(text),"text":text,"pages":len(pages),"ocr_pages_count":sum(1 for page in pages if page.get("extraction_method") in {"tesseract-ocr","mixed-pdf-ocr"}),"extraction_methods":sorted({page.get("extraction_method","text") for page in pages}),"chunks":chunks,"created_at":now(),"updated_at":now()}
    row=Resource(resource_type="knowledge_document",title=safe_title,status="indexed",payload=payload)
    db.add(row);db.commit();db.refresh(row)
    return _document_view(row)

@router.get("/search")
def search_documents(q: str, document_ids: str="", limit: int=8, db: Session=Depends(get_db), _=Depends(require_local_access)):
    ids={int(value) for value in document_ids.split(",") if value.strip().isdigit()} if document_ids else None
    rows=db.scalars(select(Resource).where(Resource.resource_type=="knowledge_document").order_by(Resource.updated_at.desc()).limit(MAX_SEARCH_DOCUMENTS)).all()
    chunks=[]
    for row in rows:
        if ids is not None and row.id not in ids: continue
        for chunk in row.payload.get("chunks",[]):
            if len(chunks)>=MAX_SEARCH_CHUNKS: break
            chunks.append({**chunk,"document_id":row.id,"document_title":row.title,"filename":row.payload.get("filename")})
        if len(chunks)>=MAX_SEARCH_CHUNKS: break
    return _rank(q,chunks,limit)

@router.post("/ask")
def ask_library(body: AskRequest, db: Session=Depends(get_db), _=Depends(require_local_access)):
    ids=body.document_ids
    rows=db.scalars(select(Resource).where(Resource.resource_type=="knowledge_document").order_by(Resource.updated_at.desc()).limit(MAX_SEARCH_DOCUMENTS)).all()
    selected=[row for row in rows if ids is None or row.id in ids]
    if ids and len(selected)!=len(set(ids)): raise HTTPException(404,"One or more selected documents were not found")
    corpus=[]
    for row in selected:
        for chunk in row.payload.get("chunks",[]):
            if len(corpus)>=MAX_SEARCH_CHUNKS: break
            corpus.append({**chunk,"document_id":row.id,"document_title":row.title,"filename":row.payload.get("filename")})
        if len(corpus)>=MAX_SEARCH_CHUNKS: break
    matches=_rank(body.question,corpus,6)
    if not matches: return {"answer":"I could not find a relevant passage in the selected library documents. Try different terms or upload source material.","citations":[],"source":"local-retrieval-no-match","grounded":False}
    context="\n\n".join(f"[Document {m['document_id']} · {m['document_title']} · page {m['page']} · {m['id']}]\n{m['text']}" for m in matches)
    answer="\n\n".join(f"Relevant excerpt from {m['document_title']} (page {m['page']}): {m['text'][:700]}" for m in matches[:3])
    source="extractive-library-retrieval"
    selected_citations=[{"document_id":m["document_id"],"document_title":m["document_title"],"chunk_id":m["id"],"page":m["page"],"extraction_method":m.get("extraction_method","text")} for m in matches[:3]]
    try:
        from app.llm import complete_json, model_is_configured
        if model_is_configured():
            generated=complete_json("Answer the learner using only the supplied document excerpts. If the excerpts do not support a claim, say so. Return JSON with answer (string), citations (array of objects with document_id, chunk_id, page). Never invent a citation.",f"Question: {body.question}\n\nExcerpts:\n{context}",max_tokens=1200)
            if isinstance(generated.get("answer"),str) and generated["answer"].strip():
                allowed={(m["document_id"],m["id"],m["page"]) for m in matches}
                citations=[]
                for citation in generated.get("citations",[])[:10]:
                    if not isinstance(citation,dict): continue
                    key=(citation.get("document_id"),citation.get("chunk_id"),citation.get("page"))
                    if key in allowed:
                        match=next(m for m in matches if (m["document_id"],m["id"],m["page"])==key)
                        citations.append({"document_id":key[0],"document_title":match["document_title"],"chunk_id":key[1],"page":key[2],"extraction_method":match.get("extraction_method","text")})
                if citations:
                    answer=generated["answer"][:8000];source="configured-model-grounded-rag";selected_citations=citations
    except Exception: pass
    return {"answer":answer,"citations":selected_citations,"source":source,"grounded":True,"retrieved_chunks":len(matches)}

@router.post("/{document_id}/learning-path")
def create_document_learning_path(document_id: int, body: LearningPathRequest, db: Session=Depends(get_db), _=Depends(require_local_access)):
    document=db.get(Resource,document_id)
    if not document or document.resource_type!="knowledge_document": raise HTTPException(404,"Knowledge document not found")
    if document.payload.get("learning_path_id"):
        existing=db.get(Resource,document.payload["learning_path_id"])
        if existing: return {"path_id":existing.id,"title":existing.title,"already_created":True}
    headings=re.findall(r"(?m)^#{1,4}\s+(.+)$",document.payload.get("text",""))
    chunks=document.payload.get("chunks",[])
    concepts=list(dict.fromkeys([h.strip()[:100] for h in headings if h.strip()]))[:8]
    if len(concepts)<3:
        concepts=[]
        for chunk in chunks[:8]:
            sentence=re.split(r"[.!?]\s+",chunk["text"])[0].strip()
            if sentence: concepts.append(sentence[:100])
    concepts=concepts[:8] or ["Core concepts"]
    for fallback in ["Practical applications","Independent demonstration"]:
        if len(concepts)<3 and fallback not in concepts: concepts.append(fallback)
    title=(body.title or f"{document.title} · Learning Path")[:180]
    path=Resource(resource_type="learning_path",title=title,status="active",payload={"description":f"A document-derived skill progression based on {document.title}.","source_document_id":document.id,"source_filename":document.payload.get("filename"),"node_ids":[],"created_at":now()})
    db.add(path);db.flush();node_ids=[]
    for index,concept in enumerate(concepts):
        stages={stage:False for stage in ["understand","visualize","explore","investigate","solve","practice","demonstrate"]}
        node=Resource(resource_type="skill",title=concept,status="available" if index==0 else "locked",payload={"path_id":path.id,"order":index,"level":"beginner" if index<2 else "intermediate","objective":f"Explain and apply {concept} using the uploaded source material.","project":f"Build a practical demonstration of {concept}.","domain":"knowledge-library","prerequisite_indexes":[] if index==0 else [index-1],"unlocked":index==0,"stages":stages,"stage_content":{"understand":{"prompt":f"Study the relevant sections in {document.title}.","why":"Identify the central idea, define its terms and explain why it matters."},"visualize":{"prompt":"Create a diagram or concept map from the source material.","why":"Represent relationships and processes visually so you can reason about them."},"explore":{"prompt":"Identify a practical application and compare examples.","why":"Connect the concept to a real use case and observe where it is useful."},"investigate":{"prompt":"Analyze an engineering problem that uses this concept.","why":"Find the constraints, failure modes and evidence that shape the solution."},"solve":{"prompt":"Write a step-by-step solution and explain trade-offs.","why":"Develop a reasoned approach before implementing it."},"practice":{"prompt":"Complete an independent exercise based on the source.","why":"Apply the concept without following a worked example."},"demonstrate":{"prompt":"Build a small artifact and record evidence.","why":"Demonstrate that you can independently use the concept in a practical context."}},"assessment_problem_id":None,"assessment":{},"evidence":[],"xp":0,"source_document_id":document.id,"created_at":now()})
        db.add(node);db.flush();node_ids.append(node.id)
    path.payload={**path.payload,"node_ids":node_ids};document.payload={**document.payload,"learning_path_id":path.id,"updated_at":now()}
    db.commit();db.refresh(path)
    return {"path_id":path.id,"title":path.title,"node_ids":node_ids,"already_created":False}

@router.post("/{document_id}/quiz")
def generate_quiz(document_id: int, body: QuizGenerateRequest, db: Session=Depends(get_db), _=Depends(require_local_access)):
    document=db.get(Resource,document_id)
    if not document or document.resource_type!="knowledge_document": raise HTTPException(404,"Knowledge document not found")
    chunks=document.payload.get("chunks",[])
    if not chunks: raise HTTPException(409,"Document has no indexed chunks")
    selected=[chunks[index % len(chunks)] for index in range(body.question_count)]
    questions=[];generated_by="source-derived-templates"
    try:
        from app.llm import complete_json, model_is_configured
        if model_is_configured():
            generated=complete_json("Generate source-grounded practice questions from the supplied excerpts. Return JSON with questions array. Each item: question, expected_answer, expected_concepts (3-8 concise terms), source_chunk_ids (must be IDs provided), difficulty. Do not use outside knowledge. Return the requested number of distinct questions.",json.dumps({"title":document.title,"difficulty":body.difficulty,"chunks":selected,"count":body.question_count},ensure_ascii=False),max_tokens=1800)
            allowed={chunk["id"] for chunk in chunks}
            for item in generated.get("questions",[])[:body.question_count]:
                if not isinstance(item,dict) or not isinstance(item.get("question"),str) or not item["question"].strip(): continue
                refs=[ref for ref in item.get("source_chunk_ids",[]) if ref in allowed][:3]
                concepts=[str(value).strip().lower()[:80] for value in item.get("expected_concepts",[]) if isinstance(value,str) and value.strip()][:8]
                if refs and concepts:
                    questions.append({"id":f"q-{len(questions)+1}","question":item["question"][:1000],"expected_answer":str(item.get("expected_answer", ""))[:2000],"expected_concepts":concepts,"source_chunk_ids":refs,"difficulty":item.get("difficulty") if item.get("difficulty") in {"easy","medium","advanced"} else body.difficulty})
            if len(questions)>=3: generated_by="configured-model-grounded-generation"
            else: questions=[]
    except Exception: questions=[]
    if not questions:
        for index,chunk in enumerate(selected[:body.question_count]):
            sentences=[sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+",chunk["text"]) if len(sentence.strip())>30]
            anchor=sentences[index % len(sentences)] if sentences else chunk["text"][:300]
            stopwords={"that","this","with","from","into","then","than","when","where","which","their","there","have","also","each","such","what","your","about","more","less","while","because","should","could","would","will","does","using","used","are","the","and","for","not","but","can","all","one","two","its","they","them","these","those"}
            concepts=list(dict.fromkeys(term for term in _terms(anchor) if len(term)>3 and term not in stopwords))[:6]
            questions.append({"id":f"q-{index+1}","question":f"Explain the key idea in this passage and describe one practical implication: {anchor[:280]}","expected_answer":anchor,"expected_concepts":concepts or ["concept","application"],"source_chunk_ids":[chunk["id"]],"difficulty":"medium" if body.difficulty=="mixed" else body.difficulty})
    quiz=Resource(resource_type="knowledge_quiz",title=("Mock test: " if body.mode=="mock_test" else "Practice: ")+document.title,status="ready",payload={"document_id":document_id,"difficulty":body.difficulty,"mode":body.mode,"time_limit_minutes":body.time_limit_minutes if body.mode=="mock_test" else None,"generated_by":generated_by,"questions":questions,"attempts":[],"active_attempt":None,"created_at":now()})
    db.add(quiz);db.commit();db.refresh(quiz)
    return _quiz_view(quiz)

@router.get("/quizzes")
def list_quizzes(db: Session=Depends(get_db), _=Depends(require_local_access)):
    rows=db.scalars(select(Resource).where(Resource.resource_type=="knowledge_quiz").order_by(Resource.updated_at.desc()).limit(100)).all()
    return [_quiz_view(row) for row in rows]

@router.get("/quizzes/{quiz_id}")
def get_quiz(quiz_id: int, db: Session=Depends(get_db), _=Depends(require_local_access)):
    row=db.get(Resource,quiz_id)
    if not row or row.resource_type!="knowledge_quiz": raise HTTPException(404,"Knowledge quiz not found")
    return _quiz_view(row)

@router.post("/quizzes/{quiz_id}/start")
def start_mock_test(quiz_id: int, db: Session=Depends(get_db), _=Depends(require_local_access)):
    row=db.get(Resource,quiz_id)
    if not row or row.resource_type!="knowledge_quiz": raise HTTPException(404,"Knowledge quiz not found")
    if row.payload.get("source_document_missing"): raise HTTPException(409,"The source document was deleted; this mock test cannot be started")
    if row.payload.get("mode","practice")!="mock_test": raise HTTPException(409,"Only timed mock tests have a start action")
    active=row.payload.get("active_attempt")
    current=datetime.now(timezone.utc)
    if active and active.get("status")=="started":
        deadline=datetime.fromisoformat(active["deadline_at"])
        if current<=deadline:
            return _quiz_view(row)
        history=list(row.payload.get("attempts",[]))
        history.append({**active,"status":"expired","expired_at":now(),"evaluation_mode":"time-limit-expired"})
        row.payload={**row.payload,"attempts":history[-20:],"active_attempt":None}
    started=current.isoformat()
    deadline=(current+timedelta(minutes=int(row.payload.get("time_limit_minutes") or 30))).isoformat()
    attempt={"attempt":len(row.payload.get("attempts",[]))+1,"status":"started","started_at":started,"deadline_at":deadline}
    row.payload={**row.payload,"active_attempt":attempt,"updated_at":started}
    row.status="in_progress"
    db.commit();db.refresh(row)
    return _quiz_view(row)


@router.post("/quizzes/{quiz_id}/submit")
def submit_quiz(quiz_id: int, body: QuizSubmitRequest, db: Session=Depends(get_db), principal=Depends(require_local_access)):
    row=db.get(Resource,quiz_id)
    if not row or row.resource_type!="knowledge_quiz": raise HTTPException(404,"Knowledge quiz not found")
    if row.payload.get("source_document_missing"): raise HTTPException(409,"The source document was deleted; this quiz is retained for history but cannot accept new attempts")
    mode=row.payload.get("mode","practice")
    active=row.payload.get("active_attempt")
    if mode=="mock_test":
        if not active or active.get("status")!="started": raise HTTPException(409,"Start the timed mock test before submitting answers")
        deadline=datetime.fromisoformat(active["deadline_at"])
        if datetime.now(timezone.utc)>deadline+timedelta(seconds=5):
            history=list(row.payload.get("attempts",[]));history.append({**active,"status":"expired","expired_at":now(),"evaluation_mode":"time-limit-expired"})
            row.payload={**row.payload,"attempts":history[-20:],"active_attempt":None,"updated_at":now()}
            row.status="expired"
            db.commit()
            raise HTTPException(409,"Mock-test time limit has expired; start a new attempt to try again")
    questions=row.payload.get("questions",[])
    if len(body.answers)!=len(questions): raise HTTPException(422,"Provide one answer for every quiz question")
    evaluations=[]
    for question,answer in zip(questions,body.answers):
        answer_terms=set(_terms(answer));expected=question.get("expected_concepts",[])
        matched=[term for term in expected if term in answer_terms or any(term in token or token in term for token in answer_terms)]
        coverage=len(matched)/max(1,len(expected));score=round(coverage*100)
        evaluations.append({"question_id":question["id"],"score":score,"matched_concepts":matched,"missing_concepts":[term for term in expected if term not in matched],"feedback":"Good concept coverage; strengthen with a concrete example." if score>=60 else "Revisit the cited source passage and include the missing key concepts.","source_chunk_ids":question.get("source_chunk_ids",[])})
    overall=round(sum(item["score"] for item in evaluations)/max(1,len(evaluations)))
    attempt_number=active.get("attempt") if mode=="mock_test" and active else len(row.payload.get("attempts",[]))+1
    submitted_at=now()
    attempt={"attempt":attempt_number,"submitted_at":submitted_at,"answers":[answer[:4000] for answer in body.answers],"score":overall,"evaluations":evaluations,"evaluation_mode":"keyword-coverage-advisory-not-semantic-grading","mode":mode}
    history=list(row.payload.get("attempts",[]));history.append(attempt)
    updated_payload={**row.payload,"attempts":history[-20:],"updated_at":submitted_at}
    if mode=="mock_test" and active:
        updated_payload["active_attempt"]={**active,"status":"completed","submitted_at":submitted_at,"score":overall}
    row.payload=updated_payload;row.status="attempted"
    document = db.get(Resource, row.payload.get("document_id"))
    tags = list((document.payload or {}).get("tags", []))[:20] if document and document.resource_type == "knowledge_document" else []
    emit_activity_event(
        db, source="knowledge_library", activity_type="quiz",
        action="source_quiz_submitted", outcome="passed" if overall >= 70 else "failed",
        skill_tags=tags, score=overall, difficulty=row.payload.get("difficulty", "unknown"),
        evidence_ref=f"knowledge-quiz:{quiz_id}:attempt:{attempt['attempt']}",
        idempotency_key=f"knowledge-quiz:{quiz_id}:attempt:{attempt['attempt']}",
        owner_id=principal["user_id"],
    )
    db.commit();db.refresh(row)
    return {"quiz_id":quiz_id,"score":overall,"evaluations":evaluations,"attempt":attempt["attempt"],"limitation":"This score measures overlap with source-derived key concepts. It is advisory and does not establish full conceptual correctness."}

@router.get("/{document_id}")
def get_document(document_id: int, db: Session=Depends(get_db), _=Depends(require_local_access)):
    row=db.get(Resource,document_id)
    if not row or row.resource_type!="knowledge_document": raise HTTPException(404,"Knowledge document not found")
    return _document_view(row,True)

@router.delete("/{document_id}")
def delete_document(document_id: int, db: Session=Depends(get_db), _=Depends(require_local_access)):
    row=db.get(Resource,document_id)
    if not row or row.resource_type!="knowledge_document": raise HTTPException(404,"Knowledge document not found")
    path_id=row.payload.get("learning_path_id")
    if path_id:
        path=db.get(Resource,path_id)
        if path and path.resource_type=="learning_path" and path.payload.get("source_document_id")==document_id:
            path.payload={**path.payload,"source_document_id":None,"source_document_missing":True,"updated_at":now()}
            nodes=db.scalars(select(Resource).where(Resource.resource_type=="skill",Resource.payload["path_id"].as_integer()==path_id)).all()
            for node in nodes: node.payload={**node.payload,"source_document_id":None,"source_document_missing":True}
    quizzes=db.scalars(select(Resource).where(Resource.resource_type=="knowledge_quiz")).all()
    for quiz in quizzes:
        if quiz.payload.get("document_id")==document_id:
            quiz.payload={**quiz.payload,"source_document_missing":True,"updated_at":now()}
    db.delete(row);db.commit()
    return {"deleted":True,"document_id":document_id}
