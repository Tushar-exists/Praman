import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from praman.library import Library
from praman.server import add_routes

from .fakes import make_praman


@pytest.fixture
def client():
    praman = make_praman()
    library = Library(praman.embedder)
    return TestClient(add_routes(FastAPI(), praman.ask, praman.index, library))


def test_answers_with_its_quote(client):
    reply = client.post("/ask", json={"question": "When did the Delhi Metro open?"}).json()
    start, end = reply["quote"]
    assert reply["status"] == "answered"
    assert reply["evidence"][0]["text"][start:end] == reply["answer"] == "2002"


def test_refusal_is_a_normal_reply(client):
    response = client.post("/ask", json={"question": "Who invented chai?"})
    assert response.status_code == 200
    assert response.json()["status"] == "refused"


@pytest.mark.parametrize("question", ["", "a", "x" * 501])
def test_rejects_bad_questions(client, question):
    assert client.post("/ask", json={"question": question}).status_code == 422


def test_log_leaves_the_question_out(client, caplog):
    caplog.set_level(logging.INFO, "praman")
    client.post("/ask", json={"question": "Is Ramesh in debt?"})
    assert "status=" in caplog.text
    assert "Ramesh" not in caplog.text


def test_an_uploaded_document_is_searched_on_its_own(client):
    text = "Our metro pass costs 2002 rupees.\n\nChai is free on Fridays."
    added = client.post("/documents?name=policy.txt", content=text.encode()).json()
    ask = {"question": "What does the metro pass cost?", "document": added["document"]}
    reply = client.post("/ask", json=ask).json()
    assert reply["answer"] == "2002"
    assert {e["title"] for e in reply["evidence"]} == {"policy.txt"}


def test_upload_problems_are_explained(client):
    assert "PDF" in client.post("/documents", content=b"\xff\xfe\x00").json()["detail"]
    assert "damaged" in client.post("/documents", content=b"%PDF-1.7 broken").json()["detail"]
    assert "no text" in client.post("/documents", content=b"  ").json()["detail"]
    assert client.post("/documents", content=b"a" * 5_000_001).status_code == 413
    gone = client.post("/ask", json={"question": "Anything?", "document": "nope"})
    assert gone.status_code == 404


def test_health(client):
    assert client.get("/health").json()["passages"] == 3
