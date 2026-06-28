import sqlite3
from datetime import datetime

DB_NAME = "trading_journal.db"

def inisialisasi_database():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS trades (
            ticket_id TEXT PRIMARY KEY,
            channel_name TEXT,
            pair TEXT,
            action TEXT,
            entry_price REAL,
            leverage INTEGER DEFAULT 50,  -- 🟩 SUNTIK DI SINI: Kolom penampung leverage dinamis
            sl REAL,
            tp REAL,
            status TEXT DEFAULT 'OPEN',
            close_price REAL DEFAULT 0.0,
            profit_loss REAL DEFAULT 0.0,
            open_time TEXT,
            close_time TEXT
        )
    ''')
    conn.commit()
    conn.close()

def catat_jurnal_baru(ticket_id, channel_name, pair, action, entry_price, leverage, sl, tp): # 🟩 Tambah parameter leverage
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    try:
        cursor.execute('''
            INSERT INTO trades (ticket_id, channel_name, pair, action, entry_price, leverage, sl, tp, open_time)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (ticket_id, channel_name, pair, action, entry_price, leverage, sl, tp, now)) # 🟩 Masukkan nilai leverage
        conn.commit()
    except Exception as e:
        print(f"⚠️ SQLite Error: {e}")
    conn.close()

def update_jurnal_close(ticket_id, status_final, harga_live, profit_loss):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cursor.execute('''
        UPDATE trades 
        SET status = ?, close_price = ?, profit_loss = ?, close_time = ? 
        WHERE ticket_id = ?
    ''', (status_final, harga_live, profit_loss, now, ticket_id))
    conn.commit()
    conn.close()