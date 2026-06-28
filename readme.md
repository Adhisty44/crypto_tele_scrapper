# 🦅 ALPHA COPIER ENGINE v4 — Autonomous Trading Protocol

Sistem otomatisasi penangkap sinyal trading Crypto dari berbagai channel Telegram, diproses menggunakan Llama-3.3 via Groq AI, dan dimonitor secara real-time via Streamlit Dashboard.

## 🚀 Fitur Utama
- **Multi-Channel Management:** Pengelompokan log riwayat otomatis berbasis folder Tab.
- **Advanced Quantitative Analytics:** Kalkulasi Max Drawdown, Equity Growth Curve, dan Win Rate.
- **Slippage & Duplication Guard:** Simulator spread pasar riil untuk pengujian yang presisi.

## folder
```text
crypto_tele_scrapper/
│
├── core/                  # 🧠 Core Engine & Business Logic
│   ├── __init__.py
│   ├── database_manager.py
│   └── notifier_bot.py
│
├── logs/                  # 📝 Streaming Terminal Logs Container
│   └── app_terminal.log
│
├── dashboard_app.py       # 📊 Frontend Dashboard UI (Streamlit)
├── scrapping_crypto1.py   # ⚡ Backend Signal Listener & Executer (Telethon)
├── .env                   # 🔒 [LOKAL] Kunci API Rahasia & Kredensial Bursa
├── .gitignore             # 🛑 [PENTING] Aturan Pencegahan Kebocoran Data ke GitHub
└── README.md              # 📖 Dokumentasi & Panduan Operasional Sistem