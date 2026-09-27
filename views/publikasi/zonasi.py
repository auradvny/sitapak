import streamlit as st
import pandas as pd
import os
import io
import json
import plotly.express as px
from sqlalchemy import text
from datetime import datetime
from components.maps import render_peta_zonasi

try:
    from fpdf import FPDF
except ImportError:
    pass

# Load CSS
try:
    from components.styles import load_publikasi_zonasi_css
    load_publikasi_zonasi_css()
except:
    pass

# ==========================================
# DATABASE ACTIONS
# ==========================================
def format_tgl(dt):
    if pd.isna(dt) or dt is None: return "-"
    if isinstance(dt, str): 
        try: dt = pd.to_datetime(dt) 
        except: return dt
    bulan_indo = {1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'Mei', 6: 'Jun', 
                  7: 'Jul', 8: 'Agt', 9: 'Sep', 10: 'Okt', 11: 'Nov', 12: 'Des'}
    return f"{dt.day:02d} {bulan_indo[dt.month]} {dt.year}, {dt.strftime('%H:%M')}"

def get_detail_data(sim_id):
    try:
        conn = st.connection("mysql", type="sql")
        query = """
            SELECT k.nama as 'Kecamatan', d.luas_lahan as 'Luas Lahan (Ha)', 
                   d.produktivitas as 'Produktivitas (Ku/Ha)', d.ketinggian as 'Ketinggian (mdpl)', 
                   d.nama_klaster as 'Klaster',
                   CASE WHEN d.is_medoid = 1 THEN 'Pusat Klaster' ELSE 'Anggota' END as 'Status'
            FROM tb_detail_zonasi d
            JOIN tb_kecamatan k ON d.kecamatan_id = k.id
            WHERE d.simulasi_id = :sim_id AND d.is_banned = 0
            ORDER BY d.nama_klaster ASC, d.is_medoid DESC
        """
        return conn.query(query, params={"sim_id": int(sim_id)}, ttl=0)
    except Exception as e:
        return pd.DataFrame()

def toggle_publikasi(sim_id, target_status):
    try:
        conn = st.connection("mysql", type="sql")
        with conn.session as s:
            if target_status == 1:
                query_unpublish_all = text("""
                    UPDATE tb_simulasi_zonasi 
                    SET is_published = 0 
                    WHERE is_published = 1
                """)
                s.execute(query_unpublish_all)

            query_update = text("""
                UPDATE tb_simulasi_zonasi 
                SET is_published = :status 
                WHERE id = :id
            """)
            s.execute(query_update, {"status": target_status, "id": sim_id})
            s.commit()

        pesan = "Peta berhasil diterbitkan ke portal publik!" if target_status == 1 else "Peta ditarik dari portal publik."
        icon = ":material/public:" if target_status == 1 else ":material/visibility_off:"
        st.session_state.notif_toast = {"pesan": pesan, "icon": icon}
    except Exception as e:
        st.error(f"Terjadi kesalahan: {e}")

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
        <div class="welcome-subtitle">Kelola penayangan Peta Zonasi untuk masyarakat luas (Portal Publik). Hanya satu peta aktif per periode.</div>
    </div>
