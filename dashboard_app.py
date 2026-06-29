import streamlit as st
import pandas as pd
import sqlite3
import ccxt
import time
import os
import plotly.express as px

# 1. SETTING HALAMAN UTAMA (WIDE MODE & PRO TRADER DARK THEME)
st.set_page_config(
    page_title="ALPHA MULTI-CHANNEL TERMINAL V4",
    page_icon="🦅",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Kustomisasi CSS Premium ala Web App Exchange
st.markdown("""
    <style>
    .block-container { padding-top: 1.5rem; padding-bottom: 0rem; }
    div[data-testid="stMetric"] { background-color: #161a25; padding: 15px; border-radius: 8px; border: 1px solid #2b313a; }
    .stTabs [data-baseweb="tab-list"] { gap: 10px; }
    .stTabs [data-baseweb="tab"] { background-color: #161a25; border: 1px solid #2b313a; border-radius: 4px; padding: 8px 16px; color: #848e9c; }
    .stTabs [data-baseweb="tab"]:hover { color: #f0b90b; }
    .stTabs [aria-selected="true"] { background-color: #2b313a !important; color: #f0b90b !important; border-color: #f0b90b !important; }
    </style>
""", unsafe_allow_html=True)

NAMA_DB_ASLI = "trading_journal.db"
exchange = ccxt.bitget()

# FUNGSI AMBIL STATISTIK GLOBAL
def hitung_statistik():
    try:
        conn = sqlite3.connect(NAMA_DB_ASLI)
        total_posisi = pd.read_sql_query("SELECT COUNT(*) as total FROM trades", conn)['total'][0]
        posisi_open = pd.read_sql_query("SELECT COUNT(*) as total FROM trades WHERE status='OPEN'", conn)['total'][0]
        close_trades = pd.read_sql_query("SELECT COUNT(*) as total FROM trades WHERE status != 'OPEN'", conn)['total'][0]
        win_trades = pd.read_sql_query("SELECT COUNT(*) as total FROM trades WHERE status='TP'", conn)['total'][0]
        
        win_rate = (win_trades / close_trades * 100) if close_trades > 0 else 0.0
        conn.close()
        return total_posisi, posisi_open, win_rate
    except:
        return 0, 0, 0.0

# SIDEBAR NAVIGATION MENU
st.sidebar.title("🦅 ALPHA COPIER V4")
st.sidebar.markdown("---")
menu_terpilih = st.sidebar.radio(
    "📊 NAVIGATION MENU",
    ["🔥 Live Trading Terminal", "📜 Historical Trades (By Channel)", "🖥️ Live System Logs"],
    index=0
)
st.sidebar.markdown("---")

if st.sidebar.button("🔄 Force Reload Dashboard"):
    st.rerun()


# ========================================================
# MENU 1: LIVE TRADING TERMINAL
# ========================================================
if menu_terpilih == "🔥 Live Trading Terminal":
    st.title("⚡ ALPHA COPIER ENGINE")
    st.caption("Real-Time AI Signal Listener & Position Monitor")
    st.markdown("---")

    tot_p, open_p, wr = hitung_statistik()
    col_m1, col_m2, col_m3 = st.columns(3)
    col_m1.metric("TOTAL TRADES", f"📊 {tot_p} Positions")
    col_m2.metric("ACTIVE POSITIONS", f"🔥 {open_p} Live")
    col_m3.metric("WIN RATE GLOBAL", f"🎯 {wr:.1f}%")
    st.write("")

    col_chart, col_terminal = st.columns([5, 4])

    try:
        conn = sqlite3.connect(NAMA_DB_ASLI)
        query = "SELECT ticket_id, channel_name, pair, action, entry_price, leverage FROM trades WHERE status = 'OPEN' ORDER BY open_time DESC"
        df_aktif = pd.read_sql_query(query, conn)
        conn.close()
    except:
        df_aktif = pd.DataFrame()

    if "koin_aktif_chart" not in st.session_state:
        st.session_state.koin_aktif_chart = "BTC/USDT:USDT"

    with col_terminal:
        col_head_left, col_head_right = st.columns([7, 3])
        with col_head_left:
            st.subheader(f"Positions ({len(df_aktif)})")
        with col_head_right:
            if not df_aktif.empty:
                if st.button("Close All", type="primary", use_container_width=True, key="btn_close_all_massal"):
                    st.toast("⏳ Menghitung harga bursa terakhir untuk penutupan massal...")
                    conn = sqlite3.connect(NAMA_DB_ASLI)
                    cursor = conn.cursor()
                    
                    for _, row in df_aktif.iterrows():
                        t_id = row['ticket_id']
                        pair = row['pair']
                        entry = float(row['entry_price'])
                        lev = int(row['leverage'])
                        direction = row['action'].upper()
                        
                        try:
                            ccxt_symbol = pair.split(":")[0]
                            ticker = exchange.fetch_ticker(ccxt_symbol)
                            current_price = float(ticker['last'])
                        except:
                            current_price = entry
                        
                        margin = 50.0 / lev
                        if "LONG" in direction or "BUY" in direction:
                            pnl_percent = ((current_price - entry) / entry) * lev * 100
                        else:
                            pnl_percent = ((entry - current_price) / entry) * lev * 100
                        pnl_usdt = margin * (pnl_percent / 100)
                        
                        cursor.execute(
                            "UPDATE trades SET status = 'CLOSED', close_price = ?, profit_loss = ?, close_time = datetime('now', 'localtime') WHERE ticket_id = ?",
                            (current_price, pnl_usdt, t_id)
                        )
                    conn.commit()
                    conn.close()
                    st.toast("🟩 BOM DETONATED: Semua posisi ditutup bersih pada harga pasar!")
                    time.sleep(1)
                    st.rerun()

        st.caption("🔄 *Auto-refreshing market feeds every 5s...*")
        st.write("")

        if df_aktif.empty:
            st.info("📭 Tidak ada posisi aktif saat ini. Bot sedang standby...")
        else:
            for idx, row in df_aktif.iterrows():
                pair = row['pair']
                ticket_id = row['ticket_id']
                entry = float(row['entry_price'])
                lev = int(row['leverage'])
                direction = row['action'].upper()
                channel_name = row['channel_name']
                
                coin_clean = pair.split(":")[0].replace("/", "")
                total_size_usdt = 50.0 
                margin = total_size_usdt / lev
                
                # --- UPDATE TRACKING LIVE PRICE & TARGET TP/SL DARI API BITGET ---
                try:
                    ccxt_symbol = pair.split(":")[0]
                    ticker = exchange.fetch_ticker(ccxt_symbol)
                    current_price = float(ticker['last'])
                    
                    raw_info = ticker.get('info', {})
                    tp_price = ticker.get('takeProfitPrice') or raw_info.get('presetTakeProfitPrice') or raw_info.get('tpTriggerPrice') or "-"
                    sl_price = ticker.get('stopLossPrice') or raw_info.get('presetStopLossPrice') or raw_info.get('slTriggerPrice') or "-"
                except:
                    current_price = entry
                    tp_price = "-"
                    sl_price = "-"
                
                amount_koin_asli = total_size_usdt / entry
                
                if "LONG" in direction or "BUY" in direction:
                    pnl_percent = ((current_price - entry) / entry) * lev * 100
                    bg_badge = "background-color: #02c076;"
                    badge_text = "BUY"
                else:
                    pnl_percent = ((entry - current_price) / entry) * lev * 100
                    bg_badge = "background-color: #f84960;"
                    badge_text = "SELL"
                    
                pnl_usdt = margin * (pnl_percent / 100)
                warna_angka = "#02c076" if pnl_percent >= 0 else "#f84960"
                sign_pnl = "+" if pnl_percent >= 0 else ""

                with st.container(border=True):
                    c1, c2 = st.columns([7, 3])
                    with c1:
                        st.markdown(f"""
                            <div style='display: flex; align-items: center; gap: 8px;'>
                                <span style='{bg_badge} color: white; padding: 2px 6px; border-radius: 4px; font-weight: bold; font-size: 12px;'>{badge_text}</span>
                                <strong style='font-size: 18px;'>{coin_clean}</strong>
                                <span style='color: #848e9c; font-size: 12px;'>Perp Cross {lev}X</span>
                            </div>
                            <div style='color: #848e9c; font-size: 11px; margin-top: 2px;'>📢 Source: {channel_name}</div>
                        """, unsafe_allow_html=True)
                    with c2:
                        if st.button("👁️ View Chart", key=f"view_{ticket_id}", use_container_width=True):
                            st.session_state.koin_aktif_chart = pair

                    st.markdown("<hr style='margin: 8px 0;' />", unsafe_allow_html=True)

                    data_col1, data_col2 = st.columns(2)
                    with data_col1:
                        st.markdown(f"""
                            <div style='color: #848e9c; font-size: 12px;'>Size / Amount</div>
                            <div style='font-size: 15px; font-weight: bold;'>{amount_koin_asli:.3f} {coin_clean.replace("USDT","")}</div>
                            <div style='font-size: 13px; color: #848e9c;'>{total_size_usdt:.1f} USDT</div>
                            <br/>
                            <div style='color: #848e9c; font-size: 12px;'>Entry Price (USDT)</div>
                            <div style='font-size: 15px; font-weight: bold; color: #eaecef;'>${entry:,.4f}</div>
                        """, unsafe_allow_html=True)
                    with data_col2:
                        st.markdown(f"""
                            <div style='color: #848e9c; font-size: 12px; text-align: right;'>PNL / ROI%</div>
                            <div style='font-size: 18px; font-weight: bold; color: {warna_angka}; text-align: right;'>{sign_pnl}{pnl_usdt:+.2f} USDT</div>
                            <div style='font-size: 14px; font-weight: bold; color: {warna_angka}; text-align: right;'>{sign_pnl}{pnl_percent:+.2f}%</div>
                            <br/>
                            <div style='color: #848e9c; font-size: 12px; text-align: right;'>Last Price (USDT)</div>
                            <div style='font-size: 15px; font-weight: bold; color: #eaecef; text-align: right;'>${current_price:,.4f}</div>
                        """, unsafe_allow_html=True)

                    # --- VISUAL DISPLAY PANEL TARGET TP/SL ---
                    st.markdown("<hr style='margin: 8px 0; border-top: 1px dashed #2b313a;' />", unsafe_allow_html=True)
                    dt_col1, dt_col2 = st.columns(2)
                    with dt_col1:
                        st.markdown(f"""
                            <div style='background-color: #161a25; padding: 8px; border-radius: 4px; border-left: 4px solid #02c076;'>
                                <div style='color: #848e9c; font-size: 11px;'>🎯 TAKE PROFIT (TP)</div>
                                <div style='font-size: 14px; font-weight: bold; color: #02c076;'>{f"${float(tp_price):,.4f}" if isinstance(tp_price, (int, float)) or (isinstance(tp_price, str) and tp_price.replace('.','',1).isdigit()) else tp_price}</div>
                            </div>
                        """, unsafe_allow_html=True)
                    with dt_col2:
                        st.markdown(f"""
                            <div style='background-color: #161a25; padding: 8px; border-radius: 4px; border-left: 4px solid #f84960;'>
                                <div style='color: #848e9c; font-size: 11px; text-align: right;'>🛑 STOP LOSS (SL)</div>
                                <div style='font-size: 14px; font-weight: bold; color: #f84960; text-align: right;'>{f"${float(sl_price):,.4f}" if isinstance(sl_price, (int, float)) or (isinstance(sl_price, str) and sl_price.replace('.','',1).isdigit()) else sl_price}</div>
                            </div>
                        """, unsafe_allow_html=True)

                    st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)

                    cb1, cb2 = st.columns([6, 4])
                    with cb2:
                        if st.button("Close Position", key=f"close_{ticket_id}", use_container_width=True):
                            conn = sqlite3.connect(NAMA_DB_ASLI)
                            cursor = conn.cursor()
                            cursor.execute(
                                "UPDATE trades SET status = 'CLOSED', close_price = ?, profit_loss = ?, close_time = datetime('now', 'localtime') WHERE ticket_id = ?", 
                                (current_price, pnl_usdt, ticket_id)
                            )
                            conn.commit()
                            conn.close()
                            st.toast(f"🟩 Posisi {coin_clean} berhasil ditutup!")
                            time.sleep(0.5)
                            st.rerun()

    with col_chart:
        st.subheader("📈 Live Interactive Pro Chart")
        koin_terpilih_chart = st.session_state.koin_aktif_chart
        clean_coin = koin_terpilih_chart.split("/")[0].replace("USDT", "").replace(":", "")
        tv_symbol = f"BITGET:{clean_coin}USDT.P"
        
        src_url = f"https://www.tradingview.com/widgetembed/?frameElementId=tv_frame&symbol={tv_symbol}&interval=5&timezone=Asia%2FJakarta&theme=dark&style=1&locale=en"
        st.components.v1.iframe(src_url, height=520)

    st.cache_data.clear()
    time.sleep(5)
    st.rerun()


