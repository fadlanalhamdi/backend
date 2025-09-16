# Nama File: ingest.py (Versi Final)

import os
import mysql.connector
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
import json

print("--- Memulai proses ingest data ---")
load_dotenv()

try:
    print("Memuat model embedding (SentenceTransformer)...")
    embedder = SentenceTransformer('BAAI/bge-m3')
    print("Model embedding berhasil dimuat.")
except Exception as e:
    print(f"Error saat memuat model embedding: {e}")
    exit()

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")
TIDB_CERT_PATH = os.getenv("TIDB_CERT_PATH")

try:
    with open('knowledge.txt', 'r', encoding='utf-8') as f:
        documents = [line.strip() for line in f if line.strip()]
    print(f"Berhasil membaca {len(documents)} baris dari knowledge.txt.")
except FileNotFoundError:
    print("Error: File 'knowledge.txt' tidak ditemukan.")
    exit()

try:
    print("Menghubungkan ke database TiDB...")
    db = mysql.connector.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
        database=DB_NAME, ssl_ca=TIDB_CERT_PATH,
        ssl_verify_cert=True, ssl_verify_identity=True
    )
    cursor = db.cursor()
    print("Koneksi database berhasil.")
except mysql.connector.Error as err:
    print(f"Gagal terhubung ke database: {err}")
    exit()

try:
    print("Menghapus data lama dari tabel 'documents'...")
    cursor.execute("TRUNCATE TABLE documents")
    db.commit()
    print("Data lama berhasil dihapus.")
except mysql.connector.Error as err:
    print(f"Error saat menghapus data lama: {err}")
    db.close()
    exit()

try:
    print("Membuat embeddings dan memasukkan data baru...")
    for doc in documents:
        embedding = embedder.encode(doc).tolist()
        embedding_str = json.dumps(embedding)

        sql = "INSERT INTO documents (text, embedding) VALUES (%s, %s)"
        val = (doc, embedding_str)
        cursor.execute(sql, val)

    db.commit()
    print(f"Berhasil memasukkan {len(documents)} dokumen baru ke database.")
except mysql.connector.Error as err:
    print(f"Error saat memasukkan data: {err}")
finally:
    db.close()
    print("Koneksi database ditutup.")

print("--- Proses ingest data selesai ---")