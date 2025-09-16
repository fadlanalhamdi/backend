# Nama File: api.py (Versi Final)
import os
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import mysql.connector
from chat_bot import respon_query

app = FastAPI(title="Smart Chatbot API with Gemini")

# Ambil Kredensial
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME", "RAG")
TIDB_CERT_PATH = os.getenv("TIDB_CERT_PATH")

if not all([DB_USER, DB_PASSWORD, TIDB_CERT_PATH]):
    raise ValueError("Variabel database di .env belum diatur.")

app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

def get_db_connection():
    db = None
    try:
        db = mysql.connector.connect(
            host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
            database=DB_NAME, ssl_ca=TIDB_CERT_PATH,
            ssl_verify_cert=True, ssl_verify_identity=True
        )
        yield db
    except mysql.connector.Error as err:
        raise HTTPException(status_code=503, detail=f"Tidak dapat terhubung ke database: {err}")
    finally:
        if db and db.is_connected():
            db.close()

class Question(BaseModel):
    query: str

@app.get("/")
def root():
    return {"message": "API is running with Google Gemini!"}

@app.post("/ask")
def ask(question: Question, db: mysql.connector.MySQLConnection = Depends(get_db_connection)):
    user_query = question.query.strip()
    if not user_query:
        raise HTTPException(status_code=400, detail="Query tidak boleh kosong.")
    try:
        answer = respon_query(database=db, query=user_query)
        return {"answer": answer}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Terjadi error internal: {str(e)}")