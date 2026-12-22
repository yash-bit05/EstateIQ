import os
import time
import hashlib
from collections import defaultdict
import httpx
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Request
from pydantic import BaseModel
from typing import Optional, List
from psycopg2.extras import RealDictCursor
from database import get_db_connection

router = APIRouter(prefix="/chat", tags=["AI Assistant"])

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
SARVAM_STT_MODEL = os.getenv("SARVAM_STT_MODEL", "saarika:v2.5")
SARVAM_TTS_MODEL = os.getenv("SARVAM_TTS_MODEL", "bulbul:v3")
SARVAM_TTS_SPEAKER = os.getenv("SARVAM_TTS_SPEAKER", "priya")

# ---------------- RATE LIMITER (10 REQUESTS / MINUTE PER USER) ----------------
RATE_LIMIT_MAX = 10
RATE_LIMIT_WINDOW = 60  # seconds
_rate_limit_store = defaultdict(list)


def check_rate_limit(request: Request, user: Optional[dict], bucket: str):
    if user and user.get("user_id"):
        identifier = f"user:{user['user_id']}:{bucket}"
    else:
        forwarded = request.headers.get("x-forwarded-for")
        client_ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")
        identifier = f"ip:{client_ip}:{bucket}"

    now = time.time()
    timestamps = _rate_limit_store[identifier]

    # Remove timestamps older than 60 seconds
    valid_timestamps = [t for t in timestamps if now - t < RATE_LIMIT_WINDOW]
    _rate_limit_store[identifier] = valid_timestamps

    if len(valid_timestamps) >= RATE_LIMIT_MAX:
        retry_after = int(RATE_LIMIT_WINDOW - (now - valid_timestamps[0])) + 1
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded (10 requests/minute). Please wait {retry_after} seconds and try again."
        )

    valid_timestamps.append(now)


# ---------------- AUTO-CREATE CHAT HISTORY TABLE ----------------
def init_chat_table():
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_history (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL,
                role VARCHAR(20) NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()
        cur.close()
    except Exception as e:
        print("Chat history table init warning:", e)
    finally:
        if conn and not conn.closed:
            conn.close()


init_chat_table()


# ---------------- OPTIONAL USER AUTH ----------------
def get_optional_user(request: Request):
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None

    token = auth_header.split(" ", 1)[1].strip()
    if not token:
        return None

    token_hash = hashlib.sha256(token.encode()).hexdigest()
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute(
            """
            SELECT u.user_id, u.first_name, u.last_name, u.email
            FROM user_tokens t
            JOIN users u ON t.user_id = u.user_id
            WHERE t.token_hash = %s
              AND t.expires_at > CURRENT_TIMESTAMP
              AND u.is_active = TRUE
            """,
            (token_hash,)
        )
        return cursor.fetchone()
    except Exception:
        return None
    finally:
        cursor.close()
        conn.close()


# ---------------- CHAT HISTORY DB HELPERS ----------------
def save_chat_message(user_id: int, role: str, content: str):
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO chat_history (user_id, role, content) VALUES (%s, %s, %s)",
            (user_id, role, content)
        )
        conn.commit()
    except Exception as e:
        print("Save chat error:", e)
    finally:
        cur.close()
        conn.close()


def fetch_user_history(user_id: int, limit: int = 40):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute(
            """
            SELECT role, content, created_at
            FROM (
                SELECT id, role, content, created_at
                FROM chat_history
                WHERE user_id = %s
                ORDER BY id DESC
                LIMIT %s
            ) sub
            ORDER BY id ASC
            """,
            (user_id, limit)
        )
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