# ========================================================
# MENU 2: HISTORICAL TRADES (ADVANCED ANALYTICS)
# ========================================================
elif menu_terpilih == "📜 Historical Trades (By Channel)":
    st.title("📜 HISTORICAL JOURNAL TERMINAL")
    st.caption("Analisis performa akurasi sinyal & manajemen risiko terperinci per Folder Channel Telegram")
    st.markdown("---")
    
    try:
        conn = sqlite3.connect(NAMA_DB_ASLI)
        df_hist = pd.read_sql_query("SELECT ticket_id, channel_name, pair, action, entry_price, leverage, status, close_price, profit_loss, open_time, close_time FROM trades WHERE status != 'OPEN' ORDER BY close_time ASC", conn)
        conn.close()
    except:
        df_hist = pd.DataFrame()
        
    if df_hist.empty:
        st.warning("📭 Belum ada catatan riwayat transaksi yang selesai (TP/SL/CLOSED).")
    else:
        daftar_channel = df_hist['channel_name'].unique().tolist()
        st.write("### 🗄️ Filter Berdasarkan Sumber Channel:")
        tabs_channel = st.tabs([f"📁 {name}" for name in daftar_channel])
        
        for i, nama_channel in enumerate(daftar_channel):
            with tabs_channel[i]:
                df_channel_filtered = df_hist[df_hist['channel_name'] == nama_channel].copy()
                
                total_trades = len(df_channel_filtered)
                list_pnl = df_channel_filtered['profit_loss'].astype(float).tolist()
                gross_profit = sum([x for x in list_pnl if x > 0])
                gross_loss = sum([abs(x) for x in list_pnl if x < 0])
                net_pnl = sum(list_pnl)
                
                win_trades_count = len(df_channel_filtered[df_channel_filtered['status'] == 'TP'])
                win_rate = (win_trades_count / total_trades * 100) if total_trades > 0 else 0.0
                profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else (gross_profit if gross_profit > 0 else 1.0)
                
                STARTING_BALANCE = 1000.0
                df_channel_filtered['Cumulative_PnL'] = df_channel_filtered['profit_loss'].cumsum()
                df_channel_filtered['Equity'] = STARTING_BALANCE + df_channel_filtered['Cumulative_PnL']
                df_channel_filtered['Peak'] = df_channel_filtered['Equity'].cummax()
                df_channel_filtered['Drawdown_Pct'] = (df_channel_filtered['Equity'] - df_channel_filtered['Peak']) / df_channel_filtered['Peak'] * 100
                
                max_drawdown = df_channel_filtered['Drawdown_Pct'].min()
                if pd.isna(max_drawdown) or max_drawdown > 0:
                    max_drawdown = 0.0
                
                warna_net = "🟩" if net_pnl >= 0 else "🟥"

                m_col1, m_col2, m_col3, m_col4 = st.columns(4)
                m_col1.metric("TOTAL TRADES", f"{total_trades} Sinyal")
                m_col2.metric("WIN RATE", f"🎯 {win_rate:.1f}%")
                m_col3.metric("PROFIT FACTOR", f"📊 {profit_factor:.2f}")
                m_col4.metric("MAX DRAWDOWN", f"⚠️ {max_drawdown:.2f}%")

                m_col5, m_col6, m_col7 = st.columns(3)
                m_col5.metric("TOTAL NET PNL", f"{warna_net} ${net_pnl:+.2f} USDT")
                m_col6.metric("TOTAL GROSS PROFIT", f"💰 ${gross_profit:.2f} USDT")
                m_col7.metric("TOTAL GROSS LOSS", f"💸 -${gross_loss:.2f} USDT")
                
                st.markdown("---")
                st.subheader("📊 Performance Analytics Charts")
                
                g_col1, g_col2 = st.columns(2)
                with g_col1:
                    st.markdown("##### 📈 Cumulative Equity Curve")
                    semua_kolom = df_channel_filtered.columns.tolist()
                    kolom_x = next((c for c in semua_kolom if 'time' in c.lower() or 'date' in c.lower()), semua_kolom[0])
                    kolom_y = next((c for c in semua_kolom if c != kolom_x), semua_kolom[-1])
                    
                    try:
                        df_chart_ready = df_channel_filtered[[kolom_x, kolom_y]]
                        fig = px.line(df_chart_ready, x=kolom_x, y=kolom_y, title=f"Grafik Pergerakan ({kolom_y} vs {kolom_x})")
                        st.plotly_chart(fig, use_container_width=True)
                    except:
                        st.warning("Belum ada data visual grafik garis saat ini.")

                with g_col2:
                    st.markdown("##### ⚔️ Gross Profit vs Gross Loss Balance")
                    df_bar_pnl = pd.DataFrame({
                        "Category": ["Gross Profit", "Gross Loss"],
                        "Amount (USDT)": [gross_profit, gross_loss]
                    })
                    
                    try:
                        df_bar_ready = df_bar_pnl.copy()
                        kolom_y_bar = [c for c in df_bar_ready.columns if c != "Category"][0]
                        fig_bar = px.bar(df_bar_ready, x="Category", y=kolom_y_bar, title="PnL Berdasarkan Kategori")
                        fig_bar.update_traces(marker_color="#02c076")
                        st.plotly_chart(fig_bar, use_container_width=True)
                    except:
                        st.warning("Belum ada data grafik batang saat ini.")
                    
                st.markdown("<br/>", unsafe_allow_html=True)
                st.markdown("##### 📅 Total Trades Executed Per Day")
                df_channel_filtered['Trade_Date'] = pd.to_datetime(df_channel_filtered['open_time']).dt.date
                df_signals_per_day = df_channel_filtered.groupby('Trade_Date').size().reset_index(name='Total Sinyal')
                
                try:
                    df_signals_ready = df_signals_per_day.copy()
                    kolom_y_signals = [c for c in df_signals_ready.columns if c != "Trade_Date"][0]
                    fig_signals = px.bar(df_signals_ready, x="Trade_Date", y=kolom_y_signals, title="Total Sinyal Masuk Per Hari")
                    fig_signals.update_traces(marker_color="#f0b90b")
                    st.plotly_chart(fig_signals, use_container_width=True)
                except:
                    st.warning("Belum ada data grafik sinyal harian.")
                
                st.write("**📋 Logs Riwayat Transaksi Selesai:**")
                
                # --- TRICK AMANKAN VARIABEL AGAR TIDAK NAMEERROR ---
                df_tampil = pd.DataFrame()
                try:
                    if 'df_channel_filtered' in locals() or 'df_channel_filtered' in globals():
                        if not df_channel_filtered.empty:
                            df_tampil = df_channel_filtered.copy()
                            kolom_di_drop = [c for c in ['channel_name', 'Cumulative_PnL', 'Equity', 'Peak'] if c in df_tampil.columns]
                            df_tampil = df_tampil.drop(columns=kolom_di_drop, errors='ignore')
                            if 'close_time' in df_tampil.columns:
                                df_tampil = df_tampil.sort_values(by='close_time', ascending=False)
                except:
                    pass

                # --- RENDER TABEL HTML BYPASS PYARROW ---
                try:
                    if not df_tampil.empty:
                        html_style = """
                        <style>
                            .custom-table { width: 100%; border-collapse: collapse; margin: 10px 0; font-size: 14px; font-family: sans-serif; color: #ffffff; }
                            .custom-table th { background-color: #1e2329; color: #f0b90b; text-align: left; padding: 12px; font-weight: bold; border-bottom: 2px solid #2b3139; }
                            .custom-table td { padding: 10px; border-bottom: 1px solid #2b3139; }
                            .custom-table tr:hover { background-color: #2b3139; }
                        </style>
                        """
                        html_tabel = df_tampil.to_html(classes='custom-table', index=False, escape=False)
                        st.markdown(html_style + html_tabel, unsafe_allow_html=True)
                    else:
                        st.info("Belum ada riwayat transaksi selesai saat ini.")
                except Exception as e:
                    st.warning(f"Gagal memuat tabel tampilan HTML: {e}")
                
                st.markdown("<br/>", unsafe_allow_html=True)
                csv_data = df_tampil.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label=f"📥 Export Jurnal {nama_channel} to CSV",
                    data=csv_data,
                    file_name=f"jurnal_alpha_{nama_channel.lower().replace(' ', '_')}.csv",
                    mime="text/csv",
                    use_container_width=True,
                    key=f"dl_btn_{i}"
                )


