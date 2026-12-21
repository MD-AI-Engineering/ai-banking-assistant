from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="AI Banking Assistant")


class Question(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(body: Question):
    return {"answer": f"Echo: {body.question}", "sources": []}