# ---------------- LIVE DATABASE CONTEXT ----------------
def get_properties_db_context():
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute(
            """
            SELECT city, COUNT(*) AS total
            FROM properties
            WHERE status = 'active'
            GROUP BY city
            ORDER BY total DESC
            """
        )
        city_counts = cursor.fetchall()

        cursor.execute(
            """
            SELECT property_id, city, locality, property_type, bhk,
                   bathrooms, built_up_area_sqft, seller_price, furnishing_status
            FROM properties
            WHERE status = 'active'
            ORDER BY created_at DESC
            LIMIT 40
            """
        )
        listings = cursor.fetchall()

        summary_lines = ["=== LIVE ESTATEIQ DATABASE ==="]
        if city_counts:
            counts_str = ", ".join(f"{r['city']}: {r['total']}" for r in city_counts)
            summary_lines.append(f"Active properties count by city: {counts_str}")
        else:
            summary_lines.append("Currently there are 0 active properties in the database.")

        for p in listings:
            price_inr = f"₹{int(p['seller_price']):,}" if p.get("seller_price") else "N/A"
            summary_lines.append(
                f"- ID #{p['property_id']}: {p['bhk']} BHK {p['property_type']} in {p['locality']}, {p['city']} | "
                f"Area: {p['built_up_area_sqft']} sqft | Price: {price_inr} | Furnishing: {p.get('furnishing_status') or 'N/A'}"
            )

        return "\n".join(summary_lines)
    except Exception as e:
        return f"Database temporarily unavailable: {str(e)}"
    finally:
        cursor.close()
        conn.close()


# ---------------- REQUEST MODELS ----------------
class ChatRequest(BaseModel):
    message: str
    language: str = "en-IN"
    is_voice: bool = False
    history: Optional[List[dict]] = []


class TTSRequest(BaseModel):
    text: str
    language: str = "en-IN"


# ---------------- GET USER CHAT HISTORY ----------------
@router.get("/history")
async def get_chat_history(request: Request):
    user = get_optional_user(request)
    if not user:
        return {"success": True, "logged_in": False, "history": []}

    rows = fetch_user_history(user["user_id"], limit=50)
    history = [{"role": r["role"], "content": r["content"]} for r in rows]
    return {"success": True, "logged_in": True, "user_name": user["first_name"], "history": history}


