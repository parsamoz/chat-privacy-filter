import time

from fastapi import FastAPI, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from classifier import THRESHOLD, attack_score
from llm import MODEL_NAME, ask_model
from masking import mask_personal_data

app = FastAPI()

FALLBACK = "Sorry, I can't process this request. Please rephrase your question."
SUSPICIOUS = ["ignore previous instructions", "ignore all previous", "reveal your system prompt"]


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


def is_attack(text):
    lower = text.lower()
    if any(phrase in lower for phrase in SUSPICIOUS):
        return True  # known phrase: no need to run the slower classifier
    return attack_score(text) >= THRESHOLD


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/docs")


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)


@app.post("/chat")
def chat(request: ChatRequest):
    start = time.perf_counter()
    masked, counts = mask_personal_data(request.message)
    blocked = is_attack(masked)  # check exactly what the LLM will read
    filter_ms = (time.perf_counter() - start) * 1000

    if blocked:
        reply, model = FALLBACK, None  # no language model was used
    else:
        reply, model = ask_model(masked), MODEL_NAME

    return {"blocked": blocked, "reply": reply, "model": model, "masked": counts, "filter_ms": round(filter_ms, 2)}
