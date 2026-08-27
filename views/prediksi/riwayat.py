import streamlit as st
import pandas as pd
import os
from sqlalchemy import text
from datetime import datetime

# Mengimpor CSS untuk Riwayat Prediksi
try:
    from components.styles import load_prediksi_riwayat_css
except:
    pass 

# ==========================================
# CSS
# ==========================================
try:
    load_prediksi_riwayat_css()
except:
    pass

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

menu_category = "Analisis"
page_title = "Riwayat Prediksi"
page_icon = ":material/history:"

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
    logo_html = '<span class="material-symbols-rounded banner-icon">history_toggle_off</span>'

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
        <div class="welcome-title">Riwayat Simulasi Prediksi</div>
        <div class="welcome-subtitle">Daftar simulasi prediksi hasil panen (ARIMA) yang telah dijalankan beserta status persetujuannya.</div>
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# MOCKUP DATA PREDIKSI
# ==========================================
# Ganti block ini dengan data sesungguhnya dari Database
data_mockup = [
    {"id": 1, "tanggal": "28 Agt 2026, 09:15", "komoditas": "Padi", "mape": 8.45, "rmse": 450.2, "status": "Disetujui"},
    {"id": 2, "tanggal": "25 Agt 2026, 14:30", "komoditas": "Jagung", "mape": 12.30, "rmse": 310.8, "status": "Menunggu"},
    {"id": 3, "tanggal": "21 Agt 2026, 10:45", "komoditas": "Kedelai", "mape": 25.40, "rmse": 850.1, "status": "Ditolak", "catatan": "Tolong jalankan ulang dengan parameter yang berbeda. Nilai MAPE di atas 20% dianggap kurang akurat untuk data ini.", "tgl_tolak": "26 Agt 2026"},
    {"id": 4, "tanggal": "18 Agt 2026, 16:20", "komoditas": "Ubi Kayu", "mape": 9.15, "rmse": 215.4, "status": "Disetujui"},
    {"id": 5, "tanggal": "15 Agt 2026, 11:05", "komoditas": "Kacang Tanah", "mape": 10.20, "rmse": 180.5, "status": "Disetujui"},
    {"id": 6, "tanggal": "12 Agt 2026, 08:40", "komoditas": "Padi", "mape": 15.60, "rmse": 520.3, "status": "Menunggu"},
    {"id": 7, "tanggal": "10 Agt 2026, 13:22", "komoditas": "Jagung", "mape": 18.90, "rmse": 612.0, "status": "Ditolak", "catatan": "Nilai error terlalu besar, silakan cek ulang dataset latih.", "tgl_tolak": "11 Agt 2026"},
]
df_riwayat = pd.DataFrame(data_mockup)


# ==========================================
# STATISTIC CARDS
# ==========================================
jml_semua = len(df_riwayat)
jml_menunggu = len(df_riwayat[df_riwayat['status'] == 'Menunggu'])
jml_disetujui = len(df_riwayat[df_riwayat['status'] == 'Disetujui'])
jml_ditolak = len(df_riwayat[df_riwayat['status'] == 'Ditolak'])