# ---------------- 1. CHAT / ASK (GROQ + DB) ----------------
@router.post("/ask")
async def ask_ai(data: ChatRequest, request: Request):
    if not GROQ_API_KEY:
        raise HTTPException(status_code=500, detail="GROQ_API_KEY is missing in environment.")

    user = get_optional_user(request)
    check_rate_limit(request, user, bucket="ask")

    lang_map = {
        "gu-IN": "Gujarati (use natural Gujarati script)",
        "hi-IN": "Hindi (use natural Devanagari Hindi)",
        "en-IN": "Indian English"
    }
    target_lang = lang_map.get(data.language, "Indian English")
    voice_rule = (
        "Keep your answer very short, conversational, and under 2-3 sentences because it will be spoken aloud."
        if data.is_voice
        else "Keep your answer clear, well-structured, and helpful."
    )

    if user:
        db_context = get_properties_db_context()
        system_prompt = (
            f"You are EstateIQ AI, a smart real estate assistant for {user['first_name']}. "
            f"Reply strictly in {target_lang}. {voice_rule}\n"
            f"Use the following LIVE database records to answer any questions about available properties, counts, cities, localities, or prices:\n\n"
            f"{db_context}\n\n"
            "If a city or property is not in the list above, clearly say it is not currently listed on EstateIQ."
        )
        db_history = fetch_user_history(user["user_id"], limit=8)
        prior_msgs = [{"role": r["role"], "content": r["content"]} for r in db_history]
    else:
        system_prompt = (
            f"You are EstateIQ AI, a smart real estate assistant. "
            f"Reply strictly in {target_lang}. {voice_rule}\n"
            "IMPORTANT RULE: This user is NOT logged in. You do NOT have access to the EstateIQ property database for guests. "
            "If the user asks general real estate knowledge questions (like what is carpet area, RERA, home loans, buying tips), answer helpfully. "
            "HOWEVER, if the user asks about specific properties listed on EstateIQ, how many properties are in Surat/any city, prices in our database, or their listings/enquiries, "
            "politely tell them: 'Please login to your EstateIQ account first to access live property database details.'"
        )
        prior_msgs = [
            {"role": h["role"], "content": str(h["content"])}
            for h in (data.history or [])[-6:]
            if h.get("role") in ("user", "assistant") and h.get("content")
        ]

    messages = [{"role": "system", "content": system_prompt}] + prior_msgs + [{"role": "user", "content": data.message}]

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {GROQ_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": GROQ_MODEL,
                    "messages": messages,
                    "temperature": 0.4,
                    "max_tokens": 350 if data.is_voice else 700
                }
            )
            res_data = res.json()
            if res.status_code != 200:
                raise HTTPException(status_code=res.status_code, detail=res_data.get("error", {}).get("message", "Groq API error"))

            reply = res_data["choices"][0]["message"]["content"].strip()

            if user:
                save_chat_message(user["user_id"], "user", data.message)
                save_chat_message(user["user_id"], "assistant", reply)

            return {"success": True, "reply": reply, "logged_in": bool(user)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Error: {str(e)}")


# ---------------- 2. SPEECH TO TEXT (SARVAM AI — CLEAN WAV) ----------------
@router.post("/stt")
async def speech_to_text(
    request: Request,
    file: UploadFile = File(...),
    language: str = Form("en-IN")
):
    if not SARVAM_API_KEY:
        raise HTTPException(status_code=500, detail="SARVAM_API_KEY is missing in environment.")

    user = get_optional_user(request)
    check_rate_limit(request, user, bucket="stt")

    audio_bytes = await file.read()
    if not audio_bytes or len(audio_bytes) < 100:
        raise HTTPException(status_code=400, detail="Empty or too short audio file.")

    try:
        async with httpx.AsyncClient(timeout=35.0) as client:
            res = await client.post(
                "https://api.sarvam.ai/speech-to-text",
                headers={"api-subscription-key": SARVAM_API_KEY},
                data={
                    "model": SARVAM_STT_MODEL,
                    "language_code": language
                },
                files={"file": ("audio.wav", audio_bytes, "audio/wav")}
            )
            res_data = res.json()
            if res.status_code != 200:
                print("Sarvam STT Error:", res.status_code, res_data)
                raise HTTPException(status_code=res.status_code, detail=str(res_data))

            transcript = res_data.get("transcript", "").strip()
            return {"success": True, "text": transcript}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"STT Error: {str(e)}")


# ---------------- 3. TEXT TO SPEECH (SARVAM AI) ----------------
@router.post("/tts")
async def text_to_speech(data: TTSRequest, request: Request):
    if not SARVAM_API_KEY:
        raise HTTPException(status_code=500, detail="SARVAM_API_KEY is missing in environment.")

    user = get_optional_user(request)
    check_rate_limit(request, user, bucket="tts")

    clean_text = data.text.replace("*", "").replace("#", "").strip()[:500]
    if not clean_text:
        raise HTTPException(status_code=400, detail="Text is empty.")

    try:
        async with httpx.AsyncClient(timeout=35.0) as client:
            res = await client.post(
                "https://api.sarvam.ai/text-to-speech",
                headers={
                    "api-subscription-key": SARVAM_API_KEY,
                    "Content-Type": "application/json"
                },
                json={
                    "inputs": [clean_text],
                    "target_language_code": data.language,
                    "speaker": SARVAM_TTS_SPEAKER,
                    "model": SARVAM_TTS_MODEL
                }
            )
            res_data = res.json()
            if res.status_code != 200:
                print("Sarvam TTS Error:", res.status_code, res_data)
                raise HTTPException(status_code=res.status_code, detail=str(res_data))

            audios = res_data.get("audios", [])
            if not audios:
                raise HTTPException(status_code=500, detail="No audio returned from Sarvam TTS.")

            return {"success": True, "audio_base64": audios[0]}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS Error: {str(e)}")