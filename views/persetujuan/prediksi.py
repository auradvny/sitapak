import streamlit as st
import pandas as pd
import os
import io
from sqlalchemy import text
from datetime import datetime

try:
    from fpdf import FPDF
except ImportError:
    pass

# Load CSS
try:
    from components.styles import load_persetujuan_prediksi_css
    load_persetujuan_prediksi_css()
except:
    pass

# ==========================================
# DATABASE LOGIC
# ==========================================
def aksi_evaluasi(sim_id, status, catatan):
    try:
        conn = st.connection("mysql", type="sql")
        with conn.session as s:
            # Update status & catatan
            query_update = text("""
                UPDATE tb_simulasi_prediksi 
                SET status_persetujuan = :status, 
                    catatan_kabid = :catatan, 
                    updated_at = NOW() 
                WHERE id = :id
            """)
            s.execute(query_update, {"status": status, "catatan": catatan, "id": sim_id})
            
            # Logika Auto-Arsip: Jika disetujui, arsipkan draf ditolak pada komoditas yang sama
            if status == 'Disetujui':
                query_get_komoditas = text("SELECT komoditas_id FROM tb_simulasi_prediksi WHERE id = :id")
                row_kom = s.execute(query_get_komoditas, {"id": sim_id}).fetchone()
                
                if row_kom:
                    kom_id = row_kom[0]
                    query_arsip = text("""
                        UPDATE tb_simulasi_prediksi 
                        SET status_persetujuan = 'Diarsipkan', 
                            updated_at = NOW() 
                        WHERE komoditas_id = :kom_id 
                          AND status_persetujuan = 'Ditolak' 
                          AND id != :id
                    """)
                    s.execute(query_arsip, {"kom_id": kom_id, "id": sim_id})

            s.commit()
            
        pesan = "Disetujui" if status == 'Disetujui' else "Dikembalikan ke Staf"
        icon = ":material/check_circle:" if status == 'Disetujui' else ":material/cancel:"
        st.session_state.notif_toast = {"pesan": f"Draft Prediksi berhasil {pesan}!", "icon": icon}
    except Exception as e:
        st.error(f"Terjadi kesalahan: {e}")

def arsipkan_simulasi(sim_id):
    try:
        conn = st.connection("mysql", type="sql")
        with conn.session as s:
            query = text("""
                UPDATE tb_simulasi_prediksi 
                SET status_persetujuan = 'Diarsipkan', 
                    is_published = 0, 
                    updated_at = NOW() 
                WHERE id = :id
            """)
            s.execute(query, {"id": sim_id})
            s.commit()
            
        st.session_state.notif_toast = {
            "pesan": "Dokumen berhasil diarsipkan dan diturunkan dari publikasi portal!", 
            "icon": ":material/archive:"
        }
    except Exception as e:
        st.error(f"Gagal mengarsipkan dokumen: {e}")

def get_detail_data(sim_id):
    try:
        conn = st.connection("mysql", type="sql")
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
        if not df.empty:
            df['Tahun'] = df['Tahun'].fillna(0).astype(int).astype(str)
            df['Tahun'] = df['Tahun'].replace('0', '-')
        return df
    except Exception as e:
        return pd.DataFrame()

def format_tgl(dt):
    if pd.isna(dt) or dt is None: return "-"
    if isinstance(dt, str): 
        try: dt = pd.to_datetime(dt) 
        except: return dt
    bulan_indo = {1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'Mei', 6: 'Jun', 
                  7: 'Jul', 8: 'Agt', 9: 'Sep', 10: 'Okt', 11: 'Nov', 12: 'Des'}
    return f"{dt.day:02d} {bulan_indo[dt.month]} {dt.year}, {dt.strftime('%H:%M')}"

