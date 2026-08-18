# zonasi.py
import streamlit as st
import pandas as pd
import os
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from sqlalchemy import text
from datetime import datetime
from components.styles import load_kmedoids_css 

# Load CSS
load_kmedoids_css()

# ==========================================
# INISIALISASI SESSION STATE
# ==========================================
if 'is_processed' not in st.session_state:
    st.session_state.is_processed = False

def run_process():
    st.session_state.is_processed = True

def reset_process():
    st.session_state.is_processed = False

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
<div class="welcome-subtitle">Lakukan pengelompokan wilayah kecamatan berdasarkan karakteristik dan potensi pertanian menggunakan algoritma K-Medoids.</div>
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# SECTION 0: STATUS DATA
# ==========================================
jml_kec = 0
jml_kom = 0
all_years = []
valid_years = []
skipped_years = []

try:
    conn = st.connection("mysql", type="sql")
    with conn.session as s:
        # Hitung referensi jumlah ideal berdasarkan data yang valid (is_banned = 0) dan ketinggian tidak null
        jml_kec = s.execute(text("SELECT COUNT(id) FROM tb_kecamatan WHERE is_banned=0 AND ketinggian_mdpl IS NOT NULL")).scalar() or 0
        jml_kom = s.execute(text("SELECT COUNT(id) FROM tb_komoditas WHERE is_banned=0")).scalar() or 0
        
        # LOGIKA BARU: Ambil tahun irisan antara tb_periode_publikasi dan tb_luas_lahan
        all_years_rows = s.execute(text("""
            SELECT DISTINCT p.tahun 
            FROM tb_periode_publikasi p
            INNER JOIN tb_luas_lahan l ON p.tahun = l.tahun
            WHERE p.is_banned = 0 AND l.is_banned = 0
            ORDER BY p.tahun ASC
        """)).fetchall()
        
        all_years = [r[0] for r in all_years_rows]
        
        target_panen = jml_kec * jml_kom
        target_lahan = jml_kec
        
        if target_panen > 0 and target_lahan > 0:
            for thn in all_years:
                # Cek Kelengkapan tb_data_panen
                panen_count = s.execute(text("""
                    SELECT COUNT(id) FROM tb_data_panen 
                    WHERE tahun = :thn 
                    AND is_banned = 0
                    AND luas_panen IS NOT NULL 
                    AND jumlah_produksi IS NOT NULL
                    AND kecamatan_id IN (SELECT id FROM tb_kecamatan WHERE is_banned = 0 AND ketinggian_mdpl IS NOT NULL)
                    AND komoditas_id IN (SELECT id FROM tb_komoditas WHERE is_banned = 0)
                """), {"thn": thn}).scalar() or 0
                
                # Cek Kelengkapan tb_luas_lahan
                lahan_count = s.execute(text("""
                    SELECT COUNT(id) FROM tb_luas_lahan 
                    WHERE tahun = :thn 
                    AND is_banned = 0
                    AND sawah_irigasi IS NOT NULL 
                    AND sawah_tadah_hujan IS NOT NULL 
                    AND bksawah_tegalan_ladang IS NOT NULL
                    AND kecamatan_id IN (SELECT id FROM tb_kecamatan WHERE is_banned = 0 AND ketinggian_mdpl IS NOT NULL)
                """), {"thn": thn}).scalar() or 0
                
                # Valid hanya jika KEDUA tabel 100% terisi penuh
                if panen_count == target_panen and lahan_count == target_lahan:
                    valid_years.append(thn)
except Exception as e:
    pass

# Penentuan rentang Tahun Proses & Tahun Dilewati
if all_years:
    # Menggunakan all_years agar rentang mencakup seluruh tahun dari 2023 - 2025
    min_thn = min(all_years)
    max_thn = max(all_years)
    jml_valid = len(valid_years)
    
    # LOGIKA BARU: Tahun dilewati adalah semua tahun publikasi aktif yang datanya tidak valid/bolong
    skipped_years = [y for y in all_years if y not in valid_years]
    
    if min_thn == max_thn:
        thn_text = str(min_thn)
    else:
        thn_text = f"{min_thn} - {max_thn}"
