# admin/beranda.py
import streamlit as st
import os       # Pastikan ini di-import
import base64   # Pastikan ini di-import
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

# Ambil Logo
logo_path = "assets/images/logo.png"
logo_base64 = get_image_base64(logo_path) if os.path.exists(logo_path) else ""

if logo_base64:
    logo_html = f'<img src="data:image/png;base64,{logo_base64}" class="welcome-img" alt="Logo SITAPAK">'
else:
    # Fallback SVG jika gambar tidak ditemukan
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
# 3. STATUS BAR 
# ==========================================
# Inisialisasi koneksi database
conn = st.connection('mysql', type='sql')
role_id = st.session_state.get('role_id', 0)

# -----------------------------------------------------
# A. AMBIL DATA PERIODE PUBLIKASI (Tahun Terbaru)
# -----------------------------------------------------
query_periode = """
    SELECT tahun, status_data, updated_at 
    FROM tb_periode_publikasi 
    WHERE is_banned = 0 
    ORDER BY tahun DESC 
    LIMIT 1
"""
df_periode = conn.query(query_periode)

# Proses data jika ditemukan
if not df_periode.empty:
    tahun_aktif = df_periode.iloc[0]['tahun']
    status_data = str(df_periode.iloc[0]['status_data']).upper()
    updated_at_raw = df_periode.iloc[0]['updated_at']
    
    # Format class CSS untuk Badge Status
    badge_class = "badge-draft" if status_data == 'DRAFT' else "badge-table-green"
    
    # Format Tanggal ke format Indonesia (Contoh: 18 Juni 2025, 14:30 WIB)
    try:
        bulan_indo = {
            1: 'Januari', 2: 'Februari', 3: 'Maret', 4: 'April', 5: 'Mei', 6: 'Juni',
            7: 'Juli', 8: 'Agustus', 9: 'September', 10: 'Oktober', 11: 'November', 12: 'Desember'
        }
        tgl = updated_at_raw.day
        bln = bulan_indo[updated_at_raw.month]
        thn = updated_at_raw.year
        jam = updated_at_raw.strftime('%H:%M')
        updated_at_str = f"{tgl} {bln} {thn}, {jam} WIB"
    except Exception:
        # Fallback jika parsing tanggal gagal
        updated_at_str = str(updated_at_raw)
else:
    # Fallback jika tidak ada data sama sekali di database
    tahun_aktif = "-"
    status_data = "KOSONG"
    updated_at_str = "-"
    badge_class = "badge-draft"

# -----------------------------------------------------
# B. CEK HAK AKSES PRATINJAU
# -----------------------------------------------------
query_cek_pratinjau = """
    SELECT sm.url 
    FROM tb_user_access_menu am
    JOIN tb_user_menu m ON am.menu_id = m.id
    JOIN tb_user_sub_menu sm ON m.id = sm.menu_id
    WHERE am.role_id = :role_id 
      AND am.is_banned = 0 
      AND m.is_banned = 0 
      AND sm.is_banned = 0 
      AND sm.is_active = 1
      AND (sm.url = 'publikasi/pratinjau' OR sm.url = 'publikasi-pratinjau')
"""
df_cek = conn.query(query_cek_pratinjau, params={"role_id": role_id})
has_pratinjau_access = not df_cek.empty

# Generate HTML Tombol jika punya akses
btn_pratinjau_html = ""
if has_pratinjau_access:
    btn_pratinjau_html = '<div class="status-action"><a href="/publikasi-pratinjau" target="_self" class="btn-outline">Lihat Pratinjau <i class="fa-solid fa-arrow-up-right-from-square"></i></a></div>'

