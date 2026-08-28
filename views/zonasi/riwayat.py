import streamlit as st
import pandas as pd
import os
from sqlalchemy import text
from datetime import datetime

# Asumsikan Anda sudah mengimpor fungsi load_zonasi_riwayat_css dari styles.py
try:
    from components.styles import load_zonasi_riwayat_css
except:
    # Fallback jika path import berbeda
    pass 

# ==========================================
# CSS
# ==========================================
try:
    load_zonasi_riwayat_css()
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
<div class="welcome-subtitle">Daftar simulasi K-Medoids yang telah dijalankan beserta status persetujuannya.</div>
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# MOCKUP DATA (Sesuai Gambar)
# ==========================================
# Ganti block ini dengan fetch dari Database asli Anda
data_mockup = [
    {"id": 1, "tanggal": "28 Agt 2026, 09:15", "k": 4, "silhouette": 0.412, "dbi": 0.290, "status": "Disetujui"},
    {"id": 2, "tanggal": "25 Agt 2026, 14:30", "k": 3, "silhouette": 0.349, "dbi": 0.328, "status": "Menunggu"},
    {"id": 3, "tanggal": "21 Agt 2026, 10:45", "k": 2, "silhouette": 0.280, "dbi": 0.450, "status": "Ditolak", "catatan": "Tolong jalankan ulang. Pembagian Cluster 2 terlalu mendominasi. Coba gunakan k=4 agar pemerataan distribusi lebih seimbang di seluruh 27 kecamatan.", "tgl_tolak": "26 Agt 2026"},
    {"id": 4, "tanggal": "18 Agt 2026, 16:20", "k": 3, "silhouette": 0.360, "dbi": 0.315, "status": "Disetujui"},
    {"id": 5, "tanggal": "15 Agt 2026, 11:05", "k": 4, "silhouette": 0.398, "dbi": 0.301, "status": "Disetujui"},
    {"id": 6, "tanggal": "12 Agt 2026, 08:40", "k": 3, "silhouette": 0.331, "dbi": 0.352, "status": "Menunggu"},
    {"id": 7, "tanggal": "10 Agt 2026, 13:22", "k": 2, "silhouette": 0.245, "dbi": 0.512, "status": "Ditolak", "catatan": "Nilai evaluasi kurang baik.", "tgl_tolak": "11 Agt 2026"},
    {"id": 8, "tanggal": "08 Agt 2026, 15:10", "k": 3, "silhouette": 0.372, "dbi": 0.298, "status": "Disetujui"},
    {"id": 9, "tanggal": "05 Agt 2026, 09:55", "k": 4, "silhouette": 0.421, "dbi": 0.272, "status": "Disetujui"},
    {"id": 10, "tanggal": "01 Agt 2026, 10:30", "k": 3, "silhouette": 0.309, "dbi": 0.361, "status": "Menunggu"},
]
df_riwayat = pd.DataFrame(data_mockup)


