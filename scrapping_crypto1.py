import os
import json
import asyncio
from datetime import datetime
import time
import builtins  # Untuk melakukan hijack print log terminal
import ccxt
from telethon import TelegramClient, events
from groq import Groq
from dotenv import load_dotenv  # 🟩 Ditambahkan untuk membaca file .env lokal

# 🟩 FIX IMPORT MODULAR: Memanggil modul dari dalam package folder 'core'
from core import database_manager as db
from core import notifier_bot as telegram_bot

# Muat environment variables dari file .env tersembunyi
load_dotenv()

# ========================================================
# 1. CONFIGURATION SWITCH & ENVIROMENT PARSER
# ========================================================
# 🔴 FALSE = Mode Simulator (Paper Trading pake harga Live)
# 🟢 TRUE  = Mode Live Trading (Langsung nembak akun Bitget Riil)
IS_LIVE_MODE = False  

# 🔒 AMAN: Semua data sensitif sekarang ditarik langsung dari .env laptop/Termux
API_ID = int(os.getenv("API_ID"))
API_HASH = os.getenv("API_HASH")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

BITGET_API_KEY = os.getenv("BITGET_API_KEY")
BITGET_SECRET  = os.getenv("BITGET_SECRET")
BITGET_PASSPHRASE = os.getenv("BITGET_PASSPHRASE")

# 🔒 DYNAMIC CHANNELS: Mengambil data string channel dari .env dan menyaringnya menjadi Integer List
raw_channels = os.getenv("CHANNEL_TARGET_CRYPTO", "")
CHANNEL_TARGET_CRYPTO = [int(x) for x in raw_channels.split(",") if x.strip()]

# Otomatis selipkan target akun pribadi 'me' ke dalam list listening
CHANNEL_TARGET_CRYPTO.append('me')

# ========================================================
# 🟩 ENGINE PENCATAT LOG TERMINAL OTOMATIS (INTERCEPTOR)
# ========================================================
def print_dan_log(*args, **kwargs):
    # Jalankan print asli ke CMD agar log hitam tetap menyala
    builtins._original_print(*args, **kwargs)
    
    # Satukan teks jika parameter print ada banyak
    teks_log = " ".join(str(arg) for arg in args)
    
    # 🟩 PATH REFACTOR: Log dialihkan ke folder khusus 'logs/' agar root tetap bersih
    try:
        # Buat folder logs jika belum ada di sistem runtime
        if not os.path.exists("logs"):
            os.makedirs("logs")
        with open("logs/app_terminal.log", "a", encoding="utf-8") as f:
            f.write(teks_log + "\n")
    except:
        pass

# Amankan fungsi print bawaan Python, lalu ganti dengan versi modifikasi kita
if not hasattr(builtins, "_original_print"):
    builtins._original_print = builtins.print
    builtins.print = print_dan_log

# ========================================================
# 2. ENGINE INITIALIZATION
# ========================================================
groq_client = Groq(api_key=GROQ_API_KEY)
config_bitget = {'enableRateLimit': True, 'options': {'defaultType': 'swap'}}

if IS_LIVE_MODE:
    config_bitget['apiKey'] = BITGET_API_KEY
    config_bitget['secret'] = BITGET_SECRET
    config_bitget['password'] = BITGET_PASSPHRASE

exchange = ccxt.bitget(config_bitget)

# Inisialisasi Telethon Telegram Client (Menggunakan parameter aman dari .env)
client = TelegramClient('session_bot_alpha', API_ID, API_HASH)


