# admin/beranda.py
import streamlit as st
import os
import base64
import pandas as pd
from sqlalchemy import text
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
# STATUS BAR
# ==========================================
conn = st.connection('mysql', type='sql')
role_id = st.session_state.get('role_id', 0)

# Mendapatkan Tahun Aktif Berdasarkan Input Maksimal
query_thn_panen = "SELECT MAX(tahun) as max_thn FROM tb_periode_panen WHERE is_banned = 0"
query_thn_lahan = "SELECT MAX(tahun) as max_thn FROM tb_luas_lahan WHERE is_banned = 0"

df_thn_panen = conn.query(query_thn_panen, ttl=0)
df_thn_lahan = conn.query(query_thn_lahan, ttl=0)

max_panen = int(df_thn_panen.iloc[0]['max_thn']) if not df_thn_panen.empty and pd.notna(df_thn_panen.iloc[0]['max_thn']) else 0
max_lahan = int(df_thn_lahan.iloc[0]['max_thn']) if not df_thn_lahan.empty and pd.notna(df_thn_lahan.iloc[0]['max_thn']) else 0

tahun_aktif = max(max_panen, max_lahan)

if tahun_aktif > 0:
    query_update = f"""
        SELECT MAX(last_update) as max_update
        FROM (
            SELECT MAX(updated_at) as last_update FROM tb_data_panen WHERE tahun = {tahun_aktif} AND is_banned = 0
            UNION ALL
            SELECT MAX(updated_at) as last_update FROM tb_luas_lahan WHERE tahun = {tahun_aktif} AND is_banned = 0
        ) as t
    """
    df_update = conn.query(query_update, ttl=0)
    updated_at_raw = df_update.iloc[0]['max_update'] if not df_update.empty and pd.notna(df_update.iloc[0]['max_update']) else None
    
    if updated_at_raw:
        try:
            bulan_indo_dict = {1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'Mei', 6: 'Jun', 7: 'Jul', 8: 'Agu', 9: 'Sep', 10: 'Okt', 11: 'Nov', 12: 'Des'}
            updated_at_str = f"{updated_at_raw.day} {bulan_indo_dict[updated_at_raw.month]} {updated_at_raw.year}, {updated_at_raw.strftime('%H:%M')} WIB"
        except:
            updated_at_str = str(updated_at_raw)
    else:
        updated_at_str = "-"
else:
    tahun_aktif = 0
    updated_at_str = "-"

query_total_komoditas = "SELECT id FROM tb_komoditas WHERE is_banned = 0 AND kategori_id = 1"
df_komoditas = conn.query(query_total_komoditas, ttl=0)
total_komoditas = len(df_komoditas) if not df_komoditas.empty else 6

df_kecamatan = conn.query("SELECT id, nama FROM tb_kecamatan WHERE is_banned = 0 ORDER BY nama ASC", ttl=0)
total_kec = len(df_kecamatan)

if tahun_aktif != 0:
    query_progress = """
        SELECT 
            kec.id, 
            kec.nama,
            COALESCE(panen.jml_input, 0) as jml_input,
            COALESCE(lahan.status_lahan, 0) as status_lahan,
            panen.panen_update,
            lahan.lahan_update
        FROM tb_kecamatan kec
        LEFT JOIN (
            SELECT p.kecamatan_id, COUNT(DISTINCT p.komoditas_id) as jml_input, MAX(p.updated_at) as panen_update
            FROM tb_data_panen p
            JOIN tb_komoditas k ON p.komoditas_id = k.id
            JOIN tb_periode_panen pp ON p.tahun = pp.tahun
            WHERE p.tahun = :tahun 
              AND p.is_banned = 0 
              AND pp.is_banned = 0
              AND k.is_banned = 0
              AND k.kategori_id = 1
              AND p.jumlah_produksi IS NOT NULL 
              AND p.luas_panen IS NOT NULL
            GROUP BY p.kecamatan_id
        ) panen ON kec.id = panen.kecamatan_id
        LEFT JOIN (
            SELECT kecamatan_id, 1 as status_lahan, MAX(updated_at) as lahan_update
            FROM tb_luas_lahan
            WHERE tahun = :tahun 
              AND is_banned = 0
              AND sawah_irigasi IS NOT NULL
              AND sawah_tadah_hujan IS NOT NULL
              AND bksawah_tegalan_ladang IS NOT NULL
            GROUP BY kecamatan_id
        ) lahan ON kec.id = lahan.kecamatan_id
        WHERE kec.is_banned = 0
    """
    df_progress = conn.query(query_progress, params={"tahun": int(tahun_aktif)}, ttl=0)
    
    if not df_progress.empty:
        df_progress['panen_update'] = pd.to_datetime(df_progress['panen_update'])
        df_progress['lahan_update'] = pd.to_datetime(df_progress['lahan_update'])
        
        df_progress['last_update'] = df_progress[['panen_update', 'lahan_update']].max(axis=1)
    else:
        df_progress['last_update'] = pd.NaT
