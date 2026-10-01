# publikasi/zonasi.py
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
# EXPORT DETAIL KLASTER
# ==========================================
def generate_excel_zonasi(df_export_data, row_data):
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    excel_buffer = io.BytesIO()
    
    id_simulasi = row_data.get('id', '-')
    pengaju = row_data.get('pengaju', '-')
    tgl_simulasi = format_tgl(row_data.get('created_at', '-'))
    basis_data = row_data.get('tahun_basis_data', '-')
    k_val = row_data.get('jumlah_k', '-')
    sil_score = row_data.get('silhouette_score', 0)
    dbi_score = row_data.get('davies_bouldin_index', 0)
    status = row_data.get('status_persetujuan', '-')
    catatan_kabid = row_data.get('catatan_kabid', '-')
    
    with pd.ExcelWriter(excel_buffer, engine='xlsxwriter') as writer:
        df_export_data.to_excel(writer, index_label="No", startrow=9, sheet_name='Data')
        workbook = writer.book
        worksheet = writer.sheets['Data']
        
        title_format = workbook.add_format({'bold': True, 'font_size': 14})
        meta_label = workbook.add_format({'bold': True, 'font_size': 11, 'color': '#475569'})
        meta_val = workbook.add_format({'font_size': 11, 'color': '#0f172a'})
        date_format = workbook.add_format({'italic': True, 'font_size': 10, 'color': '#64748b'})
        header_format = workbook.add_format({'bold': True, 'border': 1, 'bg_color': '#f8fafc', 'align': 'center'})
        cell_format = workbook.add_format({'border': 1})
        reject_format = workbook.add_format({'font_size': 11, 'color': 'red', 'bold': True, 'italic': True})
        
        worksheet.write('A1', f'LAPORAN DETAIL SIMULASI ZONASI (ID: #{id_simulasi})', title_format)
        worksheet.write('A2', f'Diunduh pada: {waktu_sekarang}', date_format)
        
        worksheet.write('A4', 'Informasi Umum', meta_label)
        worksheet.write('A5', 'Pengaju', meta_label); worksheet.write('B5', f': {pengaju}', meta_val)
        worksheet.write('A6', 'Tanggal Simulasi', meta_label); worksheet.write('B6', f': {tgl_simulasi}', meta_val)
        worksheet.write('A7', 'Status Dokumen', meta_label); worksheet.write('B7', f': {status}', meta_val)
        
        if status == 'Ditolak':
            if pd.isna(catatan_kabid) or catatan_kabid == '': catatan_kabid = '-'
            worksheet.write('A8', 'Catatan Kabid', meta_label); worksheet.write('B8', f': {catatan_kabid}', reject_format)
        
        worksheet.write('D4', 'Parameter Algoritma', meta_label)
        worksheet.write('D5', 'Tahun Basis Data', meta_label); worksheet.write('E5', f': {basis_data}', meta_val)
        worksheet.write('D6', 'Jumlah Klaster (k)', meta_label); worksheet.write('E6', f': {k_val}', meta_val)
        
        worksheet.write('G4', 'Hasil Evaluasi', meta_label)
        worksheet.write('G5', 'Silhouette Score', meta_label); worksheet.write('H5', f': {sil_score:.3f}' if pd.notna(sil_score) else ': -', meta_val)
        worksheet.write('G6', 'Davies-Bouldin', meta_label); worksheet.write('H6', f': {dbi_score:.3f}' if pd.notna(dbi_score) else ': -', meta_val)
        
        for col_num, value in enumerate(df_export_data.columns.insert(0, 'No')):
            worksheet.write(9, col_num, value, header_format)
            
        for row_num in range(len(df_export_data)):
            worksheet.write(row_num + 10, 0, row_num + 1, cell_format)
            for col_idx in range(len(df_export_data.columns)):
                val = df_export_data.iloc[row_num, col_idx]
                if pd.isna(val) or str(val).lower() == "nan":
                    final_val = "-"
                else:
                    if col_idx in [1, 2, 3]:
                        try: final_val = round(float(val), 2)
                        except ValueError: final_val = str(val)
                    else:
                        final_val = str(val)
                worksheet.write(row_num + 10, col_idx + 1, final_val, cell_format)
                
        worksheet.set_column('A:A', 5)
        worksheet.set_column('B:B', 22)
        worksheet.set_column('C:E', 18)
        worksheet.set_column('F:H', 15)
        
    return excel_buffer.getvalue()

