# kabid/beranda.py
import streamlit as st
import os
import re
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
        q_zon_antre = text("""
            SELECT COUNT(z.id) 
            FROM tb_simulasi_zonasi z
            INNER JOIN tb_user u ON z.id_user_pengaju = u.id
            WHERE z.status_persetujuan = 'Menunggu' 
              AND z.is_banned = 0 AND u.is_banned = 0
        """)
        jml_antrean_zonasi = s.execute(q_zon_antre).scalar() or 0
        
        # 2. Antrean Proyeksi
        q_pred_antre = text("""
            SELECT COUNT(p.id) 
            FROM tb_simulasi_prediksi p
            INNER JOIN tb_komoditas k ON p.komoditas_id = k.id
            INNER JOIN tb_user u ON p.id_user_pengaju = u.id
            WHERE p.status_persetujuan = 'Menunggu' 
              AND p.is_banned = 0 AND k.is_banned = 0 AND u.is_banned = 0
        """)
        jml_antrean_prediksi = s.execute(q_pred_antre).scalar() or 0
        
        # 3. Peta Zonasi Aktif
        q_zon_aktif = text("""
            SELECT z.jumlah_k, z.tahun_basis_data 
            FROM tb_simulasi_zonasi z
            INNER JOIN tb_user u ON z.id_user_pengaju = u.id
            WHERE z.is_published = 1 
              AND z.is_banned = 0 AND u.is_banned = 0
              AND z.status_persetujuan = 'Disetujui' 
            ORDER BY z.updated_at DESC LIMIT 1
        """)
        row_zon_aktif = s.execute(q_zon_aktif).fetchone()
        if row_zon_aktif:
            teks_zonasi_utama = "Tayang"
            teks_zonasi_satuan = f"({row_zon_aktif[0]} Klaster)"
            
            tahun_raw = str(row_zon_aktif[1]).strip()
            if "," in tahun_raw:
                tahun_list = [t.strip() for t in tahun_raw.split(",")]
                rentang_tahun = f"{tahun_list[0]} - {tahun_list[-1]}" if len(tahun_list) > 1 else tahun_list[0]
            else:
                rentang_tahun = tahun_raw
                
            teks_zonasi_sub = f"Basis data: {rentang_tahun}"
        else:
            teks_zonasi_utama = "Kosong"
            teks_zonasi_satuan = "(Belum ada)"
            teks_zonasi_sub = "Menunggu persetujuan & publikasi"
            
        # 4. Proyeksi Publikasi Terakhir
        q_total_komoditas = text("""
            SELECT COUNT(DISTINCT p.komoditas_id) 
            FROM tb_simulasi_prediksi p
            INNER JOIN tb_komoditas k ON p.komoditas_id = k.id
            INNER JOIN tb_user u ON p.id_user_pengaju = u.id
            WHERE p.is_published = 1 
              AND p.is_banned = 0 AND k.is_banned = 0 AND u.is_banned = 0
              AND p.status_persetujuan = 'Disetujui'
        """)
        total_komoditas_aktif = s.execute(q_total_komoditas).scalar() or 0

        if total_komoditas_aktif > 0:
            q_pred_aktif = text("""
                SELECT k.nama 
                FROM tb_simulasi_prediksi p
                INNER JOIN tb_komoditas k ON p.komoditas_id = k.id
                INNER JOIN tb_user u ON p.id_user_pengaju = u.id
                WHERE p.is_published = 1 
                  AND p.is_banned = 0 AND k.is_banned = 0 AND u.is_banned = 0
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
    <div class="stat-box-inner bg-card-dark-green">
        <div class="stat-icon icon-green"><i class="fa-solid fa-layer-group"></i></div>
        <div>
            <div class="stat-label">Antrean Zonasi (K-Medoids)</div>
            <div><span class="stat-num">{jml_antrean_zonasi}</span> <span class="stat-desc">Dokumen</span></div>
            <div class="stat-desc desc-muted">Dokumen menunggu evaluasi</div>
        </div>
    </div>
    <div class="stat-box-inner bg-card-yellow">
        <div class="stat-icon icon-yellow"><i class="fa-solid fa-chart-line"></i></div>
        <div>
            <div class="stat-label">Antrean Proyeksi (ARIMA)</div>
            <div><span class="stat-num">{jml_antrean_prediksi}</span> <span class="stat-desc">Dokumen</span></div>
            <div class="stat-desc desc-muted">Dokumen menunggu evaluasi</div>
        </div>
    </div>
    <div class="stat-box-inner bg-card-dark-green">
        <div class="stat-icon icon-dark-green"><i class="fa-solid fa-map-location-dot"></i></div>
        <div>
            <div class="stat-label">Peta Zonasi Aktif</div>
            <div><span class="stat-num">{teks_zonasi_utama}</span> <span class="stat-desc">{teks_zonasi_satuan}</span></div>
            <div class="stat-desc desc-muted">{teks_zonasi_sub}</div>
        </div>
    </div>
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
bulan_indo = {1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'Mei', 6: 'Jun', 
              7: 'Jul', 8: 'Agt', 9: 'Sep', 10: 'Okt', 11: 'Nov', 12: 'Des'}

def format_tgl(tgl):
    if pd.isna(tgl) or tgl is None:
        return "-"
    return f"{tgl.day} {bulan_indo.get(tgl.month, '')} {tgl.year}"

try:
    with conn.session as s:
        # ----------------------------------------------------
        # A. TABEL ANTREAN PROYEKSI & ZONASI
        # ----------------------------------------------------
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
            INNER JOIN tb_komoditas k ON p.komoditas_id = k.id
            INNER JOIN tb_user u ON p.id_user_pengaju = u.id
            WHERE p.status_persetujuan = 'Menunggu' 
              AND p.is_banned = 0 AND k.is_banned = 0 AND u.is_banned = 0
        """)
        res_proyeksi = s.execute(query_proyeksi).mappings().fetchall()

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
            INNER JOIN tb_user u ON z.id_user_pengaju = u.id
            WHERE z.status_persetujuan = 'Menunggu' 
              AND z.is_banned = 0 AND u.is_banned = 0
        """)
        res_zonasi = s.execute(query_zonasi).mappings().fetchall()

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

        # ----------------------------------------------------
        # B. DYNAMIC STATUS PUBLIKASI PORTAL (EVALUASI PRIORITAS)
        # ----------------------------------------------------
        status_publikasi_html = ""
        has_any_data = False

        # --- Evaluasi Modul Peta Zonasi ---
        q_cek_zonasi = text("""
            SELECT
                z.status_persetujuan,
                z.is_published,
                z.jumlah_k,
                z.updated_at
            FROM tb_simulasi_zonasi z
            INNER JOIN tb_user u ON z.id_user_pengaju = u.id
            WHERE z.is_banned = 0 AND u.is_banned = 0 AND z.status_persetujuan != 'Diarsipkan'
        """)
        res_z_all = s.execute(q_cek_zonasi).fetchall()
        
        best_z = None
        best_z_prio = 99

        for rz in res_z_all:
            z_stat = rz[0]
            z_pub = rz[1]
            z_date = rz[3]

            if z_pub == 1 and z_stat == 'Disetujui':
                prio = 1
            elif z_stat == 'Menunggu':
                prio = 2
            elif z_stat == 'Ditolak':
                prio = 3
            else:
                prio = 4

            if best_z is None:
                best_z = rz
                best_z_prio = prio
            else:
                if prio < best_z_prio:
                    best_z = rz
                    best_z_prio = prio
                elif prio == best_z_prio:
                    curr_date = best_z[3]
                    if z_date and curr_date and z_date > curr_date:
                        best_z = rz
                        best_z_prio = prio
                    elif z_date and not curr_date:
                        best_z = rz
                        best_z_prio = prio

        # Jika ada record zonasi yang aktif (tidak dibanned/diarsipkan)
        if best_z and best_z_prio < 5:
            has_any_data = True
            z_stat, z_pub, z_k, z_date = best_z
            if best_z_prio == 1:
                badge_html = f'<span class="badge-status badge-tayang">Tayang ({z_k} Klaster)</span>'
                desc_html = f"Diperbarui: {format_tgl(z_date)}"
            elif best_z_prio == 2:
                badge_html = '<span class="badge-status badge-menunggu">Menunggu Review</span>'
                desc_html = "Ada di tabel antrean"
            elif best_z_prio == 3:
                badge_html = '<span class="badge-status" style="background-color: #fee2e2; color: #ef4444; border: 1px solid #fca5a5; padding: 4px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">Ditolak (Perlu Revisi)</span>'
                desc_html = "Dikembalikan ke Staf"
            else:
                badge_html = '<span class="badge-status badge-draft">Sedang Disusun</span>'
                desc_html = "Masih di-draft oleh Staf"

            status_publikasi_html += f"""<div class="status-item-container">