# ==========================================
# EXPORT DETAIL
# ==========================================
def generate_excel_prediksi(df_export_data, row_data):
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    excel_buffer = io.BytesIO()
    
    id_simulasi = row_data.get('id', '-')
    pengaju = row_data.get('pengaju', '-')
    komoditas = row_data.get('komoditas', '-')
    tgl_simulasi = format_tgl(row_data.get('created_at', '-'))
    model_arima = row_data.get('model_arima', '-')
    periode_hist = row_data.get('periode_historis', '-')
    periode_pred = row_data.get('periode_prediksi', '-')
    mape = row_data.get('mape', None)
    rmse = row_data.get('rmse', None)
    tren = row_data.get('proyeksi_tren', '-')
    status = row_data.get('status_persetujuan', '-')
    catatan_kabid = row_data.get('catatan_kabid', '-')
    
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
        
        worksheet.write('A1', f'LAPORAN EVALUASI PREDIKSI (ID: #{id_simulasi})', title_format)
        worksheet.write('A2', f'Diunduh pada: {waktu_sekarang}', date_format)
        
        worksheet.write('A4', 'Informasi Umum', meta_label)
        worksheet.write('A5', 'Pengaju', meta_label); worksheet.write('B5', f': {pengaju}', meta_val)
        worksheet.write('A6', 'Komoditas', meta_label); worksheet.write('B6', f': {komoditas}', meta_val)
        worksheet.write('A7', 'Tanggal Simulasi', meta_label); worksheet.write('B7', f': {tgl_simulasi}', meta_val)
        worksheet.write('A8', 'Status Dokumen', meta_label); worksheet.write('B8', f': {status}', meta_val)
        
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
                if pd.isna(val) or str(val).lower() == "nan": final_val = "-"
                else:
                    if col_idx in [2, 3, 4]: 
                        try: final_val = round(float(val), 2)
                        except: final_val = str(val)
                    else: final_val = str(val)
                worksheet.write(row_num + 11, col_idx + 1, final_val, cell_format)
                
        worksheet.set_column('A:A', 5)
        worksheet.set_column('B:B', 15)
        worksheet.set_column('C:E', 25) 
        worksheet.set_column('F:H', 18)
        
    return excel_buffer.getvalue()

def generate_pdf_prediksi(df_export_data, row_data):
    if 'FPDF' not in globals(): return None
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    
    id_simulasi = row_data.get('id', '-')
    pengaju = row_data.get('pengaju', '-')
    komoditas = row_data.get('komoditas', '-')
    tgl_simulasi = format_tgl(row_data.get('created_at', '-'))
    model_arima = row_data.get('model_arima', '-')
    periode_hist = row_data.get('periode_historis', '-')
    periode_pred = row_data.get('periode_prediksi', '-')
    mape = row_data.get('mape', None)
    rmse = row_data.get('rmse', None)
    tren = row_data.get('proyeksi_tren', '-')
    status = row_data.get('status_persetujuan', '-')
    catatan_kabid = row_data.get('catatan_kabid', '-')
    
    akurasi_val = (100 - mape) if pd.notna(mape) else None
    
    class PDF(FPDF):
        def header(self):
            self.set_font('Arial', 'B', 14)
            self.cell(0, 8, f'LAPORAN EVALUASI PREDIKSI (ID: #{id_simulasi})', ln=1, align='L')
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
            align = 'C' if j in [0, 1] else 'R' 
            val = df_export_data.iloc[i, j]
            if pd.isna(val) or str(val).lower() == "nan": text_val = "-"
            else:
                if j in [2, 3, 4]:
                    try: text_val = f"{float(val):,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
                    except: text_val = str(val)
                else: text_val = str(val)
            pdf.cell(col_widths[j+1], 8, text_val, border=1, align=align)
        pdf.ln()
        
    pdf_out = pdf.output(dest='S')
    return pdf_out.encode('latin-1') if isinstance(pdf_out, str) else bytes(pdf_out)

# ==========================================
# EXPORT TABEL UTAMA
# ==========================================
def generate_excel_persetujuan_main(df_export_data, filter_teks=""):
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
        
        worksheet.write('A1', 'DATA ANTREAN PERSETUJUAN PREDIKSI', title_format)
        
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
                val = df_export_data.iloc[row_num, c]
                final_val = str(val) if pd.notna(val) else "-"
                worksheet.write(row_num + 4 + offset, c + 1, final_val, cell_format)
                
        worksheet.set_column('A:A', 6)
        worksheet.set_column('B:E', 25)
        worksheet.set_column('F:G', 15)
    return excel_buffer.getvalue()

