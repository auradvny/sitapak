# kabid/beranda.py
import streamlit as st
import os
import base64
from sqlalchemy import text
from components.styles import load_kabid_beranda_css

# ==========================================
# CSS
# ==========================================
load_kabid_beranda_css()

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

nama_lengkap = st.session_state.get('user_nama', "Kepala Bidang")
name_parts = nama_lengkap.split()
display_name = " ".join(name_parts[:2]).title() if name_parts else "Kepala Bidang"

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
<div class="welcome-subtitle">Berikut ringkasan informasi dan antrean persetujuan sistem informasi tanaman pangan hari ini.</div>
</div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# 4 GRID STATS CARD
# ==========================================
st.markdown("""
<div class="stats-grid-4">
    <!-- Stat 1 -->
    <div class="stat-k-card">
        <div class="stat-k-header">
            <div class="stat-k-icon icon-orange"><i class="fa-regular fa-clipboard"></i></div>
            Antrean Persetujuan
        </div>
        <div class="stat-k-value text-orange">12</div>
        <div class="stat-k-desc"><span class="badge-light-orange">Perlu Tindakan</span></div>
        <div class="stat-k-desc mt-1">Simulasi menunggu persetujuan</div>
    </div>
    <!-- Stat 2 -->
    <div class="stat-k-card">
        <div class="stat-k-header">
            <div class="stat-k-icon icon-green"><i class="fa-solid fa-wheat-awn"></i></div>
            Total Produksi Pangan
        </div>
        <div class="stat-k-value text-dark">2.415.000</div>
        <div class="stat-k-sub text-dark">Ton</div>
        <div class="stat-k-desc"><span class="badge-light-green"><i class="fa-solid fa-arrow-up"></i> 6.42%</span></div>
        <div class="stat-k-desc mt-1">Dibanding tahun 2024</div>
    </div>
    <!-- Stat 3 -->
    <div class="stat-k-card">
        <div class="stat-k-header">
            <div class="stat-k-icon icon-blue"><i class="fa-solid fa-arrow-trend-up"></i></div>
            Proyeksi Tren Depan
        </div>
        <div class="stat-k-value text-blue">Cenderung<br>Naik <i class="fa-solid fa-arrow-trend-up"></i></div>
        <div class="stat-k-desc mt-2">Periode 2026 - 2030</div>
    </div>
    <!-- Stat 4 -->
    <div class="stat-k-card">
        <div class="stat-k-header">
            <div class="stat-k-icon icon-green"><i class="fa-solid fa-layer-group"></i></div>
            Distribusi Zonasi Terkini
        </div>
        <div class="stat-k-value text-dark">8 Kecamatan</div>
        <div class="stat-k-sub text-dark">di Klaster Prioritas</div>
        <div class="stat-k-desc"><span class="badge-light-green">Klaster Tinggi</span></div>
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# MIDDLE GRID (APPROVALS & CHART)
# ==========================================
st.markdown("""
<div class="middle-grid-2">
    <!-- Kolom Kiri: Pending Approvals -->
    <div class="dashboard-card h-100">
        <div class="section-title flex-between">
            <div><i class="fa-regular fa-square-check"></i> Tindakan Diperlukan (Pending Approvals)</div>
            <span class="badge-light-green">12 Total</span>
        </div>
        <div style="font-size: 11px; color: #64748b; margin-bottom: 16px;">Daftar simulasi terbaru yang menunggu persetujuan Anda.</div>
        <table class="approval-table">
            <thead>
                <tr>
                    <th>Tanggal Pengajuan</th>
                    <th>Jenis Simulasi</th>
                    <th>Komoditas / Model</th>
                    <th>Diajukan Oleh</th>
                    <th>Aksi</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td>27 Agt 2026<br><span style="font-size:10px; color:#94a3b8;">09:15</span></td>
                    <td><span class="tag-prediksi">Prediksi</span><br><span style="font-size:10px; color:#94a3b8;">ARIMA</span></td>
                    <td>Padi Sawah<br><span style="font-size:10px; font-weight:600; color:#475569;">ARIMA (1,0,1)</span></td>
                    <td>Siti Nurhayati<br><span style="font-size:10px; color:#94a3b8;">Staf Analis</span></td>
                    <td><a href="#" class="btn-tinjau">Tinjau</a></td>
                </tr>
                <tr>
                    <td>26 Agt 2026<br><span style="font-size:10px; color:#94a3b8;">14:20</span></td>
                    <td><span class="tag-zonasi">Zonasi</span><br><span style="font-size:10px; color:#94a3b8;">K-Medoids</span></td>
                    <td>k = 4<br><span style="font-size:10px; font-weight:600; color:#475569;">(27 Kecamatan)</span></td>
                    <td>Budi Santosa<br><span style="font-size:10px; color:#94a3b8;">Staf Analis</span></td>
                    <td><a href="#" class="btn-tinjau">Tinjau</a></td>
                </tr>
                <tr>
                    <td>24 Agt 2026<br><span style="font-size:10px; color:#94a3b8;">10:05</span></td>
                    <td><span class="tag-prediksi">Prediksi</span><br><span style="font-size:10px; color:#94a3b8;">ARIMA</span></td>
                    <td>Jagung<br><span style="font-size:10px; font-weight:600; color:#475569;">ARIMA (0,1,1)</span></td>
                    <td>Rina Wulandari<br><span style="font-size:10px; color:#94a3b8;">Staf Analis</span></td>
                    <td><a href="#" class="btn-tinjau">Tinjau</a></td>
                </tr>
                <tr>
                    <td>22 Agt 2026<br><span style="font-size:10px; color:#94a3b8;">16:40</span></td>
                    <td><span class="tag-zonasi">Zonasi</span><br><span style="font-size:10px; color:#94a3b8;">K-Medoids</span></td>
                    <td>k = 3<br><span style="font-size:10px; font-weight:600; color:#475569;">(27 Kecamatan)</span></td>
                    <td>Doni Prasetya<br><span style="font-size:10px; color:#94a3b8;">Staf Analis</span></td>
                    <td><a href="#" class="btn-tinjau">Tinjau</a></td>
                </tr>
            </tbody>
        </table>
        <a href="/persetujuan" class="link-footer" target="_self">Lihat semua antrean &gt;</a>
    </div>
    <!-- Kolom Kanan: Chart -->
    <div class="dashboard-card h-100">
        <div class="section-title flex-between">
            <div><i class="fa-solid fa-chart-column"></i> Ringkasan Produksi Komoditas Tahun 2025</div>
            <select style="border:1px solid #e2e8f0; border-radius:6px; padding:2px 8px; font-size:11px; color:#475569; outline:none;"><option>Tahun 2025</option></select>
        </div>
        <div style="font-size: 11px; color: #64748b; margin-bottom: 8px;">Produksi (Ton) s.d. Juli 2025</div>
        <div class="chart-legend">
            <div class="legend-item"><div class="legend-color bar-2024"></div> Produksi 2024</div>
            <div class="legend-item"><div class="legend-color bar-2025"></div> Produksi 2025</div>
        </div>
        <div class="chart-container">
            <!-- Padi Sawah -->
            <div class="bar-group">
                <div class="bar bar-2024" style="height: 70%;"><div class="bar-value">920.000</div></div>
                <div class="bar bar-2025" style="height: 90%;"><div class="bar-value">1.230.000</div></div>
                <div class="bar-label">Padi Sawah</div>
            </div>
            <!-- Jagung -->
            <div class="bar-group">
                <div class="bar bar-2024" style="height: 40%;"><div class="bar-value">510.000</div></div>
                <div class="bar bar-2025" style="height: 55%;"><div class="bar-value">650.000</div></div>
                <div class="bar-label">Jagung</div>
            </div>
            <!-- Kedelai -->
            <div class="bar-group">
                <div class="bar bar-2024" style="height: 10%;"><div class="bar-value">120.000</div></div>
                <div class="bar bar-2025" style="height: 15%;"><div class="bar-value">150.000</div></div>
                <div class="bar-label">Kedelai</div>
            </div>
            <!-- Ubi Kayu -->
            <div class="bar-group">
                <div class="bar bar-2024" style="height: 30%;"><div class="bar-value">350.000</div></div>
                <div class="bar bar-2025" style="height: 35%;"><div class="bar-value">385.000</div></div>
                <div class="bar-label">Ubi Kayu</div>
            </div>
        </div>
        <div style="margin-top: 30px; display: flex; align-items: flex-start; gap: 8px; background: #f8fafc; padding: 12px; border-radius: 8px;">
            <i class="fa-solid fa-arrow-trend-up text-green" style="font-size: 16px; margin-top: 2px;"></i>
            <div style="font-size: 11px; color: #475569;">
                <strong>Total produksi tahun 2025 (s.d. Juli): 2.415.000 Ton</strong><br>
                Naik <span class="text-green fw-bold">6.42%</span> dibanding periode yang sama tahun 2024
            </div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# BOTTOM GRID (HASIL ANALISIS TERAKHIR)
# ==========================================
st.markdown("""
<div class="dashboard-section">
    <div class="section-title flex-between mb-3">
        <div><i class="fa-solid fa-server"></i> Hasil Analisis Terakhir (Status Aktif)</div>
        <a href="#" style="font-size: 11px; font-weight: 600; color: #64748b; text-decoration: none; border: 1px solid #e2e8f0; padding: 4px 10px; border-radius: 6px;">Lihat Semua Hasil Aktif &gt;</a>
    </div>
    <div style="font-size: 12px; color: #64748b; margin-top: -8px; margin-bottom: 16px;">Ringkasan hasil simulasi yang telah disetujui dan berlaku saat ini.</div>
    <div class="active-grid-2">
        <!-- Card Zonasi Aktif -->
        <div class="active-card">
            <div class="active-card-header">
                <div style="display: flex; gap: 12px; align-items: flex-start;">
                    <div style="width: 40px; height: 40px; background: #d1fae5; border-radius: 8px; display: flex; align-items: center; justify-content: center; color: #059669; font-size: 20px;">
                        <i class="fa-solid fa-layer-group"></i>
                    </div>
                    <div>
                        <div style="font-size: 10px; color: #64748b; font-weight: 600; margin-bottom: 2px;">ZONASI AKTIF</div>
                        <div class="active-card-title">K-Medoids (k = 4)</div>
                        <div class="active-card-subtitle">Disetujui: <strong>20 Agustus 2026</strong></div>
                        <div style="margin-top: 8px;"><span class="badge-light-green" style="font-weight: 500;">Berlaku hingga ada pembaruan</span></div>
                    </div>
                </div>
                <div class="badge-disetujui">Disetujui</div>
            </div>
            <div class="active-card-metrics">
                <div class="metric-box">
                    <div class="metric-title">Silhouette Score</div>
                    <div class="metric-val">0.412</div>
                    <div class="metric-sub">Kualitas Klaster</div>
                </div>
                <div class="metric-box">
                    <div class="metric-title">Davies-Bouldin Index (DBI)</div>
                    <div class="metric-val">0.290</div>
                    <div class="metric-sub">Tingkat Pemisahan</div>
                </div>
                <div class="metric-box full-width">
                    <div style="text-align: center;">
                        <div class="metric-val">27 Kecamatan</div>
                        <div class="metric-sub">Total Wilayah</div>
                    </div>
                    <div style="text-align: center;">
                        <div class="metric-val">4 Klaster</div>
                        <div class="metric-sub">Tingkat Zonasi</div>
                    </div>
                </div>
            </div>
            <div class="active-card-footer">
                <a href="/analisis-zonasi" target="_self">Lihat Detail Zonasi Aktif &gt;</a>
            </div>
        </div>
        <!-- Card Prediksi Aktif -->
        <div class="active-card">
            <div class="active-card-header">
                <div style="display: flex; gap: 12px; align-items: flex-start;">
                    <div style="width: 40px; height: 40px; background: #ffedd5; border-radius: 8px; display: flex; align-items: center; justify-content: center; color: #ea580c; font-size: 20px;">
                        <i class="fa-solid fa-chart-line"></i>
                    </div>
                    <div>
                        <div style="font-size: 10px; color: #64748b; font-weight: 600; margin-bottom: 2px;">PREDIKSI AKTIF</div>
                        <div class="active-card-title">ARIMA - Padi Sawah</div>
                        <div class="active-card-subtitle">Disetujui: <strong>18 Agustus 2026</strong></div>
                        <div style="margin-top: 8px;"><span class="badge-light-orange" style="font-weight: 500;">Berlaku hingga ada pembaruan</span></div>
                    </div>
                </div>
                <div class="badge-disetujui orange">Disetujui</div>
            </div>
            <div class="active-card-metrics">
                <div class="metric-box" style="padding: 12px;">
                    <div class="metric-title">Model Terbaik</div>
                    <div class="metric-val" style="font-size: 14px;">ARIMA (1,0,1)</div>
                    <div class="metric-sub">Orde Optimal</div>
                </div>
                <div class="metric-box" style="padding: 12px;">
                    <div class="metric-title">Tingkat Error (MAPE)</div>
                    <div class="metric-val" style="font-size: 14px;">3.70%</div>
                    <div class="metric-sub">Sangat Baik</div>
                </div>
                <div class="metric-box" style="padding: 12px;">
                    <div class="metric-title">Proyeksi Tren</div>
                    <div class="metric-val text-dark-green" style="font-size: 14px;">Cenderung Naik <i class="fa-solid fa-arrow-trend-up"></i></div>
                    <div class="metric-sub">2026 - 2030</div>
                </div>
                <div class="metric-box full-width" style="padding: 12px;">
                    <div style="text-align: center;">
                        <div class="metric-val" style="font-size: 13px;">Periode Prediksi</div>
                        <div class="metric-sub">2026 - 2030</div>
                    </div>
                    <div style="text-align: center;">
                        <div class="metric-val" style="font-size: 13px;">Horison Prediksi</div>
                        <div class="metric-sub">5 Tahun</div>
                    </div>
                    <div style="text-align: center;">
                        <div class="metric-val" style="font-size: 13px;">Interval Kepercayaan</div>
                        <div class="metric-sub">95%</div>
                    </div>
                </div>
            </div>
            <div class="active-card-footer">
                <a href="/analisis-prediksi" target="_self">Lihat Detail Prediksi Aktif &gt;</a>
            </div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)