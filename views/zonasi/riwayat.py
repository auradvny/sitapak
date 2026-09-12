# zonasi/riwayat.py
import streamlit as st
import pandas as pd
import os
import io
from sqlalchemy import text
from datetime import datetime

try:
    from components.styles import load_zonasi_riwayat_css
except:
    pass 

try:
    from fpdf import FPDF
except ImportError:
    pass

# ==========================================
# CSS
# ==========================================
try:
    load_zonasi_riwayat_css()
except:
    pass

# ==========================================
# FUNGSI EXPORT (EXCEL & PDF) & DB ACTION
# ==========================================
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

def ajukan_ke_kabid(sim_id):
    try:
        conn = st.connection("mysql", type="sql")
        with conn.session as s:
            s.execute(text("UPDATE tb_simulasi_zonasi SET status_persetujuan = 'Menunggu', updated_at = NOW() WHERE id = :id"), {"id": sim_id})
            s.commit()
        # Simpan notifikasi ke session state
        st.session_state.notif_toast = {"pesan": "Draft berhasil diajukan ke antrean Kabid!", "icon": ":material/check_circle:"}
    except Exception as e:
        st.error(f"Gagal mengajukan simulasi: {e}")

def tarik_pengajuan(sim_id):
    try:
        conn = st.connection("mysql", type="sql")
        with conn.session as s:
            s.execute(text("UPDATE tb_simulasi_zonasi SET status_persetujuan = 'Draft', updated_at = NOW() WHERE id = :id"), {"id": sim_id})
            s.commit()
        st.session_state.notif_toast = {"pesan": "Pengajuan berhasil ditarik kembali ke Draft!", "icon": ":material/undo:"}
    except Exception as e:
        st.error(f"Gagal menarik pengajuan: {e}")

def arsipkan_simulasi(sim_id):
    try:
        conn = st.connection("mysql", type="sql")
        with conn.session as s:
            s.execute(text("UPDATE tb_simulasi_zonasi SET status_persetujuan = 'Diarsipkan', updated_at = NOW() WHERE id = :id"), {"id": sim_id})
            s.commit()
        # Simpan notifikasi ke session state
        st.session_state.notif_toast = {"pesan": "Data berhasil diarsipkan!", "icon": ":material/archive:"}
    except Exception as e:
        st.error(f"Gagal mengarsipkan simulasi: {e}")

def generate_excel_zonasi(df_export_data, row_data):
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    excel_buffer = io.BytesIO()
    
    # Ekstraksi Metadata dari row_data
    id_simulasi = row_data.get('id', '-')
    pengaju = row_data.get('pengaju', '-')
    tgl_simulasi = row_data.get('tanggal', '-')
    basis_data = row_data.get('tahun_basis_data', '-')
    k_val = row_data.get('jumlah_k', '-')
    sil_score = row_data.get('silhouette_score', 0)
    dbi_score = row_data.get('davies_bouldin_index', 0)
    status = row_data.get('status_persetujuan', '-')
    
    with pd.ExcelWriter(excel_buffer, engine='xlsxwriter') as writer:
        # Geser tabel ke baris 10 untuk memberi ruang bagi Kop Laporan
        df_export_data.to_excel(writer, index_label="No", startrow=9, sheet_name='Data')
        workbook = writer.book
        worksheet = writer.sheets['Data']
        
        # Format Style
        title_format = workbook.add_format({'bold': True, 'font_size': 14})
        meta_label = workbook.add_format({'bold': True, 'font_size': 11, 'color': '#475569'})
        meta_val = workbook.add_format({'font_size': 11, 'color': '#0f172a'})
        date_format = workbook.add_format({'italic': True, 'font_size': 10, 'color': '#64748b'})
        header_format = workbook.add_format({'bold': True, 'border': 1, 'bg_color': '#f8fafc', 'align': 'center'})
        cell_format = workbook.add_format({'border': 1})
        
        # Tulis Judul & Waktu Unduh
        worksheet.write('A1', f'LAPORAN DETAIL SIMULASI ZONASI (ID: #{id_simulasi})', title_format)
        worksheet.write('A2', f'Diunduh pada: {waktu_sekarang}', date_format)
        
        # Blok Kiri: Informasi Umum
        worksheet.write('A4', 'Informasi Umum', meta_label)
        worksheet.write('A5', 'Pengaju', meta_label); worksheet.write('B5', f': {pengaju}', meta_val)
        worksheet.write('A6', 'Tanggal Simulasi', meta_label); worksheet.write('B6', f': {tgl_simulasi}', meta_val)
        worksheet.write('A7', 'Status Dokumen', meta_label); worksheet.write('B7', f': {status}', meta_val)
        
        # Blok Tengah: Parameter
        worksheet.write('D4', 'Parameter Algoritma', meta_label)
        worksheet.write('D5', 'Tahun Basis Data', meta_label); worksheet.write('E5', f': {basis_data}', meta_val)
        worksheet.write('D6', 'Jumlah Klaster (k)', meta_label); worksheet.write('E6', f': {k_val}', meta_val)
        
        # Blok Kanan: Evaluasi
        worksheet.write('G4', 'Hasil Evaluasi', meta_label)
        worksheet.write('G5', 'Silhouette Score', meta_label); worksheet.write('H5', f': {sil_score:.3f}' if pd.notna(sil_score) else ': -', meta_val)
        worksheet.write('G6', 'Davies-Bouldin', meta_label); worksheet.write('H6', f': {dbi_score:.3f}' if pd.notna(dbi_score) else ': -', meta_val)
        
        # Terapkan Format Header Tabel
        for col_num, value in enumerate(df_export_data.columns.insert(0, 'No')):
            worksheet.write(9, col_num, value, header_format)
            
        # Terapkan Format Isi Tabel
        for row_num in range(len(df_export_data)):
            worksheet.write(row_num + 10, 0, row_num + 1, cell_format)
            for col_idx in range(len(df_export_data.columns)):
                val = df_export_data.iloc[row_num, col_idx]
                worksheet.write(row_num + 10, col_idx + 1, str(val) if pd.notna(val) else "-", cell_format)
                
        # Lebar Kolom
        worksheet.set_column('A:A', 5)
        worksheet.set_column('B:B', 22)
        worksheet.set_column('C:E', 18)
        worksheet.set_column('F:H', 15)
        
    return excel_buffer.getvalue()

