from __future__ import annotations

import json
import os
import threading
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Literal, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import ollama
from ollama import Client, ResponseError

load_dotenv()

APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = int(os.getenv("APP_PORT", "11434"))

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11435")
MODEL_TRANSLATE = os.getenv("MODEL_TRANSLATE", "translategemma-fa-json:latest")
MODEL_MAIN = os.getenv("MODEL_MAIN", "martain7r/finance-llama-8b:q4_k_m")

TEMPERATURE_TRANSLATE = float(os.getenv("TEMPERATURE_TRANSLATE", "0"))
TEMPERATURE_MAIN = float(os.getenv("TEMPERATURE_MAIN", "0.2"))
MAX_TURNS = int(os.getenv("MAX_TURNS", "30"))

# ---- In-memory session store (kept while service is running) ----

Role = Literal["system", "user", "assistant"]

@dataclass
class SessionState:
    # English conversation (for finance model context)
    en_messages: List[Dict[str, str]] = field(default_factory=list)

_sessions: Dict[str, SessionState] = {}
_lock = threading.Lock()

# ---- Ollama client ----
client = Client(host=OLLAMA_HOST)

# ---- FastAPI app ----
app = FastAPI(title="Ollama WebChat (FA)")

app.mount("/static", StaticFiles(directory=str((os.path.dirname(__file__) + "/../static"))), name="static")


class ChatIn(BaseModel):
    session_id: Optional[str] = Field(default=None, description="Client session id (UUID).")
    message_fa: str = Field(..., description="User message in Persian (Farsi).")


class ChatOut(BaseModel):
    session_id: str
    reply_fa: str
    debug: Optional[dict] = None


class ResetIn(BaseModel):
    session_id: str


TRANSLATION_SCHEMA = {
    "type": "object",
    "properties": {
        "translation": {"type": "string"},
    },
    "required": ["translation"],
}


def _trim_history(messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
    # Keep system + last MAX_TURNS*2 messages (user+assistant) to control context
    if not messages:
        return messages
    system = [m for m in messages if m.get("role") == "system"]
    non_system = [m for m in messages if m.get("role") != "system"]
    keep = non_system[-(MAX_TURNS * 2):]
    return (system[:1] + keep) if system else keep


def translate(text: str, direction: Literal["fa2en", "en2fa"]) -> str:
    """
    Translate using MODEL_TRANSLATE. Uses structured output JSON schema to reliably parse.
    """
    text = (text or "").strip()
    if not text:
        return ""

    if direction == "fa2en":
        sys = "You are a translation engine. Translate the user's Persian (Farsi) text to English. Return ONLY JSON: {\"translation\": \"...\"}."
    else:
        sys = "You are a translation engine. Translate the user's English text to Persian (Farsi). Return ONLY JSON: {\"translation\": \"...\"}."

    messages = [
        {"role": "system", "content": sys},
        {"role": "user", "content": text},
    ]

    try:
        resp = client.chat(
            model=MODEL_TRANSLATE,
            messages=messages,
            stream=False,
            format=TRANSLATION_SCHEMA,
            options={"temperature": TEMPERATURE_TRANSLATE},
        )
        content = resp["message"]["content"]
        data = json.loads(content)
        return (data.get("translation") or "").strip()
    except (json.JSONDecodeError, KeyError, TypeError):
        raise HTTPException(status_code=500, detail="Translation model returned invalid JSON.")
    except ResponseError as e:
        raise HTTPException(status_code=502, detail=f"Ollama translation error: {getattr(e, 'error', str(e))}")


def finance_chat(en_user_text: str, session: SessionState) -> str:
    # Ensure a system message for finance model context
    if not session.en_messages or session.en_messages[0].get("role") != "system":
        session.en_messages.insert(
            0,
            {
                "role": "system",
                "content": (
                    "You are a helpful finance assistant. Answer in English. "
                    "Be concise and clear. If you provide financial info, add a brief disclaimer that it is not financial advice."
                ),
            },
        )

    session.en_messages.append({"role": "user", "content": en_user_text})
    session.en_messages = _trim_history(session.en_messages)

    try:
        resp = client.chat(
            model=MODEL_MAIN,
            messages=session.en_messages,
            stream=False,
            options={"temperature": TEMPERATURE_MAIN},
        )
        en_reply = resp["message"]["content"].strip()
    except ResponseError as e:
        raise HTTPException(status_code=502, detail=f"Ollama main-model error: {getattr(e, 'error', str(e))}")

    session.en_messages.append({"role": "assistant", "content": en_reply})
    session.en_messages = _trim_history(session.en_messages)
    return en_reply


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    html_path = os.path.join(os.path.dirname(__file__), "../templates/index.html")
    with open(html_path, "r", encoding="utf-8") as f:
        return f.read()


@app.get("/health")
def health():
    return {"ok": True, "ollama_host": OLLAMA_HOST, "models": {"translate": MODEL_TRANSLATE, "main": MODEL_MAIN}}


@app.post("/api/reset")
def reset(payload: ResetIn):
    with _lock:
        if payload.session_id in _sessions:
            _sessions.pop(payload.session_id, None)
    return {"ok": True}


@app.post("/api/chat", response_model=ChatOut)
def chat(payload: ChatIn):
    msg_fa = payload.message_fa.strip()
    if not msg_fa:
        raise HTTPException(status_code=400, detail="Empty message.")

    session_id = payload.session_id or str(uuid.uuid4())

    with _lock:
        session = _sessions.get(session_id)
        if session is None:
            session = SessionState()
            _sessions[session_id] = session

    # Pipeline: FA -> EN -> Finance model -> EN -> FA
    en_user = translate(msg_fa, "fa2en")
    en_reply = finance_chat(en_user, session)
    fa_reply = translate(en_reply, "en2fa")

    return ChatOut(session_id=session_id, reply_fa=fa_reply, debug=None)