else:
    df_progress = df_kecamatan.copy()
    df_progress['jml_input'] = 0
    df_progress['status_lahan'] = 0
    df_progress['last_update'] = pd.NaT

# Sorting berdasarkan update terbaru staf (jika sama/kosong, urutkan berdasarkan nama A-Z)
if 'last_update' in df_progress.columns:
    df_progress = df_progress.sort_values(by=['last_update', 'nama'], ascending=[False, True], na_position='last')

kondisi_lengkap = (df_progress['jml_input'] >= total_komoditas) & (df_progress['status_lahan'] == 1)
kondisi_kosong = (df_progress['jml_input'] == 0) & (df_progress['status_lahan'] == 0)

kec_lengkap = len(df_progress[kondisi_lengkap])
kec_kosong = len(df_progress[kondisi_kosong])
kec_proses = total_kec - kec_lengkap - kec_kosong

persen_lengkap = (kec_lengkap / total_kec * 100) if total_kec > 0 else 0
persen_proses = (kec_proses / total_kec * 100) if total_kec > 0 else 0
persen_kosong = (kec_kosong / total_kec * 100) if total_kec > 0 else 0

str_persen_lengkap = f"{persen_lengkap:.2f}".replace('.', ',')
str_persen_proses = f"{persen_proses:.2f}".replace('.', ',')
str_persen_kosong = f"{persen_kosong:.2f}".replace('.', ',')

# Mengambil maksimal 5 kecamatan teratas berdasarkan yang paling baru diedit
final_table_list = df_progress.head(5).to_dict('records')

progress_rows_html = ""
for idx, row in enumerate(final_table_list, 1):
    jml = row['jml_input']
    status_lahan = row['status_lahan']
    
    if status_lahan == 1:
        teks_lahan = "<span style='font-size: 12px; color: #10b981; display: block;'>(Lahan Terisi)</span>"
    else:
        teks_lahan = "<span style='font-size: 12px; color: #ef4444; display: block;'>(Lahan Kosong)</span>"
        
    progress_str = f"{jml}/{total_komoditas} komoditas{teks_lahan}"
    
    if jml >= total_komoditas and status_lahan == 1:
        badge = '<span class="badge-table-green"><i class="fa-solid fa-check"></i> Data Lengkap</span>'
    elif jml == 0 and status_lahan == 0:
        badge = '<span class="badge-table-red"><i class="fa-solid fa-xmark"></i> Belum Input</span>'
    else:
        badge = '<span class="badge-table-yellow"><i class="fa-solid fa-triangle-exclamation"></i> Dalam Proses</span>'
    
    progress_rows_html += f"<tr><td class=\"text-center\">{idx}</td><td>{row['nama']}</td><td class=\"text-center\">{progress_str}</td><td class=\"text-center\">{badge}</td></tr>"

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
df_akses = conn.query(query_cek_akses, params={"role_id": role_id}, ttl=0)
user_urls = df_akses['url'].tolist() if not df_akses.empty else []

has_kelola_access = 'kelola_data-panen' in user_urls or 'kelola_data/panen' in user_urls
has_zonasi_access = 'analisis-zonasi' in user_urls or 'analisis/zonasi' in user_urls
has_prediksi_access = 'analisis-prediksi' in user_urls or 'analisis/prediksi' in user_urls

btn_kelola_html = '<a href="/kelola_data-panen" target="_self" class="btn-solid"><i class="fa-solid fa-table-list"></i> Kelola Semua Data</a>' if has_kelola_access else ""

if has_zonasi_access:
    action_zonasi_html = '<div class="analysis-action"><a href="/analisis-zonasi" target="_self" class="btn-small-outline">Lihat Hasil <i class="fa-solid fa-arrow-up-right-from-square"></i></a></div>'
else:
    action_zonasi_html = "" 