else:
    thn_text = "-"
    jml_valid = 0
    skipped_years = []

# Penentuan Variabel Kondisi Tema Berdasarkan Validitas Data
if jml_valid > 0 and len(skipped_years) == 0:
    # KONDISI 1: SEMPURNA (TEMA HIJAU)
    card_bg = "#f0fdf4"        # Background luar Card
    card_border = "#a7f3d0"    # Border luar Card
    divider_color = "#a7f3d0"  # Garis pembatas
    title_color = "#065f46"    # Warna judul teks
    
    icon_name = "check"
    icon_bg = "#059669" 
    icon_border = "#d1fae5"
    
    status_title = "Status Kesiapan Data"
    status_desc = "Data siap digunakan. Seluruh catatan pada periode ini sudah terisi penuh. Sistem siap memproses pengelompokan wilayah dengan hasil yang optimal."
    
    stat1_val = thn_text
    stat1_sub = f"({jml_valid} Tahun)"
    stat3_val = "0 Tahun"
    stat3_sub = "(Status: Optimal)"

elif jml_valid > 0 and len(skipped_years) > 0:
    # KONDISI 2: ADA TAHUN DILEWATI (TEMA KUNING/ORANYE)
    card_bg = "#fffbeb"        # Background luar Card
    card_border = "#fde68a"    # Border luar Card
    divider_color = "#fde68a"  # Garis pembatas
    title_color = "#92400e"    # Warna judul teks
    
    icon_name = "warning"
    icon_bg = "#d97706" 
    icon_border = "#fef3c7"
    
    status_title = "Status Kesiapan Data"
    status_desc = "Sistem melakukan penyesuaian. Terdapat data yang belum terisi penuh di antara rentang tahun tersebut. Sistem hanya akan memproses tahun yang datanya sudah lengkap."
    
    stat1_val = thn_text
    stat1_sub = f"(Hanya {jml_valid} Tahun Valid)"
    stat3_val = f"{len(skipped_years)} Tahun"
    stat3_sub = "(Status: Disaring)"

else:
    # KONDISI 3: BELUM ADA DATA VALID SAMA SEKALI (TEMA MERAH)
    card_bg = "#fef2f2"        # Background luar Card
    card_border = "#fecaca"    # Border luar Card
    divider_color = "#fecaca"  # Garis pembatas
    title_color = "#991b1b"    # Warna judul teks
    
    icon_name = "error"
    icon_bg = "#dc2626" 
    icon_border = "#fee2e2"
    
    status_title = "Data Belum Siap"
    status_desc = "Sistem belum mendeteksi satupun tahun yang datanya terisi lengkap. Silakan lengkapi data lahan dan panen terlebih dahulu agar dapat diproses."
    
    stat1_val = "-"
    stat1_sub = "(0 Tahun Valid)"
    stat3_val = "-"
    stat3_sub = "(Tidak Diproses)"