# ========================================================
# MENU 3: LIVE SYSTEM LOGS
# ========================================================
elif menu_terpilih == "🖥️ Live System Logs":
    st.title("🖥️ LIVE SYSTEM LOGS")
    st.caption("Streaming terminal output dari bot pemantau Telegram secara real-time")
    st.markdown("---")
    
    col_l1, col_l2 = st.columns([8, 2])
    with col_l2:
        if st.button("🗑️ Clear Log File", use_container_width=True):
            try:
                with open("logs/app_terminal.log", "w", encoding="utf-8") as f:
                    f.write("=== LOG RESTART: FILE CLEARED BY USER ===\n")
                st.toast("🟩 File log berhasil dibersihkan!")
                time.sleep(0.5)
                st.rerun()
            except:
                pass

    LOG_FILE = "logs/app_terminal.log"
    
    if not os.path.exists(LOG_FILE):
        st.info("📭 Belum ada data log yang terekam. Nyalakan file `scrapping_crypto1.py` untuk mulai mencatat.")
    else:
        try:
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                baris_log = f.readlines()
            baris_terakhir = baris_log[-150:]
            teks_log_utuh = "".join(baris_terakhir)
        except Exception as e:
            teks_log_utuh = f"⚠️ Gagal membaca file log: {e}"
            
        st.code(teks_log_utuh, language="text")
        st.caption("🔄 *Auto-refreshing log feed every 3s...*")
        
    time.sleep(4)
    st.rerun()