# -----------------------------------------------------
# C. RENDER HTML STATUS BAR
# -----------------------------------------------------
st.markdown(f"""
<div class="dashboard-card status-bar">
    <div class="status-item">
        <div class="status-icon"><i class="fa-regular fa-calendar-days"></i></div>
        <div>
            <div class="status-text-label">Tahun Aktif</div>
            <div class="status-text-val">{tahun_aktif}</div>
        </div>
    </div>
    <div class="status-divider"></div>
    <div class="status-item">
        <div class="status-icon"><i class="fa-regular fa-file-lines"></i></div>
        <div>
            <div class="status-text-label">Status Data</div>
            <div class="status-text-val"><span class="{badge_class}">{status_data}</span></div>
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
{btn_pratinjau_html}
</div>
""", unsafe_allow_html=True)

# --- 4. STATS CARDS ---
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("""
    <div class="dashboard-card stat-box">
        <div class="stat-icon icon-dark-green"><i class="fa-solid fa-location-dot"></i></div>
        <div>
            <div class="stat-label">Total Kecamatan</div>
            <div><span class="stat-num">27</span> <span class="stat-desc">Kecamatan</span></div>
            <div class="stat-desc" style="color: #64748b; margin-top:5px;">Wilayah Kabupaten Banyumas</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="dashboard-card stat-box">
        <div class="stat-icon icon-green"><i class="fa-solid fa-check"></i></div>
        <div>
            <div class="stat-label">Data Lengkap</div>
            <div><span class="stat-num">23</span> <span class="stat-desc">Kecamatan</span></div>
            <div class="stat-desc desc-green" style="margin-top:5px;">85,19% <span style="color:#64748b;font-weight:normal;">dari total wilayah</span></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="dashboard-card stat-box">
        <div class="stat-icon icon-yellow"><i class="fa-solid fa-hourglass-half"></i></div>
        <div>
            <div class="stat-label">Draft / Dalam Proses</div>
            <div><span class="stat-num">1</span> <span class="stat-desc">Kecamatan</span></div>
            <div class="stat-desc desc-yellow" style="margin-top:5px;">3,70% <span style="color:#64748b;font-weight:normal;">dari total wilayah</span></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown("""
    <div class="dashboard-card stat-box">
        <div class="stat-icon icon-red"><i class="fa-solid fa-exclamation"></i></div>
        <div>
            <div class="stat-label">Belum Dilengkapi</div>
            <div><span class="stat-num">3</span> <span class="stat-desc">Kecamatan</span></div>
            <div class="stat-desc desc-red" style="margin-top:5px;">11,11% <span style="color:#64748b;font-weight:normal;">dari total wilayah</span></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# --- 5. DATA TABLES ---
col_left, col_right = st.columns([1.1, 1])

with col_left:
    st.markdown("""
    <div class="dashboard-card">
        <div class="card-title">
            <span>Progress Kelengkapan Data Tahun 2025</span>
            <a href="#" class="btn-small">Lihat Detail</a>
        </div>
        <div style="font-size: 28px; font-weight: 700; color: #059669;">85,19%</div>
        <div style="font-size: 13px; color: #64748b; margin-bottom: 8px;">23 dari 27 Kecamatan</div>
        <div class="progress-container"><div class="progress-bar"></div></div>
        <table class="custom-table" style="margin-top: 15px;">
            <thead>
                <tr><th>No.</th><th>Kecamatan</th><th>Status</th></tr>
            </thead>
            <tbody>
                <tr><td>1</td><td>Kec. Baturraden</td><td><span class="badge-table-green"><i class="fa-solid fa-check"></i> Lengkap</span></td></tr>
                <tr><td>2</td><td>Kec. Cilongok</td><td><span class="badge-table-green"><i class="fa-solid fa-check"></i> Lengkap</span></td></tr>
                <tr><td>3</td><td>Kec. Sokaraja</td><td><span class="badge-table-green"><i class="fa-solid fa-check"></i> Lengkap</span></td></tr>
                <tr><td>4</td><td>Kec. Gumelar</td><td><span class="badge-table-yellow"><i class="fa-solid fa-triangle-exclamation"></i> Tidak Lengkap</span></td></tr>
                <tr><td>5</td><td>Kec. Rawalo</td><td><span class="badge-table-red"><i class="fa-solid fa-xmark"></i> Belum Input</span></td></tr>
            </tbody>
        </table>
        <div style="text-align:center; margin-top:15px;">
            <a href="#" style="font-size:13px; color:#10b981; text-decoration:none; font-weight:600;">Lihat Semua (27 Kecamatan) <i class="fa-solid fa-arrow-right"></i></a>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col_right:
    st.markdown("""
    <div class="dashboard-card">
        <div class="card-title">
            <span>Ringkasan Produksi Tahun 2025 <span style="font-weight:normal; font-size:12px; color:#64748b;">(DRAFT)</span></span>
            <a href="#" class="btn-small">Lihat Statistik Lengkap</a>
        </div>
        <table class="custom-table" style="margin-top: 15px;">
            <thead>
                <tr><th>No.</th><th>Komoditas</th><th>Luas Panen (Ha)</th><th>Produksi (Ton)</th><th>Perubahan '24</th></tr>
            </thead>
            <tbody>
                <tr><td>1</td><td><i class="fa-solid fa-wheat-awn" style="color:#d97706; margin-right:5px;"></i> Padi</td><td>41.250</td><td>1.248.700</td><td style="color:#10b981; font-weight:600;"><i class="fa-solid fa-arrow-up"></i> 5,3%</td></tr>
                <tr><td>2</td><td><i class="fa-solid fa-corn" style="color:#eab308; margin-right:5px;"></i> Jagung</td><td>12.800</td><td>642.000</td><td style="color:#10b981; font-weight:600;"><i class="fa-solid fa-arrow-up"></i> 3,1%</td></tr>
                <tr><td>3</td><td><i class="fa-solid fa-leaf" style="color:#65a30d; margin-right:5px;"></i> Kedelai</td><td>5.600</td><td>134.000</td><td style="color:#ef4444; font-weight:600;"><i class="fa-solid fa-arrow-down"></i> 1,2%</td></tr>
                <tr><td>4</td><td><i class="fa-solid fa-seedling" style="color:#8b5cf6; margin-right:5px;"></i> Ubi Kayu</td><td>9.755</td><td>210.300</td><td style="color:#10b981; font-weight:600;"><i class="fa-solid fa-arrow-up"></i> 0,5%</td></tr>
            </tbody>
        </table>
    </div>
    """, unsafe_allow_html=True)

# --- 6. QUICK ACCESS ---
st.markdown("""
<div class="dashboard-card">
    <div class="card-title">Akses Cepat <span style="font-weight:normal; font-size:13px; color:#64748b;">(Quick Access)</span></div>
    <div class="quick-access-grid">
        <a href="#" class="qa-card">
            <div class="qa-content">
                <div class="qa-icon" style="color:#10b981;"><i class="fa-solid fa-pen"></i></div>
                <div><div class="qa-title">Input Manual</div><div class="qa-desc">Tambah data per kecamatan</div></div>
            </div>
            <div class="qa-arrow"><i class="fa-solid fa-chevron-right"></i></div>
        </a>
        <a href="#" class="qa-card">
            <div class="qa-content">
                <div class="qa-icon" style="color:#059669;"><i class="fa-solid fa-file-excel"></i></div>
                <div><div class="qa-title">Upload Excel BPS</div><div class="qa-desc">Import data massal</div></div>
            </div>
            <div class="qa-arrow"><i class="fa-solid fa-chevron-right"></i></div>
        </a>
        <a href="#" class="qa-card">
            <div class="qa-content">
                <div class="qa-icon" style="color:#0ea5e9;"><i class="fa-solid fa-network-wired"></i></div>
                <div><div class="qa-title">Simulasi K-Medoids</div><div class="qa-desc">Analisis zonasi potensi pertanian</div></div>
            </div>
            <div class="qa-arrow"><i class="fa-solid fa-chevron-right"></i></div>
        </a>
        <a href="#" class="qa-card">
            <div class="qa-content">
                <div class="qa-icon" style="color:#3b82f6;"><i class="fa-solid fa-chart-line"></i></div>
                <div><div class="qa-title">Simulasi ARIMA</div><div class="qa-desc">Prediksi produksi tanaman</div></div>
            </div>
            <div class="qa-arrow"><i class="fa-solid fa-chevron-right"></i></div>
        </a>
        <a href="#" class="qa-card">
            <div class="qa-content">
                <div class="qa-icon" style="color:#8b5cf6;"><i class="fa-solid fa-eye"></i></div>
                <div><div class="qa-title">Preview Website</div><div class="qa-desc">Lihat tampilan website publik</div></div>
            </div>
            <div class="qa-arrow"><i class="fa-solid fa-chevron-right"></i></div>
        </a>
        <a href="#" class="qa-card">
            <div class="qa-content">
                <div class="qa-icon" style="color:#d97706;"><i class="fa-solid fa-paper-plane"></i></div>
                <div><div class="qa-title">Publikasikan Data</div><div class="qa-desc">Update data ke website publik</div></div>
            </div>
            <div class="qa-arrow"><i class="fa-solid fa-chevron-right"></i></div>
        </a>
    </div>
</div>
""", unsafe_allow_html=True)

# --- 7. BOTTOM SECTIONS ---
col_bottom1, col_bottom2 = st.columns([1.5, 1])

with col_bottom1:
    st.markdown("""
    <div class="dashboard-card" style="height: 100%;">
        <div class="card-title">Hasil Analisis Terakhir <span style="font-weight:normal; font-size:13px; color:#64748b;">(2025 - PUBLIK)</span></div>
        <div style="display:flex; gap:15px; margin-top:15px;">
            <div class="analysis-card" style="flex:1;">
                <div style="font-size:32px; color:#10b981;"><i class="fa-solid fa-chart-network"></i></div>
                <div style="flex:1;">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <span style="font-size:14px; font-weight:600; color:#1e293b;">Zonasi K-Medoids</span>
                        <span class="badge-table-green">Selesai</span>
                    </div>
                    <div style="font-size:12px; color:#64748b; margin-top:2px;">3 Klaster Zona Potensi</div>
                    <div style="font-size:11px; color:#94a3b8; margin:8px 0;">Diperbarui: 18 Juni 2025, 10:15 WIB</div>
                    <a href="#" class="btn-small" style="display:inline-block;">Lihat Hasil</a>
                </div>
            </div>
            <div class="analysis-card" style="flex:1;">
                <div style="font-size:32px; color:#10b981;"><i class="fa-solid fa-chart-line"></i></div>
                <div style="flex:1;">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <span style="font-size:14px; font-weight:600; color:#1e293b;">Prediksi ARIMA</span>
                        <span class="badge-table-green">Selesai</span>
                    </div>
                    <div style="font-size:12px; color:#64748b; margin-top:2px;">Periode Prediksi: 2025 - 2027</div>
                    <div style="font-size:11px; color:#94a3b8; margin:8px 0;">Diperbarui: 18 Juni 2025, 11:20 WIB</div>
                    <a href="#" class="btn-small" style="display:inline-block;">Lihat Hasil</a>
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col_bottom2:
    st.markdown("""
    <div class="dashboard-card" style="height: 100%;">
        <div class="card-title">Tips & Peringatan</div>
        <ul class="tips-list">
            <li><span style="color:#10b981; font-size:16px;"><i class="fa-solid fa-circle-info"></i></span> <span>Pastikan semua data kecamatan terisi dengan lengkap sebelum publikasi.</span></li>
            <li><span style="color:#f59e0b; font-size:16px;"><i class="fa-solid fa-triangle-exclamation"></i></span> <span>Data dengan status 'Draft' tidak akan ditampilkan di website publik.</span></li>
            <li><span style="color:#10b981; font-size:16px;"><i class="fa-solid fa-circle-check"></i></span> <span>Lakukan simulasi secara berkala untuk mendapatkan hasil analisis terbaru.</span></li>
        </ul>
    </div>
    """, unsafe_allow_html=True)