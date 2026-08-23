# prediksi.py
import streamlit as st
import pandas as pd
import numpy as np
import os
import plotly.graph_objects as go
from sqlalchemy import text
from datetime import datetime
from components.styles import load_arima_css 

# Load CSS
load_arima_css()


# ==========================================
# INISIALISASI SESSION STATE
# ==========================================
if 'is_arima_processed' not in st.session_state:
    st.session_state.is_arima_processed = False

def reset_arima_process():
    st.session_state.is_arima_processed = False

def run_arima_process():
    st.session_state.is_arima_processed = True

# ==========================================
# BREADCRUMB & WELCOME BANNER SECTION
# ==========================================
current_filepath = os.path.abspath(__file__)
if "views" in current_filepath:
    relative_path = current_filepath.split(f"views{os.sep}")[-1].replace('.py', '')
    url_db_slash = relative_path.replace("\\", "/")      
    url_db_dash = relative_path.replace("\\", "-").replace("/", "-") 
else:
    url_db_slash = os.path.basename(__file__).replace('.py', '')
    url_db_dash = url_db_slash

menu_category = "Menu"
page_title = "Sub Menu"
page_icon = ""

try:
    conn = st.connection("mysql", type="sql")
    query_bc = text("""
        SELECT m.menu, sm.title, sm.icon 
        FROM tb_user_sub_menu sm
        JOIN tb_user_menu m ON sm.menu_id = m.id
        WHERE (sm.url = :url1 OR sm.url = :url2 OR sm.url = :url3)
          AND sm.is_active = 1 AND sm.is_banned = 0
        LIMIT 1
    """)
    with conn.session as s:
        result = s.execute(query_bc, {"url1": url_db_slash, "url2": url_db_dash, "url3": os.path.basename(__file__).replace('.py', '')}).fetchone()
        if result:
            menu_category, page_title, page_icon = result
except: pass

if page_icon and str(page_icon).strip() != "":
    icon_clean = str(page_icon).replace(":material/", "").replace(":", "").strip()
    logo_html = f'<span class="material-symbols-rounded banner-icon">{icon_clean}</span>'
else:
    logo_html = '<svg xmlns="http://www.w3.org/2000/svg" class="welcome-img" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 8v8"/><path d="M12 12c-2 0-3-1-3-3"/><path d="M12 16c-2.5 0-4-1.5-4-3"/></svg>'

