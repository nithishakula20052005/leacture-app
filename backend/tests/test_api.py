from __future__ import annotations

import io
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database import Database
from app.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import app.database as db_mod
    import app.main as main_mod
    import app.jobs as jobs_mod
    import app.seed as seed_mod
    from app.vector_store import vector_store

    test_db_path = tmp_path / "test_learneasy.db"
    test_upload_dir = tmp_path / "uploads"
    test_upload_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(settings, "db_path", str(test_db_path))
    monkeypatch.setattr(settings, "upload_dir", str(test_upload_dir))
    monkeypatch.setattr(settings, "seed_demo_lectures", True)

    fresh_db = Database(db_path=test_db_path)
    monkeypatch.setattr(db_mod, "db", fresh_db)
    monkeypatch.setattr(main_mod, "db", fresh_db)
    monkeypatch.setattr(jobs_mod, "db", fresh_db)
    monkeypatch.setattr(seed_mod, "db", fresh_db)

    vector_store._stores.clear()
    vector_store._idf.clear()

    with TestClient(app) as tc:
        yield tc


def test_health_and_seeded_lectures(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert body["app"] == "LearnEasy"
    assert body["lectureCount"] == 2
    assert body["indexedChunks"] > 0

    lec_res = client.get("/api/lectures")
    assert lec_res.status_code == 200
    lectures = lec_res.json()
    ids = {l["id"] for l in lectures}
    assert "lec-cs229-backprop" in ids
    assert "lec-cs106b-bst" in ids


def test_rag_cited_and_out_of_domain(client: TestClient):
    # Grounded CS229 question
    ask_ok = client.post(
        "/api/rag/ask",
        json={
            "lectureId": "lec-cs229-backprop",
            "question": "Where did the professor explain backpropagation?",
        },
    )
    assert ask_ok.status_code == 200
    data = ask_ok.json()
    assert data["notEnoughInfo"] is False
    assert any(c["label"] == "08:42" for c in data["citations"])

    # Out-of-domain question should safely refuse
    ask_oos = client.post(
        "/api/rag/ask",
        json={
            "lectureId": "lec-cs229-backprop",
            "question": "What is the capital of France?",
        },
    )
    assert ask_oos.status_code == 200
    oos_data = ask_oos.json()
    assert oos_data["notEnoughInfo"] is True
    assert "does not provide enough information" in oos_data["content"].lower()

    # Chat history persists and clears cleanly
    hist = client.get("/api/lectures/lec-cs229-backprop/chat")
    assert hist.status_code == 200
    assert len(hist.json()) == 4  # 2 user + 2 assistant

    clr = client.delete("/api/lectures/lec-cs229-backprop/chat")
    assert clr.status_code == 200
    assert client.get("/api/lectures/lec-cs229-backprop/chat").json() == []


def test_upload_txt_job_search_and_delete(client: TestClient):
    content = (
        "Gradient boosting builds ensembles sequentially by fitting residual errors.\n\n"
        "Each decision tree corrects mistakes made by previous trees using shrinkage rate eta.\n\n"
        "Regularization prevents overfitting when combining hundreds of weak learners."
    )
    res = client.post(
        "/api/upload/file",
        files={"file": ("gradient_boosting.txt", io.BytesIO(content.encode("utf-8")), "text/plain")},
    )
    assert res.status_code == 200
    job_id = res.json()["jobId"]
    lecture_id = res.json()["lectureId"]

    # Poll until job finishes
    final_job = None
    for _ in range(25):
        jr = client.get(f"/api/jobs/{job_id}")
        assert jr.status_code == 200
        final_job = jr.json()
        if final_job["status"] in ("ready", "error"):
            break
        time.sleep(0.1)

    assert final_job is not None
    assert final_job["status"] == "ready"

    # Search inside uploaded lecture
    search = client.get(f"/api/lectures/{lecture_id}/search", params={"q": "residual errors shrinkage"})
    assert search.status_code == 200
    results = search.json()["results"]
    assert len(results) > 0
    assert "residual" in results[0]["chunk"]["text"].lower()

    # Delete lecture cleanly
    del_res = client.delete(f"/api/lectures/{lecture_id}")
    assert del_res.status_code == 200
    assert client.get(f"/api/lectures/{lecture_id}").status_code == 404


def test_upload_validation_and_ssrf_guard(client: TestClient):
    bad_ext = client.post(
        "/api/upload/file",
        files={"file": ("malware.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    ssrf = client.post("/api/upload/link", json={"url": "http://127.0.0.1:8000/api/health"})
    assert ssrf.status_code == 400

    bad_scheme = client.post("/api/upload/link", json={"url": "file:///etc/passwd"})
    assert bad_scheme.status_code == 400


def test_progress_slides_and_exports(client: TestClient):
    # Progress save & reload
    put_res = client.put(
        "/api/lectures/lec-cs106b-bst/progress",
        json={
            "understoodTopics": {"106b-top-1": True},
            "marginNotes": {"106b-top-1": "Key rule for exams!"},
            "checklistState": {"chk-106b-2": True},
            "miniQuizAnswers": {"106b-top-1": 1},
            "quizAnswers": {"qz-106b-1": 1},
            "quizCompleted": False,
        },
    )
    assert put_res.status_code == 200
    got = client.get("/api/lectures/lec-cs106b-bst/progress").json()
    assert got["understoodTopics"]["106b-top-1"] is True
    assert got["marginNotes"]["106b-top-1"] == "Key rule for exams!"

    # Real PPTX export
    pptx = client.get("/api/lectures/lec-cs106b-bst/export/pptx", params={"theme": "indigo"})
    assert pptx.status_code == 200
    assert "presentationml.presentation" in pptx.headers["content-type"]
    assert pptx.content[:2] == b"PK"  # valid zip/pptx signature

    # Notes markdown export
    md = client.get("/api/lectures/lec-cs106b-bst/export/notes")
    assert md.status_code == 200
    assert "Binary Search Trees" in md.text

    # Slide update persists
    lec = client.get("/api/lectures/lec-cs106b-bst").json()
    new_slides = lec["presentationSlides"] + [
        {
            "id": "ps-custom-1",
            "slideNumber": 99,
            "title": "Custom Review Slide",
            "subtitle": "Added in test",
            "bullets": ["Review AVL rotations"],
            "keyTakeaway": "Balanced = O(log N)",
            "timestampRef": "Slide 11",
            "speakerNotes": "Added via PATCH test.",
        }
    ]
    patch = client.patch("/api/lectures/lec-cs106b-bst/slides", json={"slides": new_slides})
    assert patch.status_code == 200
    updated_slides = patch.json()["presentationSlides"]
    assert len(updated_slides) == len(new_slides)
    assert updated_slides[-1]["slideNumber"] == len(new_slides)