<div class="status-item-title">Peta Zonasi (K-Medoids)</div>
<div class="status-item-info">
{badge_html}
<span class="status-item-desc">{desc_html}</span>
</div>
</div>
"""
        else:
            # Tampilan bersih jika data zonasi kosong / belum ada
            status_publikasi_html += f"""<div class="status-item-container" style="justify-content: center; text-align: center; padding: 14px 10px;">
<span style="font-size: 12px; color: #64748b; font-style: italic;">Belum ada Peta Zonasi wilayah yang diterbitkan.</span>
</div>
"""

        # --- Evaluasi Komoditas Proyeksi ---
        # INNER JOIN secara otomatis MEMBUANG komoditas yang datanya kosong atau belum dikonfigurasi sama sekali.
        q_komoditas_status = text("""
            SELECT 
                k.nama,
                p.status_persetujuan,
                p.is_published,
                p.updated_at,
                p.proyeksi_tren
            FROM tb_simulasi_prediksi p
            INNER JOIN tb_komoditas k ON p.komoditas_id = k.id 
            INNER JOIN tb_user u ON p.id_user_pengaju = u.id
            WHERE p.is_banned = 0 AND k.is_banned = 0 AND u.is_banned = 0
              AND p.status_persetujuan != 'Diarsipkan'
        """)
        res_k_all = s.execute(q_komoditas_status).fetchall()

        komoditas_dict = {}

        for row in res_k_all:
            nama_kom = row[0]
            status_persetujuan = row[1]
            is_published = row[2]
            tgl_update = row[3]
            tren = row[4]

            if is_published == 1 and status_persetujuan == 'Disetujui':
                prio = 1
            elif status_persetujuan == 'Menunggu':
                prio = 2
            elif status_persetujuan == 'Ditolak':
                prio = 3
            else:
                prio = 4
                
            current = komoditas_dict.get(nama_kom)
            if not current:
                komoditas_dict[nama_kom] = (prio, status_persetujuan, is_published, tgl_update, tren)
            else:
                curr_prio = current[0]
                curr_date = current[3]

                if prio < curr_prio:
                    komoditas_dict[nama_kom] = (prio, status_persetujuan, is_published, tgl_update, tren)
                elif prio == curr_prio:
                    if tgl_update and curr_date and tgl_update > curr_date:
                        komoditas_dict[nama_kom] = (prio, status_persetujuan, is_published, tgl_update, tren)
                    elif tgl_update and not curr_date:
                        komoditas_dict[nama_kom] = (prio, status_persetujuan, is_published, tgl_update, tren)

        komoditas_list = []
        for nama_kom, data in komoditas_dict.items():
            prio, status_persetujuan, is_published, tgl_update, tren = data
            
            if prio == 1:
                tren_teks = f" ({tren})" if tren else ""
                badge_html = f'<span class="badge-status badge-tayang">Tayang{tren_teks}</span>'
                desc_html = f"Diperbarui: {format_tgl(tgl_update)}"
            elif prio == 2:
                badge_html = '<span class="badge-status badge-menunggu">Menunggu Review</span>'
                desc_html = "Ada di tabel antrean"
            elif prio == 3:
                badge_html = '<span class="badge-status" style="background-color: #fee2e2; color: #ef4444; border: 1px solid #fca5a5; padding: 4px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">Ditolak (Perlu Revisi)</span>'
                desc_html = "Dikembalikan ke Staf"
            else:
                badge_html = '<span class="badge-status badge-draft">Sedang Disusun</span>'
                desc_html = "Masih di-draft oleh Staf"
                
            komoditas_list.append((nama_kom, badge_html, desc_html))
        
        komoditas_list.sort(key=lambda x: x[0]) 

        for item in komoditas_list:
            has_any_data = True
            status_publikasi_html += f"""<div class="status-item-container">
