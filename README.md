# Laboratorium Peluang (Flask)

## Jalankan
    pip install -r requirements.txt
    Copy-Item .env.example .env     # lalu isi kunci dari https://aistudio.google.com/apikey
    python -m flask --app app run
Buka http://127.0.0.1:5000

## Deploy di Render
1. Unggah ke GitHub TANPA file .env.
2. Buat Web Service. Build: pip install -r requirements.txt
3. Start: gunicorn app:app
4. Di Environment, isi GEMINI_API_KEY (atau "Add from .env").

AI dibatasi 20 permintaan per jam per proses server.
