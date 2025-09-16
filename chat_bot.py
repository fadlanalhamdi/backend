# Nama File: chat_bot.py (Versi Final dengan Debugging)

import mysql.connector
import json
import os
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
import google.generativeai as genai

# Memuat semua variabel dari file .env
load_dotenv()

# --- Konfigurasi ---
# Mengambil kunci API dari .env
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# Validasi Kunci API
if not GOOGLE_API_KEY:
    raise ValueError("GOOGLE_API_KEY tidak ditemukan di file .env")

# Mengonfigurasi library Google
genai.configure(api_key=GOOGLE_API_KEY)

# Memilih model Gemini (gemini-1.5-flash adalah yang terbaru, cepat, dan gratis)
gemini_model = genai.GenerativeModel('gemini-1.5-flash')

# Model untuk membuat embedding (tetap sama, berjalan di komputer Anda)
embedder = SentenceTransformer('BAAI/bge-m3')

# --- Fungsi Inti ---
def search_document(database, query, k_tops=5):
    """Mencari dokumen di database berdasarkan kemiripan query."""
    limit = int(k_tops)
    embedding_list = embedder.encode(query).tolist()
    embedding_str = json.dumps(embedding_list)
    
    search_cursor = database.cursor()
    sql_query = f"SELECT text FROM documents ORDER BY vec_cosine_distance(embedding, %s) ASC LIMIT {limit}"
    
    search_cursor.execute(sql_query, (embedding_str,))
    search_results = search_cursor.fetchall()
    search_cursor.close()
    
    # Mengembalikan daftar teks dari hasil pencarian
    return [row[0] for row in search_results]

def respon_query(database, query):
    """Membuat respons chatbot menggunakan RAG dengan Gemini."""
    # 1. Cari dokumen yang relevan di database
    print(f"--- [DEBUG] Mencari dokumen untuk query: '{query}'") # <--- KODE DEBUGGING
    retrieved_doc_texts = search_document(database, query)
    print(f"--- [DEBUG] Dokumen yang ditemukan: {retrieved_doc_texts}") # <--- KODE DEBUGGING

    # Jika tidak ada dokumen yang ditemukan
    if not retrieved_doc_texts:
        return "Maaf, saya tidak dapat menemukan informasi yang relevan di dalam basis data saya."

    # 2. Gabungkan hasil pencarian menjadi satu konteks
    context = "\n".join(retrieved_doc_texts)
    
    # 3. Buat prompt yang jelas untuk Gemini
    prompt = f"""
    Anda adalah asisten AI yang cerdas. Gunakan HANYA informasi dari 'Konteks' di bawah ini untuk menjawab 'Pertanyaan'.
    Jangan gunakan pengetahuan eksternal Anda. Jika jawaban tidak ada di dalam konteks, katakan "Maaf, saya tidak dapat menemukan jawabannya di dalam dokumen yang tersedia."

    Konteks:
    {context}

    Pertanyaan: {query}
    """
    
    # 4. Kirim prompt ke Gemini API dan dapatkan hasilnya
    response = gemini_model.generate_content(prompt)
    
    return response.text

# --- Bagian untuk Menjalankan Tes Langsung ---
# Kode ini hanya berjalan jika Anda menjalankan `python chat_bot.py`
if __name__ == "__main__":
    print("CHATBOT (mode tes dengan Google Gemini) DIMULAI...")
    try:
        db_test = mysql.connector.connect(
            host=os.getenv("DB_HOST"), port=int(os.getenv("DB_PORT")),
            user=os.getenv("DB_USER"), password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME"), ssl_ca=os.getenv("TIDB_CERT_PATH"),
            ssl_verify_cert=True, ssl_verify_identity=True
        )
        print("Koneksi database untuk tes berhasil.")
        
        while True:
            query_text = input("Anda: ")
            if query_text.lower() in ['exit', 'quit', 'q']:
                break
            
            response = respon_query(database=db_test, query=query_text)
            print("Chatbot:", response)

        db_test.close()
    except Exception as e:
        print(f"Terjadi error saat tes: {e}")
    
    print("CHATBOT SELESAI.")