<div class="status-item-title">Proyeksi {item[0]}</div>
<div class="status-item-info">
{item[1]}
<span class="status-item-desc">{item[2]}</span>
</div>
</div>
"""

        # Jika benar-benar kosong total (Tidak ada Zonasi & Tidak ada Proyeksi sama sekali)
        if not has_any_data and not best_z and not komoditas_list:
            status_publikasi_html = """<div style="display: flex; align-items: center; justify-content: center; height: 100%; min-height: 180px;">
<span style="font-size: 13px; color: #64748b; font-style: italic;">Belum ada publikasi portal yang diajukan oleh Staf.</span>
</div>"""

except Exception as e:
    st.markdown(f'<div class="error-notice"><i class="fa-solid fa-triangle-exclamation"></i> Gagal memuat antrean dan status portal: {str(e)}</div>', unsafe_allow_html=True)
    df_tampil = []
    total_antrean = 0
    status_publikasi_html = '<div class="error-notice"><i class="fa-solid fa-triangle-exclamation"></i> Data gagal dimuat.</div>'

# Render tabel
approval_rows_html = ""

if df_tampil:
    for row in df_tampil:
        tgl = row['tgl_antrean']
        tgl_str = format_tgl(tgl)
        waktu_str = tgl.strftime('%H:%M') if pd.notna(tgl) else "-"
        
        jenis = str(row['jenis_simulasi'])
        if "Proyeksi" in jenis:
            tag_html = f'<span class="tag-proyeksi">Proyeksi</span><br><span class="tag-sub">ARIMA</span>'
            url_tinjau = f'/persetujuan-proyeksi?id={row["id"]}'
        else:
            tag_html = f'<span class="tag-zonasi">Zonasi</span><br><span class="tag-sub">K-Medoids</span>'
            url_tinjau = f'/persetujuan-zonasi?id={row["id"]}'
            
        komoditas = row['komoditas'] if pd.notna(row['komoditas']) else "Agregat Total"
        model = row['model'] if pd.notna(row['model']) else ""
        pengaju = row['diajukan_oleh'] if pd.notna(row['diajukan_oleh']) else "Sistem"
        jabatan = row['jabatan'] if pd.notna(row['jabatan']) else "Staf"
        
        approval_rows_html += f"<tr><td>{tgl_str}<br><span class='tag-sub'>{waktu_str}</span></td><td>{tag_html}</td><td>{komoditas}<br><span class='model-sub'>{model}</span></td><td>{pengaju}<br><span class='tag-sub'>{jabatan}</span></td><td class='text-center'><a href='{url_tinjau}' target='_self' class='btn-tinjau'>Tinjau</a></td></tr>"
else:
    approval_rows_html = "<tr><td colspan='5' class='text-center text-muted' style='padding: 24px;'>Tidak ada dokumen yang menunggu persetujuan saat ini.</td></tr>"

st.markdown(f"""
<div class="middle-grid-2">
<!-- Kolom Kiri: Pending Approvals -->
<div class="dashboard-card h-100">
<div class="card-title mb-1">
<span>Tindakan Diperlukan (Pending Approvals)</span>
<span class="badge-light-green">{total_antrean} Total</span>
</div>
<div class="card-desc">Daftar simulasi terbaru yang menunggu persetujuan Anda.</div>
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
<div class="dashboard-card h-100 flex-column">
<div class="card-title mb-1">
<span>Status Publikasi Portal</span>
</div>
<div class="card-desc mb-20">Ringkasan modul dan komoditas yang saat ini tayang di publik.</div>
<div class="status-list-container">
{status_publikasi_html}
</div>
</div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# BOTTOM GRID (HASIL ANALISIS TERAKHIR)
# ==========================================
try:
    with conn.session as s:
        # --- C. FETCH DATA ZONASI AKTIF ---
        q_zon_perf = text("""
            SELECT z.id, z.jumlah_k, z.updated_at, z.silhouette_score, z.davies_bouldin_index
            FROM tb_simulasi_zonasi z
            INNER JOIN tb_user u ON z.id_user_pengaju = u.id
            WHERE z.is_published = 1 AND z.status_persetujuan = 'Disetujui' AND z.is_banned = 0 AND u.is_banned = 0
            ORDER BY z.updated_at DESC LIMIT 1
        """)
        res_zon_perf = s.execute(q_zon_perf).fetchone()
        
        if res_zon_perf:
            z_id = res_zon_perf[0]
            z_k = res_zon_perf[1]
            z_tgl = format_tgl(res_zon_perf[2])
            z_sil = f"{res_zon_perf[3]:.3f}" if res_zon_perf[3] is not None else "-"
            z_dbi = f"{res_zon_perf[4]:.3f}" if res_zon_perf[4] is not None else "-"
            
            q_kec = text("SELECT COUNT(id) FROM tb_detail_zonasi WHERE simulasi_id = :sid AND is_banned = 0")
            z_kec = s.execute(q_kec, {"sid": z_id}).scalar() or 0
        else:
            z_k = "-"
            z_tgl = "-"
            z_sil = "-"
            z_dbi = "-"
            z_kec = 0
            
        # --- D. FETCH DATA PROYEKSI AKTIF ---
        q_pred_perf = text("""
            SELECT 
                k.nama as komoditas, 
                p.model_arima, 
                p.mape, 
                p.rmse,
                p.proyeksi_tren, 
                p.periode_prediksi, 
                p.updated_at
            FROM tb_simulasi_prediksi p
            INNER JOIN tb_komoditas k ON p.komoditas_id = k.id
            INNER JOIN tb_user u ON p.id_user_pengaju = u.id
            WHERE p.is_published = 1 AND p.status_persetujuan = 'Disetujui' 
              AND p.is_banned = 0 AND k.is_banned = 0 AND u.is_banned = 0
            ORDER BY p.updated_at DESC
        """)
        res_pred_perf = s.execute(q_pred_perf).fetchall()
        
        pred_dict = {}
        for row in res_pred_perf:
            kom = row[0]
            if kom not in pred_dict:
                pred_dict[kom] = {
                    "model": row[1],
                    "mape": row[2],
                    "rmse": row[3],
                    "tren": row[4],
                    "periode": row[5],
                    "tgl": row[6]
                }
                
        komoditas_opts = list(pred_dict.keys())
        