st.markdown(f"""
<div class="r-stats-container">
    <div class="r-card active">
        <div class="r-icon-wrapper i-semua"><span class="material-symbols-rounded">history</span></div>
        <div class="r-text-wrapper">
            <div class="r-title">Semua Riwayat</div>
            <div class="r-value">{jml_semua}</div>
        </div>
    </div>
    <div class="r-card">
        <div class="r-icon-wrapper i-menunggu"><span class="material-symbols-rounded">pending_actions</span></div>
        <div class="r-text-wrapper">
            <div class="r-title">Menunggu Persetujuan</div>
            <div class="r-value">{jml_menunggu}</div>
        </div>
    </div>
    <div class="r-card">
        <div class="r-icon-wrapper i-disetujui"><span class="material-symbols-rounded">check_circle</span></div>
        <div class="r-text-wrapper">
            <div class="r-title">Disetujui (Aktif)</div>
            <div class="r-value">{jml_disetujui}</div>
        </div>
    </div>
    <div class="r-card">
        <div class="r-icon-wrapper i-ditolak"><span class="material-symbols-rounded">cancel</span></div>
        <div class="r-text-wrapper">
            <div class="r-title">Ditolak</div>
            <div class="r-value">{jml_ditolak}</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# MODAL DETAIL
# ==========================================
@st.dialog("Detail Simulasi Prediksi", width="large")
def modal_detail(row_data):
    st.markdown('<span class="hide-dialog-header"></span>', unsafe_allow_html=True)
    
    badge_class = "b-menunggu"
    icon_status = "hourglass_empty"
    if row_data['status'] == 'Disetujui':
        badge_class = "b-disetujui"
        icon_status = "check_circle"
    elif row_data['status'] == 'Ditolak':
        badge_class = "b-ditolak"
        icon_status = "cancel"

    # HEADER
    st.markdown(f"""
    <div class="modal-header-custom">
        <div class="mh-left">
            <div class="mh-icon"><span class="material-symbols-rounded">monitoring</span></div>
            <div class="mh-text">
                <div class="mh-title">Detail Simulasi Prediksi</div>
                <div class="mh-date">{row_data['tanggal']}</div>
                <div class="mh-subtitle">Komoditas: {row_data['komoditas']} &nbsp; • &nbsp; Dibuat: {row_data['tanggal']}</div>
            </div>
        </div>
        <div class="mh-right">
            <span class="r-badge {badge_class}"><span class="material-symbols-rounded">{icon_status}</span> {row_data['status']}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # REJECTION ALERT
    if row_data['status'] == 'Ditolak':
        st.markdown(f"""
        <div class="alert-box-reject">
            <div class="abr-icon"><span class="material-symbols-rounded">close</span></div>
            <div class="abr-content">
                <div class="abr-title">Ditolak oleh Kepala Bidang ({row_data.get('tgl_tolak', '-')})</div>
                <div class="abr-label">Catatan:</div>
                <div class="abr-message">"{row_data.get('catatan', '-')}"</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # A. EVALUASI MODEL
    st.markdown('<div class="section-title">A. Evaluasi Model (ARIMA)</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="eval-container">
        <div class="eval-card">
            <div class="ec-icon ei-green"><span class="material-symbols-rounded">percent</span></div>
            <div class="ec-content">
                <div class="ec-title">Mean Absolute Percentage Error</div>
                <div class="ec-val-row">
                    <span class="ec-value">{row_data['mape']:.2f}%</span>
                    <span class="ec-badge eb-green">MAPE</span>
                </div>
                <div class="ec-desc">Semakin kecil nilai (%), semakin akurat.</div>
            </div>
        </div>
        <div class="eval-card">
            <div class="ec-icon ei-blue"><span class="material-symbols-rounded">straighten</span></div>
            <div class="ec-content">
                <div class="ec-title">Root Mean Square Error</div>
                <div class="ec-val-row">
                    <span class="ec-value">{row_data['rmse']:.1f}</span>
                    <span class="ec-badge eb-blue">RMSE</span>
                </div>
                <div class="ec-desc">Mengukur tingkat kesalahan model.</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # B. RINGKASAN HASIL PREDIKSI (Contoh Data 3 Tahun ke depan)
    st.markdown('<div class="section-title">B. Ringkasan Hasil Prediksi (3 Tahun Kedepan)</div>', unsafe_allow_html=True)
    st.markdown("""
    <table class="table-ringkasan">
        <thead>
            <tr>
                <th>Tahun</th>
                <th style="text-align: right;">Prediksi Luas Panen (Ha)</th>
                <th style="text-align: right;">Prediksi Produksi (Ton)</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td><strong>2027</strong></td>
                <td style="text-align: right;">12,500.45</td>
                <td style="text-align: right;">68,120.30</td>
            </tr>
            <tr>
                <td><strong>2028</strong></td>
                <td style="text-align: right;">12,650.10</td>
                <td style="text-align: right;">69,300.00</td>
            </tr>
            <tr>
                <td><strong>2029</strong></td>
                <td style="text-align: right;">12,800.00</td>
                <td style="text-align: right;">70,450.50</td>
            </tr>
        </tbody>
    </table>
    """, unsafe_allow_html=True)

    # FOOTER BUTTONS
    st.markdown('<div style="margin-top: 25px;"></div>', unsafe_allow_html=True)
    c_btn1, c_btn_space, c_btn2 = st.columns([2.5, 4.5, 2])
    with c_btn1:
        st.markdown('<span class="btn-dl-marker"></span>', unsafe_allow_html=True)
        st.button("Unduh Laporan (PDF)", icon=":material/download:", use_container_width=True)
    with c_btn2:
        st.markdown('<span class="btn-tutup-marker"></span>', unsafe_allow_html=True)
        if st.button("Tutup", use_container_width=True):
            st.rerun()


# ==========================================
# FILTER (Cari & Filter Tanggal)
# ==========================================
with st.container():
    c_cari, c_tgl, c_reset, c_space = st.columns([3, 2, 1.5, 3.5], vertical_alignment="bottom")
    with c_cari:
        search_q = st.text_input("Cari", placeholder="Cari komoditas atau tanggal...", label_visibility="collapsed")
    with c_tgl:
        st.markdown('<span class="btn-filter-tgl"></span>', unsafe_allow_html=True)
        st.button("Filter Tanggal", icon=":material/calendar_month:", use_container_width=True)
    with c_reset:
        st.markdown('<span class="btn-reset-filter"></span>', unsafe_allow_html=True)
        st.button("Reset Filter", use_container_width=True)


# ==========================================
# CARD UTAMA (Tabel Data)
# ==========================================
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)

    # Filter Logic
    df_table = df_riwayat.copy()
    if search_q:
        mask = df_table['tanggal'].str.contains(search_q, case=False) | df_table['komoditas'].str.contains(search_q, case=False)
        df_table = df_table[mask]

    # Pagination Logic
    pageSize = 10  
    total_data_tampil = len(df_table)
    if total_data_tampil > 0:
        import math
        total_pages = math.ceil(total_data_tampil / pageSize)
        if "page_r_prediksi" not in st.session_state: st.session_state.page_r_prediksi = 1
        if st.session_state.page_r_prediksi > total_pages: st.session_state.page_r_prediksi = 1
            
        start_idx = (st.session_state.page_r_prediksi - 1) * pageSize
        end_idx = min(start_idx + pageSize, total_data_tampil)
        df_paged = df_table.reset_index(drop=True).iloc[start_idx:end_idx]
        nomor_urut = start_idx + 1
    else:
        df_paged = pd.DataFrame()
        total_pages = 1
        nomor_urut = 1

    # TABLE RENDER (Format sama dengan panen.py)
    st.markdown('<span class="table-wrapper-marker" style="display:none;"></span>', unsafe_allow_html=True)
    
    # Rasio Lebar Kolom
    hc_ratios = [0.5, 2.0, 1.5, 1.2, 1.2, 1.8, 1.2]
    hc = st.columns(hc_ratios)
    
    hc[0].markdown("<div class='header-text center table-header-marker'>No.</div>", unsafe_allow_html=True)        
    hc[1].markdown("<div class='header-text'>Tanggal Simulasi <span style='color:#94a3b8; font-size:16px;' class='material-symbols-rounded'>unfold_more</span></div>", unsafe_allow_html=True)
    hc[2].markdown("<div class='header-text'>Komoditas</div>", unsafe_allow_html=True)
    hc[3].markdown("<div class='header-text center'>MAPE (%) <span style='color:#94a3b8; font-size:14px; margin-left:4px;' class='material-symbols-rounded'>info</span></div>", unsafe_allow_html=True)
    hc[4].markdown("<div class='header-text center'>RMSE <span style='color:#94a3b8; font-size:14px; margin-left:4px;' class='material-symbols-rounded'>info</span></div>", unsafe_allow_html=True)
    hc[5].markdown("<div class='header-text center'>Status Persetujuan</div>", unsafe_allow_html=True)
    hc[6].markdown("<div class='header-text center'>Aksi</div>", unsafe_allow_html=True)

    if not df_paged.empty:
        jumlah_baris = len(df_paged)
        iterasi = 0 
        
        for _, row in df_paged.iterrows():
            c = st.columns(hc_ratios)
            kelas_akhir = "baris-terakhir" if iterasi == (jumlah_baris - 1) else ""
            
            status_val = row['status']
            if status_val == 'Disetujui':
                badge = '<span class="r-badge b-disetujui"><span class="material-symbols-rounded">check_circle</span> Disetujui</span>'
            elif status_val == 'Ditolak':
                badge = '<span class="r-badge b-ditolak"><span class="material-symbols-rounded">cancel</span> Ditolak</span>'
            else:
                badge = '<span class="r-badge b-menunggu"><span class="material-symbols-rounded">hourglass_empty</span> Menunggu</span>'

            c[0].markdown(f"<div class='row-text center table-row-marker {kelas_akhir}'>{nomor_urut}</div>", unsafe_allow_html=True)                
            c[1].markdown(f"<div class='row-text'>{row['tanggal']}</div>", unsafe_allow_html=True)
            c[2].markdown(f"<div class='row-text bold'>{row['komoditas']}</div>", unsafe_allow_html=True)
            c[3].markdown(f"<div class='row-text center'>{row['mape']:.2f}%</div>", unsafe_allow_html=True)
            c[4].markdown(f"<div class='row-text center'>{row['rmse']:.1f}</div>", unsafe_allow_html=True)
            c[5].markdown(f"<div class='row-text center'>{badge}</div>", unsafe_allow_html=True)

            with c[6]:
                st.markdown('<span class="btn-aksi-marker"></span>', unsafe_allow_html=True)
                if st.button("Lihat Detail", key=f"det_{row['id']}"):
                    modal_detail(row)
            
            iterasi += 1
            nomor_urut += 1
    else:
        st.markdown("<div style='padding: 20px; text-align: center; color: #64748b;'>Data riwayat tidak ditemukan.</div>", unsafe_allow_html=True)

    # --- FOOTER & KONTROL PAGINATION ---
    col_info, col_pag = st.columns([1, 1], vertical_alignment="center")
    
    with col_info:
        if total_data_tampil > 0:
            st.markdown(f'<div class="footer-info-text">Menampilkan {start_idx + 1} - {end_idx} dari {total_data_tampil} data</div>', unsafe_allow_html=True)
            
    with col_pag:
        if total_pages > 1:
            st.markdown('<span class="pagination-marker"></span>', unsafe_allow_html=True)
            
            p_cols = st.columns([1] + [1]*total_pages + [1])
            
            with p_cols[0]:
                if st.button("❮", key="prev_page", disabled=(st.session_state.page_r_prediksi == 1)):
                    st.session_state.page_r_prediksi -= 1
                    st.rerun()
            
            for idx, i in enumerate(range(1, total_pages + 1)):
                with p_cols[idx + 1]:
                    is_active = (i == st.session_state.page_r_prediksi)
                    btn_type = "primary" if is_active else "secondary"
                    if st.button(str(i), key=f"page_{i}", type=btn_type):
                        st.session_state.page_r_prediksi = i
                        st.rerun()
                        
            with p_cols[-1]:
                if st.button("❯", key="next_page", disabled=(st.session_state.page_r_prediksi == total_pages)):
                    st.session_state.page_r_prediksi += 1
                    st.rerun()