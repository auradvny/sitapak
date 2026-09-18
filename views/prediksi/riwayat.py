# prediksi/riwayat.py
import streamlit as st
import pandas as pd
import os
import io
from sqlalchemy import text
from datetime import datetime

try:
    from components.styles import load_prediksi_riwayat_css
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
    load_prediksi_riwayat_css()
except:
    pass

# ==========================================
# FUNGSI EXPORT & AKSI DATABASE
# ==========================================
def get_detail_data(sim_id):
    try:
        conn = st.connection("mysql", type="sql")
        # PERBAIKAN: Hapus filter jenis_data = 'Proyeksi ARIMA' agar semua data historis dan proyeksi muncul
        query = """
            SELECT tahun as 'Tahun', 
                   jenis_data as 'Keterangan / Konteks Data',
                   produktivitas as 'Produktivitas', 
                   batas_bawah as 'Batas Bawah (Pessimistic)', 
                   batas_atas as 'Batas Atas (Optimistic)'
            FROM tb_detail_prediksi
            WHERE simulasi_id = :sim_id AND is_banned = 0
            ORDER BY tahun ASC
        """
        df = conn.query(query, params={"sim_id": int(sim_id)}, ttl=0)
        
        # PERBAIKAN: Cast kolom Tahun menjadi integer (lalu string) agar tidak muncul sebagai float (2026.0) di tabel dan export
        if not df.empty:
            df['Tahun'] = df['Tahun'].fillna(0).astype(int).astype(str)
            df['Tahun'] = df['Tahun'].replace('0', '-')
            
        return df
    except Exception as e:
        return pd.DataFrame()

def ajukan_ke_kabid(sim_id):
    try:
        conn = st.connection("mysql", type="sql")
        with conn.session as s:
            s.execute(text("UPDATE tb_simulasi_prediksi SET status_persetujuan = 'Menunggu', updated_at = NOW() WHERE id = :id"), {"id": sim_id})
            s.commit()
        st.session_state.notif_toast = {"pesan": "Draft berhasil diajukan ke antrean Kabid!", "icon": ":material/check_circle:"}
    except Exception as e:
        st.error(f"Gagal mengajukan simulasi: {e}")

def tarik_pengajuan(sim_id):
    try:
        conn = st.connection("mysql", type="sql")
        with conn.session as s:
            s.execute(text("UPDATE tb_simulasi_prediksi SET status_persetujuan = 'Draft', updated_at = NOW() WHERE id = :id"), {"id": sim_id})
            s.commit()
        st.session_state.notif_toast = {"pesan": "Pengajuan berhasil ditarik kembali ke Draft!", "icon": ":material/undo:"}
    except Exception as e:
        st.error(f"Gagal menarik pengajuan: {e}")

def arsipkan_simulasi(sim_id):
    try:
        conn = st.connection("mysql", type="sql")
        with conn.session as s:
            s.execute(text("UPDATE tb_simulasi_prediksi SET status_persetujuan = 'Diarsipkan', updated_at = NOW() WHERE id = :id"), {"id": sim_id})
            s.commit()
        st.session_state.notif_toast = {"pesan": "Data berhasil diarsipkan!", "icon": ":material/archive:"}
    except Exception as e:
        st.error(f"Gagal mengarsipkan simulasi: {e}")