except Exception as e:
    z_k = z_tgl = z_sil = z_dbi = "-"
    z_kec = 0
    komoditas_opts = []
    pred_dict = {}
    st.error(f"Gagal memuat data performa model: {str(e)}")

# TAMPILKAN KE UI MENGGUNAKAN NATIVE STREAMLIT CONTAINER CARD
with st.container(border=True):
    st.markdown("""
    <div class="mb-20">
        <div class="card-title mb-1">Performa Model Terpublikasi (Statistik)</div>
        <div class="card-desc">Ringkasan hasil simulasi yang telah disetujui dan berlaku saat ini.</div>
    </div>
    """, unsafe_allow_html=True)
    
    col_z, col_p = st.columns(2)
    
    with col_z:
        st.markdown(f"""
        <div class="active-card active-card-zonasi h-100">
            <div class="active-card-header">
                <div class="active-card-header-inner">
                    <div class="active-card-icon icon-bg-green">
                        <i class="fa-solid fa-layer-group"></i>
                    </div>
                    <div>
                        <div class="active-card-meta-title">ZONASI AKTIF</div>
                        <div class="active-card-title">K-Medoids (k = {z_k})</div>
                        <div class="active-card-subtitle">Disetujui: <strong>{z_tgl}</strong></div>
                        <div class="active-card-badge-wrap"><span class="badge-light-green fw-500">Berlaku hingga ada pembaruan</span></div>
                    </div>
                </div>
                <div class="badge-disetujui">Disetujui</div>
            </div>
            <div class="active-card-metrics">
                <div class="metric-box">
                    <div class="metric-title">Silhouette Score</div>
                    <div class="metric-val">{z_sil}</div>
                    <div class="metric-sub">Kualitas Klaster</div>
                </div>
                <div class="metric-box">
                    <div class="metric-title">Davies-Bouldin Index (DBI)</div>
                    <div class="metric-val">{z_dbi}</div>
                    <div class="metric-sub">Tingkat Pemisahan</div>
                </div>
                <div class="metric-box full-width">
                    <div class="text-center">
                        <div class="metric-val">{z_kec} Kecamatan</div>
                        <div class="metric-sub">Total Wilayah</div>
                    </div>
                    <div class="text-center">
                        <div class="metric-val">{z_k} Klaster</div>
                        <div class="metric-sub">Tingkat Zonasi</div>
                    </div>
                </div>
            </div>
            <div class="active-card-footer">
                <a href="/publikasi-zonasi" target="_self">Lihat Publikasi Zonasi <i class="fa-solid fa-chevron-right" style="font-size: 10px; margin-left: 4px;"></i></a>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
    with col_p:
        if komoditas_opts:
            kom_options = [f"ARIMA - {k}" for k in komoditas_opts]
            selected_kom_raw = st.selectbox("Pilih Komoditas", kom_options, label_visibility="collapsed")
            selected_kom = selected_kom_raw.replace("ARIMA - ", "")
            data_p = pred_dict[selected_kom]
            
            p_model_raw = str(data_p["model"]).strip() if data_p["model"] else ""
            p_model_clean = re.sub(r'^ARIMA\s*', '', p_model_raw, flags=re.IGNORECASE).strip()
            p_model_display = f"ARIMA {p_model_clean}" if p_model_clean and p_model_clean != "-" else "-"
            
            if data_p['mape'] is not None:
                mape_val = float(data_p['mape'])
                akurasi_val = 100 - mape_val
                p_akurasi = f"{akurasi_val:.2f}%"
                if mape_val < 10:
                    p_akurasi_label = "Sangat Baik"
                elif mape_val <= 20:
                    p_akurasi_label = "Baik"
                elif mape_val <= 50:
                    p_akurasi_label = "Cukup / Layak"
                else:
                    p_akurasi_label = "Buruk / Tidak Akurat"
            else:
                p_akurasi = "-"
                p_akurasi_label = "-"
                
            p_rmse = f"{data_p['rmse']:.2f}" if data_p["rmse"] is not None else "-"
            p_tren = data_p["tren"] if data_p["tren"] else "-"
            p_periode = data_p["periode"] if data_p["periode"] else "-"
            p_tgl = format_tgl(data_p["tgl"])

            if "Naik" in p_tren:
                tren_class = "text-dark-green"
                tren_icon = '<i class="fa-solid fa-arrow-trend-up"></i>'
            elif "Turun" in p_tren:
                tren_class = "text-orange"
                tren_icon = '<i class="fa-solid fa-arrow-trend-down"></i>'
            else:
                tren_class = "text-dark"
                tren_icon = '<i class="fa-solid fa-minus"></i>'
                
            st.markdown(f"""
            <div class="active-card active-card-proyeksi proyeksi-overlay-card h-100">
                <div class="active-card-header">
                    <div class="active-card-header-inner">
                        <div class="active-card-icon icon-bg-orange">
                            <i class="fa-solid fa-chart-line"></i>
                        </div>
                        <div style="width: 100%;">
                            <div class="active-card-meta-title">PROYEKSI AKTIF</div>
                            <!-- Ruang kosong pengisi Dropdown -->
                            <div class="proyeksi-dropdown-spacer"></div>
                            <div class="active-card-subtitle">Disetujui: <strong>{p_tgl}</strong></div>
                            <div class="active-card-badge-wrap"><span class="badge-light-orange fw-500">Berlaku hingga ada pembaruan</span></div>
                        </div>
                    </div>
                    <div class="badge-disetujui orange">Disetujui</div>
                </div>
                <div class="active-card-metrics metrics-grid-4">
                    <div class="metric-box-sm">
                        <div class="metric-title">Model Terbaik</div>
                        <div class="metric-val-md">{p_model_display}</div>
                        <div class="metric-sub">Orde Optimal</div>
                    </div>
                    <div class="metric-box-sm">
                        <div class="metric-title">Tingkat Akurasi</div>
                        <div class="metric-val-md">{p_akurasi}</div>
                        <div class="metric-sub">{p_akurasi_label}</div>
                    </div>
                    <div class="metric-box-sm">
                        <div class="metric-title">Proyeksi Tren</div>
                        <div class="metric-val-md {tren_class}">{p_tren} {tren_icon}</div>
                        <div class="metric-sub">Periode: {p_periode}</div>
                    </div>
                    <div class="metric-box-sm">
                        <div class="metric-title">Tingkat Error (RMSE)</div>
                        <div class="metric-val-md">{p_rmse}</div>
                        <div class="metric-sub">Ton/Ha</div>
                    </div>
                </div>
                <div class="active-card-footer">
                    <a href="/publikasi-proyeksi" target="_self">Lihat Publikasi Proyeksi <i class="fa-solid fa-chevron-right" style="font-size: 10px; margin-left: 4px;"></i></a>
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="active-card active-card-proyeksi empty-active-card h-100">
                <div class="text-muted" style="font-size: 13px;">Belum ada proyeksi terpublikasi.</div>
            </div>
            """, unsafe_allow_html=True)