def generate_pdf_zonasi(df_export_data, row_data):
    if 'FPDF' not in globals(): return None
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    
    id_simulasi = row_data.get('id', '-')
    pengaju = row_data.get('pengaju', '-')
    tgl_simulasi = format_tgl(row_data.get('created_at', '-'))
    basis_data = row_data.get('tahun_basis_data', '-')
    k_val = row_data.get('jumlah_k', '-')
    sil_score = row_data.get('silhouette_score', 0)
    dbi_score = row_data.get('davies_bouldin_index', 0)
    status = row_data.get('status_persetujuan', '-')
    catatan_kabid = row_data.get('catatan_kabid', '-')
    
    class PDF(FPDF):
        def header(self):
            self.set_font('Arial', 'B', 14)
            self.cell(0, 8, f'LAPORAN DETAIL SIMULASI ZONASI (ID: #{id_simulasi})', ln=1, align='L')
            self.set_font('Arial', 'I', 10)
            self.set_text_color(100, 116, 139) 
            self.cell(0, 6, f'Diunduh pada: {waktu_sekarang}', ln=1, align='L')
            self.ln(4)
            
    pdf = PDF(orientation='L')
    pdf.add_page()
    
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", 'B', 10)
    pdf.cell(0, 6, 'INFORMASI SIMULASI', ln=1)
    pdf.set_font("Arial", '', 10)
    
    pdf.cell(35, 6, 'Pengaju', border=0)
    pdf.cell(60, 6, f': {pengaju}', border=0)
    pdf.cell(35, 6, 'Tahun Basis Data', border=0)
    pdf.cell(40, 6, f': {basis_data}', border=0)
    pdf.cell(35, 6, 'Silhouette Score', border=0)
    pdf.cell(0, 6, f': {sil_score:.3f}' if pd.notna(sil_score) else ': -', border=0, ln=1)
    
    pdf.cell(35, 6, 'Tanggal Simulasi', border=0)
    pdf.cell(60, 6, f': {tgl_simulasi}', border=0)
    pdf.cell(35, 6, 'Jumlah Klaster (k)', border=0)
    pdf.cell(40, 6, f': {k_val}', border=0)
    pdf.cell(35, 6, 'Davies-Bouldin', border=0)
    pdf.cell(0, 6, f': {dbi_score:.3f}' if pd.notna(dbi_score) else ': -', border=0, ln=1)
    
    pdf.cell(35, 6, 'Status Dokumen', border=0)
    pdf.cell(0, 6, f': {status}', border=0, ln=1)
    
    if status == 'Ditolak':
        if pd.isna(catatan_kabid) or catatan_kabid == '': catatan_kabid = '-'
        pdf.cell(35, 6, 'Catatan Kabid', border=0)
        pdf.set_text_color(255, 0, 0)
        pdf.cell(0, 6, f': {catatan_kabid}', border=0, ln=1)
        pdf.set_text_color(0, 0, 0)
        
    pdf.ln(6)
    
    pdf.set_fill_color(248, 250, 252) 
    pdf.set_font("Arial", 'B', 9)
    
    col_widths = [10, 45, 35, 45, 35, 25, 35]
    cols = ['No'] + list(df_export_data.columns)
    
    while len(col_widths) < len(cols):
        col_widths.append(25)
    
    for i, header in enumerate(cols):
        pdf.cell(col_widths[i], 8, header, border=1, fill=True, align='C')
    pdf.ln()
    
    pdf.set_font("Arial", size=9)
    for i in range(len(df_export_data)):
        pdf.cell(col_widths[0], 8, str(i + 1), border=1, align='C')
        for j in range(len(df_export_data.columns)):
            align = 'L' if j == 0 else 'C'
            val = df_export_data.iloc[i, j]
            
            if pd.isna(val) or str(val).lower() == "nan":
                text_val = "-"
            elif isinstance(val, float) and j in [1, 2, 3]:
                text_val = f"{val:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
            else:
                text_val = str(val)
                
            pdf.cell(col_widths[j+1], 8, text_val, border=1, align=align)
        pdf.ln()
        
    pdf_out = pdf.output(dest='S')
    return pdf_out.encode('latin-1') if isinstance(pdf_out, str) else bytes(pdf_out)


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
                   d.produktivitas as 'Produktivitas (Ton/Ha)', d.ketinggian as 'Ketinggian (mdpl)', 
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
               s.status_persetujuan, s.is_published, s.catatan_kabid, s.created_at, s.updated_at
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
# MODAL DETAIL 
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

    st.markdown(f"""
    <div class="modal-header-custom">
        <div class="mh-left">
            <div class="mh-icon"><span class="material-symbols-rounded">map</span></div>
            <div class="mh-text">
                <div class="mh-title">Detail Hasil Zonasi ({basis_data_str})</div>
                <div class="mh-subtitle-row">
                    <div class="mh-subtitle-group">
                        <div class="mh-subtitle">
                            <span class="sub-item">Model: K-Medoids (k={k_str})</span>
                        </div>
                        <div class="mh-date">
                            <span class="date-item">Terakhir Diperbarui: <b>{updated_str}</b></span>
                        </div>
                    </div>
                    <div class="mh-pill-desktop">
                        <span class="status-pill {badge_class}"><span class="material-symbols-rounded">{icon_status}</span> {status_text}</span>
                    </div>
                </div>
                <div class="mh-pill-mobile">
                    <span class="status-pill {badge_class}"><span class="material-symbols-rounded">{icon_status}</span> {status_text}</span>
                </div>
            </div>
        </div>
    </div>
    """.replace('\n', ''), unsafe_allow_html=True)

    df_detail = get_detail_data(sim_id)

    if not df_detail.empty:
        c_viz, c_metrik = st.columns([7, 3], vertical_alignment="top")

        with c_viz:
            st.markdown('<div class="section-title-with-icon">Pemetaan Wilayah Zonasi</div><span class="map-wrapper-marker d-none"></span>', unsafe_allow_html=True)
            render_peta_zonasi(df_detail, tahun_basis_data=basis_data_str)

        with c_metrik:
            sil_score = row.get('silhouette_score')
            dbi_score = row.get('davies_bouldin_index')
            sil_str = f"{sil_score:.3f}" if pd.notna(sil_score) else "-"
            dbi_str = f"{dbi_score:.3f}" if pd.notna(dbi_score) else "-"

            st.markdown('<div class="section-title-with-icon">Kinerja Model</div>', unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="eval-cards-container">
                <div class="eval-card-small">
                    <div class="ec-title">Silhouette Score</div>
                    <div class="ec-value">{sil_str}</div>
                </div>
                <div class="eval-card-small">
                    <div class="ec-title">Davies-Bouldin Index</div>
                    <div class="ec-value">{dbi_str}</div>
                </div>
            </div>
            """.replace('\n', ''), unsafe_allow_html=True)

    st.markdown('<div class="section-title-with-icon title-anggota">Anggota Klaster</div>', unsafe_allow_html=True)

    html_trs = ""
    if not df_detail.empty:
        total_kec = len(df_detail)
        for klaster_name, group in df_detail.groupby('Klaster'):
            jml = len(group)
            pct = (jml / total_kec) * 100
            kec_list = ", ".join(group['Kecamatan'].tolist())

            html_trs += f"""<tr>
            <td class="col-klaster">{klaster_name}</td>
            <td class="col-jumlah">{jml} Kecamatan</td>
            <td class="col-persen">{pct:.2f}%</td>
            <td>{kec_list}</td>
            </tr>"""
    else:
        html_trs = "<tr><td colspan='4' class='center'>Data detail tidak ditemukan</td></tr>"

    st.markdown(f"""<div class="table-ringkasan-wrapper">
    <table class="table-ringkasan">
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

    df_export = get_detail_data(sim_id)

    c_dl, c_aksi, c_tutup = st.columns([1, 1, 1])

    with c_dl:
        st.markdown('<span class="btn-dl-marker"></span>', unsafe_allow_html=True)
        with st.popover("Unduh Laporan", icon=":material/download:", use_container_width=True):
            st.markdown("<div class='export-format-label'>Pilih Format:</div>", unsafe_allow_html=True)
            
            excel_data = generate_excel_zonasi(df_export, row.to_dict())
            st.download_button(label="Excel (.xlsx)", data=excel_data, file_name=f"Data_Zonasi_{sim_id}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True, key=f"dl_xl_{sim_id}")
            
            pdf_data = generate_pdf_zonasi(df_export, row.to_dict())
            if pdf_data:
                st.download_button(label="PDF (.pdf)", data=pdf_data, file_name=f"Data_Zonasi_{sim_id}.pdf", mime="application/pdf", use_container_width=True, key=f"dl_pdf_{sim_id}")

    with c_aksi:
        if is_pub == 1:
            st.markdown('<span class="btn-aksi-tarik d-none"></span>', unsafe_allow_html=True)
            with st.popover("Tarik Portal", icon=":material/cloud_off:", use_container_width=True):
                st.markdown("**Konfirmasi Penarikan**")
                st.warning("Peta ini akan disembunyikan dari portal publik.")
                if st.button("Ya, Tarik", use_container_width=True, type="primary", key=f"ya_tarik_{sim_id}"):
                    toggle_publikasi(sim_id, 0)
                    st.rerun()
        else:
            st.markdown('<span class="btn-aksi-terbit d-none"></span>', unsafe_allow_html=True)
            with st.popover("Terbitkan", icon=":material/campaign:", use_container_width=True):
                st.markdown("**Konfirmasi Publikasi**")
                st.warning("Peta lain yang sedang tayang akan otomatis diturunkan.")
                if st.button("Ya, Terbitkan", use_container_width=True, type="primary", key=f"ya_terbit_{sim_id}"):
                    toggle_publikasi(sim_id, 1)
                    st.rerun()

    with c_tutup:
        st.markdown('<span class="btn-tutup-marker"></span>', unsafe_allow_html=True)
        if st.button("Tutup", use_container_width=True, key=f"ttp_{sim_id}"):
            st.rerun()

# ==========================================
# DIALOG UNTUK TABEL UTAMA (Konfirmasi Tanpa Detail)
# ==========================================
@st.dialog("Konfirmasi Publikasi")
def modal_terbitkan_luar(sim_id, tahun_basis):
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
def modal_tarik_luar(sim_id):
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
    st.markdown('<div class="table-title-container">Manajemen Publikasi Portal (Zonasi)</div>', unsafe_allow_html=True)

    df_table = df_publikasi.copy()

    # Pagination 
    pageSize = 10  
    total_data_tampil = len(df_table)
    if total_data_tampil > 0:
        import math
        total_pages = math.ceil(total_data_tampil / pageSize)
        if "page_publikasi" not in st.session_state: st.session_state.page_publikasi = 1
        if st.session_state.page_publikasi > total_pages: st.session_state.page_publikasi = 1
            
        start_idx = (st.session_state.page_publikasi - 1) * pageSize
        end_idx = min(start_idx + pageSize, total_data_tampil)
        df_paged = df_table.reset_index(drop=True).iloc[start_idx:end_idx]
        nomor_urut = start_idx + 1
    else:
        df_paged = pd.DataFrame()
        total_pages = 1
        nomor_urut = 1

    # TABLE GRID
    with st.container():
        st.markdown('<span class="table-wrapper-marker d-none"></span>', unsafe_allow_html=True)
        hc_ratios = [0.8, 2, 2.5, 2, 2.7] 
        hc = st.columns(hc_ratios)

        hc[0].markdown("<div class='header-text center table-header-marker'>No.</div>", unsafe_allow_html=True)        
        hc[1].markdown("<div class='header-text'>Tanggal Diperbarui</div>", unsafe_allow_html=True)
        hc[2].markdown("<div class='header-text'>Tahun Basis Data</div>", unsafe_allow_html=True)
        hc[3].markdown("<div class='header-text center'>Status Tayang</div>", unsafe_allow_html=True)
        hc[4].markdown("<div class='header-text center'>Aksi Publikasi</div>", unsafe_allow_html=True)

        if not df_paged.empty:
            iterasi = 0 
            for _, row in df_paged.iterrows():
                c = st.columns(hc_ratios)
                kelas_akhir = "baris-terakhir" if iterasi == (len(df_paged) - 1) else ""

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
                                modal_tarik_luar(row['id'])
                        else:
                            st.markdown('<span class="btn-pub-col-marker btn-terbit d-none"></span>', unsafe_allow_html=True)
                            if st.button("Terbitkan", icon=":material/campaign:", key=f"btn_pub_{row['id']}", use_container_width=True):
                                modal_terbitkan_luar(row['id'], row['tahun_basis_data'])

                iterasi += 1
                nomor_urut += 1
        else:
            st.markdown("<div class='empty-filter-msg'>Tidak ada data peta yang telah disetujui.</div>", unsafe_allow_html=True)

    # FOOTER & PAGINATION 
    col_info, col_pag = st.columns([1, 1], vertical_alignment="center")
    
    with col_info:
        if total_data_tampil > 0:
            st.markdown(f'<div class="footer-info-text">Menampilkan {start_idx + 1} - {end_idx} dari {total_data_tampil} data</div>', unsafe_allow_html=True)
            
    with col_pag:
        if total_pages > 1:
            st.markdown('<span class="pagination-marker"></span>', unsafe_allow_html=True)
            
            max_visible = 3
            if total_pages <= max_visible:
                start_page = 1
                end_page = total_pages
            else:
                if st.session_state.page_publikasi <= 2:
                    start_page = 1
                    end_page = 3
                elif st.session_state.page_publikasi >= total_pages - 1:
                    start_page = total_pages - 2
                    end_page = total_pages
                else:
                    start_page = st.session_state.page_publikasi - 1
                    end_page = st.session_state.page_publikasi + 1
            
            visible_pages = list(range(start_page, end_page + 1))
            total_columns = len(visible_pages) + 2
            
            p_cols = st.columns(total_columns)
            
            with p_cols[0]:
                if st.button("", icon=":material/chevron_left:", key="prev_page_pub", disabled=(st.session_state.page_publikasi == 1)):
                    st.session_state.page_publikasi -= 1
                    st.rerun()
            
            for idx, i in enumerate(visible_pages):
                with p_cols[idx + 1]:
                    is_active = (i == st.session_state.page_publikasi)
                    btn_type = "primary" if is_active else "secondary"
                    if st.button(str(i), key=f"page_pub_{i}", type=btn_type):
                        st.session_state.page_publikasi = i
                        st.rerun()
                        
            with p_cols[-1]:
                if st.button("", icon=":material/chevron_right:", key="next_page_pub", disabled=(st.session_state.page_publikasi == total_pages)):
                    st.session_state.page_publikasi += 1
                    st.rerun()