# EXCEL: DETAIL PREDIKSI
def generate_excel_prediksi(df_export_data, row_data):
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    excel_buffer = io.BytesIO()
    
    id_simulasi = row_data.get('id', '-')
    pengaju = row_data.get('pengaju', '-')
    komoditas = row_data.get('komoditas', '-')
    tgl_simulasi = row_data.get('tanggal', '-')
    model_arima = row_data.get('model_arima', '-')
    periode_hist = row_data.get('periode_historis', '-')
    periode_pred = row_data.get('periode_prediksi', '-')
    mape = row_data.get('mape', None)
    rmse = row_data.get('rmse', None)
    tren = row_data.get('proyeksi_tren', '-')
    status = row_data.get('status_persetujuan', '-')
    catatan_kabid = row_data.get('catatan_kabid', '-')
    
    # PERBAIKAN: Hitung akurasi
    akurasi_val = (100 - mape) if pd.notna(mape) else None
    
    with pd.ExcelWriter(excel_buffer, engine='xlsxwriter') as writer:
        df_export_data.to_excel(writer, index_label="No", startrow=10, sheet_name='Data')
        workbook = writer.book
        worksheet = writer.sheets['Data']
        
        title_format = workbook.add_format({'bold': True, 'font_size': 14})
        meta_label = workbook.add_format({'bold': True, 'font_size': 11, 'color': '#475569'})
        meta_val = workbook.add_format({'font_size': 11, 'color': '#0f172a'})
        date_format = workbook.add_format({'italic': True, 'font_size': 10, 'color': '#64748b'})
        header_format = workbook.add_format({'bold': True, 'border': 1, 'bg_color': '#f8fafc', 'align': 'center'})
        cell_format = workbook.add_format({'border': 1})
        reject_format = workbook.add_format({'font_size': 11, 'color': 'red', 'bold': True, 'italic': True})
        
        worksheet.write('A1', f'LAPORAN DETAIL SIMULASI PREDIKSI (ID: #{id_simulasi})', title_format)
        worksheet.write('A2', f'Diunduh pada: {waktu_sekarang}', date_format)
        
        worksheet.write('A4', 'Informasi Umum', meta_label)
        worksheet.write('A5', 'Pengaju', meta_label); worksheet.write('B5', f': {pengaju}', meta_val)
        worksheet.write('A6', 'Komoditas', meta_label); worksheet.write('B6', f': {komoditas}', meta_val)
        worksheet.write('A7', 'Tanggal Simulasi', meta_label); worksheet.write('B7', f': {tgl_simulasi}', meta_val)
        worksheet.write('A8', 'Status Dokumen', meta_label); worksheet.write('B8', f': {status}', meta_val)
        
        # PERBAIKAN: Injeksi Catatan Kabid jika Ditolak
        if status == 'Ditolak':
            if pd.isna(catatan_kabid) or catatan_kabid == '': catatan_kabid = '-'
            worksheet.write('A9', 'Catatan Kabid', meta_label); worksheet.write('B9', f': {catatan_kabid}', reject_format)
        
        worksheet.write('D4', 'Parameter Model (ARIMA)', meta_label)
        worksheet.write('D5', 'Model', meta_label); worksheet.write('E5', f': {model_arima}', meta_val)
        worksheet.write('D6', 'Periode Historis', meta_label); worksheet.write('E6', f': {periode_hist}', meta_val)
        worksheet.write('D7', 'Periode Prediksi', meta_label); worksheet.write('E7', f': {periode_pred}', meta_val)
        
        worksheet.write('G4', 'Evaluasi & Hasil', meta_label)
        worksheet.write('G5', 'Akurasi (%)', meta_label); worksheet.write('H5', f': {akurasi_val:.2f}%' if akurasi_val is not None else ': -', meta_val)
        worksheet.write('G6', 'RMSE (Ton/Ha)', meta_label); worksheet.write('H6', f': {rmse:.2f}' if pd.notna(rmse) else ': -', meta_val)
        worksheet.write('G7', 'Proyeksi Tren', meta_label); worksheet.write('H7', f': {tren}', meta_val)
        
        for col_num, value in enumerate(df_export_data.columns.insert(0, 'No')):
            worksheet.write(10, col_num, value, header_format)
            
        for row_num in range(len(df_export_data)):
            worksheet.write(row_num + 11, 0, row_num + 1, cell_format)
            for col_idx in range(len(df_export_data.columns)):
                val = df_export_data.iloc[row_num, col_idx]
                
                # PERBAIKAN: Validasi nan permanen & Casting Numerik
                if pd.isna(val) or str(val).lower() == "nan":
                    final_val = "-"
                else:
                    if col_idx in [2, 3, 4]: # Produktivitas, Batas Bawah, Batas Atas
                        try:
                            final_val = round(float(val), 2)
                        except ValueError:
                            final_val = str(val)
                    else:
                        final_val = str(val)
                        
                worksheet.write(row_num + 11, col_idx + 1, final_val, cell_format)
                
        worksheet.set_column('A:A', 5)
        worksheet.set_column('B:B', 15)
        worksheet.set_column('C:E', 25) 
        worksheet.set_column('F:H', 18)
        
    return excel_buffer.getvalue()