if has_prediksi_access:
    action_prediksi_html = '<div class="analysis-action"><a href="/analisis-prediksi" target="_self" class="btn-small-outline">Lihat Hasil <i class="fa-solid fa-arrow-up-right-from-square"></i></a></div>'
else:
    action_prediksi_html = "" 

if btn_kelola_html:
    action_buttons_html = f'<div class="status-action">{btn_kelola_html}</div>'
    status_bar_class = "status-bar"
else:
    action_buttons_html = "<!-- Tidak ada tombol aksi -->"
    status_bar_class = "status-bar no-action-btn"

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
<div class="stat-box-inner bg-card-dark-green">
<div class="stat-icon icon-dark-green"><i class="fa-solid fa-location-dot"></i></div>
<div>
<div class="stat-label">Total Kecamatan</div>
<div><span class="stat-num">{total_kec}</span> <span class="stat-desc">Kecamatan</span></div>
<div class="stat-desc desc-muted">Wilayah Kab. Banyumas</div>
</div>
</div>
<div class="stat-box-inner bg-card-green">
<div class="stat-icon icon-green"><i class="fa-solid fa-check"></i></div>
<div>
<div class="stat-label">Data Lengkap</div>
<div><span class="stat-num">{kec_lengkap}</span> <span class="stat-desc">Kecamatan</span></div>
<div class="stat-desc desc-muted"><span class="text-green fw-bold">{str_persen_lengkap}%</span> dari total</div>
</div>
</div>
<div class="stat-box-inner bg-card-yellow">
<div class="stat-icon icon-yellow"><i class="fa-solid fa-hourglass-half"></i></div>
<div>
<div class="stat-label">Dalam Proses</div>
<div><span class="stat-num">{kec_proses}</span> <span class="stat-desc">Kecamatan</span></div>
<div class="stat-desc desc-muted"><span class="text-yellow fw-bold">{str_persen_proses}%</span> dari total</div>
</div>
</div>
<div class="stat-box-inner bg-card-red">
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
# DATA TABLES
# ==========================================
ringkasan_rows_html = ""
tahun_sebelumnya_teks = "Tahun Sebelumnya"

if tahun_aktif != 0:
    tahun_sebelumnya = int(tahun_aktif) - 1
    tahun_sebelumnya_teks = str(tahun_sebelumnya)
    
    query_cek_prev = "SELECT id FROM tb_periode_panen WHERE tahun = :prev_year AND is_banned = 0"
    df_prev_check = conn.query(query_cek_prev, params={"prev_year": tahun_sebelumnya}, ttl=0)
    has_prev_year = not df_prev_check.empty

    # Ambil maksimal 6 komoditas dan urutkan A-Z berdasarkan nama komoditas
    query_komoditas_ringkasan = """
        SELECT id, nama FROM tb_komoditas 
        WHERE is_banned = 0 AND kategori_id = 1 
        ORDER BY nama ASC LIMIT 6
    """
    df_kom_ringkasan = conn.query(query_komoditas_ringkasan, ttl=0)

    query_panen_curr = """
        SELECT komoditas_id, SUM(luas_panen) as total_luas, SUM(jumlah_produksi) as total_produksi
        FROM tb_data_panen p
        JOIN tb_periode_panen pp ON p.tahun = pp.tahun
        WHERE p.tahun = :tahun AND p.is_banned = 0 AND pp.is_banned = 0
        GROUP BY komoditas_id
    """
    df_curr = conn.query(query_panen_curr, params={"tahun": int(tahun_aktif)}, ttl=0)

    if has_prev_year:
        query_panen_prev = """
            SELECT komoditas_id, SUM(jumlah_produksi) as total_produksi_prev
            FROM tb_data_panen p
            JOIN tb_periode_panen pp ON p.tahun = pp.tahun
            WHERE p.tahun = :prev_year 
              AND p.is_banned = 0 
              AND pp.is_banned = 0
              -- [BARU] Filter Apple-to-Apple: 
              -- Hanya hitung produksi 2024 dari kecamatan yang SUDAH input data di tahun berjalan
              AND p.kecamatan_id IN (
                  SELECT kecamatan_id 
                  FROM tb_data_panen 
                  WHERE tahun = :tahun_aktif 
                    AND is_banned = 0 
                    AND jumlah_produksi IS NOT NULL
              )
            GROUP BY komoditas_id
        """
        df_prev = conn.query(query_panen_prev, params={
            "prev_year": tahun_sebelumnya, 
            "tahun_aktif": int(tahun_aktif)
        }, ttl=0)
    else:
        df_prev = pd.DataFrame(columns=['komoditas_id', 'total_produksi_prev'])

    df_ringkasan = pd.merge(df_kom_ringkasan, df_curr, left_on='id', right_on='komoditas_id', how='left')
    df_ringkasan = pd.merge(df_ringkasan, df_prev, on='komoditas_id', how='left')
    
    df_ringkasan = df_ringkasan.sort_values(by='nama', ascending=True).head(6)

    for idx, row in df_ringkasan.reset_index(drop=True).iterrows():
        nama_komoditas = row['nama']
        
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

        if has_prev_year:
            prod_prev_val = row['total_produksi_prev'] if pd.notna(row['total_produksi_prev']) else 0
            
            if prod_prev_val == 0 and prod_curr_val == 0:
                perubahan_html = '<span class="text-muted fw-bold">-</span>'
            elif prod_prev_val == 0 and prod_curr_val > 0:
                perubahan_html = '<span class="text-green fw-bold"><i class="fa-solid fa-arrow-up"></i> Baru</span>'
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

        ringkasan_rows_html += f"<tr><td class=\"text-center\">{idx + 1}</td><td>{nama_komoditas}</td><td class=\"text-center\">{luas_str}</td><td class=\"text-center\">{prod_str}</td><td class=\"text-center\">{perubahan_html}</td></tr>"