</div>
""", unsafe_allow_html=True)

if "notif_toast" in st.session_state:
    st.toast(st.session_state.notif_toast["pesan"], icon=st.session_state.notif_toast["icon"])
    del st.session_state.notif_toast

# ==========================================
# DATA
# ==========================================
df_publikasi = pd.DataFrame()
try:
    conn = st.connection("mysql", type="sql")
    query = """
        SELECT s.id, s.id_user_pengaju, u.nama AS pengaju, s.tahun_basis_data, 
               s.jumlah_k, s.silhouette_score, s.davies_bouldin_index, 
               s.status_persetujuan, s.is_published, s.updated_at
        FROM tb_simulasi_zonasi s
        LEFT JOIN tb_user u ON s.id_user_pengaju = u.id
        WHERE s.status_persetujuan = 'Disetujui' AND s.is_banned = 0
        ORDER BY s.is_published DESC, s.updated_at DESC
    """
    df_publikasi = conn.query(query, ttl=0)
    
    if not df_publikasi.empty:
        df_publikasi = df_publikasi.sort_values(by=['is_published', 'updated_at'], ascending=[False, False]).reset_index(drop=True)
        
except Exception as e:
    st.error(f"Gagal memuat data: {e}")

# ==========================================
# STATISTIK KARTU
# ==========================================
jml_disetujui = len(df_publikasi)
jml_tayang = len(df_publikasi[df_publikasi['is_published'] == 1]) if not df_publikasi.empty else 0
jml_internal = jml_disetujui - jml_tayang

st.markdown(f"""
<div class="kabid-stats-container">
    <div class="k-card k-card-total">
        <div class="k-card-body">
            <div class="k-icon-wrapper i-total"><span class="material-symbols-rounded">fact_check</span></div>
            <div class="k-text-wrapper">
                <div class="k-title">Total Disetujui</div>
                <div class="k-value">{jml_disetujui}</div>
            </div>
        </div>
    </div>
    <div class="k-card k-card-publik">
        <div class="k-card-body">
            <div class="k-icon-wrapper i-publik"><span class="material-symbols-rounded">public</span></div>
            <div class="k-text-wrapper">
                <div class="k-title">Tayang di Publik</div>
                <div class="k-value">{jml_tayang}</div>
            </div>
        </div>
    </div>
    <div class="k-card k-card-internal">
        <div class="k-card-body">
            <div class="k-icon-wrapper i-internal"><span class="material-symbols-rounded">visibility_off</span></div>
            <div class="k-text-wrapper">
                <div class="k-title">Internal Saja</div>
                <div class="k-value">{jml_internal}</div>
            </div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# MODAL DETAIL & GRAFIK (HUMAS/PRESENTER)
