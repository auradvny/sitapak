import streamlit as st
import pandas as pd
import os
import plotly.express as px
import plotly.graph_objects as go
from sqlalchemy import text
from datetime import datetime
from components.styles import load_kmedoids_css 

# Load CSS
load_kmedoids_css()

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
        <div class="welcome-title">Analisis {page_title}</div>
        <div class="welcome-subtitle">Lakukan proses klasterisasi wilayah berdasarkan karakteristik produksi tanaman pangan menggunakan algoritma K-Medoids.</div>
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# SECTION 1: KONFIGURASI PARAMETER
# ==========================================
st.markdown('<div class="section-title"><span class="material-symbols-rounded">settings</span>Konfigurasi Parameter</div>', unsafe_allow_html=True)
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
    
    c1, c2, c3, c4, c5 = st.columns([1.5, 1.5, 1.2, 0.8, 1.5], vertical_alignment="bottom")
    
    with c1:
        tahun_val = st.selectbox("Tahun Data", ["2025", "2024", "2023"])
    with c2:
        komoditas_val = st.selectbox("Komoditas", ["Semua Komoditas", "Padi", "Jagung", "Kedelai"])
    with c3:
        k_val = st.number_input("Jumlah Cluster (k)", min_value=2, max_value=10, value=3, step=1)
    with c4:
        st.markdown('<span class="btn-outline-marker"></span>', unsafe_allow_html=True)
        st.button("Reset", icon=":material/refresh:", use_container_width=True)
    with c5:
        st.button("Jalankan Proses K-Medoids", type="primary", icon=":material/play_arrow:", use_container_width=True)

    st.markdown("""
    <div class="info-box">
        <span class="material-symbols-rounded">info</span>
        Analisis menggunakan variabel: Luas Lahan, Produktivitas, dan Ketinggian (mdpl) yang telah distandarisasi.
    </div>
    """, unsafe_allow_html=True)