def generate_pdf_zonasi(df_export_data, row_data):
    if 'FPDF' not in globals():
        return None
        
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    
    # Ekstraksi Metadata
    id_simulasi = row_data.get('id', '-')
    pengaju = row_data.get('pengaju', '-')
    tgl_simulasi = row_data.get('tanggal', '-')
    basis_data = row_data.get('tahun_basis_data', '-')
    k_val = row_data.get('jumlah_k', '-')
    sil_score = row_data.get('silhouette_score', 0)
    dbi_score = row_data.get('davies_bouldin_index', 0)
    status = row_data.get('status_persetujuan', '-')
    
    class PDF(FPDF):
        def header(self):
            self.set_font('Arial', 'B', 14)
            self.cell(0, 8, f'LAPORAN DETAIL SIMULASI ZONASI (ID: #{id_simulasi})', ln=1, align='L')
            self.set_font('Arial', 'I', 10)
            self.set_text_color(100, 116, 139) 
            self.cell(0, 6, f'Diunduh pada: {waktu_sekarang}', ln=1, align='L')
            self.ln(4)
            
    # Menggunakan orientasi Landscape (L) agar tabel muat banyak kolom
    pdf = PDF(orientation='L')
    pdf.add_page()
    
    # --- BLOK METADATA ---
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", 'B', 10)
    pdf.cell(0, 6, 'INFORMASI SIMULASI', ln=1)
    pdf.set_font("Arial", '', 10)
    
    # Baris 1 Metadata
    pdf.cell(35, 6, 'Pengaju', border=0)
    pdf.cell(60, 6, f': {pengaju}', border=0)
    pdf.cell(35, 6, 'Tahun Basis Data', border=0)
    pdf.cell(40, 6, f': {basis_data}', border=0)
    pdf.cell(35, 6, 'Silhouette Score', border=0)
    pdf.cell(0, 6, f': {sil_score:.3f}' if pd.notna(sil_score) else ': -', border=0, ln=1)
    
    # Baris 2 Metadata
    pdf.cell(35, 6, 'Tanggal Simulasi', border=0)
    pdf.cell(60, 6, f': {tgl_simulasi}', border=0)
    pdf.cell(35, 6, 'Jumlah Klaster (k)', border=0)
    pdf.cell(40, 6, f': {k_val}', border=0)
    pdf.cell(35, 6, 'Davies-Bouldin', border=0)
    pdf.cell(0, 6, f': {dbi_score:.3f}' if pd.notna(dbi_score) else ': -', border=0, ln=1)
    
    # Baris 3 Metadata
    pdf.cell(35, 6, 'Status Dokumen', border=0)
    pdf.cell(0, 6, f': {status}', border=0, ln=1)
    pdf.ln(6)
    
    # --- BLOK TABEL ---
    pdf.set_fill_color(248, 250, 252) 
    pdf.set_font("Arial", 'B', 9)
    
    # Rasio kolom untuk Landscape A4
    col_widths = [10, 45, 35, 45, 35, 25, 35]
    cols = ['No'] + list(df_export_data.columns)
    
    for i, header in enumerate(cols):
        pdf.cell(col_widths[i], 8, header, border=1, fill=True, align='C')
    pdf.ln()
    
    pdf.set_font("Arial", size=9)
    for i in range(len(df_export_data)):
        pdf.cell(col_widths[0], 8, str(i + 1), border=1, align='C')
        for j in range(len(df_export_data.columns)):
            align = 'L' if j == 0 else 'C'
            val = df_export_data.iloc[i, j]
            
            # Format desimal agar rapi di PDF
            if isinstance(val, float) and j in [1, 2, 3]:
                text_val = f"{val:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
            else:
                text_val = str(val) if pd.notna(val) else "-"
                
            pdf.cell(col_widths[j+1], 8, text_val, border=1, align=align)
        pdf.ln()
        
    pdf_out = pdf.output(dest='S')
    pdf_bytes = pdf_out.encode('latin-1') if isinstance(pdf_out, str) else bytes(pdf_out)
    return pdf_bytes