# ========================================================
# 3. VISUAL CHART ENGINE (RESPONSIVE FLEXBOX LOCALHOST)
# ========================================================
def generate_debug_chart_html(pair_clean, action, entry, sl, tp):
    """
    Membuat file HTML visual chart menggunakan layout flexbox responsif
    dan parameter bersih tanpa simbol bursa khusus agar TradingView mengenalnya.
    """
    tv_symbol = f"BITGET:{pair_clean}.P"
    color_action = "#2ecc71" if action == "BUY" else "#e74c3c"

    html_content = f"""<!DOCTYPE html>
<html>
<head>
    <title>LIVE DEBUGGING CHART - {pair_clean}</title>
    <style>
        html, body {{ margin: 0; padding: 0; height: 100%; overflow: hidden; background-color: #131722; font-family: sans-serif; color: white; }}
        .page-wrapper {{ display: flex; flex-direction: column; height: 100vh; }}
        .header-bar {{ flex-shrink: 0; height: 50px; background: #1c2030; display: flex; align-items: center; padding: 0 20px; box-sizing: border-box; border-bottom: 2px solid {color_action}; }}
        .indicator {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; background: {color_action}; margin-right: 8px; }}
        .title {{ font-size: 14px; font-weight: bold; margin-right: 30px; }}
        .price-tag {{ font-size: 13px; margin-right: 20px; }}
        #chart_wrapper {{ flex: 1; min-height: 0; width: 100%; }}
        #chart_wrapper iframe {{ width: 100%; height: 100%; border: none; }}
    </style>
</head>
<body>
    <div class="page-wrapper">
        <div class="header-bar">
            <div class="indicator"></div>
            <div class="title">POSITION MONITOR: {action} {pair_clean}</div>
            <div class="price-tag" style="color:#3498db;">📍 ENTRY: <b>{entry}</b></div>
            <div class="price-tag" style="color:#2ecc71;">🎯 TARGET TP: <b>{tp}</b></div>
            <div class="price-tag" style="color:#e74c3c;">🛑 TARGET SL: <b>{sl}</b></div>
        </div>
        <div id="chart_wrapper">
            <iframe id="tv_frame" src="https://www.tradingview.com/widgetembed/?frameElementId=tv_frame&symbol={tv_symbol}&interval=5&timezone=Asia%2FJakarta&theme=dark&style=1&locale=en&hide_side_toolbar=0&allow_symbol_change=1&studies=[]&show_popup_button=0" allowtransparency="true" allowfullscreen="" frameborder="0"></iframe>
        </div>
    </div>
</body>
</html>"""
    try:
        with open("debug_chart.html", "w", encoding="utf-8") as f: f.write(html_content)
        print("🌐 Chart berhasil dibuat → debug_chart.html")
    except Exception as e: print(f"⚠️ Gagal buat HTML: {e}")

# ========================================================
# 4. BACKGROUND PATROL ENGINE (SINKRONISASI SL/TP)
# ========================================================
async def patroli_status_posisi_aktif():
    import sqlite3
    while True:
        try:
            conn = sqlite3.connect(db.DB_NAME)
            cursor = conn.cursor()
            cursor.execute("SELECT ticket_id, channel_name, pair, action, entry_price, sl, tp FROM trades WHERE status = 'OPEN'")
            open_trades = cursor.fetchall()
            conn.close()
            
            for ticket_id, channel_name, pair, action, entry_price, sl, tp in open_trades:
                # ─── LIVE MODE ───
                if IS_LIVE_MODE:
                    order_info = exchange.fetch_order(id=ticket_id, symbol=pair)
                    if order_info.get('status') == 'closed':
                        close_price = order_info.get('average', entry_price)
                        profit_loss = order_info.get('profit', 0.0)
                        status_final = "TP" if profit_loss >= 0 else "SL"
                        
                        db.update_jurnal_close(ticket_id, status_final, close_price, profit_loss)
                        telegram_bot.kirim_notifikasi_hp(f"🚨 *[LIVE CLOSED] #{ticket_id}*\nPair: {pair}\nStatus: {status_final}\nPnL: ${profit_loss:.2f}")
                
                # ─── SIMULATOR MODE ───
                else:
                    ticker = exchange.fetch_ticker(pair)
                    harga_live = ticker['last']
                    sudah_close = False
                    status_final = "OPEN"
                    
                    if action == "BUY":
                        if harga_live <= sl: sudah_close, status_final, harga_live = True, "SL", sl
                        elif harga_live >= tp: sudah_close, status_final, harga_live = True, "TP", tp
                    elif action == "SELL":
                        if harga_live >= sl: sudah_close, status_final, harga_live = True, "SL", sl
                        elif harga_live <= tp: sudah_close, status_final, harga_live = True, "TP", tp
                        
                    if sudah_close:
                        persen = (harga_live - entry_price) / entry_price
                        if action == "SELL": persen = -persen
                        profit_loss = 5.0 * persen * 10
                        
                        if status_final == "SL" and profit_loss > 0: profit_loss = -profit_loss
                        elif status_final == "TP" and profit_loss < 0: profit_loss = abs(profit_loss)
                        
                        db.update_jurnal_close(ticket_id, status_final, harga_live, profit_loss)
                        print(f"🚨 [SIMULATOR CLOSED] {pair} Menyentuh {status_final}! PnL: ${profit_loss:.2f}")
                        
                        telegram_bot.kirim_notifikasi_hp(
                            f"🚨 *[SIMULATOR CLOSED] {pair}*\n"
                            f"📌 Hasil: {status_final}\n"
                            f"📉 Close Price: ${harga_live}\n"
                            f"💰 Net PnL: ${profit_loss:.2f}"
                        )
            
        except Exception as e: pass
        await asyncio.sleep(15)

