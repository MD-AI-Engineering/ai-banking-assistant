from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ask_endpoint():
    response = client.post(
        "/ask",
        json={"question": "What is a savings account?"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": "Echo: What is a savings account?",
        "sources": [],
    }


def test_ask_missing_question():
    response = client.post("/ask", json={})

    assert response.status_code == 422


def test_ask_invalid_question_type():
    response = client.post(
        "/ask",
        json={"question": {"invalid": True}},
    )

    assert response.status_code == 422