# PDF: DETAIL PREDIKSI
def generate_pdf_prediksi(df_export_data, row_data):
    if 'FPDF' not in globals():
        return None
        
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    
    id_simulasi = row_data.get('id', '-')
    pengaju = row_data.get('pengaju', '-')
    komoditas = row_data.get('komoditas', '-')
    tgl_simulasi = row_data.get('tanggal', '-')
    model_arima = row_data.get('model_arima', '-')
    periode_hist = row_data.get('periode_historis', '-')
    periode_pred = row_data.get('periode_prediksi', '-')
    mape = row_data.get('mape', None)
    rmse = row_data.get('rmse', None)
    tren = row_data.get('proyeksi_tren', '-')
    status = row_data.get('status_persetujuan', '-')
    catatan_kabid = row_data.get('catatan_kabid', '-')
    
    # PERBAIKAN: Hitung Akurasi
    akurasi_val = (100 - mape) if pd.notna(mape) else None
    
    class PDF(FPDF):
        def header(self):
            self.set_font('Arial', 'B', 14)
            self.cell(0, 8, f'LAPORAN DETAIL SIMULASI PREDIKSI (ID: #{id_simulasi})', ln=1, align='L')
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
    pdf.cell(35, 6, 'Model ARIMA', border=0)
    pdf.cell(50, 6, f': {model_arima}', border=0)
    pdf.cell(30, 6, 'Akurasi (%)', border=0)
    pdf.cell(0, 6, f': {akurasi_val:.2f}%' if akurasi_val is not None else ': -', border=0, ln=1)
    
    pdf.cell(35, 6, 'Komoditas', border=0)
    pdf.cell(60, 6, f': {komoditas}', border=0)
    pdf.cell(35, 6, 'Periode Historis', border=0)
    pdf.cell(50, 6, f': {periode_hist}', border=0)
    pdf.cell(30, 6, 'RMSE (Ton/Ha)', border=0)
    pdf.cell(0, 6, f': {rmse:.2f}' if pd.notna(rmse) else ': -', border=0, ln=1)
    
    pdf.cell(35, 6, 'Tanggal Simulasi', border=0)
    pdf.cell(60, 6, f': {tgl_simulasi}', border=0)
    pdf.cell(35, 6, 'Periode Prediksi', border=0)
    pdf.cell(50, 6, f': {periode_pred}', border=0)
    pdf.cell(30, 6, 'Tren Proyeksi', border=0)
    pdf.cell(0, 6, f': {tren}', border=0, ln=1)

    pdf.cell(35, 6, 'Status Dokumen', border=0)
    pdf.cell(0, 6, f': {status}', border=0, ln=1)
    
    # PERBAIKAN: Injeksi Catatan Kabid jika Ditolak
    if status == 'Ditolak':
        if pd.isna(catatan_kabid) or catatan_kabid == '': catatan_kabid = '-'
        pdf.cell(35, 6, 'Catatan Kabid', border=0)
        pdf.set_text_color(255, 0, 0)
        pdf.cell(0, 6, f': {catatan_kabid}', border=0, ln=1)
        pdf.set_text_color(0, 0, 0)

    pdf.ln(6)
    
    pdf.set_fill_color(248, 250, 252) 
    pdf.set_font("Arial", 'B', 9)
    
    col_widths = [10, 20, 50, 65, 65, 65]
    cols = ['No'] + list(df_export_data.columns)
    
    for i, header in enumerate(cols):
        pdf.cell(col_widths[i], 8, header, border=1, fill=True, align='C')
    pdf.ln()
    
    pdf.set_font("Arial", size=9)
    for i in range(len(df_export_data)):
        pdf.cell(col_widths[0], 8, str(i + 1), border=1, align='C')
        for j in range(len(df_export_data.columns)):
            align = 'C' if j in [0, 1] else 'R' # Tahun dan Jenis Data di tengah
            val = df_export_data.iloc[i, j]
            
            # PERBAIKAN: Validasi nan permanen
            if pd.isna(val) or str(val).lower() == "nan":
                text_val = "-"
            else:
                if j in [2, 3, 4]:
                    try:
                        text_val = f"{float(val):,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
                    except:
                        text_val = str(val)
                else:
                    text_val = str(val)
                
            pdf.cell(col_widths[j+1], 8, text_val, border=1, align=align)
        pdf.ln()
        
    pdf_out = pdf.output(dest='S')
    pdf_bytes = pdf_out.encode('latin-1') if isinstance(pdf_out, str) else bytes(pdf_out)
    return pdf_bytes

# EXCEL & PDF RIWAYAT (TABEL UTAMA)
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
        worksheet.set_column('C:E', 20)
        worksheet.set_column('F:H', 15)
                
    return excel_buffer.getvalue()

def generate_pdf_riwayat(df_export_data, page_title_val, filter_teks=""):
    if 'FPDF' not in globals(): return None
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
    
    col_widths = [10, 40, 40, 35, 45, 25, 40]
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