# ========================================================
# 5. ORDER EXECUTION ENGINE (WITH SYMBOL FORMAT DECORATOR)
# ========================================================
def eksekusi_order_crypto(data_sinyal, channel_name):
    try:
        coin_clean = data_sinyal["pair"].replace("USDT", "").replace("/", "").replace("_", "").upper()
        symbol_resmi = f"{coin_clean}/USDT:USDT"
        
        # ─── 🛡️ GERBANG PENGAMAN EXTRA: ANTI DOUBLE-ENTRY (DETEKSI POSISI OPEN) ───
        import sqlite3
        conn = sqlite3.connect("trading_journal.db")
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM trades WHERE pair = ? AND status = 'OPEN'", (symbol_resmi,))
        posisi_ada = cursor.fetchone()[0]
        conn.close()

        if posisi_ada > 0:
            print(f"🚫 [DUPLICATE REJECT] Mengabaikan sinyal {symbol_resmi} dari [{channel_name}].")
            print(f"   Alasan: Koin ini sudah masuk radar dan posisinya sedang berjalan (OPEN) di dashboard!")
            return 
        # ─────────────────────────────────────────────────────────────────────────
        action = data_sinyal["action"]
        entry_target = data_sinyal["entry"] 
        
        # ─── 🛠️ DETEKSI & KALKULATOR OTOMATIS JIKA SL / TP KOSONG (0.0) ───
        sl_target = data_sinyal["sl"]
        tp_target = data_sinyal["tp"]
        
        ticker = exchange.fetch_ticker(symbol_resmi)
        harga_pasar = ticker['last']
        
        if entry_target == 0:
            entry_target = harga_pasar

        if sl_target == 0.0:
            if action == "BUY":
                sl_target = round(entry_target * 0.985, 4) 
            else:
                sl_target = round(entry_target * 1.015, 4) 
                
        if tp_target == 0.0:
            if action == "BUY":
                tp_target = round(entry_target * 1.03, 4)  
            else:
                tp_target = round(entry_target * 0.97, 4)  
        # ──────────────────────────────────────────────────────────────────

        # ─── 🛡️ FITUR 1: SLIPPAGE FILTER PROTECTION (BATAS TOLERANSI 3%) ───
        selisih_persen = abs(harga_pasar - entry_target) / entry_target
        BATAS_SLIPPAGE = 0.03 
        
        if selisih_persen > BATAS_SLIPPAGE:
            print(f"⚠️ [SLIPPAGE REJECT] Eksekusi {symbol_resmi} Dibatalkan!")
            print(f"   Harga Pasar (${harga_pasar}) sudah melenceng {(selisih_persen*100):.2f}% dari Target Entry Sinyal (${entry_target}). Limit toleransi hanya 3%!")
            return 
        # ──────────────────────────────────────────────────────────────────

        side = "buy" if action == "BUY" else "sell"
        mode_tag = "LIVE" if IS_LIVE_MODE else "SIMULATOR"

        leverage_factor = int(data_sinyal.get("leverage", 50))

        # Tentukan harga entry real berdasarkan mode eksekusi
        if IS_LIVE_MODE:
            exchange.load_markets()
            
            print("🔄 [API] Menghitung saldo dompet Futures Bitget Anda...")
            saldo_info = exchange.fetch_balance()
            saldo_usdt_bebas = float(saldo_info['USDT']['free'])
            print(f"💵 [WALLET INFO] Saldo USDT bebas di akun Futures: ${saldo_usdt_bebas:.2f}")
            
            if saldo_usdt_bebas < 2.0:
                print("❌ [CANCEL] Eksekusi dibatalkan: Saldo akun Futures Anda terlalu kritis (Kurang dari $2)!")
                return
                
            PERSEN_RISK = 0.02 
            margin_belanja = saldo_usdt_bebas * PERSEN_RISK
            
            if margin_belanja < 2.5:
                margin_belanja = 2.5
                
            total_value_order = margin_belanja * leverage_factor
            print(f"🎲 [MONEY MANAGEMENT] Menggunakan 2% Modal: Porsi Margin = ${margin_belanja:.2f} | Estimasi Nilai Kontrak ({leverage_factor}x) = ${total_value_order:.2f}")
            
            amount_mentah = total_value_order / harga_pasar
            amount = float(exchange.amount_to_precision(symbol_resmi, amount_mentah))
            
            params = {
                'stopLoss': {'triggerPrice': exchange.price_to_precision(symbol_resmi, sl_target)},
                'takeProfit': {'triggerPrice': exchange.price_to_precision(symbol_resmi, tp_target)}
            }
            order = exchange.create_order(symbol=symbol_resmi, type='market', side=side, amount=amount, params=params)
            ticket_id = order['id']
            entry_real = order['average'] if order['average'] else harga_pasar
        
        else:
            # ─── 🎲 SUNTIKAN: REAL-TIME SLIPPAGE SIMULATOR MODE ───
            import random
            persen_slippage_acak = random.uniform(0.0005, 0.0010) # 0.05% - 0.10%
            
            if action == "BUY":
                entry_real = round(harga_pasar * (1 + persen_slippage_acak), 4)
            else:
                entry_real = round(harga_pasar * (1 - persen_slippage_acak), 4)
                
            usd_slippage = abs(entry_real - harga_pasar)
            ticket_id = f"SIM-{datetime.now().strftime('%H%M%S')}"
            print(f"🎲 [SLIPPAGE SIMULATOR] Harga Pasar: ${harga_pasar} | Entry Real Terpapar Slippage ({persen_slippage_acak*100:.3f}%): ${entry_real} (Selisih: ${usd_slippage:.4f})")

        # ─── 🛡️ FITUR 2: SANITY CHECK PROTECTION (ANTI TRADING TERBALIK) ───
        logika_waras = True
        if action == "BUY":
            if tp_target <= entry_real or sl_target >= entry_real:
                logika_waras = False
        elif action == "SELL":
            if tp_target >= entry_real or sl_target <= entry_real:
                logika_waras = False
                
        if not logika_waras:
            print(f"⚠️ [SANITY REJECT] Eksekusi Dibatalkan! Sinyal {action} {symbol_resmi} memiliki target SL/TP terbalik atau tidak logis.")
            print(f"   Entry Real: ${entry_real} | Target TP: ${tp_target} | Target SL: ${sl_target}")
            return 
        # ──────────────────────────────────────────────────────────────────

        print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print(f"🚀 [{mode_tag} EXECUTION] Sukses Membuka Posisi {action} {symbol_resmi}")
        print(f"   📢 Asal Channel : {channel_name}")
        print(f"   ⚙️ Tuas Leverage: {leverage_factor}x")
        print(f"   📍 Entry Price  : ${entry_real}")
        print(f"   🛑 Target SL    : ${sl_target} " + ("(Auto-Calculated)" if data_sinyal["sl"] == 0 else ""))
        print(f"   🎯 Target TP    : ${tp_target} " + ("(Auto-Calculated)" if data_sinyal["tp"] == 0 else ""))
        print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

        if not IS_LIVE_MODE:
            generate_debug_chart_html(f"{coin_clean}USDT", action, entry_real, sl_target, tp_target)

        db.catat_jurnal_baru(
            ticket_id=ticket_id, 
            channel_name=channel_name, 
            pair=symbol_resmi, 
            action=action, 
            entry_price=entry_real, 
            leverage=leverage_factor,  
            sl=sl_target, 
            tp=tp_target
        )
        print(f"💾 [DATABASE] Posisi {mode_tag} #{ticket_id} ({symbol_resmi}) dikunci berstatus OPEN!")

        pesan_notif = (
            f"🚀 *[{mode_tag} POSITION OPENED]*\n"
            f"📢 Source: *{channel_name}*\n"
            f"📊 Sinyal: {action} {symbol_resmi} ({leverage_factor}x)\n"
            f"📍 Entry Price: ${entry_real}\n"
            f"🛑 Target SL: ${sl_target}\n"
            f"🎯 Target TP: ${tp_target}\n"
            f"🎫 ID Tiket: `{ticket_id}`"
        )
        telegram_bot.kirim_notifikasi_hp(pesan_notif)

    except Exception as e:
        print(f"❌ Error Eksekusi: {e}")

