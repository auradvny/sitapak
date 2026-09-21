# kabid/beranda.py
import streamlit as st
import os
import pandas as pd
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
# AMBIL DATA UNTUK 4 GRID STATS CARD
# ==========================================
try:
    with conn.session as s:
        # 1. Antrean Zonasi
        q_zon_antre = text("SELECT COUNT(id) FROM tb_simulasi_zonasi WHERE status_persetujuan = 'Menunggu' AND is_banned = 0")
        jml_antrean_zonasi = s.execute(q_zon_antre).scalar() or 0
        
        # 2. Antrean Proyeksi
        q_pred_antre = text("SELECT COUNT(id) FROM tb_simulasi_prediksi WHERE status_persetujuan = 'Menunggu' AND is_banned = 0")
        jml_antrean_prediksi = s.execute(q_pred_antre).scalar() or 0
        
        # 3. Peta Zonasi Aktif
        q_zon_aktif = text("""
            SELECT jumlah_k, tahun_basis_data 
            FROM tb_simulasi_zonasi 
            WHERE is_published = 1 
              AND is_banned = 0 
              AND status_persetujuan = 'Disetujui' 
            ORDER BY updated_at DESC LIMIT 1
        """)
        row_zon_aktif = s.execute(q_zon_aktif).fetchone()
        if row_zon_aktif:
            teks_zonasi_utama = "Tayang"
            teks_zonasi_satuan = f"({row_zon_aktif[0]} Klaster)"
            
            # Format tahun_basis_data
            tahun_raw = str(row_zon_aktif[1]).strip()
            if "," in tahun_raw:
                # Jika format koma (misal: "2020, 2021, 2022") -> ambil tahun pertama & terakhir
                tahun_list = [t.strip() for t in tahun_raw.split(",")]
                if len(tahun_list) > 1:
                    rentang_tahun = f"{tahun_list[0]} - {tahun_list[-1]}"
                else:
                    rentang_tahun = tahun_list[0]
            else:
                # Format sudah rentang (misal: "2020-2025") atau tahun tunggal
                rentang_tahun = tahun_raw
                
            teks_zonasi_sub = f"Basis data: {rentang_tahun}"
        else:
            teks_zonasi_utama = "Kosong"
            teks_zonasi_satuan = "(Belum ada)"
            teks_zonasi_sub = "Menunggu persetujuan & publikasi"
            
        # 4. Proyeksi Publikasi Terakhir
        # Hitung total komoditas unik yang tayang
        q_total_komoditas = text("""
            SELECT COUNT(DISTINCT komoditas_id) 
            FROM tb_simulasi_prediksi 
            WHERE is_published = 1 
              AND is_banned = 0 
              AND status_persetujuan = 'Disetujui'
        """)
        total_komoditas_aktif = s.execute(q_total_komoditas).scalar() or 0

        if total_komoditas_aktif > 0:
            # Cari komoditas yang paling terakhir di-publish
            q_pred_aktif = text("""
                SELECT k.nama 
                FROM tb_simulasi_prediksi p
                LEFT JOIN tb_komoditas k ON p.komoditas_id = k.id
                WHERE p.is_published = 1 
                  AND p.is_banned = 0 
                  AND p.status_persetujuan = 'Disetujui'
                ORDER BY p.updated_at DESC LIMIT 1
            """)
            row_pred_aktif = s.execute(q_pred_aktif).fetchone()
            nama_kom_terakhir = row_pred_aktif[0] if row_pred_aktif else "-"

            teks_proyeksi_utama = "Tayang"
            teks_proyeksi_satuan = f"({total_komoditas_aktif} Komoditas)"
            teks_proyeksi_sub = f"Terbaru: {nama_kom_terakhir}"
        else:
            teks_proyeksi_utama = "Kosong"
            teks_proyeksi_satuan = "(Belum ada)"
            teks_proyeksi_sub = "Menunggu persetujuan & publikasi"
            
except Exception as e:
    jml_antrean_zonasi = 0
    jml_antrean_prediksi = 0
    teks_zonasi_utama = "Kosong"
    teks_zonasi_satuan = "(Belum ada)"
    teks_zonasi_sub = "Menunggu persetujuan & publikasi"
    teks_proyeksi_utama = "Kosong"
    teks_proyeksi_satuan = "(Belum ada)"
    teks_proyeksi_sub = "Menunggu persetujuan & publikasi"

