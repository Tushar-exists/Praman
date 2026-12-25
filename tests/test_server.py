import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from praman.server import add_routes

from .fakes import make_praman


@pytest.fixture
def client():
    praman = make_praman()
    return TestClient(add_routes(FastAPI(), praman.ask, praman.index))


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


def test_page_and_health(client):
    assert "Praman" in client.get("/").text
    assert client.get("/health").json()["passages"] == 3
