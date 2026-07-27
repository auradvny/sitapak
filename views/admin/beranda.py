# admin/beranda.py
import streamlit as st
import os
import base64
import pandas as pd
from components.styles import load_admin_beranda_css

# ==========================================
# 1. LOAD CSS KHUSUS HALAMAN INI SAJA
# ==========================================
load_admin_beranda_css()

# ==========================================
# FUNGSI BANTUAN UNTUK GAMBAR
# ==========================================
def get_image_base64(image_path):
    try:
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode('utf-8')
    except Exception:
        return ""

# ==========================================
# 2. WELCOME BANNER
# ==========================================
nama_lengkap = st.session_state.get('user_nama', "Admin Utama")
name_parts = nama_lengkap.split()
display_name = " ".join(name_parts[:2]).title() if name_parts else "Admin Utama"

logo_path = "assets/images/logo.png"
logo_base64 = get_image_base64(logo_path) if os.path.exists(logo_path) else ""

if logo_base64:
    logo_html = f'<img src="data:image/png;base64,{logo_base64}" class="welcome-img" alt="Logo SITAPAK">'
else:
    logo_html = '<svg xmlns="http://www.w3.org/2000/svg" class="welcome-img" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 8v8"/><path d="M12 12c-2 0-3-1-3-3"/><path d="M12 16c-2.5 0-4-1.5-4-3"/></svg>'