# ==========================================
# 4 GRID STATS CARD
# ==========================================
st.markdown(f"""
<div class="stats-inner-grid" style="margin-bottom: 24px;">
    <!-- Card 1 -->
    <div class="stat-box-inner bg-card-dark-green">
        <div class="stat-icon icon-green"><i class="fa-solid fa-layer-group"></i></div>
        <div>
            <div class="stat-label">Antrean Zonasi (K-Medoids)</div>
            <div><span class="stat-num">{jml_antrean_zonasi}</span> <span class="stat-desc">Dokumen</span></div>
            <div class="stat-desc desc-muted">Dokumen menunggu evaluasi</div>
        </div>
    </div>
    <!-- Card 2 -->
    <div class="stat-box-inner bg-card-yellow">
        <div class="stat-icon icon-yellow"><i class="fa-solid fa-chart-line"></i></div>
        <div>
            <div class="stat-label">Antrean Proyeksi (ARIMA)</div>
            <div><span class="stat-num">{jml_antrean_prediksi}</span> <span class="stat-desc">Dokumen</span></div>
            <div class="stat-desc desc-muted">Dokumen menunggu evaluasi</div>
        </div>
    </div>
    <!-- Card 3 -->
    <div class="stat-box-inner bg-card-dark-green">
        <div class="stat-icon icon-dark-green"><i class="fa-solid fa-map-location-dot"></i></div>
        <div>
            <div class="stat-label">Peta Zonasi Aktif</div>
            <div><span class="stat-num">{teks_zonasi_utama}</span> <span class="stat-desc">{teks_zonasi_satuan}</span></div>
            <div class="stat-desc desc-muted">{teks_zonasi_sub}</div>
        </div>
    </div>
    <!-- Card 4 -->
    <div class="stat-box-inner bg-card-yellow">
        <div class="stat-icon icon-yellow"><i class="fa-solid fa-bullhorn"></i></div>
        <div>
            <div class="stat-label">Proyeksi Publikasi Aktif</div>
            <div><span class="stat-num">{teks_proyeksi_utama}</span> <span class="stat-desc">{teks_proyeksi_satuan}</span></div>
            <div class="stat-desc desc-muted">{teks_proyeksi_sub}</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# MIDDLE GRID (APPROVALS & STATUS PUBLIKASI)
# ==========================================
try:
    with conn.session as s:
        # Ambil Antrean Proyeksi
        query_proyeksi = text("""
            SELECT 
                p.id, 
                p.updated_at AS tgl_antrean, 
                'Proyeksi (ARIMA)' AS jenis_simulasi, 
                k.nama AS komoditas,
                p.model_arima AS model,
                u.nama AS diajukan_oleh,
                u.jabatan AS jabatan
            FROM tb_simulasi_prediksi p
            LEFT JOIN tb_komoditas k ON p.komoditas_id = k.id
            LEFT JOIN tb_user u ON p.id_user_pengaju = u.id
            WHERE p.status_persetujuan = 'Menunggu' AND p.is_banned = 0
        """)
        res_proyeksi = s.execute(query_proyeksi).mappings().fetchall()

        # Ambil Antrean Zonasi
        query_zonasi = text("""
            SELECT 
                z.id, 
                z.updated_at AS tgl_antrean, 
                'Zonasi (K-Medoids)' AS jenis_simulasi, 
                CONCAT('k = ', CAST(z.jumlah_k AS CHAR)) AS komoditas,
                CONCAT('(', (SELECT COUNT(dz.id) FROM tb_detail_zonasi dz WHERE dz.simulasi_id = z.id AND dz.is_banned = 0), ' Kecamatan)') AS model,
                u.nama AS diajukan_oleh,
                u.jabatan AS jabatan
            FROM tb_simulasi_zonasi z
            LEFT JOIN tb_user u ON z.id_user_pengaju = u.id
            WHERE z.status_persetujuan = 'Menunggu' AND z.is_banned = 0
        """)
        res_zonasi = s.execute(query_zonasi).mappings().fetchall()

        # Gabungkan data secara manual dengan dict
        all_antrean = [dict(row) for row in res_proyeksi] + [dict(row) for row in res_zonasi]

        if all_antrean:
            df_gabungan = pd.DataFrame(all_antrean)
            df_gabungan['tgl_antrean'] = pd.to_datetime(df_gabungan['tgl_antrean'])
            df_gabungan = df_gabungan.sort_values(by='tgl_antrean', ascending=False)
            total_antrean = len(df_gabungan)
            df_tampil = df_gabungan.head(4).to_dict('records')
        else:
            total_antrean = 0
            df_tampil = []

except Exception as e:
    st.error(f"❌ Terjadi kesalahan saat memuat data tabel antrean: {str(e)}")
    df_tampil = []
    total_antrean = 0

# Render tabel
approval_rows_html = ""
bulan_indo = {1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'Mei', 6: 'Jun', 
              7: 'Jul', 8: 'Agt', 9: 'Sep', 10: 'Okt', 11: 'Nov', 12: 'Des'}

if df_tampil:
    for row in df_tampil:
        # Format Tanggal secara aman
        tgl = row['tgl_antrean']
        if pd.isna(tgl):
            tgl_str = "-"
            waktu_str = "-"
        else:
            tgl_str = f"{tgl.day} {bulan_indo.get(tgl.month, '')} {tgl.year}"
            waktu_str = tgl.strftime('%H:%M')
        
        jenis = str(row['jenis_simulasi'])
        
        if "Proyeksi" in jenis:
            tag_html = f'<span class="tag-proyeksi">Proyeksi</span><br><span style="font-size:11.5px; color:#94a3b8;">ARIMA</span>'
            url_tinjau = f'/persetujuan-proyeksi?id={row["id"]}'
        else:
            tag_html = f'<span class="tag-zonasi">Zonasi</span><br><span style="font-size:11.5px; color:#94a3b8;">K-Medoids</span>'
            url_tinjau = f'/persetujuan-zonasi?id={row["id"]}'
            
        komoditas = row['komoditas'] if pd.notna(row['komoditas']) else "Agregat Total"
        model = row['model'] if pd.notna(row['model']) else ""
        pengaju = row['diajukan_oleh'] if pd.notna(row['diajukan_oleh']) else "Sistem"
        jabatan = row['jabatan'] if pd.notna(row['jabatan']) else "Staf"
        
        # PERBAIKAN: Format baris HTML dirapatkan tanpa indentasi agar tidak menjadi Code Block
        approval_rows_html += f"<tr><td>{tgl_str}<br><span style='font-size:11.5px; color:#94a3b8;'>{waktu_str}</span></td><td>{tag_html}</td><td>{komoditas}<br><span style='font-size:11.5px; font-weight:600; color:#475569;'>{model}</span></td><td>{pengaju}<br><span style='font-size:11.5px; color:#94a3b8;'>{jabatan}</span></td><td class='text-center'><a href='{url_tinjau}' target='_self' class='btn-tinjau'>Tinjau</a></td></tr>"
else:
    approval_rows_html = "<tr><td colspan='5' class='text-center text-muted' style='padding: 24px;'>Tidak ada dokumen yang menunggu persetujuan saat ini.</td></tr>"


# PERBAIKAN: Melepas semua indentasi di blok HTML tabel agar aman diparsing oleh Markdown
st.markdown(f"""
<div class="middle-grid-2">
    <!-- Kolom Kiri: Pending Approvals -->
    <div class="dashboard-card h-100">
        <div class="card-title" style="margin-bottom: 4px;">
            <span>Tindakan Diperlukan (Pending Approvals)</span>
            <span class="badge-light-green">{total_antrean} Total</span>
        </div>
        <div style="font-size: clamp(11.5px, 1.1vw, 13px); color: #64748b; margin-bottom: 16px;">Daftar simulasi terbaru yang menunggu persetujuan Anda.</div>
<div class="table-responsive">
<table class="custom-table">
<thead>
<tr>
<th>Tanggal Pengajuan</th>
<th>Jenis Simulasi</th>
<th>Komoditas / Model</th>
<th>Diajukan Oleh</th>
<th class="text-center">Aksi</th>
</tr>
</thead>
<tbody>
{approval_rows_html}
</tbody>
</table>
</div>
    </div>
    <!-- Kolom Kanan: Status Publikasi Portal (Live) -->
    <div class="dashboard-card h-100" style="display: flex; flex-direction: column;">
        <div class="card-title" style="margin-bottom: 4px;">
            <span>Status Publikasi Portal</span>
        </div>
        <div style="font-size: clamp(11.5px, 1.1vw, 13px); color: #64748b; margin-bottom: 20px;">Ringkasan modul dan komoditas yang saat ini tayang di publik.</div>
        <div style="flex: 1; display: flex; flex-direction: column; justify-content: flex-start; padding-bottom: 10px; gap: 16px;">
            <!-- Baris 1: K-Medoids -->
            <div style="border-bottom: 1px dashed #e2e8f0; padding-bottom: 12px;">
                <div style="font-weight: 700; font-size: clamp(12.5px, 1.2vw, 14px); color: #1e293b; margin-bottom: 8px;">Peta Zonasi (K-Medoids)</div>
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span style="background-color: #ecfdf5; color: #059669; padding: 4px 10px; border-radius: 9999px; font-size: 11.5px; font-weight: 600;">Tayang (4 Klaster)</span>
                    <span style="font-size: 11.5px; color: #94a3b8;">Diperbarui: 20 Agt 2026</span>
                </div>
            </div>
            <!-- Baris 2: Padi Sawah -->
            <div style="border-bottom: 1px dashed #e2e8f0; padding-bottom: 12px;">
                <div style="font-weight: 700; font-size: clamp(12.5px, 1.2vw, 14px); color: #1e293b; margin-bottom: 8px;">Proyeksi Padi Sawah</div>
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span style="background-color: #ecfdf5; color: #059669; padding: 4px 10px; border-radius: 9999px; font-size: 11.5px; font-weight: 600;">Tayang (Tren Naik)</span>
                    <span style="font-size: 11.5px; color: #94a3b8;">Diperbarui: 18 Agt 2026</span>
                </div>
            </div>
            <!-- Baris 3: Jagung -->
            <div style="border-bottom: 1px dashed #e2e8f0; padding-bottom: 12px;">
                <div style="font-weight: 700; font-size: clamp(12.5px, 1.2vw, 14px); color: #1e293b; margin-bottom: 8px;">Proyeksi Jagung</div>
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span style="background-color: #fffbeb; color: #d97706; padding: 4px 10px; border-radius: 9999px; font-size: 11.5px; font-weight: 600;">Menunggu Review</span>
                    <span style="font-size: 11.5px; color: #94a3b8;">Ada di tabel antrean</span>
                </div>
            </div>
            <!-- Baris 4: Kedelai -->
            <div>
                <div style="font-weight: 700; font-size: clamp(12.5px, 1.2vw, 14px); color: #1e293b; margin-bottom: 8px;">Proyeksi Kedelai</div>
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span style="background-color: #f1f5f9; color: #475569; padding: 4px 10px; border-radius: 9999px; font-size: 11.5px; font-weight: 600;">Belum Ada Data</span>
                    <span style="font-size: 11.5px; color: #94a3b8;">Staf belum mengajukan</span>
                </div>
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
        <div>Hasil Analisis Terakhir (Status Aktif)</div>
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
                <a href="/publikasi-zonasi" target="_self">Lihat Detail Zonasi Aktif &gt;</a>
            </div>
        </div>
        <!-- Card Proyeksi Aktif -->
        <div class="active-card">
            <div class="active-card-header">
                <div style="display: flex; gap: 12px; align-items: flex-start;">
                    <div style="width: 40px; height: 40px; background: #ffedd5; border-radius: 8px; display: flex; align-items: center; justify-content: center; color: #ea580c; font-size: 20px;">
                        <i class="fa-solid fa-chart-line"></i>
                    </div>
                    <div>
                        <div style="font-size: 10px; color: #64748b; font-weight: 600; margin-bottom: 2px;">PROYEKSI AKTIF</div>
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
                        <div class="metric-val" style="font-size: 13px;">Periode Proyeksi</div>
                        <div class="metric-sub">2026 - 2030</div>
                    </div>
                    <div style="text-align: center;">
                        <div class="metric-val" style="font-size: 13px;">Horizon Proyeksi</div>
                        <div class="metric-sub">5 Tahun</div>
                    </div>
                    <div style="text-align: center;">
                        <div class="metric-val" style="font-size: 13px;">Interval Kepercayaan</div>
                        <div class="metric-sub">95%</div>
                    </div>
                </div>
            </div>
            <div class="active-card-footer">
                <a href="/publikasi-proyeksi" target="_self">Lihat Detail Proyeksi Aktif &gt;</a>
            </div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)