from fastapi import FastAPI, Request, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import create_engine, text
import requests
import json
import re
import csv
from io import StringIO

# =========================
# PostgreSQL
# =========================

DATABASE_URL = "postgresql://postgres:1234@localhost:5432/fire_db"
engine = create_engine(DATABASE_URL)

# =========================
# FastAPI
# =========================

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# =========================
# JSON extractor
# =========================

def extract_json(text_response: str):
    match = re.search(r"\{.*\}", text_response, re.DOTALL)
    if match:
        return json.loads(match.group())
    raise ValueError("LLM did not return valid JSON")

# =========================
# LLM ANALYSIS
# =========================

def analyze_ticket(ticket):

    prompt = f"""
Ты анализируешь клиентские обращения.

Отвечай ТОЛЬКО чистым JSON.
Без markdown.
Без пояснений.
Без текста вне JSON.

Шкала приоритета:
10 = критично
7-9 = серьёзно
4-6 = средне
1-3 = низкий приоритет

Допустимые типы:
- Жалоба
- Претензия
- Мошеннические действия
- Смена данных
- Неработоспособность приложения
- Консультация
- Спам

Формат ответа строго такой:

{{
"type": "",
"sentiment": "Positive/Neutral/Negative",
"priority": 1-10,
"language": "RU/KZ/ENG",
"summary": ""
}}

Данные клиента:
segment: {ticket['segment']}
country: {ticket['country']}

Обращение:
"{ticket['description']}"
"""

    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "qwen2.5:7b",
            "prompt": prompt,
            "stream": False
        },
        timeout=120
    )

    raw = response.json()["response"].strip()

    try:
        return extract_json(raw)
    except:
        print("LLM RAW:", raw)
        raise ValueError("Invalid JSON from LLM")

# =========================
# Dashboard
# =========================

@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):

    with engine.connect() as conn:
        tickets = conn.execute(
            text("""
                SELECT id,
                       description,
                       type,
                       sentiment,
                       priority,
                       language,
                       summary
                FROM tickets
                ORDER BY id
            """)
        ).fetchall()

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "tickets": tickets
        }
    )

# =========================
# Batch Processing
# =========================

@app.post("/process")
def process():

    with engine.connect() as conn:

        tickets_raw = conn.execute(
            text("""
                SELECT id, description, segment, country
                FROM tickets
                WHERE type IS NULL
            """)
        ).fetchall()

        for t in tickets_raw:

            ticket = {
                "id": t[0],
                "description": t[1],
                "segment": t[2],
                "country": t[3]
            }

            print(f"Processing ticket {ticket['id']}")

            analysis = analyze_ticket(ticket)

            conn.execute(
                text("""
                    UPDATE tickets
                    SET type = :type,
                        sentiment = :sentiment,
                        priority = :priority,
                        language = :language,
                        summary = :summary
                    WHERE id = :id
                """),
                {
                    "type": analysis.get("type"),
                    "sentiment": analysis.get("sentiment"),
                    "priority": analysis.get("priority"),
                    "language": analysis.get("language"),
                    "summary": analysis.get("summary"),
                    "id": ticket["id"]
                }
            )

        conn.commit()

    return RedirectResponse("/", status_code=303)

# =========================
# CSV Upload
# =========================

@app.post("/upload_csv")
async def upload_csv(file: UploadFile = File(...)):

    contents = await file.read()
    decoded = contents.decode("utf-8")

    csv_reader = csv.DictReader(StringIO(decoded))

    with engine.connect() as conn:
        for row in csv_reader:

            conn.execute(
                text("""
                    INSERT INTO tickets (
                        description,
                        segment,
                        country
                    )
                    VALUES (
                        :description,
                        :segment,
                        :country
                    )
                """),
                {
                    "description": row.get("description"),
                    "segment": row.get("segment"),
                    "country": row.get("country")
                }
            )

        conn.commit()

    return RedirectResponse("/", status_code=303)