else:
    ringkasan_rows_html = '<tr><td colspan="5" class="text-center text-muted">Tidak ada data tahun aktif</td></tr>'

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
<tr><th class="col-no">No.</th><th>Kecamatan</th><th class="text-center">Progress Pengisian</th><th class="text-center">Status</th></tr>
</thead>
<tbody>
{progress_rows_html}
</tbody>
</table>
</div>
</div>
<div class="dashboard-card data-card">
<div class="card-title">
<span>Ringkasan Data Panen {tahun_aktif if tahun_aktif != 0 else ""}</span>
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

bulan_indo = {1: 'Januari', 2: 'Februari', 3: 'Maret', 4: 'April', 5: 'Mei', 6: 'Juni', 
              7: 'Juli', 8: 'Agustus', 9: 'September', 10: 'Oktober', 11: 'November', 12: 'Desember'}

# --- AMBIL DATA ZONASI TERAKHIR ---
query_zonasi = """
    SELECT tahun_basis_data, jumlah_k, updated_at, status_persetujuan 
    FROM tb_simulasi_zonasi 
    WHERE is_banned = 0 
    ORDER BY created_at DESC 
    LIMIT 1
"""
df_zonasi = conn.query(query_zonasi, ttl=0)

if not df_zonasi.empty:
    tahun_basis = df_zonasi.iloc[0]['tahun_basis_data']
    jumlah_k = df_zonasi.iloc[0]['jumlah_k']
    status_persetujuan_zonasi = df_zonasi.iloc[0]['status_persetujuan']
    tgl_update = df_zonasi.iloc[0]['updated_at']
    
    try:
        tgl_update_str = f"{tgl_update.day} {bulan_indo[tgl_update.month]} {tgl_update.year}, {tgl_update.strftime('%H:%M')} WIB"
    except:
        tgl_update_str = str(tgl_update)
        
    zonasi_title_html = '<span class="analysis-title">Zonasi K-Medoids</span>'
    zonasi_desc_html = f'<div class="analysis-desc mt-1">Status: <strong>{status_persetujuan_zonasi.title()}</strong><br>Tahun Basis: {tahun_basis} | {jumlah_k} Klaster Zona Potensi</div>'
    zonasi_date_html = f'<div class="analysis-date">Diperbarui: {tgl_update_str}</div>'
    zonasi_btn_html = action_zonasi_html 
else:
    zonasi_title_html = '<span class="analysis-title">Zonasi K-Medoids</span>'
    zonasi_desc_html = '<div class="analysis-desc mt-1"><span class="text-muted"><strong>Belum Ada Data Simulasi</strong><br>Sistem belum menemukan riwayat analisis klasterisasi yang tersimpan.</span></div>'
    zonasi_date_html = ''
    zonasi_btn_html = '<div class="analysis-action mt-2"><a href="/zonasi-simulasi" target="_self" class="btn-small-outline">Simulasi K-Medoids</a></div>'