# Rendering HTML dengan penyesuaian Style Card 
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
            <div class="stat-title">Tahun Diproses</div>
            <div class="stat-value">{stat1_val}</div>
            <div class="stat-sub">{stat1_sub}</div>
        </div>
        <div class="status-stat">
            <span class="material-symbols-rounded stat-icon" style="color: {icon_bg};">location_on</span>
            <div class="stat-title">Jumlah Wilayah</div>
            <div class="stat-value">{jml_kec}</div>
            <div class="stat-sub">Kecamatan</div>
        </div>
        <div class="status-stat">
            <span class="material-symbols-rounded stat-icon" style="color: {icon_bg};">database</span>
            <div class="stat-title">Tahun Dilewati</div>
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
    
    c1, c_spacer, c2, c3 = st.columns([2, 2.5, 1.2, 1.8], vertical_alignment="bottom")
    
    if not st.session_state.is_processed:
        k_options = ["Auto (Cari yang Terbaik)"]
        is_disabled = True 
        info_html = """
        <div class="info-box-kmedoids">
            <span class="material-symbols-rounded icon-bulb">lightbulb</span>
            <div>
                Sistem akan secara otomatis mencari jumlah cluster (k) dengan Silhouette Score terbaik.<br>
                Anda juga dapat memilih jumlah cluster secara manual sesuai kebutuhan.
            </div>
        </div>
        """
    else:
        k_options = ["3", "2", "4", "5", "6", "7", "8", "9", "10"]
        is_disabled = False 
        info_html = """
        <div class="info-box-kmedoids">
            <span class="material-symbols-rounded icon-bulb">info</span>
            Sumber Data: Agregasi Makro (Total Luas Lahan, Produktivitas, Ketinggian mdpl).
        </div>
        """
    
    with c1:
        k_val = st.selectbox("Jumlah Cluster (k)", k_options, disabled=is_disabled)
        
    with c_spacer:
        st.markdown('<span class="spacer-marker"></span>', unsafe_allow_html=True)
        
    with c2:
        st.markdown('<span class="btn-outline-marker"></span>', unsafe_allow_html=True)
        st.button("Reset", icon=":material/refresh:", use_container_width=True, on_click=reset_process)
        
    with c3:
        st.markdown('<span class="btn-run-marker"></span>', unsafe_allow_html=True)
        st.button("Jalankan K-Medoids", type="primary", icon=":material/play_arrow:", use_container_width=True, on_click=run_process)

    st.markdown(info_html, unsafe_allow_html=True)