def generate_pdf_persetujuan_main(df_export_data, filter_teks=""):
    if 'FPDF' not in globals(): return None
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    
    class PDF(FPDF):
        def header(self):
            self.set_font('Arial', 'B', 14)
            self.cell(0, 8, 'DATA ANTREAN PERSETUJUAN PREDIKSI', ln=1, align='L')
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
    
    # PERBAIKAN: Menambahkan 1 nilai width lagi agar pas 7 kolom
    # Urutan: No(10), Tgl(40), Pengaju(45), Komoditas(40), Tahun(40), Akurasi(25), Status(40)
    col_widths = [10, 40, 45, 40, 40, 25, 40]
    cols = ['No'] + list(df_export_data.columns)
    
    for i, header in enumerate(cols):
        pdf.cell(col_widths[i], 8, header, border=1, fill=True, align='C')
    pdf.ln()
    
    pdf.set_font("Arial", size=9)
    for i in range(len(df_export_data)):
        # PERBAIKAN: Menambahkan baris cetak untuk index [5] (Kolom Status)
        pdf.cell(col_widths[0], 8, str(i + 1), border=1, align='C')
        pdf.cell(col_widths[1], 8, str(df_export_data.iloc[i, 0]), border=1, align='C')
        pdf.cell(col_widths[2], 8, str(df_export_data.iloc[i, 1]), border=1, align='L') 
        pdf.cell(col_widths[3], 8, str(df_export_data.iloc[i, 2]), border=1, align='C')
        pdf.cell(col_widths[4], 8, str(df_export_data.iloc[i, 3]), border=1, align='C')
        pdf.cell(col_widths[5], 8, str(df_export_data.iloc[i, 4]), border=1, align='C')
        pdf.cell(col_widths[6], 8, str(df_export_data.iloc[i, 5]), border=1, align='C', ln=1)
        
    pdf_out = pdf.output(dest='S')
    return pdf_out.encode('latin-1') if isinstance(pdf_out, str) else bytes(pdf_out)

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

menu_category = "Persetujuan"
page_title = "Persetujuan Prediksi"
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
    logo_html = '<span class="material-symbols-rounded banner-icon">fact_check</span>'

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
        <div class="welcome-subtitle">Tinjau, evaluasi, dan berikan persetujuan untuk draf simulasi prediksi (ARIMA) yang diajukan staf.</div>
    </div>
</div>
""", unsafe_allow_html=True)

if "notif_toast" in st.session_state:
    st.toast(st.session_state.notif_toast["pesan"], icon=st.session_state.notif_toast["icon"])
    del st.session_state.notif_toast

# ==========================================
# FETCH DATA & STATS
# ==========================================
df_pengajuan = pd.DataFrame()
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
        WHERE s.status_persetujuan IN ('Menunggu', 'Disetujui', 'Ditolak', 'Diarsipkan') AND s.is_banned = 0
        ORDER BY CASE WHEN s.status_persetujuan = 'Menunggu' THEN 1 ELSE 2 END, s.updated_at DESC
    """
    df_pengajuan = conn.query(query, ttl=0)
except Exception as e:
    st.error(f"Gagal memuat data: {e}")

now = datetime.now()
jml_menunggu = 0
jml_disetujui_tahun_ini = 0
jml_ditolak_tahun_ini = 0

if not df_pengajuan.empty:
    jml_menunggu = len(df_pengajuan[df_pengajuan['status_persetujuan'] == 'Menunggu'])
    
    df_setuju = df_pengajuan[df_pengajuan['status_persetujuan'] == 'Disetujui'].copy()
    if not df_setuju.empty:
        df_setuju['updated_at'] = pd.to_datetime(df_setuju['updated_at'])
        jml_disetujui_tahun_ini = len(df_setuju[df_setuju['updated_at'].dt.year == now.year])
        
    df_tolak = df_pengajuan[df_pengajuan['status_persetujuan'] == 'Ditolak'].copy()
    if not df_tolak.empty:
        df_tolak['updated_at'] = pd.to_datetime(df_tolak['updated_at'])
        jml_ditolak_tahun_ini = len(df_tolak[df_tolak['updated_at'].dt.year == now.year])