menu_category = "Analisis"
page_title = "Riwayat Prediksi"
page_icon = ":material/history:"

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
    logo_html = '<span class="material-symbols-rounded banner-icon">history_toggle_off</span>'

st.markdown(f"""
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0" rel="stylesheet" />
<div class="breadcrumb-container">
    <span class="bc-menu">{menu_category.title()}</span>
    <span class="bc-separator"><span class="material-symbols-rounded">chevron_right</span></span>
    <span class="bc-submenu">{page_title}</span>
</div>
<div class="welcome-banner">
    <div class="welcome-logo-container">{logo_html}</div>
    <div class="welcome-text">
        <div class="welcome-title">{page_title}</div>
        <div class="welcome-subtitle">Daftar simulasi prediksi hasil panen (ARIMA) yang telah dijalankan beserta status persetujuannya.</div>
    </div>
</div>
""", unsafe_allow_html=True)

if "notif_toast" in st.session_state:
    st.toast(st.session_state.notif_toast["pesan"], icon=st.session_state.notif_toast["icon"])
    del st.session_state.notif_toast

# ==========================================
# MENGAMBIL DATA DATABASE (REAL DATA)
# ==========================================
df_riwayat = pd.DataFrame()
try:
    conn = st.connection("mysql", type="sql")
    query = """
        SELECT s.id, s.id_user_pengaju, u.nama AS pengaju, 
               k.nama AS komoditas,
               s.periode_historis, s.periode_prediksi, s.model_arima, 
               s.mape, s.rmse, s.proyeksi_tren, 
               s.status_persetujuan, s.is_published, s.catatan_kabid, 
               s.created_at, s.updated_at
        FROM tb_simulasi_prediksi s
        LEFT JOIN tb_user u ON s.id_user_pengaju = u.id
        LEFT JOIN tb_komoditas k ON s.komoditas_id = k.id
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
# STATISTIC CARDS (SERAGAM DENGAN ZONASI)
# ==========================================
st.markdown(f"""
<div class="new-stats-container">
    <div class="n-card n-card-semua">
        <div class="n-card-body">
            <div class="n-icon-wrapper i-semua"><span class="material-symbols-rounded">update</span></div>
            <div class="n-text-wrapper">
                <div class="n-title">Semua Riwayat</div>
                <div class="n-value">{jml_semua}</div>
            </div>
        </div>
    </div>
    <div class="n-card n-card-menunggu">
        <div class="n-card-body">
            <div class="n-icon-wrapper i-menunggu"><span class="material-symbols-rounded">hourglass_empty</span></div>
            <div class="n-text-wrapper">
                <div class="n-title">Menunggu Persetujuan</div>
                <div class="n-value">{jml_menunggu}</div>
            </div>
        </div>
    </div>
    <div class="n-card n-card-disetujui">
        <div class="n-card-body">
            <div class="n-icon-wrapper i-disetujui"><span class="material-symbols-rounded">check_circle</span></div>
            <div class="n-text-wrapper">
                <div class="n-title">Disetujui</div>
                <div class="n-value">{jml_disetujui}</div>
            </div>
        </div>
    </div>
    <div class="n-card n-card-ditolak">
        <div class="n-card-body">
            <div class="n-icon-wrapper i-ditolak"><span class="material-symbols-rounded">cancel</span></div>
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
    st.info("Apakah Anda yakin ingin mengajukan data ini ke Kepala Bidang? Anda masih dapat menarik kembali pengajuan selama statusnya masih 'Menunggu'.")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Ya, Ajukan", use_container_width=True, type="primary", icon=":material/near_me:"):
            ajukan_ke_kabid(sim_id)
            st.rerun()
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