# ==========================================
@st.dialog(" ", width="large")
def modal_tinjau(row):
    sim_id = row['id']
    is_pub = row.get('is_published', 0)

    badge_class = "p-aktif-publik" if is_pub == 1 else "p-internal"
    icon_status = "public" if is_pub == 1 else "visibility_off"
    status_text = "Tayang di Publik" if is_pub == 1 else "Internal Saja"

    basis_data_str = row.get('tahun_basis_data', '-')
    k_str = row.get('jumlah_k', '-')
    updated_str = format_tgl(row.get('updated_at'))

    # PERBAIKAN: Layout Header Modal disamakan dengan persetujuan (tanggal pindah ke bawah, ada pill mobile)
    st.markdown(f"""
    <div class="modal-header-custom">
        <div class="mh-left">
            <div class="mh-icon"><span class="material-symbols-rounded">map</span></div>
            <div class="mh-text">
                <div class="mh-title">Detail Hasil Zonasi ({basis_data_str})</div>
                <div class="mh-subtitle-row">
                    <div class="mh-subtitle">
                        <span class="sub-item">Model: K-Medoids (k={k_str})</span>
                    </div>
                    <div class="mh-pill-desktop">
                        <span class="status-pill {badge_class}"><span class="material-symbols-rounded">{icon_status}</span> {status_text}</span>
                    </div>
                </div>
                <div class="mh-date">
                    <span class="date-item">Tanggal ACC: <b>{updated_str}</b></span>
                </div>
                <div class="mh-pill-mobile">
                    <span class="status-pill {badge_class}"><span class="material-symbols-rounded">{icon_status}</span> {status_text}</span>
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    df_detail = get_detail_data(sim_id)

    if not df_detail.empty:
        c_viz, c_metrik = st.columns([7, 3], vertical_alignment="top")

        with c_viz:
            st.markdown('<div class="section-title-with-icon">Pemetaan Wilayah Zonasi</div>', unsafe_allow_html=True)
            render_peta_zonasi(df_detail)

        with c_metrik:
            sil_score = row.get('silhouette_score')
            dbi_score = row.get('davies_bouldin_index')
            sil_str = f"{sil_score:.3f}" if pd.notna(sil_score) else "-"
            dbi_str = f"{dbi_score:.3f}" if pd.notna(dbi_score) else "-"

            st.markdown('<div class="section-title-with-icon">Kinerja Model</div>', unsafe_allow_html=True)
            st.markdown(f"""
            <div style="display: flex; flex-direction: column; gap: 16px; margin-top: 8px;">
                <div class="eval-card-small" style="display: flex; flex-direction: column; align-items: flex-start; gap: 4px; padding: 16px; width: 100%;">
                    <div class="ec-title" style="margin-bottom: 0;">Silhouette Score</div>
                    <div class="ec-value" style="font-size: 24px;">{sil_str}</div>
                </div>
                <div class="eval-card-small" style="display: flex; flex-direction: column; align-items: flex-start; gap: 4px; padding: 16px; width: 100%;">
                    <div class="ec-title" style="margin-bottom: 0;">Davies-Bouldin Index</div>
                    <div class="ec-value" style="font-size: 24px;">{dbi_str}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown('<div class="section-title-with-icon">Anggota Klaster</div>', unsafe_allow_html=True)

    html_trs = ""
    if not df_detail.empty:
        total_kec = len(df_detail)
        for klaster_name, group in df_detail.groupby('Klaster'):
            jml = len(group)
            pct = (jml / total_kec) * 100
            kec_list = ", ".join(group['Kecamatan'].tolist())

            html_trs += f"""<tr>
            <td style="font-weight:600; width:15%;">{klaster_name}</td>
            <td style="width:20%;">{jml} Kecamatan</td>
            <td style="width:15%;">{pct:.2f}%</td>
            <td>{kec_list}</td>
            </tr>"""
    else:
        html_trs = "<tr><td colspan='4' class='text-center'>Data detail tidak ditemukan</td></tr>"

    st.markdown(f"""<div class="table-ringkasan-wrapper">
    <table class="table-ringkasan" style="width:100%;">
    <thead>
        <tr>
            <th>Klaster</th>
            <th>Jumlah Kecamatan</th>
            <th>Persentase</th>
            <th>Kecamatan</th>
        </tr>
    </thead>
    <tbody>
        {html_trs}
    </tbody>
    <tfoot>
        <tr>
            <td>Total</td>
            <td>{len(df_detail) if not df_detail.empty else 0} Kecamatan</td>
            <td>100%</td>
            <td>—</td>
        </tr>
    </tfoot>
    </table>
    </div>""", unsafe_allow_html=True)

    st.markdown('<div class="modal-footer-spacing"></div>', unsafe_allow_html=True)

    c_space, c_dl, c_tutup = st.columns([4, 2.5, 1.5])

    with c_dl:
        st.markdown('<span class="btn-dl-marker"></span>', unsafe_allow_html=True)
        if st.button("Unduh Laporan", icon=":material/download:", use_container_width=True, key=f"dl_{sim_id}"):
            pass 

    with c_tutup:
        st.markdown('<span class="btn-tutup-marker"></span>', unsafe_allow_html=True)
        if st.button("Tutup", use_container_width=True, key=f"ttp_{sim_id}"):
            st.rerun()

# ==========================================
# MODAL KONFIRMASI PUBLIKASI & PENARIKAN
# ==========================================
@st.dialog("Konfirmasi Publikasi")
def modal_terbitkan(sim_id, tahun_basis):
    st.info(f"Apakah Anda yakin ingin menayangkan Peta Zonasi ({tahun_basis}) ini? Peta lain yang sedang tayang saat ini akan otomatis diturunkan.")
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Ya, Terbitkan", use_container_width=True, type="primary", icon=":material/campaign:"):
            toggle_publikasi(sim_id, 1)
            st.rerun()
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

@st.dialog("Konfirmasi Penarikan")
def modal_tarik(sim_id):
    st.warning("Apakah Anda yakin ingin menarik peta ini? Peta ini akan disembunyikan dari portal publik masyarakat.")
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Ya, Tarik", use_container_width=True, type="primary", icon=":material/cloud_off:"):
            toggle_publikasi(sim_id, 0)
            st.rerun()
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

# ==========================================
# TABLE UTAMA (RINGKAS)
# ==========================================
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
    st.markdown('<div class="table-title-container">Manajemen Publikasi Portal</div>', unsafe_allow_html=True)

    df_table = df_publikasi.copy()

    with st.container():
        st.markdown('<span class="table-wrapper-marker d-none"></span>', unsafe_allow_html=True)
        hc_ratios = [0.8, 2, 2.5, 2, 2.7] 
        hc = st.columns(hc_ratios)

        hc[0].markdown("<div class='header-text center table-header-marker'>No.</div>", unsafe_allow_html=True)        
        hc[1].markdown("<div class='header-text'>Tanggal Disetujui</div>", unsafe_allow_html=True)
        hc[2].markdown("<div class='header-text'>Tahun Basis Data</div>", unsafe_allow_html=True)
        hc[3].markdown("<div class='header-text center'>Status Tayang</div>", unsafe_allow_html=True)
        hc[4].markdown("<div class='header-text center'>Aksi Publikasi</div>", unsafe_allow_html=True)

        if not df_table.empty:
            iterasi = 0 
            nomor_urut = 1
            for _, row in df_table.iterrows():
                c = st.columns(hc_ratios)
                kelas_akhir = "baris-terakhir" if iterasi == (len(df_table) - 1) else ""

                is_pub = row['is_published']
                if is_pub == 1:
                    badge = '<span class="status-badge badge-publik"><span class="material-symbols-rounded">public</span> Tayang</span>'
                else:
                    badge = '<span class="status-badge badge-internal"><span class="material-symbols-rounded">visibility_off</span> Internal</span>'

                tgl_str = format_tgl(row['updated_at'])
                basis_data = str(row['tahun_basis_data'])

                c[0].markdown(f"<div class='row-text center table-row-marker {kelas_akhir}'>{nomor_urut}</div>", unsafe_allow_html=True)                
                c[1].markdown(f"<div class='row-text'>{tgl_str}</div>", unsafe_allow_html=True)
                c[2].markdown(f"<div class='row-text'>{basis_data}</div>", unsafe_allow_html=True)
                c[3].markdown(f"<div class='row-text center'>{badge}</div>", unsafe_allow_html=True)

                with c[4]:
                    b_cols = st.columns([1, 1.2]) 

                    with b_cols[0]:
                        st.markdown('<span class="btn-tinjau-col-marker d-none"></span>', unsafe_allow_html=True)
                        if st.button("Detail", icon=":material/visibility:", key=f"det_{row['id']}", use_container_width=True):
                            modal_tinjau(row)

                    with b_cols[1]:
                        if is_pub == 1:
                            st.markdown('<span class="btn-pub-col-marker btn-tarik d-none"></span>', unsafe_allow_html=True)
                            if st.button("Tarik Portal", icon=":material/cloud_off:", key=f"btn_unpub_{row['id']}", use_container_width=True):
                                modal_tarik(row['id'])
                        else:
                            st.markdown('<span class="btn-pub-col-marker btn-terbit d-none"></span>', unsafe_allow_html=True)
                            if st.button("Terbitkan", icon=":material/campaign:", key=f"btn_pub_{row['id']}", use_container_width=True):
                                modal_terbitkan(row['id'], row['tahun_basis_data'])

                iterasi += 1
                nomor_urut += 1
        else:
            st.markdown("<div class='empty-filter-msg'>Tidak ada data peta yang telah disetujui.</div>", unsafe_allow_html=True)