# --- AMBIL DATA PREDIKSI TERAKHIR ---
query_prediksi = """
    SELECT p.periode_prediksi, p.proyeksi_tren, p.updated_at, p.status_persetujuan, 
           p.komoditas_id, k.nama as nama_komoditas, k.is_banned as kom_banned
    FROM tb_simulasi_prediksi p
    LEFT JOIN tb_komoditas k ON p.komoditas_id = k.id
    WHERE p.is_banned = 0
    ORDER BY p.created_at DESC
    LIMIT 1
"""
df_prediksi = conn.query(query_prediksi, ttl=0)

if not df_prediksi.empty:
    periode_prediksi = df_prediksi.iloc[0]['periode_prediksi']
    proyeksi_tren = df_prediksi.iloc[0]['proyeksi_tren']
    status_persetujuan_arima = df_prediksi.iloc[0]['status_persetujuan']
    
    komoditas_id = df_prediksi.iloc[0]['komoditas_id']
    nama_komoditas_raw = df_prediksi.iloc[0]['nama_komoditas']
    kom_banned = df_prediksi.iloc[0]['kom_banned']
    
    if pd.isna(komoditas_id):
        nama_komoditas = "Agregat Total"
    elif pd.isna(nama_komoditas_raw):
        nama_komoditas = "Komoditas Tidak Ditemukan"
    elif kom_banned == 1:
        nama_komoditas = f"{nama_komoditas_raw} <span style='color: #ef4444; font-size: 11px; font-weight: 600; padding: 2px 6px; background-color: #fee2e2; border-radius: 4px; margin-left: 4px;'>Dihapus</span>"
    else:
        nama_komoditas = nama_komoditas_raw
        
    tgl_update_arima = df_prediksi.iloc[0]['updated_at']
    
    try:
        tgl_update_arima_str = f"{tgl_update_arima.day} {bulan_indo[tgl_update_arima.month]} {tgl_update_arima.year}, {tgl_update_arima.strftime('%H:%M')} WIB"
    except:
        tgl_update_arima_str = str(tgl_update_arima)
        
    arima_title_html = '<span class="analysis-title">Prediksi ARIMA</span>'
    arima_desc_html = f'<div class="analysis-desc mt-1">Status: <strong>{status_persetujuan_arima.title()}</strong><br>Periode Prediksi: {periode_prediksi} | Komoditas: {nama_komoditas} ({proyeksi_tren})</div>'
    arima_date_html = f'<div class="analysis-date">Diperbarui: {tgl_update_arima_str}</div>'
    arima_btn_html = action_prediksi_html
else:
    arima_title_html = '<span class="analysis-title">Prediksi ARIMA</span>'
    arima_desc_html = '<div class="analysis-desc mt-1"><span class="text-muted"><strong>Belum Ada Data Simulasi</strong><br>Sistem belum menemukan riwayat peramalan panen yang tersimpan.</span></div>'
    arima_date_html = ''
    arima_btn_html = '<div class="analysis-action mt-2"><a href="/prediksi-simulasi" target="_self" class="btn-small-outline">Simulasi ARIMA</a></div>'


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
{arima_title_html}
</div>
{arima_desc_html}
{arima_date_html}
{arima_btn_html}
</div>
</div>
</div>
</div>
""", unsafe_allow_html=True)

with col_bottom2:
    st.markdown("""
<div class="dashboard-card tips-card h-100">
<div class="card-title">Tips & Peringatan</div>
<div class="tips-list mt-3">
<div class="tips-item">
<div class="tips-icon text-green"><i class="fa-solid fa-circle-info"></i></div> 
<div class="tips-text">Pastikan seluruh data Panen dan Lahan telah diinput lengkap sebelum menjalankan simulasi.</div>
</div>
<div class="tips-item">
<div class="tips-icon text-orange"><i class="fa-solid fa-triangle-exclamation"></i></div> 
<div class="tips-text">Hasil analisis akan tayang di publik setelah mendapat status "Disetujui" oleh Kepala Bidang.</div>
</div>
<div class="tips-item">
<div class="tips-icon text-green-dark"><i class="fa-solid fa-circle-check"></i></div> 
<div class="tips-text">Lakukan simulasi ulang jika Anda baru saja merevisi angka panen atau lahan agar laporan tetap akurat.</div>
</div>
</div>
</div>
""", unsafe_allow_html=True)