# ==========================================
# MODAL DETAIL PREDIKSI
# ==========================================
@st.dialog(" ", width="large")
def modal_detail(row_data):
    status_val = row_data['status_persetujuan']
    badge_class = "p-menunggu"
    icon_status = "pending"
    status_text = "Menunggu Persetujuan"
    
    if status_val == 'Disetujui':
        if row_data.get('is_published', 0) == 1:
            badge_class = "p-aktif-publik"
            icon_status = "public"
            status_text = "Disetujui & Diterbitkan ke Publik"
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
    komoditas_str = row_data.get('komoditas', '-')
    model_str = row_data.get('model_arima', '-')
    
    created_str = row_data.get('tanggal', '-')
    updated_val = row_data.get('updated_at', None)
    updated_str = format_tgl(updated_val) if pd.notna(updated_val) else "-"

    # HEADER MODAL
    st.markdown(f"""
    <div class="modal-header-custom">
        <div class="mh-left">
            <div class="mh-icon"><span class="material-symbols-rounded">monitoring</span></div>
            <div class="mh-text">
                <div class="mh-title">Detail Simulasi Prediksi</div>
                <div class="mh-subtitle-row">
                    <div class="mh-subtitle">
                        <span class="sub-item">Diajukan oleh: {pengaju_str}</span>
                        <span class="sub-separator">&nbsp;|&nbsp;</span>
                        <span class="sub-item">Komoditas: {komoditas_str}</span>
                        <span class="sub-separator">&nbsp;|&nbsp;</span>
                        <span class="sub-item">Model: {model_str}</span>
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

    # BAGIAN A: PARAMETER & EVALUASI MODEL
    st.markdown('<div class="section-title-with-icon">Parameter & Evaluasi Model</div>', unsafe_allow_html=True)
    
    hist_str = row_data.get('periode_historis', '-')
    tren_str = row_data.get('proyeksi_tren', '-')
    
    st.markdown(f"""
    <div style="font-size:13px; color:#475569; margin-bottom: 12px; margin-top:-4px;">
        Periode Historis: <b>{hist_str}</b> &nbsp;|&nbsp; Proyeksi Tren: <b>{tren_str}</b>
    </div>
    """, unsafe_allow_html=True)

    mape_val = row_data['mape']
    rmse_val = row_data['rmse']
    
    akurasi_val = (100 - mape_val) if pd.notna(mape_val) else None
    
    akurasi_str = f"{akurasi_val:.2f}%" if akurasi_val is not None else "-"
    rmse_str = f"{rmse_val:.2f}" if pd.notna(rmse_val) else "-"

    st.markdown(f"""
    <div class="eval-container">
        <div class="eval-card">
            <div class="ec-content">
                <div class="ec-title">Tingkat Akurasi Model</div>
                <div class="ec-val-row">
                    <span class="ec-value">{akurasi_str}</span>
                    <span class="ec-badge eb-green">AKURASI</span>
                </div>
                <div class="ec-desc">Tingkat akurasi / error dalam persen</div>
            </div>
        </div>
        <div class="eval-card">
            <div class="ec-content">
                <div class="ec-title">Root Mean Square Error (Ton/Ha)</div>
                <div class="ec-val-row">
                    <span class="ec-value">{rmse_str}</span>
                    <span class="ec-badge eb-blue">RMSE</span>
                </div>
                <div class="ec-desc">Deviasi rata-rata dari nilai aktual</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # BAGIAN B: TABEL HASIL PREDIKSI (Horizontal Scroll)
    st.markdown('<div class="section-title-with-icon">Tabel Data Lengkap (Semua Data)</div>', unsafe_allow_html=True)
    
    df_detail = get_detail_data(row_data['id'])
    
    html_trs = ""
    if not df_detail.empty:
        for _, r in df_detail.iterrows():
            tahun = str(r['Tahun'])
            jenis_str = str(r['Keterangan / Konteks Data']) if pd.notna(r['Keterangan / Konteks Data']) else "-"
            
            # PERBAIKAN: Validasi super ketat Pemusnahan nan
            def format_angka(val):
                if pd.isna(val) or str(val).lower() == "nan":
                    return "-"
                try:
                    return f"{float(val):,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
                except:
                    return "-"

            prd = format_angka(r['Produktivitas'])
            bb = format_angka(r['Batas Bawah (Pessimistic)'])
            ba = format_angka(r['Batas Atas (Optimistic)'])
            
            html_trs += f"""<tr>
                <td style="font-weight:600;">{tahun}</td>
                <td>{jenis_str}</td>
                <td class="text-right" style="color:#0f172a; font-weight:700;">{prd}</td>
                <td class="text-right">{bb}</td>
                <td class="text-right">{ba}</td>
            </tr>"""
    else:
        html_trs = "<tr><td colspan='5' class='text-center'>Data detail tidak ditemukan</td></tr>"

    st.markdown(f"""
    <div class="table-ringkasan-wrapper">
        <table class="table-ringkasan">
            <thead>
                <tr>
                    <th>Tahun</th>
                    <th>Jenis Data</th>
                    <th class="text-right">Produktivitas</th>
                    <th class="text-right">Batas Bawah (Pessimistic)</th>
                    <th class="text-right">Batas Atas (Optimistic)</th>
                </tr>
            </thead>
            <tbody>
                {html_trs}
            </tbody>
        </table>
    </div>
    """, unsafe_allow_html=True)

    # BAGIAN C: FOOTER BUTTONS
    st.markdown('<div class="modal-footer-spacing"></div>', unsafe_allow_html=True)
    
    if status_val in ['Draft', 'Ditolak']:
        c_btn1, c_btn2, c_btn3 = st.columns([3, 3, 2])
        with c_btn1:
            st.markdown('<span class="btn-dl-marker"></span>', unsafe_allow_html=True)
            unduh_label = "Unduh Draft" if status_val == 'Draft' else "Unduh Detail"
            with st.popover(unduh_label, icon=":material/download:", use_container_width=True):
                st.markdown("<div class='export-format-label'>Pilih Format:</div>", unsafe_allow_html=True)
                excel_data = generate_excel_prediksi(df_detail, row_data)
                st.download_button(label="Excel (.xlsx)", data=excel_data, file_name=f"Prediksi_{row_data['id']}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True, key=f"mdl_xl_{row_data['id']}")
                pdf_data = generate_pdf_prediksi(df_detail, row_data)
                if pdf_data:
                    st.download_button(label="PDF (.pdf)", data=pdf_data, file_name=f"Prediksi_{row_data['id']}.pdf", mime="application/pdf", use_container_width=True, key=f"mdl_pdf_{row_data['id']}")
        with c_btn2:
            st.markdown('<span class="btn-arsipkan-modal-marker"></span>', unsafe_allow_html=True)
            if st.button("Arsipkan", icon=":material/archive:", use_container_width=True, key=f"mdl_ars_{row_data['id']}"):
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
                st.markdown("<div class='export-format-label'>Pilih Format:</div>", unsafe_allow_html=True)
                excel_data = generate_excel_prediksi(df_detail, row_data)
                st.download_button(label="Excel (.xlsx)", data=excel_data, file_name=f"Prediksi_{row_data['id']}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True, key=f"mdl_xl_{row_data['id']}")
                pdf_data = generate_pdf_prediksi(df_detail, row_data)
                if pdf_data:
                    st.download_button(label="PDF (.pdf)", data=pdf_data, file_name=f"Prediksi_{row_data['id']}.pdf", mime="application/pdf", use_container_width=True, key=f"mdl_pdf_{row_data['id']}")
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
                st.markdown("<div class='export-format-label'>Pilih Format:</div>", unsafe_allow_html=True)
                excel_data = generate_excel_prediksi(df_detail, row_data)
                st.download_button(label="Excel (.xlsx)", data=excel_data, file_name=f"Prediksi_{row_data['id']}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True, key=f"mdl_xl_{row_data['id']}")
                pdf_data = generate_pdf_prediksi(df_detail, row_data)
                if pdf_data:
                    st.download_button(label="PDF (.pdf)", data=pdf_data, file_name=f"Prediksi_{row_data['id']}.pdf", mime="application/pdf", use_container_width=True, key=f"mdl_pdf_{row_data['id']}")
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

    st.markdown('<div class="table-title-container">Data Riwayat Prediksi</div>', unsafe_allow_html=True)
    
    # KONTROL FILTER (Identik dengan Zonasi)
    st.markdown('<div class="table-filter-marker"></div>', unsafe_allow_html=True)
    c_f1, c_f2, c_f3, c_reset, c_exp = st.columns([1.5, 1.5, 1.5, 1.2, 1.2], vertical_alignment="bottom")
    
    with c_f1:
        if "filter_p_pengaju" not in st.session_state: st.session_state.filter_p_pengaju = "Semua Pengaju"
        pengaju_opts = ["Semua Pengaju", "Hanya Pengajuan Saya"]
        val_pengaju = st.selectbox("Filter Pengaju", pengaju_opts, key="filter_p_pengaju")
        st.markdown('<span class="filter-col-marker" style="display:none;"></span>', unsafe_allow_html=True)

    with c_f2: 
        if "filter_p_status" not in st.session_state: st.session_state.filter_p_status = "Semua Status"
        status_opts = ["Semua Status", "Draft", "Menunggu", "Disetujui", "Ditolak", "Diarsipkan"]
        val_status = st.selectbox("Status Persetujuan", status_opts, key="filter_p_status")
        
    with c_f3:
        if "filter_p_tgl" not in st.session_state: st.session_state.filter_p_tgl = [] 
        
        val_tgl = st.date_input(
            "Filter Tanggal", 
            key="filter_p_tgl", 
            value=st.session_state.filter_p_tgl, 
            max_value=datetime.now().date(), 
            format="DD/MM/YYYY"
        )
        
    # LOGIKA FILTER TABLE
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
            if current_user_id: df_table = df_table[df_table['id_user_pengaju'] == current_user_id]
            elif current_user_nama: df_table = df_table[df_table['pengaju'] == current_user_nama]
            else: st.warning("Gagal menerapkan filter: Sesi Pengguna tidak ditemukan.")

    active_filters = []
    if val_status != "Semua Status": active_filters.append(f"Status: {val_status}")
    if val_tgl:
        if isinstance(val_tgl, tuple) and len(val_tgl) == 2: active_filters.append(f"Tanggal: {val_tgl[0].strftime('%d/%m/%Y')} - {val_tgl[1].strftime('%d/%m/%Y')}")
        elif isinstance(val_tgl, tuple) and len(val_tgl) == 1: active_filters.append(f"Tanggal: {val_tgl[0].strftime('%d/%m/%Y')}")
        elif hasattr(val_tgl, 'strftime'): active_filters.append(f"Tanggal: {val_tgl.strftime('%d/%m/%Y')}")
    if val_pengaju == "Hanya Pengajuan Saya": active_filters.append("Pengajuan Saya")
        
    filter_teks = f"(Filter Aktif: {', '.join(active_filters)})" if active_filters else ""

    with c_reset:
        st.markdown('<span class="btn-reset-filter"></span>', unsafe_allow_html=True)
        def reset_filter():
            st.session_state.filter_p_status = "Semua Status"
            st.session_state.filter_p_tgl = [] 
            st.session_state.filter_p_pengaju = "Semua Pengaju"
        st.button("Reset Filter", on_click=reset_filter, use_container_width=True, icon=":material/refresh:")

    with c_exp:
        st.markdown('<span class="btn-export-marker"></span>', unsafe_allow_html=True)
        if not df_table.empty:
            with st.popover("Export", icon=":material/download:", use_container_width=True):
                st.markdown("<div class='export-format-label'>Pilih Format:</div>", unsafe_allow_html=True)
                
                df_export_main = df_table[['created_at', 'pengaju', 'komoditas', 'periode_prediksi', 'mape', 'status_persetujuan']].copy()
                df_export_main['mape'] = df_export_main['mape'].apply(lambda x: 100 - x if pd.notna(x) else None)
                df_export_main.columns = ['Tanggal Simulasi', 'Pengaju', 'Komoditas', 'Periode', 'Akurasi (%)', 'Status Persetujuan']
                
                df_export_main['Tanggal Simulasi'] = df_export_main['Tanggal Simulasi'].apply(format_tgl)
                df_export_main.index = range(1, len(df_export_main) + 1)
                
                excel_data_main = generate_excel_riwayat(df_export_main, page_title, filter_teks)
                st.download_button(label="Excel (.xlsx)", icon=":material/table:", data=excel_data_main, file_name="Data_Riwayat_Prediksi.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
                
                pdf_data_main = generate_pdf_riwayat(df_export_main, page_title, filter_teks)
                if pdf_data_main:
                    st.download_button(label="PDF (.pdf)", icon=":material/picture_as_pdf:", data=pdf_data_main, file_name="Data_Riwayat_Prediksi.pdf", mime="application/pdf", use_container_width=True)
        else:
            st.button("Export", disabled=True, use_container_width=True, icon=":material/download:")

    # Pagination Logic
    pageSize = 10  
    total_data_tampil = len(df_table)
    if total_data_tampil > 0:
        import math
        total_pages = math.ceil(total_data_tampil / pageSize)
        if "page_r_prediksi" not in st.session_state: st.session_state.page_r_prediksi = 1
        if st.session_state.page_r_prediksi > total_pages: st.session_state.page_r_prediksi = 1
            
        start_idx = (st.session_state.page_r_prediksi - 1) * pageSize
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
        
        hc_ratios = [0.5, 1.4, 1.8, 1.4, 1.6, 1.2, 1.5, 1.8]
        hc = st.columns(hc_ratios)
        
        hc[0].markdown("<div class='header-text center table-header-marker'>No.</div>", unsafe_allow_html=True)        
        hc[1].markdown("<div class='header-text'>Tanggal Simulasi</div>", unsafe_allow_html=True)
        hc[2].markdown("<div class='header-text'>Pengaju</div>", unsafe_allow_html=True)
        hc[3].markdown("<div class='header-text'>Komoditas</div>", unsafe_allow_html=True)
        hc[4].markdown("<div class='header-text center'>Periode Prediksi</div>", unsafe_allow_html=True)
        hc[5].markdown("<div class='header-text center'>Akurasi (%)</div>", unsafe_allow_html=True)
        hc[6].markdown("<div class='header-text center'>Status</div>", unsafe_allow_html=True)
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
                        badge = '<span class="status-badge badge-aktif-publik-solid"><span class="material-symbols-rounded">public</span> Aktif Publik</span>'
                    else:
                        badge = '<span class="status-badge badge-lengkap"><span class="material-symbols-rounded">check_circle</span> Disetujui</span>'
                elif status_val == 'Ditolak':
                    badge = '<span class="status-badge badge-belum"><span class="material-symbols-rounded">cancel</span> Ditolak</span>'
                elif status_val == 'Diarsipkan':
                    badge = '<span class="status-badge badge-diarsipkan"><span class="material-symbols-rounded">archive</span> Diarsipkan</span>'
                elif status_val == 'Draft':
                    badge = '<span class="status-badge badge-draft"><span class="material-symbols-rounded">edit_document</span> Draft</span>'
                else:
                    badge = '<span class="status-badge badge-menunggu"><span class="material-symbols-rounded">hourglass_empty</span> Menunggu</span>'

                row_data_dict = row.to_dict()
                row_data_dict['tanggal'] = format_tgl(row['created_at'])
                row_data_dict['tgl_tolak'] = format_tgl(row['updated_at']) if status_val == 'Ditolak' else '-'

                pengaju_str = row['pengaju'] if pd.notna(row['pengaju']) else "-"
                komoditas_str = row['komoditas'] if pd.notna(row['komoditas']) else "-"
                periode_str = row['periode_prediksi'] if pd.notna(row['periode_prediksi']) else "-"
                
                akurasi_val = 100 - row['mape'] if pd.notna(row['mape']) else None
                akurasi_str = f"{akurasi_val:.2f}%" if akurasi_val is not None else "-"

                c[0].markdown(f"<div class='row-text center table-row-marker {kelas_akhir}'>{nomor_urut}</div>", unsafe_allow_html=True)                
                c[1].markdown(f"<div class='row-text'>{format_tgl(row['created_at'])}</div>", unsafe_allow_html=True)
                c[2].markdown(f"<div class='row-text'>{pengaju_str}</div>", unsafe_allow_html=True)
                c[3].markdown(f"<div class='row-text'>{komoditas_str}</div>", unsafe_allow_html=True)
                c[4].markdown(f"<div class='row-text center'>{periode_str}</div>", unsafe_allow_html=True)
                c[5].markdown(f"<div class='row-text center'>{akurasi_str}</div>", unsafe_allow_html=True)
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
            st.markdown("<div class='empty-filter-msg'>Data riwayat tidak ditemukan berdasarkan filter yang dipilih.</div>", unsafe_allow_html=True)

    # FOOTER & KONTROL PAGINATION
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
                if st.session_state.page_r_prediksi <= 2:
                    start_page = 1
                    end_page = 3
                elif st.session_state.page_r_prediksi >= total_pages - 1:
                    start_page = total_pages - 2
                    end_page = total_pages
                else:
                    start_page = st.session_state.page_r_prediksi - 1
                    end_page = st.session_state.page_r_prediksi + 1
            
            visible_pages = list(range(start_page, end_page + 1))
            total_columns = len(visible_pages) + 2
            
            p_cols = st.columns(total_columns)
            
            with p_cols[0]:
                if st.button("", icon=":material/chevron_left:", key="prev_page", disabled=(st.session_state.page_r_prediksi == 1)):
                    st.session_state.page_r_prediksi -= 1
                    st.rerun()
            
            for idx, i in enumerate(visible_pages):
                with p_cols[idx + 1]:
                    is_active = (i == st.session_state.page_r_prediksi)
                    btn_type = "primary" if is_active else "secondary"
                    if st.button(str(i), key=f"page_{i}", type=btn_type):
                        st.session_state.page_r_prediksi = i
                        st.rerun()
                        
            with p_cols[-1]:
                if st.button("", icon=":material/chevron_right:", key="next_page", disabled=(st.session_state.page_r_prediksi == total_pages)):
                    st.session_state.page_r_prediksi += 1
                    st.rerun()