# ========================================================
# 6. MAIN RUNNER & SEMANTIC AI PARSER
# ========================================================
db.inisialisasi_database()
client = TelegramClient('bot_crypto', API_ID, API_HASH)

PROMPT_SYSTEM = """
Kamu adalah AI asisten trading crypto profesional yang bertugas mengekstrak sinyal trading dari chat Telegram.

LOGIKA ANALISIS:
1. Sinyal VALID bisa berbentuk format lengkap ATAU format singkat/kilat. Contoh format singkat: "LONG #VELVET 50x 1.4400", "SHORT BTC 1.4500", "BUY ETHNEAR".
2. Jika teks berisi instruksi posisi baru (ada nama KOIN/PAIR, ada arah LONG/SHORT atau BUY/SELL, dan ada angka HARGA ENTRY), maka statusnya WAJIB "NEW_SIGNAL".
3. Laporan pencapaian target profit ("TP1 Hit!", "Secured 200%"), ajakan maraton, pamer profit, berita, atau edukasi WAJIB berstatus "IGNORE".

ATURAN EKSTRAKSI DATA:
- pair: Ambil nama koinnya dan WAJIB pastikan diakhiri kata "USDT". Jika di chat tertulis "#VELVET" atau "VELVET", ubah menjadi "VELVETUSDT". hapus simbol #, $, atau /.
- action: Ubah LONG menjadi "BUY", dan SHORT menjadi "SELL".
- entry: Ambil angka harga entry/open posisi. Jika berupa zona (0.22 - 0.23), ambil angka pertamanya (0.22).
- tp: Cari angka TP. Jika di chat tidak ada tulisan TP sama sekali, cari angka harga tertinggi berikutnya yang masuk akal, jika benar-benar tidak ada set menjadi 0.0 (nanti bot yang hitung).
- sl: Cari angka Stop Loss. Jika di chat TIDAK ADA info SL sama sekali, set menjadi 0.0 (Bot akan membuat SL otomatis demi keamanan).

KEMBALIKAN HANYA JSON MURNI:
{"status": "NEW_SIGNAL", "pair": "VELVETUSDT", "action": "BUY", "entry": 1.4400, "sl": 0.0, "tp": 1.4800} atau {"status": "IGNORE"}
"""