# ==========================================
# SECTION 2: RINGKASAN EVALUASI
# ==========================================
st.markdown('<div class="section-title mt-4"><span class="material-symbols-rounded">science</span> 2. Ringkasan Evaluasi</div>', unsafe_allow_html=True)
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
        <div class="metric-value text-sm">Ajibarang, Baturraden, Gumelar</div>
        <div class="metric-desc">3 medoid terpilih</div>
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
st.markdown('<div class="section-title mt-4"><span class="material-symbols-rounded">list_alt</span> 3. Detail Proses Algoritma</div>', unsafe_allow_html=True)
with st.container():
    st.markdown('<div class="unified-card-marker p-0"></div>', unsafe_allow_html=True)
    d1, d2, d3 = st.columns([1.5, 1.2, 1.3])
    
    with d1:
        st.markdown('<div class="detail-box-title"><span class="material-symbols-rounded">data_object</span> Data Standarisasi (Preview)</div>', unsafe_allow_html=True)
        # Mock Data Preview
        preview_html = """
        <table class="custom-preview-table">
            <thead>
                <tr>
                    <th>Kecamatan</th>
                    <th class="center">Luas Lahan<br><small>(Z-Score)</small></th>
                    <th class="center">Produktivitas<br><small>(Z-Score)</small></th>
                    <th class="center">Ketinggian<br><small>(Z-Score)</small></th>
                </tr>
            </thead>
            <tbody>
                <tr><td>Ajibarang</td><td class="center">0.85</td><td class="center">1.12</td><td class="center">-0.35</td></tr>
                <tr><td>Banyumas</td><td class="center">-0.45</td><td class="center">-0.12</td><td class="center">0.18</td></tr>
                <tr><td>Baturraden</td><td class="center">0.32</td><td class="center">0.92</td><td class="center">-1.05</td></tr>
                <tr><td>Cilongok</td><td class="center">-0.78</td><td class="center">-0.65</td><td class="center">0.42</td></tr>
                <tr><td>Gumelar</td><td class="center">0.61</td><td class="center">-0.28</td><td class="center">-0.62</td></tr>
            </tbody>
        </table>
        <div class="preview-footer">* Menampilkan 5 data pertama dari 27 kecamatan</div>
        """
        st.markdown(preview_html, unsafe_allow_html=True)
        
    with d2:
        st.markdown('<div class="detail-box-title"><span class="material-symbols-rounded">share_location</span> Medoid Terpilih (Pusat Klaster)</div>', unsafe_allow_html=True)
        st.markdown("""
        <div class="medoid-list">
            <div class="medoid-item">
                <div class="m-icon text-green bg-green-light"><span class="material-symbols-rounded">person</span></div>
                <div class="m-text"><strong>Cluster 1 (Tinggi)</strong><br>Ajibarang</div>
            </div>
            <div class="medoid-item">
                <div class="m-icon text-blue bg-blue-light"><span class="material-symbols-rounded">groups</span></div>
                <div class="m-text"><strong>Cluster 2 (Sedang)</strong><br>Baturraden</div>
            </div>
            <div class="medoid-item">
                <div class="m-icon text-orange bg-orange-light"><span class="material-symbols-rounded">person</span></div>
                <div class="m-text"><strong>Cluster 3 (Rendah)</strong><br>Gumelar</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
    with d3:
        st.markdown('<div class="detail-box-title"><span class="material-symbols-rounded">account_tree</span> Proses Algoritma</div>', unsafe_allow_html=True)
        st.markdown("""
        <ul class="stepper">
            <li><span class="step-num">1</span> <div class="step-text"><strong>Load Data</strong><br>Data berhasil dimuat</div></li>
            <li><span class="step-num">2</span> <div class="step-text"><strong>Standardisasi</strong><br>Variabel dinormalisasi (Z-score)</div></li>
            <li><span class="step-num">3</span> <div class="step-text"><strong>Pemilihan Medoid Awal</strong><br>Medoid awal dipilih secara acak</div></li>
            <li><span class="step-num">4</span> <div class="step-text"><strong>Iterasi & Update Medoid</strong><br>Iterasi dilakukan hingga stabil</div></li>
            <li><span class="step-num">5</span> <div class="step-text"><strong>Evaluasi (Silhouette Score)</strong><br>Kualitas klaster dihitung</div></li>
            <li><span class="step-num last">6</span> <div class="step-text"><strong>Selesai</strong><br>Proses klasterisasi berhasil</div></li>
        </ul>
        """, unsafe_allow_html=True)


# ==========================================
# SECTION 4: VISUALISASI HASIL KLASTERISASI
# ==========================================
st.markdown('<div class="section-title mt-4"><span class="material-symbols-rounded">insert_chart</span> 4. Visualisasi Hasil Klasterisasi</div>', unsafe_allow_html=True)
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
    v1, v2 = st.columns([1.6, 1])
    
    # Mock Data untuk Grafik
    import numpy as np
    np.random.seed(42)
    df_scatter = pd.DataFrame({
        'Luas Lahan (Z-Score)': np.random.normal(0, 1, 30),
        'Produktivitas (Z-Score)': np.random.normal(0, 1, 30),
        'Cluster': np.random.choice(['Cluster 1 (Tinggi)', 'Cluster 2 (Sedang)', 'Cluster 3 (Rendah)'], 30)
    })
    
    color_map = {'Cluster 1 (Tinggi)': '#10b981', 'Cluster 2 (Sedang)': '#3b82f6', 'Cluster 3 (Rendah)': '#f59e0b'}
    
    with v1:
        st.markdown('<div class="chart-title">Scatter Plot: Luas Lahan vs Produktivitas (Z-Score)</div>', unsafe_allow_html=True)
        fig_scatter = px.scatter(df_scatter, x='Luas Lahan (Z-Score)', y='Produktivitas (Z-Score)', color='Cluster', 
                                 color_discrete_map=color_map, height=350)
        # Menambahkan mock medoid stars
        fig_scatter.add_trace(go.Scatter(x=[1, -1, 0.5], y=[1, 0.5, -1.5], mode='markers', marker=dict(symbol='star', size=15, color='black'), name='Medoid'))
        fig_scatter.update_layout(margin=dict(l=20, r=20, t=20, b=20), legend=dict(orientation="v", yanchor="top", y=1, xanchor="left", x=1.02), plot_bgcolor='white')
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
st.markdown('<div class="section-title mt-4"><span class="material-symbols-rounded">table_view</span> 5. Hasil Zonasi Kecamatan</div>', unsafe_allow_html=True)
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
    
    # Toolbar Tabel
    t1, t2, t3, t4 = st.columns([1.5, 1.5, 2, 1])
    with t1:
        st.text_input("Cari kecamatan...", placeholder="Cari kecamatan...", label_visibility="collapsed")
    with t2:
        st.selectbox("Filter", ["Semua Cluster", "Cluster 1 (Tinggi)", "Cluster 2 (Sedang)", "Cluster 3 (Rendah)"], label_visibility="collapsed")
    with t4:
        st.markdown('<span class="btn-export-marker"></span>', unsafe_allow_html=True)
        st.button("Export Excel", icon=":material/download:", use_container_width=True)
        
    st.markdown("<br>", unsafe_allow_html=True)

    # UI Tabel Mirip Lahan
    st.markdown('<span class="table-wrapper-marker"></span>', unsafe_allow_html=True)
    hc_ratios = [0.5, 1.5, 1.2, 1.2, 1.2, 1.5, 1.0]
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
        {"no": 1, "kec": "Ajibarang", "luas": "1.245", "prod": "9,82", "tinggi": "145", "cluster": "Cluster 1 (Tinggi)", "class": "badge-green-outline"},
        {"no": 2, "kec": "Banyumas", "luas": "820", "prod": "6,11", "tinggi": "212", "cluster": "Cluster 2 (Sedang)", "class": "badge-blue-outline"},
        {"no": 3, "kec": "Baturraden", "luas": "1.050", "prod": "8,97", "tinggi": "820", "cluster": "Cluster 2 (Sedang)", "class": "badge-blue-outline"},
        {"no": 4, "kec": "Cilongok", "luas": "560", "prod": "5,23", "tinggi": "310", "cluster": "Cluster 3 (Rendah)", "class": "badge-orange-outline"},
        {"no": 5, "kec": "Gumelar", "luas": "980", "prod": "6,84", "tinggi": "184", "cluster": "Cluster 1 (Tinggi)", "class": "badge-green-outline"}
    ]
    
    for row in data_zonasi:
        c = st.columns(hc_ratios)
        c[0].markdown(f"<div class='row-text center table-row-marker'>{row['no']}</div>", unsafe_allow_html=True)                
        c[1].markdown(f"<div class='row-text bold'>{row['kec']}</div>", unsafe_allow_html=True)
        c[2].markdown(f"<div class='row-text center'>{row['luas']}</div>", unsafe_allow_html=True)
        c[3].markdown(f"<div class='row-text center'>{row['prod']}</div>", unsafe_allow_html=True)
        c[4].markdown(f"<div class='row-text center'>{row['tinggi']}</div>", unsafe_allow_html=True)
        c[5].markdown(f"<div class='row-text center'><span class='status-badge {row['class']}'>{row['cluster']}</span></div>", unsafe_allow_html=True)
        c[6].markdown(f"<div class='row-text center'><span class='text-green flex-center'><span class='material-symbols-rounded text-md mr-1'>check_circle</span> Selesai</span></div>", unsafe_allow_html=True)
        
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