st.markdown(f"""
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0" rel="stylesheet" />
<div class="breadcrumb-container">
    <span class="bc-menu">{menu_category.title()}</span>
    <span class="bc-separator"><i class="fa-solid fa-chevron-right"></i></span>
    <span class="bc-submenu">{page_title}</span>
</div>
<div class="welcome-banner">
    <div class="welcome-logo-container">{logo_html}</div>
    <div class="welcome-text">
        <div class="welcome-title">{page_title}</div>
<div class="welcome-subtitle">Lakukan peramalan produktivitas tanaman pangan menggunakan algoritma ARIMA (AutoRegressive Integrated Moving Average).</div>
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# SECTION 0: STATUS KESIAPAN DERET WAKTU
# ==========================================
# KONDISI: SEMPURNA (TEMA HIJAU)
card_bg = "#f0fdf4"        # Background luar Card
card_border = "#a7f3d0"    # Border luar Card
divider_color = "#a7f3d0"  # Garis pembatas
title_color = "#065f46"    # Warna judul teks

icon_name = "check"
icon_bg = "#059669" 
icon_border = "#d1fae5"

status_title = "Status Kesiapan Deret Waktu"
status_desc = "Sistem mendeteksi riwayat data berurutan tanpa jeda. Model ARIMA membutuhkan minimal 5 tahun data historis berurutan untuk dapat mengenali pola tren peramalan secara akurat."

stat1_val = "2018 - 2025"
stat1_sub = "(8 Tahun)"
stat2_val = "Tidak Ada Jeda"
stat2_sub = "(Valid)"
stat3_val = "Layak Diproses"
stat3_sub = "(Optimal)"

st.markdown(f"""
<div class="status-card-container" style="background-color: {card_bg}; border-color: {card_border};">
    <div class="status-left">
        <div class="status-icon-large" style="background-color: {icon_bg}; border-color: {icon_border};">
            <span class="material-symbols-rounded">{icon_name}</span>
        </div>
        <div class="status-text-area">
            <div class="status-title" style="color: {title_color};">{status_title}</div>
            <div class="status-desc">{status_desc}</div>
        </div>
    </div>
    <div class="status-divider" style="background-color: {divider_color};"></div>
    <div class="status-right">
        <div class="status-stat">
            <span class="material-symbols-rounded stat-icon" style="color: {icon_bg};">calendar_month</span>
            <div class="stat-title">Tahun Tersedia</div>
            <div class="stat-value">{stat1_val}</div>
            <div class="stat-sub">{stat1_sub}</div>
        </div>
        <div class="status-stat">
            <span class="material-symbols-rounded stat-icon" style="color: {icon_bg};">format_list_bulleted</span>
            <div class="stat-title">Status Urutan</div>
            <div class="stat-value">{stat2_val}</div>
            <div class="stat-sub">{stat2_sub}</div>
        </div>
        <div class="status-stat">
            <span class="material-symbols-rounded stat-icon" style="color: {icon_bg};">verified</span>
            <div class="stat-title">Kelayakan Model</div>
            <div class="stat-value">{stat3_val}</div>
            <div class="stat-sub">{stat3_sub}</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# SECTION 1: KONFIGURASI PARAMETER
# ==========================================
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title"><span class="material-symbols-rounded">settings</span>Konfigurasi Parameter</div>', unsafe_allow_html=True)
    
    # Grid 5 Kolom sejajar (seperti halaman zonasi)
    c1, c2, c_spacer, c3, c4 = st.columns([2, 2, 0.4, 1.2, 2.0], vertical_alignment="bottom")
    
    with c1:
        komoditas = st.selectbox("Pilih Komoditas", ["Padi Sawah", "Jagung", "Kedelai", "Kacang Tanah", "Ubi Kayu", "Ubi Jalar"])
    with c2:
        durasi = st.selectbox("Durasi Prediksi", ["1 Tahun ke depan", "3 Tahun ke depan (2026 - 2028)", "5 Tahun ke depan"])
    
    with c_spacer:
        st.markdown('<span class="spacer-marker"></span>', unsafe_allow_html=True)
        
    with c3:
        st.markdown('<span class="btn-outline-marker"></span>', unsafe_allow_html=True)
        st.button("Reset", icon=":material/refresh:", use_container_width=True, on_click=reset_arima_process)
        
    with c4:
        st.markdown('<span class="btn-run-marker"></span>', unsafe_allow_html=True)
        st.button("Jalankan Prediksi ARIMA", type="primary", icon=":material/play_arrow:", use_container_width=True, on_click=run_arima_process)
        
    st.markdown("""
    <div class="info-box-arima">
        <span class="material-symbols-rounded icon-bulb">lightbulb</span>
        <div>
            Model ARIMA akan menganalisis pola historis produktivitas komoditas yang dipilih dan memberikan prediksi sesuai durasi yang Anda tentukan.
        </div>
    </div>
    """, unsafe_allow_html=True)


# ==========================================
# CONDITIONAL RENDERING (Hasil & Evaluasi)
# ==========================================
if st.session_state.is_arima_processed:
    
    # --- 2. RINGKASAN EVALUASI ---
    with st.container():
        st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title title-evaluasi"><span class="material-symbols-rounded">assignment_turned_in</span>Ringkasan Evaluasi</div>', unsafe_allow_html=True)
        
        m1, m2, m3, m4 = st.columns(4)
        
        # Kotak 1: MODEL TERBAIK
        m1.markdown("""
        <div class="metric-card">
            <div class="metric-icon bg-blue-light text-blue"><span class="material-symbols-rounded">workspace_premium</span></div>
            <div class="metric-content">
                <div class="metric-title">Model Terbaik</div>
                <div class="metric-value">ARIMA (1,1,1)</div>
                <div class="metric-desc">Orde parameter paling optimal</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Kotak 2: TINGKAT ERROR (MAPE)
        m2.markdown("""
        <div class="metric-card">
            <div class="metric-icon bg-green-light text-green"><span class="material-symbols-rounded">track_changes</span></div>
            <div class="metric-content">
                <div class="metric-title">Tingkat Error (MAPE)</div>
                <div class="metric-value">4.2% <span class="badge badge-green">Sangat Baik</span></div>
                <div class="metric-desc">Rata-rata persentase penyimpangan</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Kotak 3: EVALUASI TEKNIS (RMSE) - Kotak Tambahan
        m3.markdown("""
        <div class="metric-card">
            <div class="metric-icon bg-green-light text-green"><span class="material-symbols-rounded">query_stats</span></div>
            <div class="metric-content">
                <div class="metric-title">Evaluasi Teknis (RMSE)</div>
                <div class="metric-value">0.38 <span style="font-size: 14px; color: #64748b; font-weight: normal; margin-left: 4px;">Ton/Ha</span></div>
                <div class="metric-desc">Penyimpangan absolut data latih</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Kotak 4: PROYEKSI TREN
        m4.markdown("""
        <div class="metric-card">
            <div class="metric-icon bg-orange-light text-orange"><span class="material-symbols-rounded">trending_up</span></div>
            <div class="metric-content">
                <div class="metric-title">Proyeksi Tren</div>
                <div class="metric-value">Cenderung Naik</div>
                <div class="metric-desc">Pola 5 tahun ke depan</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # --- 3. DETAIL PROSES ALGORITMA ---
    with st.container():
        st.markdown('<div class="unified-card-marker p-0"></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title"><span class="material-symbols-rounded">memory</span>Detail Proses Algoritma</div>', unsafe_allow_html=True)
        st.markdown("""
        <div class="horizontal-stepper-container">
            <div class="horizontal-stepper">
                <div class="step-item">
                    <div class="step-circle">1</div>
                    <div class="step-content">
                        <div class="step-title">Load Data</div>
                        <div class="step-desc">Memuat data historis</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">2</div>
                    <div class="step-content">
                        <div class="step-title">Uji Stasioneritas</div>
                        <div class="step-desc">ADF Test untuk stasioneritas data</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">3</div>
                    <div class="step-content">
                        <div class="step-title">Diferensiasi Data (d)</div>
                        <div class="step-desc">Menentukan tingkat diferensiasi optimal</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">4</div>
                    <div class="step-content">
                        <div class="step-title">Pencarian Orde (p,q)</div>
                        <div class="step-desc">Grid search untuk mencari orde terbaik</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">5</div>
                    <div class="step-content">
                        <div class="step-title">Evaluasi Model</div>
                        <div class="step-desc">Hitung AIC, MAPE dan validasi model</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">6</div>
                    <div class="step-content">
                        <div class="step-title">Peramalan Selesai</div>
                        <div class="step-desc">Model siap untuk digunakan</div>
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # --- 4. VISUALISASI PERAMALAN ---
    with st.container():
        st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="section-title"><span class="material-symbols-rounded">insights</span>Visualisasi Peramalan (Produktivitas {komoditas})</div>', unsafe_allow_html=True)
        
        # MOCKUP DATA UNTUK PLOTLY
        hist_x = [2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]
        hist_y = [4.5, 4.8, 5.1, 5.3, 5.6, 5.7, 5.9, 6.1]
        
        pred_x = [2025, 2026, 2027, 2028]
        pred_y = [6.1, 6.3, 6.6, 6.8]
        upper_y = [6.1, 6.8, 7.2, 7.5]
        lower_y = [6.1, 5.8, 6.0, 6.2]
        
        fig = go.Figure()
        
        # Confidence Interval (Batas Kepercayaan 95%)
        fig.add_trace(go.Scatter(
            x=pred_x + pred_x[::-1],
            y=upper_y + lower_y[::-1],
            fill='toself',
            fillcolor='rgba(239, 68, 68, 0.15)',
            line=dict(color='rgba(255,255,255,0)'),
            name='Batas Kepercayaan (95%)',
            hoverinfo="skip"
        ))
        
        # Garis Data Historis
        fig.add_trace(go.Scatter(
            x=hist_x, y=hist_y,
            mode='lines+markers+text',
            name='Data Historis (Aktual)',
            line=dict(color='#2563eb', width=3),
            marker=dict(size=8),
            text=[f"{val:.1f}" for val in hist_y],
            textposition="top center",
            textfont=dict(color="#1e293b", size=11)
        ))
        
        # Garis Prediksi ARIMA
        fig.add_trace(go.Scatter(
            x=pred_x, y=pred_y,
            mode='lines+markers+text',
            name='Prediksi (ARIMA)',
            line=dict(color='#dc2626', width=3, dash='dash'),
            marker=dict(size=8),
            text=["", "6.3", "6.6", "6.8"],
            textposition="top center",
            textfont=dict(color="#1e293b", size=11)
        ))

        fig.update_layout(
            margin=dict(l=20, r=20, t=40, b=20),
            plot_bgcolor='white',
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
            xaxis=dict(title="Tahun", showgrid=True, gridcolor="#f1f5f9", tickmode='linear', dtick=1),
            yaxis=dict(title="Produktivitas (Ton/Ha)", showgrid=True, gridcolor="#f1f5f9", range=[4.0, 7.5]),
            height=380
        )
        
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
        
        # Custom Legend Bawah Chart
        st.markdown("""
        <div style="display:flex; justify-content:center; gap: 20px; margin-top: -10px; margin-bottom: 10px;">
            <div style="background-color: #eff6ff; color: #1d4ed8; padding: 4px 20px; border-radius: 4px; font-size: 13px; font-weight: 500;">Data Historis</div>
            <div style="background-color: #fef2f2; color: #b91c1c; padding: 4px 20px; border-radius: 4px; font-size: 13px; font-weight: 500;">Data Prediksi</div>
        </div>
        """, unsafe_allow_html=True)

    # --- 5. HASIL PROYEKSI TAHUNAN ---
    with st.container():
        st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
        
        # Toolbar Tabel (Menyamakan dengan zonasi)
        c_title, c_spacer, c_save, c_export = st.columns([3.5, 0.5, 1.6, 1.2], vertical_alignment="bottom")
        
        with c_title:
            st.markdown('<div class="section-title mb-2"><span class="material-symbols-rounded">table_chart</span>Hasil Proyeksi Tahunan</div>', unsafe_allow_html=True)
            
        with c_spacer:
            st.markdown('<span class="spacer-marker"></span>', unsafe_allow_html=True)
            
        with c_save:
            st.markdown('<span class="btn-save-marker"></span>', unsafe_allow_html=True)
            st.button("Simpan Simulasi", type="primary", icon=":material/save:", use_container_width=True, key="save_pred")
            
        with c_export:
            st.markdown('<span class="btn-export-marker"></span>', unsafe_allow_html=True)
            st.button("Export Excel", icon=":material/download:", use_container_width=True, key="export_pred")

        # TABEL CUSTOM HTML
        st.markdown('<span class="table-wrapper-marker" style="display:none;"></span>', unsafe_allow_html=True)
        hc_ratios = [1, 2, 2, 2, 1.5]
        hc = st.columns(hc_ratios)
        
        hc[0].markdown("<div class='header-text center table-header-marker'>Tahun</div>", unsafe_allow_html=True)        
        hc[1].markdown("<div class='header-text center'>Proyeksi Produktivitas (Ton/Ha)</div>", unsafe_allow_html=True)
        hc[2].markdown("<div class='header-text center'>Estimasi Pesimis<br><span style='font-weight:normal; font-size:11px;'>(Batas Bawah)</span></div>", unsafe_allow_html=True)
        hc[3].markdown("<div class='header-text center'>Estimasi Optimis<br><span style='font-weight:normal; font-size:11px;'>(Batas Atas)</span></div>", unsafe_allow_html=True)
        hc[4].markdown("<div class='header-text center'>Status (Proyeksi)</div>", unsafe_allow_html=True)
        
        # MOCK DATA TABEL
        data_tabel = [
            {"tahun": 2026, "proyeksi": "6.30", "pesimis": "5.80", "optimis": "6.80"},
            {"tahun": 2027, "proyeksi": "6.60", "pesimis": "6.00", "optimis": "7.20"},
            {"tahun": 2028, "proyeksi": "6.80", "pesimis": "6.20", "optimis": "7.50"}
        ]
        
        for idx, row in enumerate(data_tabel):
            c = st.columns(hc_ratios)
            kelas_akhir = "baris-terakhir" if idx == len(data_tabel)-1 else ""
            
            c[0].markdown(f"<div class='row-text center table-row-marker {kelas_akhir}'>{row['tahun']}</div>", unsafe_allow_html=True)                
            c[1].markdown(f"<div class='row-text center'>{row['proyeksi']}</div>", unsafe_allow_html=True)
            c[2].markdown(f"<div class='row-text center'>{row['pesimis']}</div>", unsafe_allow_html=True)
            c[3].markdown(f"<div class='row-text center'>{row['optimis']}</div>", unsafe_allow_html=True)
            c[4].markdown(f"<div class='row-text center' style='color:#10b981; font-weight:500;'><span class='material-symbols-rounded' style='font-size:16px; margin-right:4px;'>trending_up</span> Proyeksi</div>", unsafe_allow_html=True)
            
        # Pagination Mock (Menyamakan struktur dengan zonasi)
        col_info, col_pag = st.columns([1, 1], vertical_alignment="center")
        
        with col_info:
            st.markdown(f'<div class="footer-info-text">Menampilkan 1 - 3 dari 3 data</div>', unsafe_allow_html=True)
            
        with col_pag:
            st.markdown('<span class="pagination-marker"></span>', unsafe_allow_html=True)
            p_cols = st.columns(3)
            with p_cols[0]: st.button("❮", disabled=True, key="prev_mock")
            with p_cols[1]: st.button("1", type="primary", key="pg1_mock")
            with p_cols[2]: st.button("❯", disabled=True, key="next_mock")

else:
    # ==========================================
    # TAMPILAN EMPTY STATE
    # ==========================================
    st.markdown("""
    <div class="empty-state-container">
        <div class="empty-state-icon">
            <span class="material-symbols-rounded">insights</span>
        </div>
        <div class="empty-state-title">Belum Ada Prediksi yang Dijalankan</div>
        <div class="empty-state-desc">Silakan pilih komoditas, durasi, lalu klik tombol <strong>Jalankan Prediksi ARIMA</strong>. Setelah itu hasil proyeksi, grafik tren, dan evaluasi model akan ditampilkan di sini.</div>
    </div>
    """, unsafe_allow_html=True)