@client.on(events.NewMessage(chats=CHANNEL_TARGET_CRYPTO)) 
async def handler_pesan(event):
    try:
        chat = await event.get_chat()
        nama_channel_asli = chat.title if hasattr(chat, 'title') and chat.title else "Saved Messages"

        cuplikan_teks = (event.message.message[:50] + '...') if len(event.message.message) > 50 else event.message.message
        cuplikan_teks = cuplikan_teks.replace('\n', ' ')

        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile", response_format={"type": "json_object"},
            messages=[{"role": "system", "content": PROMPT_SYSTEM}, {"role": "user", "content": event.message.message}],
            temperature=0.1
        )
        hasil_ai = json.loads(response.choices[0].message.content)
        
        if hasil_ai.get("status") == "NEW_SIGNAL":
            eksekusi_order_crypto(hasil_ai, nama_channel_asli)
        else:
            print(f"🗑️  [FILTERED] [{nama_channel_asli}] Pesan Diabaikan: \"{cuplikan_teks}\"")
            
    except Exception as e:
        print(f"⚠️ Error di Handler: {e}")

async def main():
    print(f"\n=======================================================")
    print(f"🔥 BOT COPIER STANDBY (NOTIFIER TELEGRAM ACTIVE)")
    print(f"=======================================================")
    asyncio.create_task(patroli_status_posisi_aktif())
    await client.start()
    await client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())