def generate_excel_riwayat(df_export_data, page_title_val, filter_teks=""):
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    excel_buffer = io.BytesIO()
    
    with pd.ExcelWriter(excel_buffer, engine='xlsxwriter') as writer:
        offset = 1 if filter_teks != "" else 0
        df_export_data.to_excel(writer, index_label="No", startrow=3 + offset, sheet_name='Data')
        workbook = writer.book
        worksheet = writer.sheets['Data']
        
        title_format = workbook.add_format({'bold': True, 'font_size': 14})
        filter_format = workbook.add_format({'font_size': 11, 'color': '#0369a1', 'italic': True})
        date_format = workbook.add_format({'italic': True, 'font_size': 11, 'color': '#64748b'})
        header_format = workbook.add_format({'bold': True, 'border': 1, 'bg_color': '#f8fafc', 'align': 'center'})
        cell_format = workbook.add_format({'border': 1})
        
        worksheet.write('A1', f'DATA {page_title_val.upper()}', title_format)
        
        row_idx = 1
        if filter_teks:
            worksheet.write(row_idx, 0, filter_teks, filter_format)
            row_idx += 1
            
        worksheet.write(row_idx, 0, f'Tanggal Tarikan: {waktu_sekarang}', date_format)
        
        for col_num, value in enumerate(df_export_data.columns.insert(0, 'No')):
            worksheet.write(3 + offset, col_num, value, header_format)
            
        for row_num in range(len(df_export_data)):
            worksheet.write(row_num + 4 + offset, 0, row_num + 1, cell_format)
            for c in range(len(df_export_data.columns)):
                worksheet.write(row_num + 4 + offset, c + 1, str(df_export_data.iloc[row_num, c]), cell_format)
                
        worksheet.set_column('A:A', 6)
        worksheet.set_column('B:B', 20)
        worksheet.set_column('C:C', 25)
        worksheet.set_column('D:F', 15)
        worksheet.set_column('G:G', 20)
                
    return excel_buffer.getvalue()

def generate_pdf_riwayat(df_export_data, page_title_val, filter_teks=""):
    if 'FPDF' not in globals():
        return None

    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    
    class PDF(FPDF):
        def header(self):
            self.set_font('Arial', 'B', 14)
            self.cell(0, 8, f'DATA {page_title_val.upper()}', ln=1, align='L')
            
            if filter_teks:
                self.set_font('Arial', 'I', 11)
                self.set_text_color(3, 105, 161) 
                self.cell(0, 6, filter_teks, ln=1, align='L')
                self.ln(2)
                
            self.set_font('Arial', 'I', 11)
            self.set_text_color(100, 116, 139) 
            self.cell(0, 8, f'Tanggal Tarikan: {waktu_sekarang}', ln=1, align='L')
            self.ln(4)
            
    pdf = PDF(orientation='L')
    pdf.add_page()
    pdf.set_fill_color(248, 250, 252) 
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", 'B', 9)
    
    col_widths = [10, 40, 50, 20, 30, 30, 40]
    cols = ['No'] + list(df_export_data.columns)
    
    for i, header in enumerate(cols):
        pdf.cell(col_widths[i], 8, header, border=1, fill=True, align='C')
    pdf.ln()
    
    pdf.set_font("Arial", size=9)
    for i in range(len(df_export_data)):
        pdf.cell(col_widths[0], 8, str(i + 1), border=1, align='C')
        pdf.cell(col_widths[1], 8, str(df_export_data.iloc[i, 0]), border=1, align='C')
        pdf.cell(col_widths[2], 8, str(df_export_data.iloc[i, 1]), border=1, align='L') 
        pdf.cell(col_widths[3], 8, str(df_export_data.iloc[i, 2]), border=1, align='C')
        pdf.cell(col_widths[4], 8, str(df_export_data.iloc[i, 3]), border=1, align='C')
        pdf.cell(col_widths[5], 8, str(df_export_data.iloc[i, 4]), border=1, align='C')
        pdf.cell(col_widths[6], 8, str(df_export_data.iloc[i, 5]), border=1, align='C', ln=1)
        
    pdf_out = pdf.output(dest='S')
    pdf_bytes = pdf_out.encode('latin-1') if isinstance(pdf_out, str) else bytes(pdf_out)
    return pdf_bytes

# ==========================================
# FORMATTING
# ==========================================
def format_tgl(dt):
    if pd.isna(dt) or dt is None: return "-"
    if isinstance(dt, str): 
        try: dt = pd.to_datetime(dt) 
        except: return dt
    bulan_indo = {1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'Mei', 6: 'Jun', 
                  7: 'Jul', 8: 'Agt', 9: 'Sep', 10: 'Okt', 11: 'Nov', 12: 'Des'}
    return f"{dt.day:02d} {bulan_indo[dt.month]} {dt.year}, {dt.strftime('%H:%M')}"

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

# TANGKAP DAN TAMPILKAN NOTIFIKASI
if "notif_toast" in st.session_state:
    st.toast(st.session_state.notif_toast["pesan"], icon=st.session_state.notif_toast["icon"])
    del st.session_state.notif_toast

# ==========================================
# GET DATA DARI DATABASE
# ==========================================
df_riwayat = pd.DataFrame()
try:
    conn = st.connection("mysql", type="sql")
    query = """
        SELECT s.id, s.id_user_pengaju, u.nama AS pengaju, s.tahun_basis_data, 
               s.jumlah_k, s.silhouette_score, s.davies_bouldin_index, 
               s.status_persetujuan, s.is_published, s.catatan_kabid, s.created_at, s.updated_at
        FROM tb_simulasi_zonasi s
        LEFT JOIN tb_user u ON s.id_user_pengaju = u.id
        WHERE s.is_banned = 0
        ORDER BY s.created_at DESC
    """
    df_riwayat = conn.query(query, ttl=0)
except Exception as e:
    st.error(f"Gagal memuat data simulasi: {e}")

jml_semua = len(df_riwayat[df_riwayat['status_persetujuan'] != 'Diarsipkan']) if not df_riwayat.empty else 0
jml_menunggu = len(df_riwayat[df_riwayat['status_persetujuan'] == 'Menunggu']) if not df_riwayat.empty else 0
jml_disetujui = len(df_riwayat[df_riwayat['status_persetujuan'] == 'Disetujui']) if not df_riwayat.empty else 0
jml_ditolak = len(df_riwayat[df_riwayat['status_persetujuan'] == 'Ditolak']) if not df_riwayat.empty else 0

