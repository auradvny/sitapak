# admin/beranda.py
import streamlit as st
import os
import base64
import pandas as pd
from components.styles import load_admin_beranda_css

# ==========================================
# CSS
# ==========================================
load_admin_beranda_css()

def get_image_base64(image_path):
    try:
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode('utf-8')
    except Exception:
        return ""

# ==========================================
# BREADCRUMB & WELCOME BANNER
# ==========================================
import os
from sqlalchemy import text

current_filepath = os.path.abspath(__file__)

if "views" in current_filepath:
    relative_path = current_filepath.split(f"views{os.sep}")[-1].replace('.py', '')
    url_db_slash = relative_path.replace("\\", "/") 
    url_db_dash = relative_path.replace("\\", "-").replace("/", "-") 
else:
    url_db_slash = os.path.basename(__file__).replace('.py', '')
    url_db_dash = url_db_slash

menu_category = "Beranda"
page_title = "Dashboard"
page_icon = ""

try:
    conn = st.connection("mysql", type="sql")
    query_bc = text("""
        SELECT 
            m.menu, 
            sm.title, 
            sm.icon 
        FROM tb_user_sub_menu sm
        JOIN tb_user_menu m ON sm.menu_id = m.id
        WHERE (sm.url = :url1 OR sm.url = :url2 OR sm.url = :url3)
          AND sm.is_active = 1 
          AND sm.is_banned = 0
        LIMIT 1
    """)
    with conn.session as s:
        result = s.execute(query_bc, {
            "url1": url_db_slash, 
            "url2": url_db_dash,
            "url3": os.path.basename(__file__).replace('.py', '')
        }).fetchone()
        
        if result:
            menu_category = result[0] 
            page_title = result[1]    
            page_icon = result[2]     
except Exception as e:
    pass 

if page_icon and str(page_icon).strip() != "":
    icon_clean = str(page_icon).replace(":material/", "").replace(":", "").strip()
    logo_html = f'<span class="material-symbols-rounded banner-icon">{icon_clean}</span>'
else:
    logo_html = '<svg xmlns="http://www.w3.org/2000/svg" class="welcome-img" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 8v8"/><path d="M12 12c-2 0-3-1-3-3"/><path d="M12 16c-2.5 0-4-1.5-4-3"/></svg>'

nama_lengkap = st.session_state.get('user_nama', "Admin Utama")
name_parts = nama_lengkap.split()
display_name = " ".join(name_parts[:2]).title() if name_parts else "Admin Utama"