# ==========================================
# CONDITIONAL RENDERING (Tampil jika sudah diproses)
# ==========================================
if st.session_state.is_processed:

    # ==========================================
    # SECTION 2: RINGKASAN EVALUASI
    # ==========================================
    with st.container():
        st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title title-evaluasi"><span class="material-symbols-rounded">science</span>Ringkasan Evaluasi</div>', unsafe_allow_html=True)
        m1, m2, m3, m4 = st.columns(4)

        m1.markdown("""
        <div class="metric-card">
            <div class="metric-icon bg-green-light text-green"><span class="material-symbols-rounded">pie_chart</span></div>
            <div class="metric-content">
                <div class="metric-title">Silhouette Score</div>
                <div class="metric-value">0.73 <span class="badge badge-green">Baik</span></div>
                <div class="metric-desc">Rentang: -1 s.d 1</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        m2.markdown("""
        <div class="metric-card">
            <div class="metric-icon bg-blue-light text-blue"><span class="material-symbols-rounded">sync</span></div>
            <div class="metric-content">
                <div class="metric-title">Jumlah Iterasi</div>
                <div class="metric-value">6</div>
                <div class="metric-desc">Iterasi hingga konvergen</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        m3.markdown("""
        <div class="metric-card">
            <div class="metric-icon bg-orange-light text-orange"><span class="material-symbols-rounded">star</span></div>
            <div class="metric-content">
                <div class="metric-title">Medoid Terpilih</div>
                <div class="metric-value text-sm">Ajibarang, Baturraden, Gumelar, Banyumas</div>
                <div class="metric-desc">4 medoid terpilih</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        m4.markdown("""
        <div class="metric-card">
            <div class="metric-icon bg-green-light text-green"><span class="material-symbols-rounded">verified_user</span></div>
            <div class="metric-content">
                <div class="metric-title">Status Proses</div>
                <div class="metric-value text-green">Berhasil</div>
                <div class="metric-desc">Proses klasterisasi selesai</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # ==========================================
    # SECTION 3: DETAIL PROSES ALGORITMA
    # ==========================================
    with st.container():
        st.markdown('<div class="unified-card-marker p-0"></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title title-algoritma"><span class="material-symbols-rounded">memory</span>Detail Proses Algoritma</div>', unsafe_allow_html=True)
        
        st.markdown("""
        <div class="horizontal-stepper-container">
            <div class="horizontal-stepper">
                <div class="step-item">
                    <div class="step-circle">1</div>
                    <div class="step-content">
                        <div class="step-title">Load Data</div>
                        <div class="step-desc">Data berhasil dimuat</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">2</div>
                    <div class="step-content">
                        <div class="step-title">Standarisasi</div>
                        <div class="step-desc">Variabel dinormalisasi (Z-score)</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">3</div>
                    <div class="step-content">
                        <div class="step-title">Pemilihan Medoid Awal</div>
                        <div class="step-desc">Menggunakan metode <strong class="text-green">K-Means++ Initializer</strong></div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">4</div>
                    <div class="step-content">
                        <div class="step-title">Iterasi & Update Medoid</div>
                        <div class="step-desc">Iterasi dilakukan hingga stabil</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">5</div>
                    <div class="step-content">
                        <div class="step-title">Evaluasi (Silhouette Score)</div>
                        <div class="step-desc">Kualitas klaster dihitung</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">6</div>
                    <div class="step-content">
                        <div class="step-title">Selesai</div>
                        <div class="step-desc">Proses klasterisasi berhasil</div>
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)


    # ==========================================
    # SECTION 4: VISUALISASI HASIL KLASTERISASI
    # ==========================================
    with st.container():
        st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title"><span class="material-symbols-rounded">gps_fixed</span>Visualisasi Hasil Klasterisasi</div>', unsafe_allow_html=True)
        
        # Header Tools & Legenda Kustom
        t1, t2, t3 = st.columns([1.5, 1.5, 4])
        with t1:
            st.selectbox("Pilih Sumbu X", ["Luas Lahan", "Produktivitas", "Ketinggian"])
        with t2:
            st.selectbox("Pilih Sumbu Y", ["Produktivitas", "Luas Lahan", "Ketinggian"])
        with t3:
            st.markdown("""
            <div class="custom-legend-container">
                <div class="legend-item"><span class="dot cluster-1"></span> Cluster 1</div>
                <div class="legend-item"><span class="dot cluster-2"></span> Cluster 2</div>
                <div class="legend-item"><span class="dot cluster-3"></span> Cluster 3</div>
                <div class="legend-item"><span class="material-symbols-rounded icon-star">star</span> Medoid</div>
            </div>
            """, unsafe_allow_html=True)
                    
        # Mock Data untuk Grafik
        np.random.seed(42)
        df_scatter = pd.DataFrame({
            'Luas Lahan (Z-Score)': np.random.normal(0, 1, 30),
            'Produktivitas (Z-Score)': np.random.normal(0, 1, 30),
            'Cluster': np.random.choice(['Cluster 1', 'Cluster 2', 'Cluster 3'], 30)
        })
        color_map = {'Cluster 1': '#10b981', 'Cluster 2': '#3b82f6', 'Cluster 3': '#f59e0b'}
        
        v1, v2 = st.columns([1.5, 1])
        
        with v1:
            st.markdown('<div class="chart-title">Scatter Plot: Luas Lahan vs Produktivitas (Z-Score)</div>', unsafe_allow_html=True)
            fig_scatter = px.scatter(df_scatter, x='Luas Lahan (Z-Score)', y='Produktivitas (Z-Score)', color='Cluster', 
                                     color_discrete_map=color_map, height=350)
            # Mock medoid stars
            fig_scatter.add_trace(go.Scatter(x=[1, -1, 0.5], y=[1, 0.5, -1.5], mode='markers', marker=dict(symbol='star', size=15, color='black'), name='Medoid', showlegend=False))
            fig_scatter.update_layout(margin=dict(l=20, r=20, t=20, b=20), showlegend=False, plot_bgcolor='white')
            fig_scatter.update_xaxes(showgrid=True, gridwidth=1, gridcolor='#f1f5f9', zeroline=True, zerolinewidth=2, zerolinecolor='#cbd5e1')
            fig_scatter.update_yaxes(showgrid=True, gridwidth=1, gridcolor='#f1f5f9', zeroline=True, zerolinewidth=2, zerolinecolor='#cbd5e1')
            st.plotly_chart(fig_scatter, use_container_width=True, config={'displayModeBar': False})
            
        with v2:
            st.markdown('<div class="chart-title">Distribusi Klaster</div>', unsafe_allow_html=True)
            df_bar = pd.DataFrame({'Cluster': ['Cluster 1<br>(Tinggi)', 'Cluster 2<br>(Sedang)', 'Cluster 3<br>(Rendah)'], 'Jumlah': [6, 14, 7]})
            fig_bar = px.bar(df_bar, x='Cluster', y='Jumlah', text='Jumlah', height=350)
            fig_bar.update_traces(marker_color=['#10b981', '#3b82f6', '#f59e0b'], textposition='outside')
            fig_bar.update_layout(margin=dict(l=20, r=20, t=30, b=20), plot_bgcolor='white', yaxis_title="Jumlah Kecamatan", xaxis_title="")
            fig_bar.update_yaxes(showgrid=True, gridwidth=1, gridcolor='#f1f5f9', range=[0, 20])
            st.plotly_chart(fig_bar, use_container_width=True, config={'displayModeBar': False})


    # ==========================================
    # SECTION 5: HASIL ZONASI KECAMATAN
    # ==========================================
    with st.container():
        st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title"><span class="material-symbols-rounded">grid_on</span>Hasil Zonasi Kecamatan</div>', unsafe_allow_html=True)
        
        # Toolbar Tabel
        t1, t2, t3, t4, t5 = st.columns([1.5, 1.5, 0.2, 1.6, 1.2])
        with t1:
            st.text_input("Cari kecamatan...", placeholder="Cari kecamatan...", label_visibility="collapsed")
        with t2:
            st.selectbox("Filter Cluster", ["Semua Cluster", "Cluster 1", "Cluster 2", "Cluster 3"], label_visibility="collapsed")
        with t4:
            st.button("Simpan Hasil Simulasi", type="primary", icon=":material/save:", use_container_width=True)
        with t5:
            st.markdown('<span class="btn-export-marker"></span>', unsafe_allow_html=True)
            st.button("Export Excel", icon=":material/download:", use_container_width=True)
        
        st.markdown("<br>", unsafe_allow_html=True)

        # --- TAMBAHKAN CONTAINER DI SINI ---
        # Membungkus UI Tabel agar CSS marker terisolasi hanya untuk tabel
        with st.container():
            st.markdown('<span class="table-wrapper-marker"></span>', unsafe_allow_html=True)
            hc_ratios = [0.5, 1.5, 1.2, 1.2, 1.2, 1.5, 1.5]
            hc = st.columns(hc_ratios)
            
            hc[0].markdown("<div class='header-text center table-header-marker'>No.</div>", unsafe_allow_html=True)        
            hc[1].markdown("<div class='header-text'>Kecamatan</div>", unsafe_allow_html=True)
            hc[2].markdown("<div class='header-text center'>Luas Lahan (ha)</div>", unsafe_allow_html=True)
            hc[3].markdown("<div class='header-text center'>Produktivitas (ton/ha)</div>", unsafe_allow_html=True)
            hc[4].markdown("<div class='header-text center'>Ketinggian (mdpl)</div>", unsafe_allow_html=True)
            hc[5].markdown("<div class='header-text center'>Cluster</div>", unsafe_allow_html=True)
            hc[6].markdown("<div class='header-text center'>Status</div>", unsafe_allow_html=True)
            
            # Mock Data Table Rows
            data_zonasi = [
                {"no": 1, "kec": "Ajibarang", "luas": "1.245", "prod": "9.82", "tinggi": "145", "cluster": "Cluster 1 (Tinggi)", "class": "badge-green-outline", "status_text": "PUSAT KLASTER<br>(MEDOID)", "status_icon": "star", "status_class": "badge-status-medoid"},
                {"no": 2, "kec": "Banyumas", "luas": "820", "prod": "6.11", "tinggi": "212", "cluster": "Cluster 2 (Sedang)", "class": "badge-blue-outline", "status_text": "Anggota", "status_icon": "group", "status_class": "badge-status-anggota"},
                {"no": 3, "kec": "Baturraden", "luas": "1.050", "prod": "8.97", "tinggi": "820", "cluster": "Cluster 2 (Sedang)", "class": "badge-blue-outline", "status_text": "Anggota", "status_icon": "group", "status_class": "badge-status-anggota"},
                {"no": 4, "kec": "Cilongok", "luas": "560", "prod": "5.23", "tinggi": "310", "cluster": "Cluster 3 (Rendah)", "class": "badge-orange-outline", "status_text": "Anggota", "status_icon": "group", "status_class": "badge-status-anggota"},
                {"no": 5, "kec": "Gumelar", "luas": "980", "prod": "6.84", "tinggi": "184", "cluster": "Cluster 1 (Tinggi)", "class": "badge-green-outline", "status_text": "PUSAT KLASTER<br>(MEDOID)", "status_icon": "star", "status_class": "badge-status-medoid"}
            ]
            
            for row in data_zonasi:
                c = st.columns(hc_ratios)
                c[0].markdown(f"<div class='row-text center table-row-marker'>{row['no']}</div>", unsafe_allow_html=True)                
                c[1].markdown(f"<div class='row-text bold'>{row['kec']}</div>", unsafe_allow_html=True)
                c[2].markdown(f"<div class='row-text center'>{row['luas']}</div>", unsafe_allow_html=True)
                c[3].markdown(f"<div class='row-text center'>{row['prod']}</div>", unsafe_allow_html=True)
                c[4].markdown(f"<div class='row-text center'>{row['tinggi']}</div>", unsafe_allow_html=True)
                c[5].markdown(f"<div class='row-text center'><span class='status-badge {row['class']}'>{row['cluster']}</span></div>", unsafe_allow_html=True)
                c[6].markdown(f"<div class='row-text center'><span class='{row['status_class']}'><span class='material-symbols-rounded'>{row['status_icon']}</span> {row['status_text']}</span></div>", unsafe_allow_html=True)
                
            # Pagination
            st.markdown("<br>", unsafe_allow_html=True)
            col_info, col_pag = st.columns([1, 1], vertical_alignment="center")
            with col_info:
                st.markdown('<div class="footer-info-text">Menampilkan 1 - 5 dari 27 data</div>', unsafe_allow_html=True)
            with col_pag:
                st.markdown('<span class="pagination-marker"></span>', unsafe_allow_html=True)
                p_cols = st.columns([1,1,1,1,1,1,1])
                p_cols[0].button("❮", key="p_prev")
                p_cols[1].button("1", type="primary", key="p1")
                p_cols[2].button("2", key="p2")
                p_cols[3].button("3", key="p3")
                p_cols[4].markdown("<div class='center mt-2'>...</div>", unsafe_allow_html=True)
                p_cols[5].button("6", key="p6")
                p_cols[6].button("❯", key="p_next")

else:
    # ==========================================
    # TAMPILAN EMPTY STATE (Saat halaman baru diload / di-reset)
    # ==========================================
    st.markdown("""
    <div class="empty-state-container">
        <div class="empty-state-icon">
            <span class="material-symbols-rounded">analytics</span>
        </div>
        <div class="empty-state-title">Belum Ada Analisis yang Berjalan</div>
        <div class="empty-state-desc">Silakan klik tombol <strong>Jalankan Proses K-Medoids</strong>, kemudian ringkasan evaluasi dan hasil klasterisasi akan ditampilkan di sini.</div>
    </div>
    """, unsafe_allow_html=True)