import os
import requests
from dotenv import load_dotenv


# ⚠️ ISI KREDENSIAL BOT TELEGRAM NOTIFIKASI KAMU DI SINI:
load_dotenv()

# 🔒 GERBANG PENGAMAN: Token sekarang ditarik dinamis dari .env lokal perangkat
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID")

def kirim_notifikasi_hp(pesan):
    """Mengirim pesan langsung ke Telegram HP kamu"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": pesan,
        "parse_mode": "Markdown"
    }
    try:
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print(f"⚠️ Gagal mengirim notifikasi Telegram Bot: {e}")