st.markdown(f"""
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0" rel="stylesheet" />

<div class="breadcrumb-container">
    <span class="bc-menu">{menu_category.title()}</span>
    <span class="bc-separator"><i class="fa-solid fa-chevron-right"></i></span>
    <span class="bc-submenu">{page_title}</span>
</div>

<div class="welcome-banner">
    <div class="welcome-logo-container">
        {logo_html}
    </div>
    <div class="welcome-text">
        <div class="welcome-title">Selamat Datang, {display_name}!</div>
        <div class="welcome-subtitle">Kelola data tanaman pangan dan pantau progres kelengkapan data wilayah Kabupaten Banyumas.</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# 3 & 4. STATUS BAR & STATS CARDS (GABUNGAN)
# ==========================================
conn = st.connection('mysql', type='sql')
role_id = st.session_state.get('role_id', 0)

# Cek Data Periode (TAMBAH TTL=0 DISINI)
query_periode = "SELECT tahun, status_data, updated_at FROM tb_periode_publikasi WHERE is_banned = 0 ORDER BY tahun DESC LIMIT 1"
df_periode = conn.query(query_periode, ttl=0)

if not df_periode.empty:
    tahun_aktif = df_periode.iloc[0]['tahun']
    status_data_raw = str(df_periode.iloc[0]['status_data']).upper()
    
    if status_data_raw == 'PUBLISHED':
        status_display = "PUBLIK"
        badge_class = "badge-publik"
    else:
        status_display = "DRAFT"
        badge_class = "badge-draft"
        
    updated_at_raw = df_periode.iloc[0]['updated_at']

    try:
        bulan_indo = {1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'Mei', 6: 'Jun', 7: 'Jul', 8: 'Agu', 9: 'Sep', 10: 'Okt', 11: 'Nov', 12: 'Des'}
        updated_at_str = f"{updated_at_raw.day} {bulan_indo[updated_at_raw.month]} {updated_at_raw.year}, {updated_at_raw.strftime('%H:%M')} WIB"
    except:
        updated_at_str = str(updated_at_raw)
else:
    tahun_aktif, status_display, updated_at_str, badge_class = 0, "KOSONG", "-", "badge-draft"

# --- LOGIKA PENGAMBILAN DATA KELENGKAPAN ---
# 1. Hitung total komoditas aktif (Tanaman Pangan) - (TAMBAH TTL=0 DISINI)
query_total_komoditas = "SELECT id FROM tb_komoditas WHERE is_banned = 0 AND kategori_id = 1"
df_komoditas = conn.query(query_total_komoditas, ttl=0)
total_komoditas = len(df_komoditas) if not df_komoditas.empty else 6

# 2. Ambil data semua kecamatan aktif - (TAMBAH TTL=0 DISINI)
df_kecamatan = conn.query("SELECT id, nama FROM tb_kecamatan WHERE is_banned = 0 ORDER BY nama ASC", ttl=0)
total_kec = len(df_kecamatan)

# 3. Hitung jumlah input per kecamatan & ambil Waktu Update Terakhir
if tahun_aktif != 0:
    query_panen = """
        SELECT p.kecamatan_id, COUNT(DISTINCT p.komoditas_id) as jml_input, MAX(p.updated_at) as last_update
        FROM tb_data_panen p
        JOIN tb_komoditas k ON p.komoditas_id = k.id
        WHERE p.tahun = :tahun 
          AND p.is_banned = 0 
          AND k.kategori_id = 1
          AND p.jumlah_produksi IS NOT NULL 
          AND p.luas_panen IS NOT NULL
        GROUP BY p.kecamatan_id
    """
    # (TAMBAH TTL=0 DISINI)
    df_panen_count = conn.query(query_panen, params={"tahun": int(tahun_aktif)}, ttl=0)
else:
    df_panen_count = pd.DataFrame(columns=['kecamatan_id', 'jml_input', 'last_update'])

df_progress = pd.merge(df_kecamatan, df_panen_count, left_on='id', right_on='kecamatan_id', how='left')
df_progress['jml_input'] = df_progress['jml_input'].fillna(0).astype(int)

# Urutkan berdasarkan update terbaru (terbaru di atas, kecamatan belum input di bawah)
if 'last_update' in df_progress.columns:
    df_progress = df_progress.sort_values(by='last_update', ascending=False, na_position='last')

# Hitung metrik persentase
kec_lengkap = len(df_progress[df_progress['jml_input'] >= total_komoditas])
kec_kosong = len(df_progress[df_progress['jml_input'] == 0])
kec_proses = total_kec - kec_lengkap - kec_kosong

persen_lengkap = (kec_lengkap / total_kec * 100) if total_kec > 0 else 0
persen_proses = (kec_proses / total_kec * 100) if total_kec > 0 else 0
persen_kosong = (kec_kosong / total_kec * 100) if total_kec > 0 else 0

str_persen_lengkap = f"{persen_lengkap:.2f}".replace('.', ',')
str_persen_proses = f"{persen_proses:.2f}".replace('.', ',')
str_persen_kosong = f"{persen_kosong:.2f}".replace('.', ',')

# =======================================================
# LOGIKA TABEL DINAMIS (MAKSIMAL 5 DATA CAMPURAN)
# =======================================================
# Pisahkan data ke dalam kategori
list_lengkap = df_progress[df_progress['jml_input'] >= total_komoditas].to_dict('records')
list_proses = df_progress[(df_progress['jml_input'] > 0) & (df_progress['jml_input'] < total_komoditas)].to_dict('records')
list_kosong = df_progress[df_progress['jml_input'] == 0].to_dict('records')

final_table_list = []
# a) Maksimal 3 data pertama ambil dari yang Lengkap
final_table_list.extend(list_lengkap[:3])

# b) Data ke-4 diprioritaskan Tidak Lengkap (Proses), jika kosong pakai Belum Input
if list_proses:
    final_table_list.append(list_proses.pop(0))
elif list_kosong:
    final_table_list.append(list_kosong.pop(0))

# c) Data ke-5 diprioritaskan Belum Input
if list_kosong:
    final_table_list.append(list_kosong.pop(0))

# d) Jika masih kurang dari 5 baris (misal semuanya Lengkap), lengkapi dari sisa yang ada
used_ids = [x['id'] for x in final_table_list]
remaining = [x for x in (list_lengkap + list_proses + list_kosong) if x['id'] not in used_ids]

while len(final_table_list) < 5 and remaining:
    final_table_list.append(remaining.pop(0))

# Generate HTML baris tabel
progress_rows_html = ""
for idx, row in enumerate(final_table_list, 1):
    jml = row['jml_input']
    if jml >= total_komoditas:
        badge = '<span class="badge-table-green"><i class="fa-solid fa-check"></i> Lengkap</span>'
    elif jml > 0:
        badge = '<span class="badge-table-yellow"><i class="fa-solid fa-triangle-exclamation"></i> Tidak Lengkap</span>'
    else:
        badge = '<span class="badge-table-red"><i class="fa-solid fa-xmark"></i> Belum Input</span>'
    
    # Tambahkan class="text-center" ke kolom No dan Status agar seimbang dengan Headernya
    progress_rows_html += f"<tr><td class=\"text-center\">{idx}</td><td>{row['nama']}</td><td class=\"text-center\">{badge}</td></tr>"


# Cek Akses (Kelola Data & Pratinjau)
query_cek_akses = """
    SELECT sm.url 
    FROM tb_user_access_menu am
    JOIN tb_user_menu m ON am.menu_id = m.id
    JOIN tb_user_sub_menu sm ON m.id = sm.menu_id
    WHERE am.role_id = :role_id 
      AND am.is_banned = 0 
      AND m.is_banned = 0 
      AND sm.is_banned = 0 
      AND sm.is_active = 1
"""
# (TAMBAH TTL=0 DISINI JUGA BIAR MENU AKSES REALTIME JIKA ADA PERUBAHAN HAK AKSES)
df_akses = conn.query(query_cek_akses, params={"role_id": role_id}, ttl=0)
user_urls = df_akses['url'].tolist() if not df_akses.empty else []

has_kelola_access = 'kelola_data-panen' in user_urls or 'kelola_data/panen' in user_urls
has_pratinjau_access = 'publikasi-pratinjau' in user_urls or 'publikasi/pratinjau' in user_urls

# --- TAMBAHKAN PENGECEKAN AKSES ANALISIS DI SINI ---
has_zonasi_access = 'analisis-zonasi' in user_urls or 'analisis/zonasi' in user_urls
has_prediksi_access = 'analisis-prediksi' in user_urls or 'analisis/prediksi' in user_urls

btn_kelola_html = '<a href="/kelola_data-panen" target="_self" class="btn-solid"><i class="fa-solid fa-table-list"></i> Kelola Semua Data</a>' if has_kelola_access else ""
btn_pratinjau_html = '<a href="/publikasi-pratinjau" target="_self" class="btn-outline">Lihat Pratinjau <i class="fa-solid fa-arrow-up-right-from-square"></i></a>' if has_pratinjau_access else ""

# --- TAMBAHKAN PEMBUATAN TOMBOL ANALISIS DI SINI ---
# Pastikan menggunakan format SATU BARIS (single-line string)
if has_zonasi_access:
    action_zonasi_html = '<div class="analysis-action"><a href="/analisis-zonasi" target="_self" class="btn-small-outline">Lihat Hasil <i class="fa-solid fa-arrow-up-right-from-square"></i></a></div>'
else:
    action_zonasi_html = "" 

if has_prediksi_access:
    action_prediksi_html = '<div class="analysis-action"><a href="/analisis-prediksi" target="_self" class="btn-small-outline">Lihat Hasil <i class="fa-solid fa-arrow-up-right-from-square"></i></a></div>'
else:
    action_prediksi_html = "" 

if btn_kelola_html or btn_pratinjau_html:
    action_buttons_html = f'<div class="status-action">{btn_kelola_html}{btn_pratinjau_html}</div>'
    status_bar_class = "status-bar"
else:
    action_buttons_html = "<!-- Tidak ada tombol aksi -->"
    status_bar_class = "status-bar no-action-btn"

# RENDER SATU KOTAK BESAR (Status Bar + Stats Cards)
st.markdown(f"""
<div class="dashboard-card">
    <div class="{status_bar_class}">
        <div class="status-item">
            <div class="status-icon"><i class="fa-regular fa-calendar-days"></i></div>
            <div>
                <div class="status-text-label">Tahun Aktif</div>
                <div class="status-text-val">{tahun_aktif if tahun_aktif != 0 else "-"}</div>
            </div>
        </div>
        <div class="status-divider"></div>
        <div class="status-item">
            <div class="status-icon"><i class="fa-regular fa-file-lines"></i></div>
            <div>
                <div class="status-text-label">Status Data</div>
                <div class="status-text-val"><span class="{badge_class}">{status_display}</span></div>
            </div>
        </div>
        <div class="status-divider"></div>
        <div class="status-item">
            <div class="status-icon"><i class="fa-regular fa-clock"></i></div>
            <div>
                <div class="status-text-label">Terakhir Diperbarui</div>
                <div class="status-text-val">{updated_at_str}</div>
            </div>
        </div>
        {action_buttons_html}
    </div>
    <div class="status-stats-divider"></div>
    <div class="stats-inner-grid">
        <div class="stat-box-inner">
            <div class="stat-icon icon-dark-green"><i class="fa-solid fa-location-dot"></i></div>
            <div>
                <div class="stat-label">Total Kecamatan</div>
                <div><span class="stat-num">{total_kec}</span> <span class="stat-desc">Kecamatan</span></div>
                <div class="stat-desc desc-muted">Wilayah Kab. Banyumas</div>
            </div>
        </div>
        <div class="stat-box-inner">
            <div class="stat-icon icon-green"><i class="fa-solid fa-check"></i></div>
            <div>
                <div class="stat-label">Data Lengkap</div>
                <div><span class="stat-num">{kec_lengkap}</span> <span class="stat-desc">Kecamatan</span></div>
                <div class="stat-desc desc-muted"><span class="text-green fw-bold">{str_persen_lengkap}%</span> dari total</div>
            </div>
        </div>
        <div class="stat-box-inner">
            <div class="stat-icon icon-yellow"><i class="fa-solid fa-hourglass-half"></i></div>
            <div>
                <div class="stat-label">Dalam Proses</div>
                <div><span class="stat-num">{kec_proses}</span> <span class="stat-desc">Kecamatan</span></div>
                <div class="stat-desc desc-muted"><span class="text-yellow fw-bold">{str_persen_proses}%</span> dari total</div>
            </div>
        </div>
        <div class="stat-box-inner">
            <div class="stat-icon icon-red"><i class="fa-solid fa-exclamation"></i></div>
            <div>
                <div class="stat-label">Belum Input</div>
                <div><span class="stat-num">{kec_kosong}</span> <span class="stat-desc">Kecamatan</span></div>
                <div class="stat-desc desc-muted"><span class="text-red fw-bold">{str_persen_kosong}%</span> dari total</div>
            </div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# 5. DATA TABLES
# ==========================================

# ---------------------------------------------------------
# A. LOGIKA UNTUK TABEL RINGKASAN PRODUKSI
# ---------------------------------------------------------
ringkasan_rows_html = ""
tahun_sebelumnya_teks = "Tahun Sebelumnya"

if tahun_aktif != 0:
    tahun_sebelumnya = int(tahun_aktif) - 1
    tahun_sebelumnya_teks = str(tahun_sebelumnya)
    
    # 1. Cek apakah tahun sebelumnya ada dan tidak di-banned di periode publikasi
    query_cek_prev = "SELECT id FROM tb_periode_publikasi WHERE tahun = :prev_year AND is_banned = 0"
    df_prev_check = conn.query(query_cek_prev, params={"prev_year": tahun_sebelumnya}, ttl=0) # (TAMBAH TTL=0)
    has_prev_year = not df_prev_check.empty

    # 2. Ambil maksimal 6 Komoditas (Kategori 1 / Tanaman Pangan), urut Abjad A-Z
    query_komoditas_ringkasan = """
        SELECT id, nama FROM tb_komoditas 
        WHERE is_banned = 0 AND kategori_id = 1 
        ORDER BY nama ASC LIMIT 6
    """
    df_kom_ringkasan = conn.query(query_komoditas_ringkasan, ttl=0) # (TAMBAH TTL=0)

    # 3. Ambil Total Data Panen Tahun Aktif
    query_panen_curr = """
        SELECT komoditas_id, SUM(luas_panen) as total_luas, SUM(jumlah_produksi) as total_produksi
        FROM tb_data_panen
        WHERE tahun = :tahun AND is_banned = 0
        GROUP BY komoditas_id
    """
    df_curr = conn.query(query_panen_curr, params={"tahun": int(tahun_aktif)}, ttl=0) # (TAMBAH TTL=0)

    # 4. Ambil Total Produksi Tahun Sebelumnya (Jika Valid)
    if has_prev_year:
        query_panen_prev = """
            SELECT komoditas_id, SUM(jumlah_produksi) as total_produksi_prev
            FROM tb_data_panen
            WHERE tahun = :prev_year AND is_banned = 0
            GROUP BY komoditas_id
        """
        df_prev = conn.query(query_panen_prev, params={"prev_year": tahun_sebelumnya}, ttl=0) # (TAMBAH TTL=0)
    else:
        df_prev = pd.DataFrame(columns=['komoditas_id', 'total_produksi_prev'])

    # 5. Gabungkan Data (Merge)
    df_ringkasan = pd.merge(df_kom_ringkasan, df_curr, left_on='id', right_on='komoditas_id', how='left')
    df_ringkasan = pd.merge(df_ringkasan, df_prev, on='komoditas_id', how='left')

    # 6. Looping untuk membuat baris HTML tabel ringkasan
    for idx, row in df_ringkasan.iterrows():
        nama_komoditas = row['nama']
        
        # Cek dan Format Nilai Null menjadi "-"
        if pd.isna(row['total_luas']) or row['total_luas'] == 0:
            luas_str = "-"
        else:
            luas_str = "{:,.0f}".format(row['total_luas']).replace(',', '.')
            
        if pd.isna(row['total_produksi']) or row['total_produksi'] == 0:
            prod_str = "-"
            prod_curr_val = 0
        else:
            prod_str = "{:,.0f}".format(row['total_produksi']).replace(',', '.')
            prod_curr_val = row['total_produksi']

        # Hitung Persentase Perubahan
        if has_prev_year:
            prod_prev_val = row['total_produksi_prev'] if pd.notna(row['total_produksi_prev']) else 0
            
            if prod_prev_val == 0 and prod_curr_val == 0:
                perubahan_html = '<span class="text-muted fw-bold">-</span>'
            elif prod_prev_val == 0 and prod_curr_val > 0:
                perubahan_html = '<span class="text-green fw-bold"><i class="fa-solid fa-arrow-up"></i> 100%</span>'
            else:
                pct = ((prod_curr_val - prod_prev_val) / prod_prev_val) * 100
                str_pct = f"{abs(pct):.1f}".replace('.', ',') + "%"
                
                if pct > 0:
                    perubahan_html = f'<span class="text-green fw-bold"><i class="fa-solid fa-arrow-up"></i> {str_pct}</span>'
                elif pct < 0:
                    perubahan_html = f'<span class="text-red fw-bold"><i class="fa-solid fa-arrow-down"></i> {str_pct}</span>'
                else:
                    perubahan_html = '<span class="text-muted fw-bold">- 0%</span>'
        else:
            perubahan_html = '<span class="text-muted-italic">Data pembanding tidak ada</span>'

        # Tambahkan class="text-center" ke kolom No, Luas, Produksi, dan Perubahan
        ringkasan_rows_html += f"<tr><td class=\"text-center\">{idx + 1}</td><td>{nama_komoditas}</td><td class=\"text-center\">{luas_str}</td><td class=\"text-center\">{prod_str}</td><td class=\"text-center\">{perubahan_html}</td></tr>"
else:
    ringkasan_rows_html = '<tr><td colspan="5" class="text-center text-muted">Tidak ada data tahun aktif</td></tr>'

# ---------------------------------------------------------
# RENDER HTML DATA TABLES
# ---------------------------------------------------------
st.markdown(f"""
<div class="data-tables-grid">
    <div class="dashboard-card data-card">
        <div class="card-title">
            <span>Progress Kelengkapan Data Tahun {tahun_aktif if tahun_aktif != 0 else "-"}</span>
        </div>
        <div class="progress-val">{str_persen_lengkap}%</div>
        <div class="progress-wrapper">
            <div class="progress-info">{kec_lengkap} dari {total_kec} Kecamatan</div>
            <div class="progress-container">
                <div class="progress-bar" style="width: {persen_lengkap}%;"></div>
            </div>
        </div>
        <div class="table-responsive">
            <table class="custom-table mt-3">
                <thead>
                    <tr><th class="col-no">No.</th><th>Kecamatan</th><th>Status</th></tr>
                </thead>
                <tbody>
                    {progress_rows_html}
                </tbody>
            </table>
        </div>
    </div>
    <div class="dashboard-card data-card">
        <div class="card-title">
            <span>Ringkasan Produksi {tahun_aktif if tahun_aktif != 0 else "-"} <span class="{badge_class} badge-title-margin">{status_display}</span></span>
        </div>
        <div class="table-responsive">
            <table class="custom-table mt-3">
                <thead>
                    <tr><th class="col-no">No.</th><th>Komoditas</th><th>Luas Panen (Ha)</th><th>Produksi (Ton)</th><th>Perubahan dari {tahun_sebelumnya_teks}</th></tr>
                </thead>
                <tbody>
                    {ringkasan_rows_html}
                </tbody>
            </table>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# BOTTOM SECTIONS
# ==========================================

# --- AMBIL DATA SIMULASI ZONASI TERBARU (YANG DISETUJUI) ---
query_zonasi = """
    SELECT jumlah_k, updated_at 
    FROM tb_simulasi_zonasi 
    WHERE status_persetujuan = 'Disetujui' AND is_banned = 0 
    ORDER BY updated_at DESC 
    LIMIT 1
"""
df_zonasi = conn.query(query_zonasi, ttl=0)

if not df_zonasi.empty:
    jumlah_k = df_zonasi.iloc[0]['jumlah_k']
    tgl_update = df_zonasi.iloc[0]['updated_at']
    
    try:
        bulan_indo = {1: 'Januari', 2: 'Februari', 3: 'Maret', 4: 'April', 5: 'Mei', 6: 'Juni', 
                      7: 'Juli', 8: 'Agustus', 9: 'September', 10: 'Oktober', 11: 'November', 12: 'Desember'}
        tgl_update_str = f"{tgl_update.day} {bulan_indo[tgl_update.month]} {tgl_update.year}, {tgl_update.strftime('%H:%M')} WIB"
    except:
        tgl_update_str = str(tgl_update)
        
    zonasi_title_html = '<span class="analysis-title">Zonasi K-Medoids</span>'
    zonasi_desc_html = f'<div class="analysis-desc">{jumlah_k} Klaster Zona Potensi</div>'
    zonasi_date_html = f'<div class="analysis-date">Diperbarui: {tgl_update_str}</div>'
    
    # Gunakan tombol "Lihat Hasil" yang sudah dibuat berdasarkan hak akses di atas
    zonasi_btn_html = action_zonasi_html 
else:
    # Tampilan jika kosong / belum ada yang disetujui
    zonasi_title_html = '<span class="analysis-title">Zonasi K-Medoids</span>'
    zonasi_desc_html = '<div class="analysis-desc mt-1"><span class="text-muted"><strong>Belum Ada Data Simulasi</strong><br>Sistem belum menemukan riwayat analisis klasterisasi yang disetujui.</span></div>'
    zonasi_date_html = ''
    zonasi_btn_html = '<div class="analysis-action mt-2"><a href="/zonasi-simulasi" target="_self" class="btn-small-outline">Simulasi K-Medoids</a></div>'

col_bottom1, col_bottom2 = st.columns([1.7, 1])

col_bottom1, col_bottom2 = st.columns([1.7, 1])

with col_bottom1:
    st.markdown(f"""
<div class="dashboard-card h-100">
<div class="card-title">Hasil Analisis Terakhir</div>
<div class="analysis-grid mt-3">
<div class="analysis-card flex-1">
<div class="analysis-icon"><i class="fa-solid fa-circle-nodes"></i></div>
<div class="analysis-content flex-1">
<div class="analysis-header flex-between">
{zonasi_title_html}
</div>
{zonasi_desc_html}
{zonasi_date_html}
{zonasi_btn_html}
</div>
</div>
<div class="analysis-card flex-1">
<div class="analysis-icon"><i class="fa-solid fa-chart-line"></i></div>
<div class="analysis-content flex-1">
<div class="analysis-header flex-between">
<span class="analysis-title">Prediksi ARIMA</span>
</div>
<div class="analysis-desc">Periode Prediksi: 2025 - 2027</div>
<div class="analysis-date">Diperbarui: 18 Juni 2025, 11:20 WIB</div>
{action_prediksi_html}
</div>
</div>
</div>
</div>
""", unsafe_allow_html=True)

with col_bottom2:
    st.markdown("""
<div class="dashboard-card tips-card h-100">
<div class="card-title">Tips & Peringatan</div>
<ul class="tips-list mt-3">
<li>
<div class="tips-icon text-green"><i class="fa-solid fa-circle-info"></i></div> 
<div class="tips-text">Pastikan semua data kecamatan terisi dengan lengkap sebelum publikasi.</div>
</li>
<li>
<div class="tips-icon text-orange"><i class="fa-solid fa-triangle-exclamation"></i></div> 
<div class="tips-text">Data dengan status "Draft" tidak akan ditampilkan di website publik.</div>
</li>
<li>
<div class="tips-icon text-green-dark"><i class="fa-solid fa-circle-check"></i></div> 
<div class="tips-text">Lakukan simulasi secara berkala untuk mendapatkan hasil analisis terbaru.</div>
</li>
</ul>
</div>
""", unsafe_allow_html=True)