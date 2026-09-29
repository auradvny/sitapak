# publikasi/prediksi.py
import streamlit as st
import pandas as pd
import os
import io
import json
import plotly.express as px
from sqlalchemy import text
from datetime import datetime

try:
    from fpdf import FPDF
except ImportError:
    pass

# Load CSS
try:
    from components.styles import load_publikasi_prediksi_css
    load_publikasi_prediksi_css()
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

def toggle_publikasi(sim_id, komoditas_id, target_status):
    try:
        conn = st.connection("mysql", type="sql")
        with conn.session as s:
            # Jika diterbitkan (1), matikan publikasi prediksi lain dengan komoditas yang sama
            if target_status == 1:
                query_unpublish_all = text("""
                    UPDATE tb_simulasi_prediksi 
                    SET is_published = 0 
                    WHERE is_published = 1 AND komoditas_id = :kom_id
                """)
                s.execute(query_unpublish_all, {"kom_id": komoditas_id})

            query_update = text("""
                UPDATE tb_simulasi_prediksi 
                SET is_published = :status 
                WHERE id = :id
            """)
            s.execute(query_update, {"status": target_status, "id": sim_id})
            s.commit()

        pesan = "Hasil Prediksi berhasil diterbitkan ke portal publik!" if target_status == 1 else "Hasil Prediksi ditarik dari portal publik."
        icon = ":material/public:" if target_status == 1 else ":material/visibility_off:"
        st.session_state.notif_toast = {"pesan": pesan, "icon": icon}
    except Exception as e:
        st.error(f"Terjadi kesalahan: {e}")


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
        
        worksheet.write('A1', f'LAPORAN DETAIL SIMULASI PREDIKSI (ID: #{id_simulasi})', title_format)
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
    logo_html = '<svg xmlns="http://www.w3.org/2000/svg" class="welcome-img" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M2 12h4l3-9 5 18 3-9h5"/><path d="M2 12h4l3-9 5 18 3-9h5"/></svg>'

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
        <div class="welcome-subtitle">Kelola penayangan Prediksi untuk masyarakat luas (Portal Publik). Hanya satu prediksi aktif per komoditas.</div>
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
    # PERUBAHAN: LEFT JOIN tb_komoditas diubah menjadi JOIN tb_komoditas dan ditambahkan filter k.is_banned = 0
    query = """
        SELECT s.id, s.id_user_pengaju, u.nama AS pengaju, s.komoditas_id, k.nama AS komoditas,
               s.periode_historis, s.periode_prediksi, s.model_arima,
               s.mape, s.rmse, s.proyeksi_tren,
               s.status_persetujuan, s.is_published, s.catatan_kabid, s.created_at, s.updated_at
        FROM tb_simulasi_prediksi s
        LEFT JOIN tb_user u ON s.id_user_pengaju = u.id
        JOIN tb_komoditas k ON s.komoditas_id = k.id
        WHERE s.status_persetujuan = 'Disetujui' 
          AND s.is_banned = 0 
          AND k.is_banned = 0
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

    pengaju_str = row.get('pengaju', '-')
    komoditas_str = row.get('komoditas', '-')
    model_str = row.get('model_arima', '-')
    updated_str = format_tgl(row.get('updated_at'))

    st.markdown(f"""
    <div class="modal-header-custom">
        <div class="mh-left">
            <div class="mh-icon"><span class="material-symbols-rounded">monitoring</span></div>
            <div class="mh-text">
                <div class="mh-title">Detail Hasil Prediksi ({komoditas_str})</div>
                <div class="mh-subtitle-row">
                    <div class="mh-subtitle-group">
                        <div class="mh-subtitle">
                            <span class="sub-item">Model: {model_str}</span>
                        </div>
                        <div class="mh-date">
                            <span class="date-item">Tanggal ACC: <b>{updated_str}</b></span>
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

    mape_val = row['mape']
    rmse_val = row['rmse']
    akurasi_val = (100 - mape_val) if pd.notna(mape_val) else None
    
    akurasi_str = f"{akurasi_val:.2f}%" if akurasi_val is not None else "-"
    rmse_str = f"{rmse_val:.2f}" if pd.notna(rmse_val) else "-"
    hist_str = row.get('periode_historis', '-')
    tren_str = row.get('proyeksi_tren', '-')
    
    st.markdown('<div class="section-title-with-icon">Parameter & Evaluasi Model</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="param-eval-subtitle">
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
                <div class="ec-desc">Persentase ketepatan model (berdasarkan 100% - nilai MAPE)</div>
            </div>
        </div>
        <div class="eval-card">
            <div class="ec-content">
                <div class="ec-title">Root Mean Square Error (Ton/Ha)</div>
                <div class="ec-val-row">
                    <span class="ec-value">{rmse_str}</span>
                    <span class="ec-badge eb-blue">RMSE</span>
                </div>
                <div class="ec-desc">Estimasi rentang penyimpangan data hasil prediksi terhadap data asli</div>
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
                <td class="col-tahun">{tahun}</td>
                <td>{jenis_str}</td>
                <td class="text-right col-produktivitas">{prd}</td>
                <td class="text-right">{bb}</td>
                <td class="text-right">{ba}</td>
            </tr>"""
    else:
        html_trs = "<tr><td colspan='5' class='center'>Data detail tidak ditemukan</td></tr>"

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

    df_export = get_detail_data(sim_id)

    c_space, c_dl, c_tutup = st.columns([4, 2.5, 1.5])

    with c_dl:
        st.markdown('<span class="btn-dl-marker"></span>', unsafe_allow_html=True)
        with st.popover("Unduh Laporan", icon=":material/download:", use_container_width=True):
            st.markdown("<div class='export-format-label'>Pilih Format:</div>", unsafe_allow_html=True)
            
            excel_data = generate_excel_prediksi(df_export, row.to_dict())
            st.download_button(label="Excel (.xlsx)", data=excel_data, file_name=f"Data_Prediksi_{sim_id}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True, key=f"dl_xl_{sim_id}")
            
            pdf_data = generate_pdf_prediksi(df_export, row.to_dict())
            if pdf_data:
                st.download_button(label="PDF (.pdf)", data=pdf_data, file_name=f"Data_Prediksi_{sim_id}.pdf", mime="application/pdf", use_container_width=True, key=f"dl_pdf_{sim_id}")

    with c_tutup:
        st.markdown('<span class="btn-tutup-marker"></span>', unsafe_allow_html=True)
        if st.button("Tutup", use_container_width=True, key=f"ttp_{sim_id}"):
            st.rerun()

# ==========================================
# MODAL KONFIRMASI PUBLIKASI & PENARIKAN
# ==========================================
@st.dialog("Konfirmasi Publikasi")
def modal_terbitkan(sim_id, komoditas_id, komoditas):
    st.info(f"Apakah Anda yakin ingin menayangkan Prediksi Komoditas ({komoditas}) ini? Jika ada prediksi lain yang tayang untuk komoditas ini, akan otomatis diturunkan.")
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Ya, Terbitkan", use_container_width=True, type="primary", icon=":material/campaign:"):
            toggle_publikasi(sim_id, komoditas_id, 1)
            st.rerun()
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

@st.dialog("Konfirmasi Penarikan")
def modal_tarik(sim_id):
    st.warning("Apakah Anda yakin ingin menarik prediksi ini? Data prediksi ini akan disembunyikan dari portal publik masyarakat.")
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Ya, Tarik", use_container_width=True, type="primary", icon=":material/cloud_off:"):
            toggle_publikasi(sim_id, None, 0)
            st.rerun()
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

# ==========================================
# TABLE UTAMA (RINGKAS)
# ==========================================
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
    st.markdown('<div class="table-title-container">Manajemen Publikasi Portal (Prediksi)</div>', unsafe_allow_html=True)

    df_table = df_publikasi.copy()
    
    # --- START FILTER DROPDOWN ---
    if not df_table.empty:
        st.markdown('<div class="filter-row-marker"></div>', unsafe_allow_html=True)
        col_f1, col_f2, col_reset, col_space = st.columns([2, 2, 1, 1], vertical_alignment="bottom")
        
        with col_f1:
            if "filter_kom_pub_prd" not in st.session_state:
                st.session_state.filter_kom_pub_prd = "Semua Komoditas"
            
            list_komoditas = ["Semua Komoditas"] + sorted(df_table['komoditas'].dropna().unique().tolist())
            idx_kom = list_komoditas.index(st.session_state.filter_kom_pub_prd) if st.session_state.filter_kom_pub_prd in list_komoditas else 0
            
            filter_komoditas = st.selectbox("Pilih Komoditas", options=list_komoditas, index=idx_kom, key="filter_kom_pub_prd")
            st.markdown('<span class="filter-col-marker d-none"></span>', unsafe_allow_html=True)
            
        with col_f2:
            if "filter_status_pub_prd" not in st.session_state:
                st.session_state.filter_status_pub_prd = "Semua Status"
                
            status_opts = ["Semua Status", "Tayang di Publik", "Internal Saja"]
            idx_stat = status_opts.index(st.session_state.filter_status_pub_prd) if st.session_state.filter_status_pub_prd in status_opts else 0
            
            filter_status = st.selectbox("Pilih Status Tayang", options=status_opts, index=idx_stat, key="filter_status_pub_prd")
            
        with col_reset:
            st.markdown('<span class="btn-reset-filter"></span>', unsafe_allow_html=True)
            def reset_filter_publikasi():
                st.session_state.filter_kom_pub_prd = "Semua Komoditas"
                st.session_state.filter_status_pub_prd = "Semua Status"
            st.button("Reset Filter", on_click=reset_filter_publikasi, use_container_width=True, icon=":material/refresh:")
            
        # Menerapkan filter ke dalam dataframe table
        if filter_komoditas != "Semua Komoditas":
            df_table = df_table[df_table['komoditas'] == filter_komoditas]
            
        if filter_status == "Tayang di Publik":
            df_table = df_table[df_table['is_published'] == 1]
        elif filter_status == "Internal Saja":
            df_table = df_table[df_table['is_published'] == 0]
            
    # --- END FILTER DROPDOWN ---

    # Pagination 
    pageSize = 10  
    total_data_tampil = len(df_table)
    if total_data_tampil > 0:
        import math
        total_pages = math.ceil(total_data_tampil / pageSize)
        if "page_publikasi_prd" not in st.session_state: st.session_state.page_publikasi_prd = 1
        if st.session_state.page_publikasi_prd > total_pages: st.session_state.page_publikasi_prd = 1
            
        start_idx = (st.session_state.page_publikasi_prd - 1) * pageSize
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
        hc[1].markdown("<div class='header-text'>Tanggal Disetujui</div>", unsafe_allow_html=True)
        hc[2].markdown("<div class='header-text'>Komoditas</div>", unsafe_allow_html=True)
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
                komoditas = str(row['komoditas'])

                c[0].markdown(f"<div class='row-text center table-row-marker {kelas_akhir}'>{nomor_urut}</div>", unsafe_allow_html=True)                
                c[1].markdown(f"<div class='row-text'>{tgl_str}</div>", unsafe_allow_html=True)
                c[2].markdown(f"<div class='row-text'>{komoditas}</div>", unsafe_allow_html=True)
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
                                modal_terbitkan(row['id'], row['komoditas_id'], row['komoditas'])

                iterasi += 1
                nomor_urut += 1
        else:
            st.markdown("<div class='empty-filter-msg'>Tidak ada data prediksi yang ditemukan.</div>", unsafe_allow_html=True)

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
                if st.session_state.page_publikasi_prd <= 2:
                    start_page = 1
                    end_page = 3
                elif st.session_state.page_publikasi_prd >= total_pages - 1:
                    start_page = total_pages - 2
                    end_page = total_pages
                else:
                    start_page = st.session_state.page_publikasi_prd - 1
                    end_page = st.session_state.page_publikasi_prd + 1
            
            visible_pages = list(range(start_page, end_page + 1))
            total_columns = len(visible_pages) + 2
            
            p_cols = st.columns(total_columns)
            
            with p_cols[0]:
                if st.button("", icon=":material/chevron_left:", key="prev_page_pub_prd", disabled=(st.session_state.page_publikasi_prd == 1)):
                    st.session_state.page_publikasi_prd -= 1
                    st.rerun()
            
            for idx, i in enumerate(visible_pages):
                with p_cols[idx + 1]:
                    is_active = (i == st.session_state.page_publikasi_prd)
                    btn_type = "primary" if is_active else "secondary"
                    if st.button(str(i), key=f"page_pub_prd_{i}", type=btn_type):
                        st.session_state.page_publikasi_prd = i
                        st.rerun()
                        
            with p_cols[-1]:
                if st.button("", icon=":material/chevron_right:", key="next_page_pub_prd", disabled=(st.session_state.page_publikasi_prd == total_pages)):
                    st.session_state.page_publikasi_prd += 1
                    st.rerun()