st.markdown(f"""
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
import pandas as pd
conn = st.connection('mysql', type='sql')
role_id = st.session_state.get('role_id', 0)

# Cek Data Periode
query_periode = "SELECT tahun, status_data, updated_at FROM tb_periode_publikasi WHERE is_banned = 0 ORDER BY tahun DESC LIMIT 1"
df_periode = conn.query(query_periode)

if not df_periode.empty:
    tahun_aktif = df_periode.iloc[0]['tahun']
    status_data_raw = str(df_periode.iloc[0]['status_data']).upper()
    
    # --- TRANSLASI BAHASA INDONESIA & PENYESUAIAN WARNA ---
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
# 1. Hitung total komoditas aktif (Tanaman Pangan)
query_total_komoditas = "SELECT id FROM tb_komoditas WHERE is_banned = 0 AND kategori_id = 1"
df_komoditas = conn.query(query_total_komoditas)
total_komoditas = len(df_komoditas) if not df_komoditas.empty else 6

# 2. Ambil data semua kecamatan aktif
df_kecamatan = conn.query("SELECT id, nama FROM tb_kecamatan WHERE is_banned = 0 ORDER BY nama ASC")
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
    df_panen_count = conn.query(query_panen, params={"tahun": int(tahun_aktif)})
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
    
    progress_rows_html += f"<tr><td>{idx}</td><td>{row['nama']}</td><td>{badge}</td></tr>"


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
df_akses = conn.query(query_cek_akses, params={"role_id": role_id})
user_urls = df_akses['url'].tolist() if not df_akses.empty else []

has_kelola_access = 'kelola_data-entri' in user_urls or 'kelola_data/entri' in user_urls
has_pratinjau_access = 'publikasi-pratinjau' in user_urls or 'publikasi/pratinjau' in user_urls

btn_kelola_html = '<a href="/kelola_data-entri" target="_self" class="btn-solid"><i class="fa-solid fa-table-list"></i> Kelola Semua Data</a>' if has_kelola_access else ""
btn_pratinjau_html = '<a href="/publikasi-pratinjau" target="_self" class="btn-outline">Lihat Pratinjau <i class="fa-solid fa-arrow-up-right-from-square"></i></a>' if has_pratinjau_access else ""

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
                    <tr><th>No.</th><th>Kecamatan</th><th>Status</th></tr>
                </thead>
                <tbody>
                    {progress_rows_html}
                </tbody>
            </table>
        </div>
    </div>
    <div class="dashboard-card data-card">
        <div class="card-title">
            <span>Ringkasan Produksi {tahun_aktif if tahun_aktif != 0 else "-"} <span class="{badge_class}" style="margin-left: 8px; vertical-align: middle;">{status_display}</span></span>
        </div>
        <div class="table-responsive">
            <table class="custom-table mt-3">
                <thead>
                    <tr><th>No.</th><th>Komoditas</th><th>Luas Panen(Ha)</th><th>Produksi (Ton)</th><th>Perubahan dari 2024</th></tr>
                </thead>
                <tbody>
                    <tr><td>1</td><td>Padi</td><td>41.250</td><td>1.248.700</td><td class="text-green fw-bold"><i class="fa-solid fa-arrow-up"></i> 5,3%</td></tr>
                    <tr><td>2</td><td>Jagung</td><td>12.800</td><td>642.000</td><td class="text-green fw-bold"><i class="fa-solid fa-arrow-up"></i> 3,1%</td></tr>
                    <tr><td>3</td><td>Kedelai</td><td>5.600</td><td>134.000</td><td class="text-red fw-bold"><i class="fa-solid fa-arrow-down"></i> 1,2%</td></tr>
                    <tr><td>4</td><td>Ubi Kayu</td><td>9.755</td><td>210.300</td><td class="text-green fw-bold"><i class="fa-solid fa-arrow-up"></i> 0,5%</td></tr>
                </tbody>
            </table>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# 7. BOTTOM SECTIONS
# ==========================================
col_bottom1, col_bottom2 = st.columns([1.5, 1])

with col_bottom1:
    st.markdown("""
    <div class="dashboard-card h-100">
        <div class="card-title">Hasil Analisis Terakhir <span class="title-badge">(2025 - PUBLIK)</span></div>
        <div class="analysis-grid">
            <div class="analysis-card flex-1">
                <div class="analysis-icon text-green"><i class="fa-solid fa-chart-network"></i></div>
                <div class="flex-1">
                    <div class="flex-between">
                        <span class="analysis-title">Zonasi K-Medoids</span>
                        <span class="badge-table-green">Selesai</span>
                    </div>
                    <div class="analysis-desc">3 Klaster Zona Potensi</div>
                    <div class="analysis-date">Diperbarui: 18 Juni 2025</div>
                    <a href="#" class="btn-small">Lihat Hasil</a>
                </div>
            </div>
            <div class="analysis-card flex-1">
                <div class="analysis-icon text-green"><i class="fa-solid fa-chart-line"></i></div>
                <div class="flex-1">
                    <div class="flex-between">
                        <span class="analysis-title">Prediksi ARIMA</span>
                        <span class="badge-table-green">Selesai</span>
                    </div>
                    <div class="analysis-desc">Periode: 2025 - 2027</div>
                    <div class="analysis-date">Diperbarui: 18 Juni 2025</div>
                    <a href="#" class="btn-small">Lihat Hasil</a>
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col_bottom2:
    st.markdown("""
    <div class="dashboard-card h-100">
    <div class="card-title">Hasil Analisis Terakhir <span class="{badge_class}" style="margin-left: 8px; vertical-align: middle;">{tahun_aktif if tahun_aktif != 0 else "-"} - {status_display}</span></div>
    <div class="analysis-grid">
            <li><span class="tips-icon text-green"><i class="fa-solid fa-circle-info"></i></span> <span>Pastikan data kecamatan terisi lengkap sebelum publikasi.</span></li>
            <li><span class="tips-icon text-yellow"><i class="fa-solid fa-triangle-exclamation"></i></span> <span>Status 'Draft' tidak ditampilkan di web publik.</span></li>
            <li><span class="tips-icon text-green"><i class="fa-solid fa-circle-check"></i></span> <span>Lakukan simulasi rutin untuk hasil analisis terbaru.</span></li>
        </ul>
    </div>
    """, unsafe_allow_html=True)