# ==========================================
# STATISTIC CARDS
# ==========================================
st.markdown(f"""
<div class="new-stats-container">
    <div class="n-card n-card-semua">
        <div class="n-card-body">
            <div class="n-icon-wrapper i-semua"><i class="fa-solid fa-clock-rotate-left"></i></div>
            <div class="n-text-wrapper">
                <div class="n-title">Semua Riwayat</div>
                <div class="n-value">{jml_semua}</div>
            </div>
        </div>
    </div>
    <div class="n-card n-card-menunggu">
        <div class="n-card-body">
            <div class="n-icon-wrapper i-menunggu"><i class="fa-solid fa-hourglass-half"></i></div>
            <div class="n-text-wrapper">
                <div class="n-title">Menunggu Persetujuan</div>
                <div class="n-value">{jml_menunggu}</div>
            </div>
        </div>
    </div>
    <div class="n-card n-card-disetujui">
        <div class="n-card-body">
            <div class="n-icon-wrapper i-disetujui"><i class="fa-solid fa-check-circle"></i></div>
            <div class="n-text-wrapper">
                <div class="n-title">Disetujui</div>
                <div class="n-value">{jml_disetujui}</div>
            </div>
        </div>
    </div>
    <div class="n-card n-card-ditolak">
        <div class="n-card-body">
            <div class="n-icon-wrapper i-ditolak"><i class="fa-solid fa-circle-xmark"></i></div>
            <div class="n-text-wrapper">
                <div class="n-title">Ditolak</div>
                <div class="n-value">{jml_ditolak}</div>
            </div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# MODAL KONFIRMASI PENGAJUAN
# ==========================================
@st.dialog("Konfirmasi Pengajuan")
def modal_ajukan(sim_id):
    st.warning("Apakah Anda yakin data ini sudah final? Anda tidak bisa membatalkannya setelah ini.")
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Ya, Ajukan", use_container_width=True, type="primary", icon=":material/near_me:"):
            ajukan_ke_kabid(sim_id)
            st.rerun()
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

# ==========================================
# MODAL DETAIL
# ==========================================
@st.dialog(" ", width="large")
def modal_detail(row_data):
    st.markdown('<span class="hide-dialog-header"></span>', unsafe_allow_html=True)
    
    status_val = row_data['status_persetujuan']
    badge_class = "p-menunggu"
    icon_status = "pending"
    status_text = "Menunggu Persetujuan"
    
    if status_val == 'Disetujui':
        if row_data.get('is_published', 0) == 1:
            badge_class = "p-aktif-publik"
            icon_status = "public"
            status_text = "Disetujui & Diterbitkan ke Portal Publik"
        else:
            badge_class = "p-disetujui"
            icon_status = "check_circle"
            status_text = "Disetujui"
    elif status_val == 'Ditolak':
        badge_class = "p-ditolak"
        icon_status = "cancel"
        status_text = "Ditolak"
    elif status_val == 'Diarsipkan':
        badge_class = "p-diarsipkan"
        icon_status = "archive"
        status_text = "Diarsipkan"
    elif status_val == 'Draft':
        badge_class = "p-draft"
        icon_status = "edit_document"
        status_text = "Draft"

    pengaju_str = row_data.get('pengaju', '-')
    basis_data_str = row_data.get('tahun_basis_data', '-')
    k_str = row_data.get('jumlah_k', '-')
    
    created_str = row_data.get('tanggal', '-')
    updated_val = row_data.get('updated_at', None)
    updated_str = format_tgl(updated_val) if pd.notna(updated_val) else "-"

    # HEADER (Status-pill ditaruh kanan)
    st.markdown(f"""
    <div class="modal-header-custom">
        <div class="mh-left">
            <div class="mh-icon"><span class="material-symbols-rounded">dashboard</span></div>
            <div class="mh-text">
                <div class="mh-title">Detail Simulasi Zonasi</div>
                <div class="mh-subtitle-row">
                    <div class="mh-subtitle">
                        <span class="sub-item">Diajukan oleh: {pengaju_str}</span>
                        <span class="sub-separator">&nbsp;|&nbsp;</span>
                        <span class="sub-item">Basis Data: {basis_data_str}</span>
                        <span class="sub-separator">&nbsp;|&nbsp;</span>
                        <span class="sub-item">Model: k = {k_str}</span>
                    </div>
                    <div class="mh-pill-desktop">
                        <span class="status-pill {badge_class}"><span class="material-symbols-rounded">{icon_status}</span> {status_text}</span>
                    </div>
                </div>
                <div class="mh-date">
                    <span class="date-item">Simulasi dibuat pada: <b>{created_str}</b>.</span>
                    <span class="date-item">Terakhir diperbarui pada: <b>{updated_str}</b>.</span>
                </div>
                <div class="mh-pill-mobile">
                    <span class="status-pill {badge_class}"><span class="material-symbols-rounded">{icon_status}</span> {status_text}</span>
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # REJECTION ALERT
    if status_val == 'Ditolak':
        catatan = row_data.get('catatan_kabid', '-')
        if pd.isna(catatan) or catatan == '': catatan = '-'
        st.markdown(f"""
        <div class="alert-box-reject">
            <div class="abr-icon"><span class="material-symbols-rounded">close</span></div>
            <div class="abr-content">
                <div class="abr-title">Ditolak oleh Kepala Bidang ({row_data.get('tgl_tolak', '-')})</div>
                <div class="abr-label">Catatan:</div>
                <div class="abr-message">"{catatan}"</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # A. EVALUASI ALGORITMA (Desain Baru Tanpa Icon, Lebih Kompak)
    sil_score = row_data['silhouette_score']
    dbi_score = row_data['davies_bouldin_index']
    sil_str = f"{sil_score:.3f}" if pd.notna(sil_score) else "-"
    dbi_str = f"{dbi_score:.3f}" if pd.notna(dbi_score) else "-"

    st.markdown('<div class="section-title-with-icon">Ringkasan Evaluasi Algoritma</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="eval-container">
        <div class="eval-card">
            <div class="ec-content">
                <div class="ec-title">Silhouette Score</div>
                <div class="ec-val-row">
                    <span class="ec-value">{sil_str}</span>
                    <span class="ec-badge eb-green">Kualitas Klaster</span>
                </div>
                <div class="ec-desc">Semakin mendekati 1, semakin baik</div>
            </div>
        </div>
        <div class="eval-card">
            <div class="ec-content">
                <div class="ec-title">Davies-Bouldin Index (DBI)</div>
                <div class="ec-val-row">
                    <span class="ec-value">{dbi_str}</span>
                    <span class="ec-badge eb-blue">Tingkat Pemisahan</span>
                </div>
                <div class="ec-desc">Semakin mendekati 0, semakin baik</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # B. RINGKASAN ANGGOTA KLASTER
    st.markdown('<div class="section-title-with-icon">Ringkasan Anggota Klaster</div>', unsafe_allow_html=True)
    
    df_detail = pd.DataFrame()
    try:
        conn = st.connection("mysql", type="sql")
        query_detail = """
            SELECT d.nama_klaster, k.nama as nama_kecamatan 
            FROM tb_detail_zonasi d
            JOIN tb_kecamatan k ON d.kecamatan_id = k.id
            WHERE d.simulasi_id = :sim_id AND d.is_banned = 0
            ORDER BY d.nama_klaster ASC
        """
        df_detail = conn.query(query_detail, params={"sim_id": row_data['id']})
    except Exception as e:
        pass

    html_trs = ""
    if not df_detail.empty:
        total_kec = len(df_detail)
        for klaster_name, group in df_detail.groupby('nama_klaster'):
            jml = len(group)
            pct = (jml / total_kec) * 100
            kec_list = ", ".join(group['nama_kecamatan'].tolist()[:5])
            if jml > 5: kec_list += ", ..."
                
            html_trs += f"""<tr>
<td>{klaster_name}</td>
<td>{jml} Kecamatan</td>
<td>{pct:.2f}%</td>
<td>{kec_list}</td>
</tr>"""
    else:
        html_trs = "<tr><td colspan='4' style='text-align:center;'>Data detail tidak ditemukan</td></tr>"

    # Tabel dibungkus div class wrapper agar bordernya sempurna sesuai permintaan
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

    # FOOTER BUTTONS
    st.markdown('<div style="margin-top: 16px;"></div>', unsafe_allow_html=True)
    
    df_export = get_detail_data(row_data['id'])
    
    if status_val in ['Draft', 'Ditolak']:
        c_btn1, c_btn2, c_btn3 = st.columns([3, 3, 2])
        
        with c_btn1:
            st.markdown('<span class="btn-dl-marker"></span>', unsafe_allow_html=True)
            unduh_label = "Unduh Draft" if status_val == 'Draft' else "Unduh Detail"
            with st.popover(unduh_label, icon=":material/download:", use_container_width=True):
                st.markdown("<div style='font-size: clamp(11px, 1.5vw, 13px); font-weight: 600; color: #475569; margin-bottom: 8px;'>Pilih Format:</div>", unsafe_allow_html=True)
                
                # PERBAIKAN: Mengirimkan row_data seutuhnya
                excel_data = generate_excel_zonasi(df_export, row_data)
                st.download_button(label="Excel (.xlsx)", data=excel_data, file_name=f"Data_Zonasi_{row_data['id']}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True, key=f"mdl_xl_{row_data['id']}")
                
                # PERBAIKAN: Mengirimkan row_data seutuhnya
                pdf_data = generate_pdf_zonasi(df_export, row_data)
                if pdf_data:
                    st.download_button(label="PDF (.pdf)", data=pdf_data, file_name=f"Data_Zonasi_{row_data['id']}.pdf", mime="application/pdf", use_container_width=True, key=f"mdl_pdf_{row_data['id']}")
                    
        with c_btn2:
            st.markdown('<span class="btn-arsipkan-modal-marker"></span>', unsafe_allow_html=True)
            arsip_label = "Arsipkan" if status_val == 'Draft' else "Arsipkan"
            if st.button(arsip_label, icon=":material/archive:", use_container_width=True, key=f"mdl_ars_{row_data['id']}"):
                arsipkan_simulasi(row_data['id'])
                st.rerun()
                
        with c_btn3:
            st.markdown('<span class="btn-tutup-marker"></span>', unsafe_allow_html=True)
            if st.button("Tutup", use_container_width=True, key=f"mdl_ttp_{row_data['id']}"):
                st.rerun()
                
    elif status_val == 'Menunggu':
        c_btn1, c_btn2, c_btn3 = st.columns([3, 3, 2])
        
        with c_btn1:
            st.markdown('<span class="btn-dl-marker"></span>', unsafe_allow_html=True)
            with st.popover("Unduh Detail", icon=":material/download:", use_container_width=True):
                st.markdown("<div style='font-size: clamp(11px, 1.5vw, 13px); font-weight: 600; color: #475569; margin-bottom: 8px;'>Pilih Format:</div>", unsafe_allow_html=True)
                
                # PERBAIKAN: Mengirimkan row_data seutuhnya
                excel_data = generate_excel_zonasi(df_export, row_data)
                st.download_button(label="Excel (.xlsx)", data=excel_data, file_name=f"Data_Zonasi_{row_data['id']}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True, key=f"mdl_xl_{row_data['id']}")
                
                # PERBAIKAN: Mengirimkan row_data seutuhnya
                pdf_data = generate_pdf_zonasi(df_export, row_data)
                if pdf_data:
                    st.download_button(label="PDF (.pdf)", data=pdf_data, file_name=f"Data_Zonasi_{row_data['id']}.pdf", mime="application/pdf", use_container_width=True, key=f"mdl_pdf_{row_data['id']}")
                    
        with c_btn2:
            st.markdown('<span class="btn-tarik-modal-marker"></span>', unsafe_allow_html=True)
            if st.button("Tarik Pengajuan", icon=":material/undo:", use_container_width=True, key=f"mdl_trk_{row_data['id']}"):
                tarik_pengajuan(row_data['id'])
                st.rerun()
                
        with c_btn3:
            st.markdown('<span class="btn-tutup-marker"></span>', unsafe_allow_html=True)
            if st.button("Tutup", use_container_width=True, key=f"mdl_ttp_{row_data['id']}"):
                st.rerun()
                
    else:
        c_btn1, c_space, c_btn3 = st.columns([3, 5, 2])
        
        with c_btn1:
            st.markdown('<span class="btn-dl-marker"></span>', unsafe_allow_html=True)
            with st.popover("Unduh Detail", icon=":material/download:", use_container_width=True):
                st.markdown("<div style='font-size: clamp(11px, 1.5vw, 13px); font-weight: 600; color: #475569; margin-bottom: 8px;'>Pilih Format:</div>", unsafe_allow_html=True)
                
                # PERBAIKAN: Mengirimkan row_data seutuhnya
                excel_data = generate_excel_zonasi(df_export, row_data)
                st.download_button(label="Excel (.xlsx)", data=excel_data, file_name=f"Data_Zonasi_{row_data['id']}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True, key=f"mdl_xl_{row_data['id']}")
                
                # PERBAIKAN: Mengirimkan row_data seutuhnya
                pdf_data = generate_pdf_zonasi(df_export, row_data)
                if pdf_data:
                    st.download_button(label="PDF (.pdf)", data=pdf_data, file_name=f"Data_Zonasi_{row_data['id']}.pdf", mime="application/pdf", use_container_width=True, key=f"mdl_pdf_{row_data['id']}")
                    
        with c_btn3:
            st.markdown('<span class="btn-tutup-marker"></span>', unsafe_allow_html=True)
            if st.button("Tutup", use_container_width=True, key=f"mdl_ttp_{row_data['id']}"):
                st.rerun()


# ==========================================
# CARD UTAMA (Tabel Data)
# ==========================================
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
    
    df_table = df_riwayat.copy()

    # 1. Baris Judul
    st.markdown('<div class="table-title-container"><i class="fa-solid fa-table-list"></i> Data Riwayat Zonasi</div>', unsafe_allow_html=True)
    
    # 2. Baris Filter & Export
    st.markdown('<div class="table-filter-marker"></div>', unsafe_allow_html=True)
    c_f1, c_f2, c_f3, c_reset, c_exp = st.columns([1.5, 1.5, 1.5, 1.2, 1.2], vertical_alignment="bottom")
    
    with c_f1:
        if "filter_pengaju" not in st.session_state:
            st.session_state.filter_pengaju = "Semua Pengaju"
        pengaju_opts = ["Semua Pengaju", "Hanya Pengajuan Saya"]
        val_pengaju = st.selectbox("Filter Pengaju", pengaju_opts, key="filter_pengaju")
        st.markdown('<span class="filter-col-marker" style="display:none;"></span>', unsafe_allow_html=True)

    with c_f2: 
        if "filter_status" not in st.session_state:
            st.session_state.filter_status = "Semua Status"
        status_opts = ["Semua Status", "Draft", "Menunggu", "Disetujui", "Ditolak", "Diarsipkan"]
        val_status = st.selectbox("Status Persetujuan", status_opts, key="filter_status")
        
    with c_f3:
        if "filter_tgl" not in st.session_state:
            st.session_state.filter_tgl = [] 
        val_tgl = st.date_input("Filter Tanggal", key="filter_tgl", value=st.session_state.filter_tgl, format="DD/MM/YYYY")
        
    # LOGIKA FILTER
    if not df_table.empty:
        if val_status == "Semua Status":
            df_table = df_table[df_table['status_persetujuan'] != 'Diarsipkan']
        else:
            df_table = df_table[df_table['status_persetujuan'] == val_status]
            
        if val_tgl:
            tgl_filter = val_tgl
            if isinstance(tgl_filter, tuple) and len(tgl_filter) == 2:
                s_date, e_date = tgl_filter
                df_table['date_only'] = pd.to_datetime(df_table['created_at']).dt.date
                df_table = df_table[(df_table['date_only'] >= s_date) & (df_table['date_only'] <= e_date)]
            elif isinstance(tgl_filter, tuple) and len(tgl_filter) == 1:
                 s_date = tgl_filter[0]
                 df_table['date_only'] = pd.to_datetime(df_table['created_at']).dt.date
                 df_table = df_table[df_table['date_only'] == s_date]
            elif hasattr(tgl_filter, 'year'): 
                df_table['date_only'] = pd.to_datetime(df_table['created_at']).dt.date
                df_table = df_table[df_table['date_only'] == tgl_filter]
                
        if val_pengaju == "Hanya Pengajuan Saya":
            current_user_id = st.session_state.get('user_id')
            current_user_nama = st.session_state.get('user_nama')
            
            if current_user_id:
                df_table = df_table[df_table['id_user_pengaju'] == current_user_id]
            elif current_user_nama:
                df_table = df_table[df_table['pengaju'] == current_user_nama]
            else:
                st.warning("Gagal menerapkan filter 'pengajuan saya': Sesi Pengguna tidak ditemukan.")

    active_filters = []
    if val_status != "Semua Status":
        active_filters.append(f"Status: {val_status}")
    if val_tgl:
        if isinstance(val_tgl, tuple) and len(val_tgl) == 2:
            active_filters.append(f"Tanggal: {val_tgl[0].strftime('%d/%m/%Y')} - {val_tgl[1].strftime('%d/%m/%Y')}")
        elif isinstance(val_tgl, tuple) and len(val_tgl) == 1:
            active_filters.append(f"Tanggal: {val_tgl[0].strftime('%d/%m/%Y')}")
        elif hasattr(val_tgl, 'strftime'):
            active_filters.append(f"Tanggal: {val_tgl.strftime('%d/%m/%Y')}")
    
    if val_pengaju == "Hanya Pengajuan Saya":
        active_filters.append("Pengajuan Saya")
        
    filter_teks = ""
    if active_filters:
        filter_teks = f"(Filter Aktif: {', '.join(active_filters)})"

    with c_reset:
        st.markdown('<span class="btn-reset-filter"></span>', unsafe_allow_html=True)
        def reset_filter():
            st.session_state.filter_status = "Semua Status"
            st.session_state.filter_tgl = [] 
            st.session_state.filter_pengaju = "Semua Pengaju"
        st.button("Reset Filter", on_click=reset_filter, use_container_width=True, icon=":material/refresh:")

    with c_exp:
        st.markdown('<span class="btn-export-marker"></span>', unsafe_allow_html=True)
        if not df_table.empty:
            with st.popover("Export", icon=":material/download:", use_container_width=True):
                st.markdown("<div style='font-size: 13px; font-weight: 600; color: #475569; margin-bottom: 8px;'>Pilih Format:</div>", unsafe_allow_html=True)
                
                df_export_main = df_table[['created_at', 'pengaju', 'jumlah_k', 'silhouette_score', 'davies_bouldin_index', 'status_persetujuan']].copy()
                df_export_main.columns = ['Tanggal Simulasi', 'Pengaju', 'Model (k)', 'Silhouette Score', 'DBI', 'Status Persetujuan']
                df_export_main['Tanggal Simulasi'] = df_export_main['Tanggal Simulasi'].apply(format_tgl)
                df_export_main.index = range(1, len(df_export_main) + 1)
                
                excel_data_main = generate_excel_riwayat(df_export_main, page_title, filter_teks)
                st.download_button(
                    label="Excel (.xlsx)", 
                    icon=":material/table:",
                    data=excel_data_main, 
                    file_name="Data_Riwayat_Zonasi.xlsx", 
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
                
                pdf_data_main = generate_pdf_riwayat(df_export_main, page_title, filter_teks)
                if pdf_data_main:
                    st.download_button(
                        label="PDF (.pdf)", 
                        icon=":material/picture_as_pdf:",
                        data=pdf_data_main, 
                        file_name="Data_Riwayat_Zonasi.pdf", 
                        mime="application/pdf",
                        use_container_width=True
                    )
                else:
                    st.caption("PDF gagal dimuat (Library FPDF belum diinstal).")
        else:
            st.button("Export", disabled=True, use_container_width=True, icon=":material/download:")

    # Pagination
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
    with st.container():
        st.markdown('<span class="table-wrapper-marker" style="display:none;"></span>', unsafe_allow_html=True)
        
        hc_ratios = [0.5, 1.6, 1.8, 1.2, 1.4, 1.4, 1.5, 1.8]
        hc = st.columns(hc_ratios)
        
        hc[0].markdown("<div class='header-text center table-header-marker'>No.</div>", unsafe_allow_html=True)        
        hc[1].markdown("<div class='header-text'>Tanggal Simulasi</div>", unsafe_allow_html=True)
        hc[2].markdown("<div class='header-text'>Pengaju</div>", unsafe_allow_html=True)
        hc[3].markdown("<div class='header-text center'>Model (k)</div>", unsafe_allow_html=True)
        hc[4].markdown("<div class='header-text center'>Silhouette Score</div>", unsafe_allow_html=True)
        hc[5].markdown("<div class='header-text center'>DBI</div>", unsafe_allow_html=True)
        hc[6].markdown("<div class='header-text center'>Status Persetujuan</div>", unsafe_allow_html=True)
        hc[7].markdown("<div class='header-text center'>Aksi</div>", unsafe_allow_html=True)

        if not df_paged.empty:
            jumlah_baris = len(df_paged)
            iterasi = 0 
            
            for _, row in df_paged.iterrows():
                c = st.columns(hc_ratios)
                kelas_akhir = "baris-terakhir" if iterasi == (jumlah_baris - 1) else ""
                
                status_val = row['status_persetujuan']
                is_pub = row.get('is_published', 0)
                
                if status_val == 'Disetujui':
                    if is_pub == 1:
                        badge = '<span class="status-badge badge-aktif-publik-solid"><span class="material-symbols-rounded" style="font-size: 14px;">public</span> Aktif Publik</span>'
                    else:
                        badge = '<span class="status-badge badge-lengkap"><span class="material-symbols-rounded" style="font-size: 14px;">check_circle</span> Disetujui</span>'
                elif status_val == 'Ditolak':
                    badge = '<span class="status-badge badge-belum"><span class="material-symbols-rounded" style="font-size: 14px;">cancel</span> Ditolak</span>'
                elif status_val == 'Diarsipkan':
                    badge = '<span class="status-badge badge-diarsipkan"><span class="material-symbols-rounded" style="font-size: 14px;">archive</span> Diarsipkan</span>'
                elif status_val == 'Draft':
                    badge = '<span class="status-badge badge-draft"><span class="material-symbols-rounded" style="font-size: 14px;">edit_document</span> Draft</span>'
                else:
                    badge = '<span class="status-badge badge-menunggu"><span class="material-symbols-rounded" style="font-size: 14px;">hourglass_empty</span> Menunggu</span>'

                row_data_dict = row.to_dict()
                row_data_dict['tanggal'] = format_tgl(row['created_at'])
                row_data_dict['tgl_tolak'] = format_tgl(row['updated_at']) if status_val == 'Ditolak' else '-'

                sil_score = row['silhouette_score']
                dbi_score = row['davies_bouldin_index']
                sil_str = f"{sil_score:.3f}" if pd.notna(sil_score) else "-"
                dbi_str = f"{dbi_score:.3f}" if pd.notna(dbi_score) else "-"
                pengaju_str = row['pengaju'] if pd.notna(row['pengaju']) else "-"

                c[0].markdown(f"<div class='row-text center table-row-marker {kelas_akhir}'>{nomor_urut}</div>", unsafe_allow_html=True)                
                c[1].markdown(f"<div class='row-text'>{format_tgl(row['created_at'])}</div>", unsafe_allow_html=True)
                c[2].markdown(f"<div class='row-text'>{pengaju_str}</div>", unsafe_allow_html=True)
                c[3].markdown(f"<div class='row-text center'>k = {row['jumlah_k']}</div>", unsafe_allow_html=True)
                c[4].markdown(f"<div class='row-text center'>{sil_str}</div>", unsafe_allow_html=True)
                c[5].markdown(f"<div class='row-text center'>{dbi_str}</div>", unsafe_allow_html=True)
                c[6].markdown(f"<div class='row-text center'>{badge}</div>", unsafe_allow_html=True)

                with c[7]:
                    if status_val == 'Draft':
                        b_cols = st.columns([1, 1])
                        
                        with b_cols[0]:
                            st.markdown('<span class="btn-ajukan-col-marker" style="display:none;"></span>', unsafe_allow_html=True)
                            if st.button("Ajukan", icon=":material/near_me:", key=f"ajk_{row['id']}", help="Ajukan ke Kabid"):
                                modal_ajukan(row['id'])
                                
                        with b_cols[1]:
                            st.markdown('<span class="btn-detail-col-marker" style="display:none;"></span>', unsafe_allow_html=True)
                            if st.button("Detail", icon=":material/visibility:", key=f"det_{row['id']}", help="Lihat Detail"):
                                modal_detail(row_data_dict)
                    else:
                        b_cols = st.columns([1])
                        
                        with b_cols[0]:
                            st.markdown('<span class="btn-detail-col-marker" style="display:none;"></span>', unsafe_allow_html=True)
                            if st.button("Detail", icon=":material/visibility:", key=f"det_{row['id']}", help="Lihat Detail"):
                                modal_detail(row_data_dict)

                iterasi += 1
                nomor_urut += 1
        else:
            st.markdown("<div style='padding: 20px; text-align: center; color: #64748b;'>Data riwayat tidak ditemukan berdasarkan filter yang dipilih.</div>", unsafe_allow_html=True)

    # FOOTER & KONTROL PAGINATION
    col_info, col_pag = st.columns([1, 1], vertical_alignment="center")
    
    with col_info:
        if total_data_tampil > 0:
            st.markdown(f'<div class="footer-info-text">Menampilkan {start_idx + 1} - {end_idx} dari {total_data_tampil} data</div>', unsafe_allow_html=True)
            
    with col_pag:
        if total_pages > 1:
            st.markdown('<span class="pagination-marker" style="display:none;"></span>', unsafe_allow_html=True)
            
            max_visible = 3
            
            if total_pages <= max_visible:
                start_page = 1
                end_page = total_pages
            else:
                if st.session_state.page_r_zonasi <= 2:
                    start_page = 1
                    end_page = 3
                elif st.session_state.page_r_zonasi >= total_pages - 1:
                    start_page = total_pages - 2
                    end_page = total_pages
                else:
                    start_page = st.session_state.page_r_zonasi - 1
                    end_page = st.session_state.page_r_zonasi + 1
            
            visible_pages = list(range(start_page, end_page + 1))
            total_columns = len(visible_pages) + 2
            
            p_cols = st.columns(total_columns)
            
            with p_cols[0]:
                if st.button("", icon=":material/chevron_left:", key="prev_page", disabled=(st.session_state.page_r_zonasi == 1)):
                    st.session_state.page_r_zonasi -= 1
                    st.rerun()
            
            for idx, i in enumerate(visible_pages):
                with p_cols[idx + 1]:
                    is_active = (i == st.session_state.page_r_zonasi)
                    btn_type = "primary" if is_active else "secondary"
                    if st.button(str(i), key=f"page_{i}", type=btn_type):
                        st.session_state.page_r_zonasi = i
                        st.rerun()
                        
            with p_cols[-1]:
                if st.button("", icon=":material/chevron_right:", key="next_page", disabled=(st.session_state.page_r_zonasi == total_pages)):
                    st.session_state.page_r_zonasi += 1
                    st.rerun()