st.markdown(f"""
<div class="kabid-stats-container">
    <div class="k-card k-card-menunggu">
        <div class="k-card-body">
            <div class="k-icon-wrapper i-menunggu"><span class="material-symbols-rounded">pending_actions</span></div>
            <div class="k-text-wrapper">
                <div class="k-title">Menunggu Review</div>
                <div class="k-value">{jml_menunggu}</div>
            </div>
        </div>
    </div>
    <div class="k-card k-card-disetujui">
        <div class="k-card-body">
            <div class="k-icon-wrapper i-disetujui"><span class="material-symbols-rounded">task_alt</span></div>
            <div class="k-text-wrapper">
                <div class="k-title">Disetujui (Tahun Ini)</div>
                <div class="k-value">{jml_disetujui_tahun_ini}</div>
            </div>
        </div>
    </div>
    <div class="k-card k-card-ditolak">
        <div class="k-card-body">
            <div class="k-icon-wrapper i-ditolak"><span class="material-symbols-rounded">assignment_return</span></div>
            <div class="k-text-wrapper">
                <div class="k-title">Ditolak (Tahun Ini)</div>
                <div class="k-value">{jml_ditolak_tahun_ini}</div>
            </div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# MODAL TINJAU & EVALUASI
# ==========================================
@st.dialog(" ", width="large")
def modal_tinjau(row):
    sim_id = row['id']
    status_val = row['status_persetujuan']
    
    badge_class = "p-menunggu"
    icon_status = "pending"
    status_text = "Menunggu Persetujuan"
    
    if status_val == 'Disetujui':
        if row.get('is_published', 0) == 1:
            badge_class = "p-aktif-publik"
            icon_status = "public"
            status_text = "Disetujui & Diterbitkan"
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

    pengaju_str = row.get('pengaju', '-')
    komoditas_str = row.get('komoditas', '-')
    model_str = row.get('model_arima', '-')
    
    created_str = format_tgl(row.get('created_at'))
    updated_val = row.get('updated_at', None)
    updated_str = format_tgl(updated_val) if pd.notna(updated_val) else "-"
    
    st.markdown(f"""
    <div class="modal-header-custom">
        <div class="mh-left">
            <div class="mh-icon"><span class="material-symbols-rounded">monitoring</span></div>
            <div class="mh-text">
                <div class="mh-title">Evaluasi Simulasi Prediksi</div>
                <div class="mh-subtitle-row">
                    <div class="mh-subtitle">
                        <span class="sub-item">Oleh: {pengaju_str}</span>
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
                    <span class="date-item">Diajukan pada: <b>{created_str}</b>.</span>
                    <span class="date-item">Terakhir diperbarui: <b>{updated_str}</b>.</span>
                </div>
                <div class="mh-pill-mobile">
                    <span class="status-pill {badge_class}"><span class="material-symbols-rounded">{icon_status}</span> {status_text}</span>
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if status_val == 'Ditolak':
        catatan = row.get('catatan_kabid', '-')
        if pd.isna(catatan) or catatan == '': catatan = '-'
        st.markdown(f"""
        <div class="alert-box-reject">
            <div class="abr-icon"><span class="material-symbols-rounded">close</span></div>
            <div class="abr-content">
                <div class="abr-title">Ditolak oleh Kepala Bidang ({updated_str})</div>
                <div class="abr-label">Catatan:</div>
                <div class="abr-message">"{catatan}"</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    mape_val = row['mape']
    rmse_val = row['rmse']
    akurasi_val = (100 - mape_val) if pd.notna(mape_val) else None
    
    akurasi_str = f"{akurasi_val:.2f}%" if akurasi_val is not None else "-"
    rmse_str = f"{rmse_val:.2f}" if pd.notna(rmse_val) else "-"
    hist_str = row.get('periode_historis', '-')
    tren_str = row.get('proyeksi_tren', '-')
    
    st.markdown('<div class="section-title-with-icon">Parameter & Evaluasi Model</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div style="font-size:13px; color:#475569; margin-bottom: 12px; margin-top:-4px;">
        Periode Historis: <b>{hist_str}</b> &nbsp;|&nbsp; Proyeksi Tren: <b>{tren_str}</b>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown(f"""
    <div class="eval-container">
        <div class="eval-card">
            <div class="ec-content">
                <div class="ec-title">Tingkat Akurasi Model</div>
                <div class="ec-val-row">
                    <span class="ec-value">{akurasi_str}</span>
                    <span class="ec-badge eb-green">AKURASI</span>
                </div>
                <div class="ec-desc">Tingkat akurasi / error (100 - MAPE)</div>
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

    st.markdown('<div class="section-title-with-icon">Tabel Proyeksi Data Lengkap</div>', unsafe_allow_html=True)
    df_detail = get_detail_data(sim_id)
    
    html_trs = ""
    if not df_detail.empty:
        for _, r in df_detail.iterrows():
            tahun = str(r['Tahun'])
            jenis_str = str(r['Keterangan / Konteks Data']) if pd.notna(r['Keterangan / Konteks Data']) else "-"
            
            def format_angka(val):
                if pd.isna(val) or str(val).lower() == "nan": return "-"
                try: return f"{float(val):,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
                except: return "-"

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
                    <th class="text-right">Batas Bawah</th>
                    <th class="text-right">Batas Atas</th>
                </tr>
            </thead>
            <tbody>
                {html_trs}
            </tbody>
        </table>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="modal-footer-spacing"></div>', unsafe_allow_html=True)
    
    if status_val == 'Menunggu':
        st.markdown("""
        <div class="modal-divider"></div>
        <div class="form-heading">Formulir Persetujuan</div>
        """, unsafe_allow_html=True)
        
        catatan_input = st.text_area("Catatan Tambahan (Wajib diisi jika dikembalikan ke staf):", 
                                     value=row['catatan_kabid'] if pd.notna(row['catatan_kabid']) else "")
            
        st.markdown("<div class='spacer-20'></div>", unsafe_allow_html=True)
        
        c_dl, c_tolak, c_setuju, c_tutup = st.columns([2.5, 3, 3, 2])
        
        with c_dl:
            st.markdown('<span class="btn-dl-marker"></span>', unsafe_allow_html=True)
            with st.popover("Unduh Detail", icon=":material/download:", use_container_width=True):
                st.markdown("<div class='export-format-label'>Pilih Format:</div>", unsafe_allow_html=True)
                
                excel_data = generate_excel_prediksi(df_detail, row.to_dict())
                st.download_button(label="Excel (.xlsx)", data=excel_data, file_name=f"Data_Prediksi_{sim_id}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True, key=f"dl_xl_m_{sim_id}")
                
                pdf_data = generate_pdf_prediksi(df_detail, row.to_dict())
                if pdf_data:
                    st.download_button(label="PDF (.pdf)", data=pdf_data, file_name=f"Data_Prediksi_{sim_id}.pdf", mime="application/pdf", use_container_width=True, key=f"dl_pdf_m_{sim_id}")

        with c_tolak:
            st.markdown('<span class="btn-tolak-marker"></span>', unsafe_allow_html=True)
            with st.popover("Kembalikan", icon=":material/assignment_return:", use_container_width=True):
                st.markdown("**Konfirmasi Penolakan**")
                st.warning("Draf akan dikembalikan ke staf.")
                if st.button("Ya, Kembalikan", use_container_width=True, type="primary", key=f"ya_tolak_{sim_id}"):
                    if not catatan_input.strip():
                        st.error("Silakan tutup kotak ini dan isi Catatan Tambahan di form utama!")
                    else:
                        aksi_evaluasi(sim_id, "Ditolak", catatan_input)
                        st.rerun()
                    
        with c_setuju:
            st.markdown('<span class="btn-setuju-marker"></span>', unsafe_allow_html=True)
            with st.popover("Setujui Draf", icon=":material/check_circle:", use_container_width=True):
                st.markdown("**Konfirmasi Persetujuan**")
                st.warning("Draf prediksi lain pada komoditas yang sama otomatis diarsipkan.")
                if st.button("Ya, Setujui", use_container_width=True, type="primary", key=f"ya_setuju_{sim_id}"):
                    aksi_evaluasi(sim_id, "Disetujui", catatan_input)
                    st.rerun()

        with c_tutup:
            st.markdown('<span class="btn-tutup-marker"></span>', unsafe_allow_html=True)
            if st.button("Tutup", use_container_width=True, key=f"ttp_m_{sim_id}"):
                st.rerun()
                
    else:
        if status_val != 'Ditolak' and pd.notna(row['catatan_kabid']) and str(row['catatan_kabid']).strip():
            st.markdown("### Catatan Persetujuan")
            st.info(row['catatan_kabid'])
            
        st.markdown("<div class='spacer-20'></div>", unsafe_allow_html=True)
        
        if status_val == 'Disetujui':
            c_dl, c_arsip, c_tutup = st.columns([3, 3, 2])
            
            with c_dl:
                st.markdown('<span class="btn-dl-marker"></span>', unsafe_allow_html=True)
                with st.popover("Unduh Detail", icon=":material/download:", use_container_width=True):
                    st.markdown("<div class='export-format-label'>Pilih Format:</div>", unsafe_allow_html=True)
                    
                    excel_data = generate_excel_prediksi(df_detail, row.to_dict())
                    st.download_button(label="Excel (.xlsx)", data=excel_data, file_name=f"Data_Prediksi_{sim_id}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True, key=f"dl_xl_s_{sim_id}")
                    
                    pdf_data = generate_pdf_prediksi(df_detail, row.to_dict())
                    if pdf_data:
                        st.download_button(label="PDF (.pdf)", data=pdf_data, file_name=f"Data_Prediksi_{sim_id}.pdf", mime="application/pdf", use_container_width=True, key=f"dl_pdf_s_{sim_id}")
            
            with c_arsip:
                st.markdown('<span class="btn-arsip-marker"></span>', unsafe_allow_html=True)
                with st.popover("Arsipkan", icon=":material/archive:", use_container_width=True):
                    st.markdown("**Konfirmasi Pengarsipan**")
                    st.warning("Dokumen ini akan diturunkan dari publikasi portal.")
                    if st.button("Ya, Arsipkan", use_container_width=True, type="primary", key=f"ya_arsip_{sim_id}"):
                        arsipkan_simulasi(sim_id)
                        st.rerun()
                    
            with c_tutup:
                st.markdown('<span class="btn-tutup-marker"></span>', unsafe_allow_html=True)
                if st.button("Tutup", use_container_width=True, key=f"ttp_s_{sim_id}"):
                    st.rerun()
        else:
            c_dl, c_space, c_tutup = st.columns([3, 5, 2])
            
            with c_dl:
                st.markdown('<span class="btn-dl-marker"></span>', unsafe_allow_html=True)
                with st.popover("Unduh Detail", icon=":material/download:", use_container_width=True):
                    st.markdown("<div class='export-format-label'>Pilih Format:</div>", unsafe_allow_html=True)
                    
                    excel_data = generate_excel_prediksi(df_detail, row.to_dict())
                    st.download_button(label="Excel (.xlsx)", data=excel_data, file_name=f"Data_Prediksi_{sim_id}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True, key=f"dl_xl_{sim_id}")
                    
                    pdf_data = generate_pdf_prediksi(df_detail, row.to_dict())
                    if pdf_data:
                        st.download_button(label="PDF (.pdf)", data=pdf_data, file_name=f"Data_Prediksi_{sim_id}.pdf", mime="application/pdf", use_container_width=True, key=f"dl_pdf_{sim_id}")

            with c_tutup:
                st.markdown('<span class="btn-tutup-marker"></span>', unsafe_allow_html=True)
                if st.button("Tutup", use_container_width=True, key=f"ttp_{sim_id}"):
                    st.rerun()


# ==========================================
# TABLE UTAMA
# ==========================================
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
    st.markdown('<div class="table-title-container">Antrean Persetujuan Prediksi</div>', unsafe_allow_html=True)
    
    st.markdown('<div class="table-filter-marker"></div>', unsafe_allow_html=True)
    
    c_f1, c_f2, c_reset, c_exp = st.columns([2, 2, 1.2, 1.2], vertical_alignment="bottom")
    
    with c_f1:
        if "filter_status_prediksi" not in st.session_state:
            st.session_state.filter_status_prediksi = "Menunggu" 
        status_opts = ["Semua Status", "Menunggu", "Disetujui", "Ditolak", "Diarsipkan"]
        idx = status_opts.index(st.session_state.filter_status_prediksi) if st.session_state.filter_status_prediksi in status_opts else 0
        val_status = st.selectbox("Filter Status", status_opts, index=idx, key="filter_status_prediksi")
        st.markdown('<span class="filter-col-marker d-none"></span>', unsafe_allow_html=True)
        
    with c_f2:
        if "filter_tgl_prediksi" not in st.session_state:
            st.session_state.filter_tgl_prediksi = []
            
        val_tgl = st.date_input(
            "Filter Tanggal", 
            key="filter_tgl_prediksi", 
            value=st.session_state.filter_tgl_prediksi, 
            max_value=datetime.now().date(), 
            format="DD/MM/YYYY"
        )

    # FILTER
    df_table = df_pengajuan.copy()
    if not df_table.empty:
        if val_status == "Semua Status":
            df_table = df_table[df_table['status_persetujuan'] != 'Diarsipkan']
        else:
            df_table = df_table[df_table['status_persetujuan'] == val_status]
            
        if val_tgl:
            if isinstance(val_tgl, tuple) and len(val_tgl) == 2:
                df_table['date_only'] = pd.to_datetime(df_table['created_at']).dt.date
                df_table = df_table[(df_table['date_only'] >= val_tgl[0]) & (df_table['date_only'] <= val_tgl[1])]
            elif isinstance(val_tgl, tuple) and len(val_tgl) == 1:
                df_table['date_only'] = pd.to_datetime(df_table['created_at']).dt.date
                df_table = df_table[df_table['date_only'] == val_tgl[0]]
            elif hasattr(val_tgl, 'year'): 
                df_table['date_only'] = pd.to_datetime(df_table['created_at']).dt.date
                df_table = df_table[df_table['date_only'] == val_tgl]

    active_filters = []
    if val_status != "Semua Status": active_filters.append(f"Status: {val_status}")
    if val_tgl:
        if isinstance(val_tgl, tuple) and len(val_tgl) == 2:
            active_filters.append(f"Tanggal: {val_tgl[0].strftime('%d/%m/%Y')} - {val_tgl[1].strftime('%d/%m/%Y')}")
        elif isinstance(val_tgl, tuple) and len(val_tgl) == 1:
            active_filters.append(f"Tanggal: {val_tgl[0].strftime('%d/%m/%Y')}")
        elif hasattr(val_tgl, 'strftime'):
            active_filters.append(f"Tanggal: {val_tgl.strftime('%d/%m/%Y')}")
            
    filter_teks = f"(Filter Aktif: {', '.join(active_filters)})" if active_filters else ""

    with c_reset:
        st.markdown('<span class="btn-reset-filter"></span>', unsafe_allow_html=True)
        def reset_filter():
            st.session_state.filter_status_prediksi = "Menunggu"
            st.session_state.filter_tgl_prediksi = [] 
        st.button("Reset Filter", on_click=reset_filter, use_container_width=True, icon=":material/refresh:")
        
    with c_exp:
        st.markdown('<span class="btn-export-marker"></span>', unsafe_allow_html=True)
        if not df_table.empty:
            with st.popover("Export", icon=":material/download:", use_container_width=True):
                st.markdown("<div class='export-format-label'>Pilih Format:</div>", unsafe_allow_html=True)
                
                df_export_main = df_table[['created_at', 'pengaju', 'komoditas', 'periode_prediksi', 'mape', 'status_persetujuan']].copy()
                df_export_main.columns = ['Tanggal Pengajuan', 'Nama Pengaju', 'Komoditas', 'Tahun', 'Akurasi (%)', 'Status Persetujuan']
                df_export_main['Tanggal Pengajuan'] = df_export_main['Tanggal Pengajuan'].apply(format_tgl)
                df_export_main['Akurasi (%)'] = df_export_main['Akurasi (%)'].apply(lambda x: 100 - x if pd.notna(x) else None)
                df_export_main.index = range(1, len(df_export_main) + 1)
                
                excel_data_main = generate_excel_persetujuan_main(df_export_main, filter_teks)
                st.download_button(
                    label="Excel (.xlsx)", icon=":material/table:", data=excel_data_main, 
                    file_name="Data_Persetujuan_Prediksi.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True
                )
                
                pdf_data_main = generate_pdf_persetujuan_main(df_export_main, filter_teks)
                if pdf_data_main:
                    st.download_button(
                        label="PDF (.pdf)", icon=":material/picture_as_pdf:", data=pdf_data_main, 
                        file_name="Data_Persetujuan_Prediksi.pdf", mime="application/pdf", use_container_width=True
                    )
        else:
            st.button("Export", disabled=True, use_container_width=True, icon=":material/download:")

    # Pagination 
    pageSize = 10  
    total_data_tampil = len(df_table)
    if total_data_tampil > 0:
        import math
        total_pages = math.ceil(total_data_tampil / pageSize)
        if "page_persetujuan_prd" not in st.session_state: st.session_state.page_persetujuan_prd = 1
        if st.session_state.page_persetujuan_prd > total_pages: st.session_state.page_persetujuan_prd = 1
            
        start_idx = (st.session_state.page_persetujuan_prd - 1) * pageSize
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
        # Rasio disesuaikan untuk 7 kolom
        hc_ratios = [0.5, 1.7, 1.8, 2.2, 1.2, 1.4, 1.4]
        hc = st.columns(hc_ratios)
        
        hc[0].markdown("<div class='header-text center table-header-marker'>No.</div>", unsafe_allow_html=True)        
        hc[1].markdown("<div class='header-text'>Tanggal Simulasi</div>", unsafe_allow_html=True)
        hc[2].markdown("<div class='header-text'>Nama Pengaju</div>", unsafe_allow_html=True)
        hc[3].markdown("<div class='header-text'>Detail Prediksi</div>", unsafe_allow_html=True)
        hc[4].markdown("<div class='header-text center'>Akurasi</div>", unsafe_allow_html=True)
        hc[5].markdown("<div class='header-text center'>Status</div>", unsafe_allow_html=True)
        hc[6].markdown("<div class='header-text center'>Aksi</div>", unsafe_allow_html=True)
    
        if not df_paged.empty:
            iterasi = 0 
            for _, row in df_paged.iterrows():
                c = st.columns(hc_ratios)
                kelas_akhir = "baris-terakhir" if iterasi == (len(df_paged) - 1) else ""
                
                # Badge Status
                status_val = row['status_persetujuan']
                if status_val == 'Disetujui':
                    badge = '<span class="status-badge badge-lengkap"><span class="material-symbols-rounded">check_circle</span> Disetujui</span>'
                elif status_val == 'Ditolak':
                    badge = '<span class="status-badge badge-belum"><span class="material-symbols-rounded">cancel</span> Ditolak</span>'
                elif status_val == 'Diarsipkan':
                    badge = '<span class="status-badge badge-diarsipkan"><span class="material-symbols-rounded">archive</span> Diarsipkan</span>'
                else:
                    badge = '<span class="status-badge badge-menunggu"><span class="material-symbols-rounded">pending_actions</span> Menunggu</span>'
    
                tgl_str = format_tgl(row['created_at'])
                pengaju_str = row['pengaju'] if pd.notna(row['pengaju']) else "-"
                
                # Detail Prediksi Gabungan
                kom_str = row['komoditas'] if pd.notna(row['komoditas']) else "-"
                per_str = row['periode_prediksi'] if pd.notna(row['periode_prediksi']) else "-"
                detail_prediksi = f"{kom_str} ({per_str})"
                
                # Akurasi
                akurasi = 100 - row['mape'] if pd.notna(row['mape']) else None
                akurasi_str = f"{akurasi:.2f}%" if akurasi is not None else "-"
                
                c[0].markdown(f"<div class='row-text center table-row-marker {kelas_akhir}'>{nomor_urut}</div>", unsafe_allow_html=True)                
                c[1].markdown(f"<div class='row-text'>{tgl_str}</div>", unsafe_allow_html=True)
                c[2].markdown(f"<div class='row-text'>{pengaju_str}</div>", unsafe_allow_html=True)
                c[3].markdown(f"<div class='row-text bold'>{detail_prediksi}</div>", unsafe_allow_html=True)
                c[4].markdown(f"<div class='row-text center'>{akurasi_str}</div>", unsafe_allow_html=True)
                c[5].markdown(f"<div class='row-text center'>{badge}</div>", unsafe_allow_html=True)
    
                with c[6]:
                    b_cols = st.columns([1])
                    with b_cols[0]:
                        st.markdown('<span class="btn-tinjau-col-marker d-none"></span>', unsafe_allow_html=True)
                        btn_label = "Tinjau & Evaluasi" if status_val == 'Menunggu' else "Lihat Detail"
                        icon_btn = ":material/plagiarism:" if status_val == 'Menunggu' else ":material/visibility:"
                        if st.button(btn_label, icon=icon_btn, key=f"tinjau_{row['id']}", use_container_width=True):
                            modal_tinjau(row)
    
                iterasi += 1
                nomor_urut += 1
        else:
            st.markdown("<div class='empty-filter-msg'>Tidak ada data pengajuan dalam status ini.</div>", unsafe_allow_html=True)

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
                if st.session_state.page_persetujuan_prd <= 2:
                    start_page = 1
                    end_page = 3
                elif st.session_state.page_persetujuan_prd >= total_pages - 1:
                    start_page = total_pages - 2
                    end_page = total_pages
                else:
                    start_page = st.session_state.page_persetujuan_prd - 1
                    end_page = st.session_state.page_persetujuan_prd + 1
            
            visible_pages = list(range(start_page, end_page + 1))
            total_columns = len(visible_pages) + 2
            
            p_cols = st.columns(total_columns)
            
            with p_cols[0]:
                if st.button("", icon=":material/chevron_left:", key="prev_page_p_prd", disabled=(st.session_state.page_persetujuan_prd == 1)):
                    st.session_state.page_persetujuan_prd -= 1
                    st.rerun()
            
            for idx, i in enumerate(visible_pages):
                with p_cols[idx + 1]:
                    is_active = (i == st.session_state.page_persetujuan_prd)
                    btn_type = "primary" if is_active else "secondary"
                    if st.button(str(i), key=f"page_p_prd_{i}", type=btn_type):
                        st.session_state.page_persetujuan_prd = i
                        st.rerun()
                        
            with p_cols[-1]:
                if st.button("", icon=":material/chevron_right:", key="next_page_p_prd", disabled=(st.session_state.page_persetujuan_prd == total_pages)):
                    st.session_state.page_persetujuan_prd += 1
                    st.rerun()