# ==========================================
# STATISTIC CARDS
# ==========================================
# Menghitung statistik berdasarkan mock data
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
@st.dialog("Detail Simulasi Zonasi", width="large")
def modal_detail(row_data):
    st.markdown('<span class="hide-dialog-header"></span>', unsafe_allow_html=True)
    
    # Header Status Badge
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
            <div class="mh-icon"><span class="material-symbols-rounded">calendar_month</span></div>
            <div class="mh-text">
                <div class="mh-title">Detail Simulasi</div>
                <div class="mh-date">{row_data['tanggal']}</div>
                <div class="mh-subtitle">Model: k = {row_data['k']} &nbsp; • &nbsp; Dibuat: {row_data['tanggal']}</div>
            </div>
        </div>
        <div class="mh-right">
            <span class="r-badge {badge_class}"><span class="material-symbols-rounded">{icon_status}</span> {row_data['status']}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # REJECTION ALERT (Jika ditolak)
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

    # A. EVALUASI ALGORITMA
    st.markdown('<div class="section-title">A. Evaluasi Algoritma</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="eval-container">
        <div class="eval-card">
            <div class="ec-icon ei-green"><span class="material-symbols-rounded">show_chart</span></div>
            <div class="ec-content">
                <div class="ec-title">Silhouette Score</div>
                <div class="ec-val-row">
                    <span class="ec-value">{row_data['silhouette']:.3f}</span>
                    <span class="ec-badge eb-green">Kualitas Klaster</span>
                </div>
                <div class="ec-desc">Semakin mendekati 1, semakin baik</div>
            </div>
        </div>
        <div class="eval-card">
            <div class="ec-icon ei-blue"><span class="material-symbols-rounded">pie_chart</span></div>
            <div class="ec-content">
                <div class="ec-title">Davies-Bouldin Index (DBI)</div>
                <div class="ec-val-row">
                    <span class="ec-value">{row_data['dbi']:.3f}</span>
                    <span class="ec-badge eb-blue">Tingkat Pemisahan</span>
                </div>
                <div class="ec-desc">Semakin mendekati 0, semakin baik</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # B. RINGKASAN ANGGOTA KLASTER
    st.markdown('<div class="section-title">B. Ringkasan Anggota Klaster</div>', unsafe_allow_html=True)
    
    # Mockup Data Tabel Klaster
    st.markdown("""
    <table class="table-ringkasan">
        <thead>
            <tr>
                <th>Klaster</th>
                <th>Jumlah Kecamatan</th>
                <th>Persentase</th>
                <th>Kecamatan (Contoh)</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td><span class="dot-k d-hijau"></span> Klaster 1 (Tinggi)</td>
                <td>6 Kecamatan</td>
                <td>22.22%</td>
                <td>Ajibarang, Gumelar, Purwokerto Barat, Sokaraja, Baturraden, Kembaran</td>
            </tr>
            <tr>
                <td><span class="dot-k d-biru"></span> Klaster 2 (Sedang)</td>
                <td>16 Kecamatan</td>
                <td>59.26%</td>
                <td>Purwokerto Timur, Purwokerto Selatan, Sumbang, Kalibagor, Banyumas, Pekuncen, Cilongok, ...</td>
            </tr>
            <tr>
                <td><span class="dot-k d-oranye"></span> Klaster 3 (Rendah)</td>
                <td>5 Kecamatan</td>
                <td>18.52%</td>
                <td>Lumbir, Wangon, Jatilawang, Rawalo, Somagede</td>
            </tr>
        </tbody>
        <tfoot>
            <tr>
                <td>Total</td>
                <td>27 Kecamatan</td>
                <td>100%</td>
                <td>—</td>
            </tr>
        </tfoot>
    </table>
    """, unsafe_allow_html=True)

    # FOOTER BUTTONS
    st.markdown('<div style="margin-top: 25px;"></div>', unsafe_allow_html=True)
    c_btn1, c_btn_space, c_btn2 = st.columns([2, 5, 2])
    with c_btn1:
        st.markdown('<span class="btn-dl-marker"></span>', unsafe_allow_html=True)
        st.button("Unduh Ringkasan (PDF)", icon=":material/download:", use_container_width=True)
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
        search_q = st.text_input("Cari", placeholder="Cari tanggal simulasi...", label_visibility="collapsed")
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

    # Filter by Search (Mockup logic)
    df_table = df_riwayat.copy()
    if search_q:
        df_table = df_table[df_table['tanggal'].str.contains(search_q, case=False)]

    # Pagination Logic
    pageSize = 10  
    total_data_tampil = len(df_table)
    if total_data_tampil > 0:
        import math
        total_pages = math.ceil(total_data_tampil / pageSize)
        if "page_r_zonasi" not in st.session_state: st.session_state.page_r_zonasi = 1
        if st.session_state.page_r_zonasi > total_pages: st.session_state.page_r_zonasi = 1
            
        start_idx = (st.session_state.page_r_zonasi - 1) * pageSize
        end_idx = min(start_idx + pageSize, total_data_tampil)
        df_paged = df_table.reset_index(drop=True).iloc[start_idx:end_idx]
        nomor_urut = start_idx + 1
    else:
        df_paged = pd.DataFrame()
        total_pages = 1
        nomor_urut = 1

    # TABLE RENDER
    st.markdown('<span class="table-wrapper-marker" style="display:none;"></span>', unsafe_allow_html=True)
    
    # Rasio Lebar Kolom
    hc_ratios = [0.5, 2.2, 1, 1.5, 1.8, 1.5, 1.2]
    hc = st.columns(hc_ratios)
    
    hc[0].markdown("<div class='header-text center table-header-marker'>No.</div>", unsafe_allow_html=True)        
    hc[1].markdown("<div class='header-text'>Tanggal Simulasi <span style='color:#94a3b8; font-size:16px;' class='material-symbols-rounded'>unfold_more</span></div>", unsafe_allow_html=True)
    hc[2].markdown("<div class='header-text center'>Model (k)</div>", unsafe_allow_html=True)
    hc[3].markdown("<div class='header-text center'>Silhouette Score <span style='color:#94a3b8; font-size:14px; margin-left:4px;' class='material-symbols-rounded'>info</span></div>", unsafe_allow_html=True)
    hc[4].markdown("<div class='header-text center'>Davies-Bouldin Index (DBI) <span style='color:#94a3b8; font-size:14px; margin-left:4px;' class='material-symbols-rounded'>info</span></div>", unsafe_allow_html=True)
    hc[5].markdown("<div class='header-text center'>Status Persetujuan</div>", unsafe_allow_html=True)
    hc[6].markdown("<div class='header-text center'>Aksi</div>", unsafe_allow_html=True)

    if not df_paged.empty:
        jumlah_baris = len(df_paged)
        iterasi = 0 
        
        for _, row in df_paged.iterrows():
            c = st.columns(hc_ratios)
            kelas_akhir = "baris-terakhir" if iterasi == (jumlah_baris - 1) else ""
            
            # Badge Status Table
            status_val = row['status']
            if status_val == 'Disetujui':
                badge = '<span class="r-badge b-disetujui"><span class="material-symbols-rounded">check_circle</span> Disetujui</span>'
            elif status_val == 'Ditolak':
                badge = '<span class="r-badge b-ditolak"><span class="material-symbols-rounded">cancel</span> Ditolak</span>'
            else:
                badge = '<span class="r-badge b-menunggu"><span class="material-symbols-rounded">hourglass_empty</span> Menunggu</span>'

            c[0].markdown(f"<div class='row-text center table-row-marker {kelas_akhir}'>{nomor_urut}</div>", unsafe_allow_html=True)                
            c[1].markdown(f"<div class='row-text'>{row['tanggal']}</div>", unsafe_allow_html=True)
            c[2].markdown(f"<div class='row-text center'>k = {row['k']}</div>", unsafe_allow_html=True)
            c[3].markdown(f"<div class='row-text center'>{row['silhouette']:.3f}</div>", unsafe_allow_html=True)
            c[4].markdown(f"<div class='row-text center'>{row['dbi']:.3f}</div>", unsafe_allow_html=True)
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
                if st.button("❮", key="prev_page", disabled=(st.session_state.page_r_zonasi == 1)):
                    st.session_state.page_r_zonasi -= 1
                    st.rerun()
            
            for idx, i in enumerate(range(1, total_pages + 1)):
                with p_cols[idx + 1]:
                    is_active = (i == st.session_state.page_r_zonasi)
                    btn_type = "primary" if is_active else "secondary"
                    if st.button(str(i), key=f"page_{i}", type=btn_type):
                        st.session_state.page_r_zonasi = i
                        st.rerun()
                        
            with p_cols[-1]:
                if st.button("❯", key="next_page", disabled=(st.session_state.page_r_zonasi == total_pages)):
                    st.session_state.page_r_zonasi += 1
                    st.rerun()