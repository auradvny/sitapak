# prediksi/simulasi.py
import streamlit as st
import pandas as pd
import numpy as np
import os
import io
import plotly.graph_objects as go
from sqlalchemy import text
from datetime import datetime
import math

# --- IMPORT ALGORITMA ARIMA & EVALUASI ---
try:
    from pmdarima import auto_arima
    from sklearn.metrics import mean_absolute_percentage_error, mean_squared_error
except ImportError:
    st.error("Silakan install library untuk peramalan terlebih dahulu: pip install pmdarima scikit-learn")

# --- IMPORT FPDF UNTUK EXPORT PDF ---
try:
    from fpdf import FPDF
except ImportError:
    FPDF = None
    st.warning("Silakan install library fpdf untuk mengaktifkan export PDF: pip install fpdf")

import warnings
warnings.filterwarnings('ignore')

from components.styles import load_arima_css 

# Load CSS
load_arima_css()

# ==========================================
# FUNGSI EXPORT (EXCEL & PDF)
# ==========================================
def generate_arima_excel(df_export, komoditas_name, min_year, max_year, order, akurasi):
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    output = io.BytesIO()
    
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df_export.to_excel(writer, index_label="No", startrow=5, sheet_name='Draft Simulasi')
        workbook = writer.book
        worksheet = writer.sheets['Draft Simulasi']
        
        title_format = workbook.add_format({'bold': True, 'font_size': 13})
        param_format = workbook.add_format({'font_size': 11, 'color': '#0f172a', 'bold': True})
        date_format = workbook.add_format({'italic': True, 'font_size': 10, 'color': '#64748b'})
        warning_format = workbook.add_format({'italic': True, 'font_size': 10, 'color': '#dc2626'})
        header_format = workbook.add_format({'bold': True, 'border': 1, 'bg_color': '#f8fafc', 'align': 'center'})
        cell_format = workbook.add_format({'border': 1, 'align': 'center'})
        
        worksheet.write('A1', 'DRAFT SEMENTARA: HASIL SIMULASI PERAMALAN PRODUKTIVITAS', title_format)
        worksheet.write('A2', f'Fokus: Komoditas {komoditas_name.upper()} | Model: ARIMA{order} | Akurasi: {akurasi:.2f}%', param_format)
        worksheet.write('A3', f'Periode Historis: {min_year} - {max_year} | Ditarik pada: {waktu_sekarang}', date_format)
        worksheet.write('A4', '* CATATAN: Dokumen ini adalah hasil percobaan (draft) dan belum disimpan ke sistem resmi.', warning_format)
        
        for col_num, value in enumerate(df_export.columns.insert(0, 'No')):
            worksheet.write(5, col_num, value, header_format)
            
        for row_num in range(len(df_export)):
            worksheet.write(row_num + 6, 0, row_num + 1, cell_format)
            for c in range(len(df_export.columns)):
                val = df_export.iloc[row_num, c]
                if isinstance(val, (int, float)):
                    worksheet.write(row_num + 6, c + 1, round(val, 2), cell_format)
                else:
                    worksheet.write(row_num + 6, c + 1, str(val), cell_format)
                
    return output.getvalue()

def generate_arima_pdf(df_export, komoditas_name, min_year, max_year, order, akurasi):
    if FPDF is None: return None
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    
    class PDF(FPDF):
        def header(self):
            self.set_font('Arial', 'B', 13)
            self.set_text_color(15, 23, 42)
            self.cell(0, 6, 'DRAFT SEMENTARA: HASIL SIMULASI PERAMALAN PRODUKTIVITAS', ln=1, align='L')
            
            self.set_font('Arial', 'B', 10)
            self.set_text_color(15, 23, 42)
            self.cell(0, 6, f'Fokus: Komoditas {komoditas_name.upper()}   |   Model: ARIMA{order}   |   Akurasi: {akurasi:.2f}%', ln=1, align='L')
            
            self.set_font('Arial', 'I', 9)
            self.set_text_color(100, 116, 139) 
            self.cell(0, 5, f'Periode Historis: {min_year} - {max_year}   |   Ditarik pada: {waktu_sekarang}', ln=1, align='L')
            self.set_text_color(220, 38, 38) 
            self.cell(0, 5, '* CATATAN: Dokumen ini adalah hasil percobaan (draft) dan belum disimpan ke sistem resmi.', ln=1, align='L')
            self.ln(6)
            
    pdf = PDF(orientation='P', unit='mm', format='A4')
    pdf.add_page()
    pdf.set_fill_color(248, 250, 252) 
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", 'B', 8)
    
    # --- LOGIKA DINAMIS PENGHAPUSAN KOLOM ---
    has_bounds = 'Estimasi Pesimis (Batas Bawah)' in df_export.columns
    
    if has_bounds:
        columns = ['No', 'Tahun', 'Produktivitas', 'Batas Bawah', 'Batas Atas', 'Tren YoY', 'Keterangan']
        col_widths = [10, 15, 30, 28, 28, 35, 44] # Total lebar 190
    else:
        columns = ['No', 'Tahun', 'Produktivitas', 'Tren YoY', 'Keterangan']
        col_widths = [15, 25, 40, 45, 65] # Dilebarkan agar memenuhi kertas (Total 190)
    
    total_width = sum(col_widths)
    margin_left = (210 - total_width) / 2
    pdf.set_x(margin_left)
    
    for i, col in enumerate(columns):
        pdf.cell(col_widths[i], 8, col, border=1, fill=True, align='C')
    pdf.ln()
    
    pdf.set_font("Arial", '', 8)
    
    def format_val(val):
        if isinstance(val, (int, float)):
            return f"{val:.2f}".replace('.',',')
        return str(val)
        
    for i, row in df_export.reset_index(drop=True).iterrows():
        pdf.set_x(margin_left) 
        pdf.cell(col_widths[0], 8, str(i+1), border=1, align='C')
        pdf.cell(col_widths[1], 8, str(row['Tahun']), border=1, align='C')
        pdf.cell(col_widths[2], 8, format_val(row['Produktivitas (Ton/Ha)']), border=1, align='C')
        
        if has_bounds:
            pdf.cell(col_widths[3], 8, format_val(row['Estimasi Pesimis (Batas Bawah)']), border=1, align='C')
            pdf.cell(col_widths[4], 8, format_val(row['Estimasi Optimis (Batas Atas)']), border=1, align='C')
            pdf.cell(col_widths[5], 8, str(row['Tren Pertumbuhan']), border=1, align='C')
            pdf.cell(col_widths[6], 8, str(row['Keterangan']), border=1, align='C')
        else:
            # Jika Batas Bawah dan Atas dihapus, langsung print Tren dan Keterangan
            pdf.cell(col_widths[3], 8, str(row['Tren Pertumbuhan']), border=1, align='C')
            pdf.cell(col_widths[4], 8, str(row['Keterangan']), border=1, align='C')
        pdf.ln()
        
    pdf_out = pdf.output(dest='S')
    return pdf_out.encode('latin-1') if isinstance(pdf_out, str) else bytes(pdf_out)


# ==========================================
# INISIALISASI SESSION STATE & FUNGSI PROSES
# ==========================================
if 'is_arima_processed' not in st.session_state:
    st.session_state.is_arima_processed = False
if 'arima_result' not in st.session_state:
    st.session_state.arima_result = None

def reset_arima_process():
    st.session_state.is_arima_processed = False
    st.session_state.arima_result = None
    # Reset juga inputan UI kembali ke default nya
    st.session_state.k_komoditas = None
    st.session_state.k_durasi = "1 Tahun ke depan"

def run_arima_calculation(komoditas_terpilih, durasi_str, min_year, max_year):
    try:
        # Ekstrak angka tahun dari string (misal: "3 Tahun ke depan" -> 3)
        n_periods = int(durasi_str.split(" ")[0])
        
        conn = st.connection("mysql", type="sql")
        
        query = """
            SELECT tahun, SUM(jumlah_produksi) AS prod, SUM(luas_panen) AS luas 
            FROM tb_data_panen 
            WHERE is_banned=0 
            AND kecamatan_id IN (SELECT id FROM tb_kecamatan WHERE is_banned=0)
            AND komoditas_id = (SELECT id FROM tb_komoditas WHERE nama = :kom_nama AND is_banned=0 LIMIT 1)
            AND tahun BETWEEN :min_y AND :max_y
            GROUP BY tahun ORDER BY tahun ASC
        """
        params = {"kom_nama": komoditas_terpilih, "min_y": min_year, "max_y": max_year}
            
        df_raw = conn.query(query, params=params, ttl=0)
        
        if df_raw.empty:
            st.error("Gagal memuat data dari database.")
            return False
            
        # PERBAIKAN 1: Pelindung Pembagian Nol (Mencegah Infinity/Crash)
        df_raw['Produktivitas'] = np.where(df_raw['luas'] == 0, 0, df_raw['prod'] / df_raw['luas'])
        df_raw.set_index('tahun', inplace=True)
        
        # Reindex untuk memastikan rentang tahun lengkap (agar yang kosong jadi NaN lalu diinterpolasi)
        full_index = pd.Index(range(min_year, max_year + 1), name='tahun')
        df_ts = df_raw.reindex(full_index)
        
        # Interpolasi (KONDISI 2: Menambal data bolong)
        df_ts['Produktivitas'] = df_ts['Produktivitas'].interpolate(method='linear', limit_direction='both')
        
        # Eksekusi Auto-ARIMA (Tambahkan .values agar aman dari error index statsmodels)
        model_arima = auto_arima(df_ts['Produktivitas'].values, seasonal=False, stepwise=True, suppress_warnings=True, error_action="ignore", trace=False)
        
        # Evaluasi
        pred_hist = model_arima.predict_in_sample()
        actual = df_ts['Produktivitas'].values
        
        mape_val = mean_absolute_percentage_error(actual, pred_hist) * 100
        akurasi_val = 100 - mape_val
        rmse_val = np.sqrt(mean_squared_error(actual, pred_hist))
        
        # Peramalan Masa Depan
        pred_future, conf_int = model_arima.predict(n_periods=n_periods, return_conf_int=True)
        
        # PERBAIKAN 1: Gunakan [-1] biasa (bukan .iloc[-1]) karena pred_future sekarang adalah Numpy Array
        trend_diff = pred_future[-1] - actual[-1]
        if trend_diff > 0.05:
            macro_trend = ("Cenderung Naik", "trending_up", "card-green")
        elif trend_diff < -0.05:
            macro_trend = ("Cenderung Turun", "trending_down", "card-red")
        else:
            macro_trend = ("Cenderung Stabil", "trending_flat", "card-orange")
            
        # Persiapan Data Tabel (Historis + Proyeksi)
        tabel_data = []
        last_val = None 
        
        # 1. Loop Data Historis (df_ts masih berbentuk Pandas, jadi .items() tetap aman)
        for year, val in df_ts['Produktivitas'].items():
            if last_val is None:
                status, color, icon = "-", "#64748b", "remove"
            elif val > last_val:
                status, color, icon = "Naik", "#10b981", "trending_up"
            elif val < last_val:
                status, color, icon = "Turun", "#ef4444", "trending_down"
            else:
                status, color, icon = "Stabil", "#f59e0b", "trending_flat"
                
            tabel_data.append({
                "tahun": int(year),
                "produktivitas": val,
                "pesimis": "-",
                "optimis": "-",
                "status": status,
                "color": color,
                "icon": icon,
                "keterangan": "Data Aktual"
            })
            last_val = val
            
        # PERBAIKAN 2: Kita buat list tahun masa depan secara manual karena Array tidak punya index tahun
        pred_years = [max_year + j + 1 for j in range(n_periods)]
        
        # 2. Loop Data Proyeksi (Gunakan enumerate biasa, bukan .items())
        for i, val in enumerate(pred_future):
            year = pred_years[i] # Ambil tahun dari list yang kita buat di atas
            if val > last_val:
                status, color, icon = "Naik", "#10b981", "trending_up"
            elif val < last_val:
                status, color, icon = "Turun", "#ef4444", "trending_down"
            else:
                status, color, icon = "Stabil", "#f59e0b", "trending_flat"
                
            tabel_data.append({
                "tahun": int(year),
                "produktivitas": val,
                "pesimis": conf_int[i][0],
                "optimis": conf_int[i][1],
                "status": status,
                "color": color,
                "icon": icon,
                "keterangan": "Proyeksi ARIMA"
            })
            last_val = val
            
        # Simpan ke session_state
        st.session_state.arima_result = {
            "komoditas": komoditas_terpilih,
            "min_year": min_year,
            "max_year": max_year,
            "hist_x": df_ts.index.tolist(),
            "hist_y": df_ts['Produktivitas'].tolist(),
            "pred_x": pred_years,   # PERBAIKAN 3: Gunakan list manual (bukan pred_future.index)
            "pred_y": pred_future.tolist(),
            "upper_y": [c[1] for c in conf_int],
            "lower_y": [c[0] for c in conf_int],
            "order": model_arima.order,
            "mape": mape_val,
            "akurasi": akurasi_val,
            "rmse": rmse_val,
            "macro_trend": macro_trend,
            "tabel_data": tabel_data
        }
        
        # --- Notifikasi ---
        st.session_state.notif_toast = {
            "pesan": f"Peramalan berhasil! Sistem menggunakan model ARIMA{model_arima.order}.", 
            "icon": ":material/auto_awesome:"
        }
        
        st.session_state.is_arima_processed = True
        return True
        
    except Exception as e:
        st.error(f"Terjadi kesalahan saat pemrosesan algoritma ARIMA: {e}")
        return False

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
<div class="welcome-subtitle">Lakukan peramalan produktivitas tanaman pangan menggunakan algoritma ARIMA (AutoRegressive Integrated Moving Average).</div>
    </div>
</div>
""", unsafe_allow_html=True)

# --- TAMPILKAN TOAST NOTIFIKASI SIMPAN ---
if "notif_toast" in st.session_state:
    st.toast(st.session_state.notif_toast["pesan"], icon=st.session_state.notif_toast["icon"])
    del st.session_state.notif_toast

# ==========================================
# PRE-FETCH KOMODITAS VALID (Otomatis Saat Halaman Dimuat)
# ==========================================
komoditas_list = []
try:
    conn = st.connection("mysql", type="sql")
    with conn.session as s:
        # Mengambil SEMUA komoditas yang aktif (is_banned = 0) agar user tidak kebingungan
        kom_rows = s.execute(text("SELECT nama FROM tb_komoditas WHERE is_banned=0 ORDER BY nama ASC")).fetchall()
        komoditas_list = [r[0] for r in kom_rows]
except Exception:
    pass
    
if len(komoditas_list) == 0:
    komoditas_list = ["(Tidak Ada Komoditas)"]

# Tentukan komoditas terpilih saat ini (None digunakan sebagai placeholder default)
# --- PERBAIKAN: MEMPERTAHANKAN STATE SAAT PINDAH HALAMAN ---
default_kom_index = None
if st.session_state.get('is_arima_processed') and st.session_state.get('arima_result'):
    saved_kom = st.session_state.arima_result.get('komoditas')
    if saved_kom in komoditas_list:
        default_kom_index = komoditas_list.index(saved_kom)

# Tentukan komoditas terpilih saat ini (Prioritas: Widget Session -> Saved Session -> None)
if "k_komoditas" in st.session_state:
    selected_kom = st.session_state["k_komoditas"]
else:
    # Jika widget hilang (karena pindah halaman), gunakan komoditas hasil perhitungan terakhir
    selected_kom = komoditas_list[default_kom_index] if default_kom_index is not None else None

# ==========================================
# SECTION 0: STATUS KESIAPAN DERET WAKTU
# ==========================================
jml_kec = 0
jml_kom = 0
valid_years = []

if selected_kom not in [None, "(Tidak Ada Komoditas Individu Valid)"]:
    try:
        conn = st.connection("mysql", type="sql")
        with conn.session as s:
            jml_kec = s.execute(text("SELECT COUNT(id) FROM tb_kecamatan WHERE is_banned=0")).scalar() or 0
            jml_kom = 1
            kom_filter = "AND komoditas_id = (SELECT id FROM tb_komoditas WHERE nama = :selected_kom AND is_banned = 0 LIMIT 1)"
            params_sql = {"selected_kom": selected_kom}
                
            target_panen = jml_kec * jml_kom
            
            if target_panen > 0:
                all_years_rows = s.execute(text("""
                    SELECT tahun FROM tb_periode_panen WHERE is_banned=0 ORDER BY tahun ASC
                """)).fetchall()
                all_pub_years = [r[0] for r in all_years_rows]
                
                for thn in all_pub_years:
                    params_sql["thn"] = thn
                    panen_count = s.execute(text(f"""
                        SELECT COUNT(id) FROM tb_data_panen 
                        WHERE tahun = :thn 
                        AND is_banned = 0
                        AND luas_panen IS NOT NULL 
                        AND jumlah_produksi IS NOT NULL
                        AND kecamatan_id IN (SELECT id FROM tb_kecamatan WHERE is_banned = 0)
                        {kom_filter}
                    """), params_sql).scalar() or 0
                    
                    if panen_count == target_panen:
                        valid_years.append(thn)
    except Exception as e:
        pass

# --- LOGIKA PENENTUAN KONDISI DERET WAKTU ---
min_year = 0
max_year = 0
rentang = 0
jeda_count = 0
is_valid_for_arima = False

if selected_kom in [None, "(Tidak Ada Komoditas Individu Valid)"]:
    condition = 4 # Menunggu Pilihan
elif valid_years:
    valid_years.sort()
    latest_segment = [valid_years[0]]
    
    for i in range(1, len(valid_years)):
        diff = valid_years[i] - valid_years[i-1]
        # PERBAIKAN 3: Batas toleransi diperketat menjadi 3
        if diff >= 3: 
            latest_segment = [valid_years[i]]
        else:
            latest_segment.append(valid_years[i])
            
    min_year = latest_segment[0]
    max_year = latest_segment[-1]
    rentang = (max_year - min_year) + 1
    jumlah_baris = len(latest_segment)
    
    if rentang >= 5:
        is_valid_for_arima = True
        if jumlah_baris == rentang:
            condition = 1 # Berurutan Sempurna
        else:
            condition = 2 # Diinterpolasi (bolong maksimal 1)
            jeda_count = rentang - jumlah_baris
    else:
        condition = 3 # Rentang data terlalu singkat (< 5 tahun)
else:
    condition = 3 # Tidak ada data

# --- SETUP TEMA & TEKS KARTU ---
if condition == 1:
    theme_class = "theme-success"
    icon_name = "check"
    status_title = "Status Kesiapan Deret Waktu"
    status_desc = "Sistem mendeteksi riwayat data berurutan tanpa jeda. Model memiliki titik waktu historis yang memadai untuk mengenali pola tren peramalan secara akurat."
    stat1_val = f"{min_year} - {max_year}"; stat1_sub = f"({rentang} Tahun)"
    stat2_val = "Tidak Ada Jeda"; stat2_sub = "(Valid)"
    
elif condition == 2:
    missing_years = [str(y) for y in range(min_year, max_year + 1) if y not in latest_segment]
    if len(missing_years) <= 3:
        missing_str = ", ".join(missing_years)
    else:
        missing_str = f"{', '.join(missing_years[:2])}, dan {len(missing_years) - 2} tahun lainnya"
        
    theme_class = "theme-warning"
    icon_name = "warning"
    status_title = "Status Kesiapan Deret Waktu"
    status_desc = f"Sistem melakukan penyesuaian otomatis. Ditemukan kekosongan data pada tahun <b>{missing_str}</b>. Sistem menerapkan metode Interpolasi Linear untuk menambal kekosongan agar keutuhan deret waktu terjaga."
    stat1_val = f"{min_year} - {max_year}"; stat1_sub = f"({rentang} Tahun)"
    stat2_val = f"{jeda_count} Tahun Kosong"; stat2_sub = "(Diinterpolasi)"

elif condition == 4:
    theme_class = "theme-waiting"
    icon_name = "touch_app"
    status_title = "Pilih Komoditas Terlebih Dahulu"
    status_desc = "Silakan pilih salah satu komoditas pada form di bawah untuk melihat status kesiapan data historis deret waktu sebelum menjalankan prediksi."
    stat1_val = "-"; stat1_sub = "(Menunggu)"
    stat2_val = "-"; stat2_sub = "(Menunggu)"
    
else:
    theme_class = "theme-error"
    icon_name = "error"
    status_title = "Data Belum Memenuhi Syarat"
    status_desc = "Data historis terlalu singkat atau terputus. Model peramalan ARIMA membutuhkan minimal 5 tahun data berurutan untuk dapat diproses secara valid."
    
    if valid_years:
        stat1_val = f"{min_year}" if min_year == max_year else f"{min_year} - {max_year}"
        stat1_sub = f"(Hanya {rentang} Tahun)"
        stat2_val = "Jeda Melebihi Batas" if (rentang > 0 and rentang != jumlah_baris) else "Terlalu Singkat"
    else:
        stat1_val = "-"
        stat1_sub = "(0 Tahun)"
        stat2_val = "Belum Ada Data"
        
    stat2_sub = "(Invalid)"

teks_komoditas_val = str(selected_kom) if condition != 4 else "-"
teks_komoditas_sub = "(Komoditas Terpilih)" if condition != 4 else "(Menunggu)"

# HTML Render yang Jauh Lebih Bersih:
st.markdown(f"""
<div class="status-card-container {theme_class}">
    <div class="status-left">
        <div class="status-icon-large">
            <span class="material-symbols-rounded">{icon_name}</span>
        </div>
        <div class="status-text-area">
            <div class="status-title">{status_title}</div>
            <div class="status-desc">{status_desc}</div>
        </div>
    </div>
    <div class="status-divider"></div>
    <div class="status-right">
        <div class="status-stat">
            <span class="material-symbols-rounded stat-icon">calendar_month</span>
            <div class="stat-title">Periode Historis</div>
            <div class="stat-value">{stat1_val}</div>
            <div class="stat-sub">{stat1_sub}</div>
        </div>
        <div class="status-stat">
            <span class="material-symbols-rounded stat-icon">format_list_bulleted</span>
            <div class="stat-title">Status Urutan</div>
            <div class="stat-value">{stat2_val}</div>
            <div class="stat-sub">{stat2_sub}</div>
        </div>
        <div class="status-stat">
            <span class="material-symbols-rounded stat-icon">eco</span>
            <div class="stat-title">Fokus Analisis</div>
            <div class="stat-value">{teks_komoditas_val}</div>
            <div class="stat-sub">{teks_komoditas_sub}</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# SECTION 1: KONFIGURASI PARAMETER
# ==========================================
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Konfigurasi Parameter</div>', unsafe_allow_html=True)
    
    c1, c2, c_spacer, c3, c4 = st.columns([2, 2, 0.4, 1.2, 2.0], vertical_alignment="bottom")
    
    with c1:
        # Menambahkan parameter index dari state yang tersimpan (jika ada) agar tidak reset saat kembali ke halaman
        komoditas = st.selectbox(
            "Pilih Komoditas", 
            options=komoditas_list, 
            index=default_kom_index, 
            placeholder="Pilih Komoditas...", 
            key="k_komoditas"
        )
        active_komoditas = komoditas
            
    with c2:
        # --- LOGIKA PEMBATASAN PREDIKSI DINAMIS (Aturan h <= n/2) ---
        # Menentukan batas maksimal tahun prediksi berdasarkan ketersediaan data historis
        if rentang >= 6:
            batas_maksimal = 3
        elif rentang == 5:
            batas_maksimal = 2
        else:
            batas_maksimal = 0 # Data tidak valid (di bawah 5 tahun)
            
        # Membuat list opsi dropdown secara dinamis
        default_durasi_index = 0
        if batas_maksimal > 0:
            pilihan_durasi = [f"{i} Tahun ke depan" for i in range(1, batas_maksimal + 1)]
            is_durasi_disabled = False
            
            # --- PERBAIKAN: KEMBALIKAN DURASI YANG TERSIMPAN ---
            if st.session_state.get('is_arima_processed') and st.session_state.get('arima_result'):
                # Pastikan user belum mengubah komoditas lain
                if active_komoditas == st.session_state.arima_result.get('komoditas'):
                    n_periods = len(st.session_state.arima_result.get('pred_x', []))
                    saved_durasi_str = f"{n_periods} Tahun ke depan"
                    if saved_durasi_str in pilihan_durasi:
                        default_durasi_index = pilihan_durasi.index(saved_durasi_str)
        else:
            pilihan_durasi = ["Menunggu Data Valid"]
            is_durasi_disabled = True
            
        durasi = st.selectbox(
            "Durasi Prediksi", 
            options=pilihan_durasi, 
            index=default_durasi_index, 
            key="k_durasi", 
            disabled=is_durasi_disabled
        )
        active_durasi = durasi
    
    with c_spacer:
        st.markdown('<span class="spacer-marker"></span>', unsafe_allow_html=True)
        
    with c3:
        st.markdown('<span class="btn-outline-marker"></span>', unsafe_allow_html=True)
        st.button("Reset", icon=":material/refresh:", use_container_width=True, on_click=reset_arima_process)
        
    with c4:
        st.markdown('<span class="btn-run-marker"></span>', unsafe_allow_html=True)
        # Tombol akan dikunci (disabled) jika user belum memilih komoditas sama sekali (bernilai None)
        is_btn_disabled = not is_valid_for_arima or active_komoditas in [None, "(Tidak Ada Komoditas Individu Valid)"]
        
        # Jangan gunakan on_click untuk task yang lama agar tidak blur screen, gunakan eksekusi top-down
        jalankan_btn = st.button("Jalankan ARIMA", type="primary", icon=":material/play_arrow:", use_container_width=True, disabled=is_btn_disabled)
        
    st.markdown("""
    <div class="info-box-arima">
        <span class="material-symbols-rounded icon-bulb">lightbulb</span>
        <div>
            Model ARIMA akan menganalisis pola historis produktivitas komoditas yang dipilih dan memberikan prediksi sesuai durasi yang Anda tentukan.
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # --- EKSEKUSI PROSES ALGORITMA DI LUAR ON_CLICK ---
    if jalankan_btn:
        sukses = run_arima_calculation(active_komoditas, active_durasi, min_year, max_year)
        if sukses:
            st.rerun() # Refresh instan untuk memuat hasil di bawahnya


# ==========================================
# CONDITIONAL RENDERING (Hasil & Evaluasi)
# ==========================================
if st.session_state.is_arima_processed and st.session_state.arima_result is not None:
    res = st.session_state.arima_result

    # --- 2. RINGKASAN EVALUASI ---
    with st.container():
        st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title title-evaluasi">Ringkasan Evaluasi</div>', unsafe_allow_html=True)
        
        m1, m2, m3, m4 = st.columns(4)
        
        m1.markdown(f"""
        <div class="metric-card card-blue">
            <div class="metric-icon"><span class="material-symbols-rounded">workspace_premium</span></div>
            <div class="metric-content">
                <div class="metric-title">Model Terbaik</div>
                <div class="metric-value">ARIMA {res['order']}</div>
                <div class="metric-desc">Orde parameter paling optimal</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        m2.markdown(f"""
        <div class="metric-card card-purple">
            <div class="metric-icon"><span class="material-symbols-rounded">track_changes</span></div>
            <div class="metric-content">
                <div class="metric-title">Tingkat Akurasi</div>
                <div class="metric-value">{res['akurasi']:.2f}%</div>
                <div class="metric-desc">Margin Error (MAPE): {res['mape']:.2f}%</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        m3.markdown(f"""
        <div class="metric-card card-teal">
            <div class="metric-icon"><span class="material-symbols-rounded">query_stats</span></div>
            <div class="metric-content">
                <div class="metric-title">Evaluasi Teknis (RMSE)</div>
                <div class="metric-value">{res['rmse']:.3f} <span class="metric-value-sub">Ton/Ha</span></div>
                <div class="metric-desc">Penyimpangan absolut data latih</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        mt = res['macro_trend']
        mt = res['macro_trend']
        m4.markdown(f"""
        <div class="metric-card {mt[2]}">
            <div class="metric-icon"><span class="material-symbols-rounded">{mt[1]}</span></div>
            <div class="metric-content">
                <div class="metric-title">Proyeksi Tren Makro</div>
                <!-- Tambahkan class metric-value-text di sini -->
                <div class="metric-value metric-value-text">{mt[0]}</div>
                <div class="metric-desc">Secara agregat ke masa depan</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # --- 3. DETAIL PROSES ALGORITMA ---
    with st.expander("Klik di sini untuk melihat log detail proses algoritma"):
        st.markdown('<div class="section-title">Detail Proses Algoritma</div>', unsafe_allow_html=True)
        st.markdown("""
        <div class="horizontal-stepper-container">
            <div class="horizontal-stepper">
                <div class="step-item">
                    <div class="step-circle">1</div>
                    <div class="step-content">
                        <div class="step-title">Load Data</div>
                        <div class="step-desc">Memuat data historis</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">2</div>
                    <div class="step-content">
                        <div class="step-title">Interpolasi</div>
                        <div class="step-desc">Linear method diterapkan</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">3</div>
                    <div class="step-content">
                        <div class="step-title">Uji Stasioneritas</div>
                        <div class="step-desc">Menentukan tingkat (d)</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">4</div>
                    <div class="step-content">
                        <div class="step-title">Pencarian Orde (p,q)</div>
                        <div class="step-desc">Grid search model terbaik</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">5</div>
                    <div class="step-content">
                        <div class="step-title">Evaluasi Model</div>
                        <div class="step-desc">Hitung metrik MAPE/RMSE</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">6</div>
                    <div class="step-content">
                        <div class="step-title">Peramalan Selesai</div>
                        <div class="step-desc">Prediksi berhasil dihitung</div>
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # --- 4. VISUALISASI PERAMALAN ---
    with st.container():
        st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
        
        teks_grafik = f"Komoditas {res['komoditas']}"
            
        st.markdown(f'<div class="section-title">Visualisasi Proyeksi ({teks_grafik})</div>', unsafe_allow_html=True)
        
        fig = go.Figure()
        
        # Boundary / Confidence Interval
        pred_x_ci = res['pred_x'] + res['pred_x'][::-1]
        pred_y_ci = res['upper_y'] + res['lower_y'][::-1]
        
        # Tambahkan titik sambungan dari tahun aktual terakhir
        sambungan_x = [res['hist_x'][-1]] + res['pred_x']
        sambungan_y = [res['hist_y'][-1]] + res['pred_y']
        
        fig.add_trace(go.Scatter(
            x=pred_x_ci, y=pred_y_ci,
            fill='toself', fillcolor='rgba(239, 68, 68, 0.15)',
            line=dict(color='rgba(255,255,255,0)'),
            name='Rentang Keyakinan (95%)', hoverinfo="skip"
        ))
        
        # Garis Historis
        fig.add_trace(go.Scatter(
            x=res['hist_x'], y=res['hist_y'],
            mode='lines+markers+text',
            name='Data Historis (Aktual)',
            line=dict(color='#2563eb', width=3),
            marker=dict(size=8),
            text=[f"{val:.2f}" for val in res['hist_y']],
            textposition="top center",
            textfont=dict(color="#1e293b", size=11)
        ))
        
        # Garis Prediksi
        fig.add_trace(go.Scatter(
            x=sambungan_x, y=sambungan_y,
            mode='lines+markers+text',
            name='Proyeksi (ARIMA)',
            line=dict(color='#dc2626', width=3, dash='dash'),
            marker=dict(size=8),
            text=[""] + [f"{val:.2f}" for val in res['pred_y']],
            textposition="top center",
            textfont=dict(color="#1e293b", size=11)
        ))

        # Kalkulasi range Y dinamis
        min_y_axis = min(min(res['hist_y']), min(res['lower_y'])) * 0.95
        max_y_axis = max(max(res['hist_y']), max(res['upper_y'])) * 1.05

        fig.update_layout(
            margin=dict(l=20, r=20, t=40, b=20),
            plot_bgcolor='white',
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
            xaxis=dict(title="Tahun", showgrid=True, gridcolor="#f1f5f9", tickmode='linear', dtick=1),
            yaxis=dict(title="Produktivitas (Ton/Ha)", showgrid=True, gridcolor="#f1f5f9", range=[min_y_axis, max_y_axis]),
            height=380
        )
        
        st.markdown('<span class="chart-wrapper-marker" style="display:none;"></span>', unsafe_allow_html=True)
        
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
        
        st.markdown("""
        <div class="chart-legend-wrapper">
            <div class="legend-box legend-hist">Data Historis</div>
            <div class="legend-box legend-pred">Data Proyeksi</div>
        </div>
        """, unsafe_allow_html=True)

    # --- 5. HASIL PROYEKSI TAHUNAN ---
    with st.container():
        st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title">Rincian Proyeksi Tahunan</div>', unsafe_allow_html=True)
        
        # Toolbar Tabel
        c_filter, c_spacer, c_save, c_export = st.columns([2.5, 2.0, 1.6, 1.2], vertical_alignment="bottom")
        
        with c_filter:
            filter_tahun = st.selectbox("Urutan Tahun", ["Tahun Terlama ke Terbaru", "Tahun Terbaru ke Terlama"], label_visibility="collapsed")
            
        with c_spacer:
            st.markdown('<span class="spacer-marker"></span>', unsafe_allow_html=True)
            
        # Logika Pengurutan
        tabel_data = res['tabel_data'].copy()
        if filter_tahun == "Tahun Terbaru ke Terlama":
            tabel_data.reverse()
            
        # Persiapan Data Export Dasar
        df_export = pd.DataFrame({
            "Tahun": [row["tahun"] for row in tabel_data],
            "Produktivitas (Ton/Ha)": [row["produktivitas"] for row in tabel_data],
            "Estimasi Pesimis (Batas Bawah)": [row["pesimis"] for row in tabel_data],
            "Estimasi Optimis (Batas Atas)": [row["optimis"] for row in tabel_data],
            "Tren Pertumbuhan": [row["status"] for row in tabel_data],
            "Keterangan": [row["keterangan"] for row in tabel_data]
        })
            
        # --- Fungsi Simpan Prediksi ---
        with c_save:
            st.markdown('<span class="btn-save-marker"></span>', unsafe_allow_html=True)
            
            # --- PROTEKSI DUPLIKASI (Signature) ---
            # Membuat signature unik dari hasil prediksi saat ini
            sim_signature = f"{res['komoditas']}_{res['min_year']}_{res['max_year']}_{res['order']}_{res['mape']:.4f}"
            is_already_saved_in_ui = (st.session_state.get('saved_arima_signature') == sim_signature)
            
            if st.button("Simpan Proyeksi", type="primary", icon=":material/save:", use_container_width=True, disabled=is_already_saved_in_ui):
                try:
                    conn = st.connection("mysql", type="sql")
                    with conn.session as s:
                        # 1. Format Periode Historis & Prediksi
                        periode_historis = f"{res['min_year']} - {res['max_year']}"
                        
                        pred_years = res['pred_x']
                        if len(pred_years) == 1:
                            periode_prediksi = str(pred_years[0])
                        elif len(pred_years) > 1:
                            periode_prediksi = f"{pred_years[0]} - {pred_years[-1]}"
                        else:
                            periode_prediksi = "-"
                            
                        # Format Orde ARIMA ke bentuk string (contoh: ARIMA(1,0,1))
                        model_arima_str = f"ARIMA{res['order']}"

                        # 2. CEK DUPLIKASI DI DATABASE SEBELUM MENYIMPAN
                        cek_duplikat = text("""
                            SELECT id FROM tb_simulasi_prediksi 
                            WHERE komoditas_id = (SELECT id FROM tb_komoditas WHERE nama = :nama LIMIT 1)
                                AND periode_historis = :p_hist 
                                AND periode_prediksi = :p_pred
                                AND model_arima = :model
                                AND ROUND(mape, 4) = ROUND(:mape, 4)
                                AND status_persetujuan IN ('Draft', 'Menunggu', 'Disetujui')
                                AND is_banned = 0
                            LIMIT 1
                        """)
                        ada_duplikat = s.execute(cek_duplikat, {
                            "nama": res['komoditas'],
                            "p_hist": periode_historis,
                            "p_pred": periode_prediksi,
                            "model": model_arima_str,
                            "mape": float(res['mape'])
                        }).fetchone()

                        if ada_duplikat:
                            # Jika data identik sudah ada di database
                            st.session_state.saved_arima_signature = sim_signature
                            st.session_state.notif_toast = {
                                "pesan": "Dibatalkan: Hasil peramalan identik sudah pernah disimpan di riwayat!", 
                                "icon": ":material/warning:"  
                            }
                            st.rerun()
                        
                        else:
                            # 3. PROSES PENYIMPANAN DATA BARU
                            id_user = st.session_state.get('user_id', 1) 
                            
                            # Cari komoditas_id
                            kom_id = None
                            kom_result = s.execute(
                                text("SELECT id FROM tb_komoditas WHERE nama = :nama LIMIT 1"),
                                {"nama": res['komoditas']}
                            ).fetchone()
                            
                            if kom_result:
                                kom_id = kom_result[0]
                            else:
                                raise Exception("Komoditas tidak valid atau tidak ditemukan.")
                                
                            # Insert Tabel Header (Ubah 'menunggu' menjadi 'Draft')
                            insert_simulasi = text("""
                                INSERT INTO tb_simulasi_prediksi 
                                (id_user_pengaju, komoditas_id, periode_historis, periode_prediksi, model_arima, mape, rmse, proyeksi_tren, status_persetujuan, catatan_kabid, created_at, updated_at, is_banned) 
                                VALUES (:id_user, :kom_id, :p_hist, :p_pred, :model, :mape, :rmse, :tren, 'Draft', NULL, NOW(), NOW(), 0)
                            """)
                            
                            result_simulasi = s.execute(insert_simulasi, {
                                "id_user": id_user,
                                "kom_id": kom_id,
                                "p_hist": periode_historis,
                                "p_pred": periode_prediksi,
                                "model": model_arima_str,
                                "mape": float(res['mape']),
                                "rmse": float(res['rmse']),
                                "tren": res['macro_trend'][0]
                            })
                            
                            id_simulasi = result_simulasi.lastrowid
                            
                            # Insert Tabel Detail (tb_detail_prediksi)
                            insert_detail = text("""
                                INSERT INTO tb_detail_prediksi 
                                (simulasi_id, tahun, produktivitas, batas_bawah, batas_atas, jenis_data, created_at, updated_at, is_banned) 
                                VALUES (:sim_id, :tahun, :prod, :b_bawah, :b_atas, :jenis, NOW(), NOW(), 0)
                            """)
                            
                            for row_data in res['tabel_data']:
                                b_bawah = row_data['pesimis'] if row_data['pesimis'] != "-" else None
                                b_atas = row_data['optimis'] if row_data['optimis'] != "-" else None
                                prod_val = row_data['produktivitas']
                                
                                s.execute(insert_detail, {
                                    "sim_id": id_simulasi,
                                    "tahun": int(row_data['tahun']),
                                    "prod": float(prod_val),
                                    "b_bawah": float(b_bawah) if b_bawah is not None else None,
                                    "b_atas": float(b_atas) if b_atas is not None else None,
                                    "jenis": row_data['keterangan']
                                })
                                
                            s.commit()
                            
                            # Kunci tombol di UI dan beri notifikasi sukses
                            st.session_state.saved_arima_signature = sim_signature
                            st.session_state.notif_toast = {
                                "pesan": "Hasil proyeksi berhasil disimpan ke Draft!", 
                                "icon": ":material/check_circle:"
                            }
                            st.rerun()
                except Exception as e:
                    st.error(f"Gagal menyimpan data simulasi: {e}")
            
        with c_export:
            st.markdown('<span class="btn-export-marker"></span>', unsafe_allow_html=True)
            if not df_export.empty:
                with st.popover("Export", icon=":material/download:", use_container_width=True):
                    st.markdown("<div class='export-format-label' style='margin-bottom:8px;'>Pilih Data & Format:</div>", unsafe_allow_html=True)
                    
                    # --- OPSI FILTER DATA SEBELUM EXPORT ---
                    jenis_export = st.radio("Pilih Data", ["Semua Data", "Khusus Proyeksi", "Khusus Aktual"], label_visibility="collapsed")
                    
                    # Menyaring DataFrame sesuai opsi yang dipilih
                    df_to_export = df_export.copy()
                    if jenis_export == "Khusus Proyeksi":
                        df_to_export = df_to_export[df_to_export['Keterangan'] == 'Proyeksi ARIMA']
                    elif jenis_export == "Khusus Aktual":
                        df_to_export = df_to_export[df_to_export['Keterangan'] == 'Data Aktual']
                        # PERBAIKAN: Hapus kolom batas jika yang diexport khusus Data Aktual
                        df_to_export = df_to_export.drop(columns=['Estimasi Pesimis (Batas Bawah)', 'Estimasi Optimis (Batas Atas)'])
                        
                    # --- PENAMAAN FILE DINAMIS ---
                    file_suffix = jenis_export.replace(" ", "_")
                    nama_file_base = f"Draft_ARIMA_{res['komoditas']}_{file_suffix}"
                    
                    # INI SOLUSI PERBAIKAN JARAK GARISNYA
                    st.markdown("<hr class='export-divider'>", unsafe_allow_html=True)
                    
                    # --- TOMBOL DOWNLOAD EXCEL & PDF ---
                    excel_data = generate_arima_excel(df_to_export, res['komoditas'], res['min_year'], res['max_year'], res['order'], res['akurasi'])
                    st.download_button(
                        label="Excel (.xlsx)", 
                        icon=":material/table:",
                        data=excel_data, 
                        file_name=f"{nama_file_base}.xlsx", 
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                    
                    pdf_data = generate_arima_pdf(df_to_export, res['komoditas'], res['min_year'], res['max_year'], res['order'], res['akurasi'])
                    if pdf_data:
                        st.download_button(
                            label="PDF (.pdf)", 
                            icon=":material/picture_as_pdf:",
                            data=pdf_data, 
                            file_name=f"{nama_file_base}.pdf", 
                            mime="application/pdf",
                            use_container_width=True
                        )
                    else:
                        st.caption("PDF gagal dimuat (Library FPDF belum diinstal).")
            else:
                st.button("Export", disabled=True, icon=":material/download:", use_container_width=True)


        # --- FUNGSI BADGE BANTUAN ---
        def get_tren_badge(status):
            if status == "Naik": 
                return "<span class='badge badge-naik'><span class='material-symbols-rounded' style='font-size:14px; margin-right:2px; vertical-align:middle;'>trending_up</span> Naik</span>"
            if status == "Turun": 
                return "<span class='badge badge-turun'><span class='material-symbols-rounded' style='font-size:14px; margin-right:2px; vertical-align:middle;'>trending_down</span> Turun</span>"
            if status == "Stabil": 
                return "<span class='badge badge-stabil'><span class='material-symbols-rounded' style='font-size:14px; margin-right:2px; vertical-align:middle;'>trending_flat</span> Stabil</span>"
            return "<span class='badge-null'>-</span>"

        def get_konteks_badge(keterangan):
            if keterangan == "Data Aktual": return "<span class='badge badge-aktual'>Aktual</span>"
            return "<span class='badge badge-prediksi'>Prediksi</span>"

        # --- PEMBAGIAN TAMPILAN KE DALAM 3 TAB ---
        # HAPUS: st.markdown("<div class='mt-16'></div>", unsafe_allow_html=True) <-- Hapus baris ini
        tab1, tab2, tab3 = st.tabs(["Proyeksi", "Aktual", "Semua Data"])
        
        # ==========================================
        # TAB 1: KHUSUS HASIL PROYEKSI
        # ==========================================
        with tab1:
            # HAPUS: st.markdown("<div style='margin-bottom: 8px;'></div>", unsafe_allow_html=True) <-- Hapus baris ini
            if "expanded_t1" not in st.session_state: st.session_state.expanded_t1 = None
            
            df_t1 = [r for r in tabel_data if r['keterangan'] == 'Proyeksi ARIMA']
            
            with st.container():
                st.markdown('<span class="table-wrapper-marker" style="display:none;"></span>', unsafe_allow_html=True)
                hc_ratios_t1 = [0.8, 1.5, 1.5, 1.5, 1.2, 0.4] 
                hc = st.columns(hc_ratios_t1)
                
                # --- HEADER TABEL TAB 1 ---
                hc[0].markdown("<div class='header-text center table-header-marker table-t1-marker'>Tahun</div>", unsafe_allow_html=True)        
                hc[1].markdown("<div class='header-text center'><div class='th-wrapper'>Produktivitas<br><span class='th-sub'>(Ton/Ha)</span></div></div>", unsafe_allow_html=True)
                hc[2].markdown("<div class='header-text center'><div class='th-wrapper'>Estimasi Pesimis<br><span class='th-sub'>(Batas Bawah)</span></div></div>", unsafe_allow_html=True)
                hc[3].markdown("<div class='header-text center'><div class='th-wrapper'>Estimasi Optimis<br><span class='th-sub'>(Batas Atas)</span></div></div>", unsafe_allow_html=True)
                hc[4].markdown("<div class='header-text center'><div class='th-wrapper'>Tren YoY<br><span class='th-sub'>(Year over Year)</span></div></div>", unsafe_allow_html=True)
                hc[5].markdown("<div class='header-text center'></div>", unsafe_allow_html=True)
                
                pageSize = 10 
                total_data_tampil = len(df_t1)
                
                if total_data_tampil > 0:
                    total_pages = math.ceil(total_data_tampil / pageSize)
                    if "page_arima_t1" not in st.session_state: st.session_state.page_arima_t1 = 1
                    if st.session_state.page_arima_t1 > total_pages: st.session_state.page_arima_t1 = 1
                        
                    start_idx = (st.session_state.page_arima_t1 - 1) * pageSize
                    end_idx = min(start_idx + pageSize, total_data_tampil)
                    tabel_paged = df_t1[start_idx:end_idx]
                else:
                    tabel_paged = []
                    total_pages = 1
                
                for idx, row in enumerate(tabel_paged):
                    is_expanded = (st.session_state.expanded_t1 == str(row['tahun']))
                    kelas_akhir = "baris-terakhir" if idx == len(tabel_paged)-1 else ""
                    kelas_expanded = "row-expanded" if is_expanded else ""
                    
                    val_pesimis = f"{row['pesimis']:.2f}" if isinstance(row['pesimis'], (int, float)) else str(row['pesimis'])
                    val_optimis = f"{row['optimis']:.2f}" if isinstance(row['optimis'], (int, float)) else str(row['optimis'])
                    tren_badge = get_tren_badge(row['status'])
                    
                    # --- BARIS DATA TAB 1 ---
                    c = st.columns(hc_ratios_t1)
                    c[0].markdown(f"<div class='row-text center table-row-marker table-t1-marker {kelas_akhir} {kelas_expanded} fw-500'>{row['tahun']}</div>", unsafe_allow_html=True)                
                    c[1].markdown(f"<div class='row-text center'>{row['produktivitas']:.2f}</div>", unsafe_allow_html=True)
                    c[2].markdown(f"<div class='row-text center'>{val_pesimis}</div>", unsafe_allow_html=True)
                    c[3].markdown(f"<div class='row-text center'>{val_optimis}</div>", unsafe_allow_html=True)
                    c[4].markdown(f"<div class='row-text center'>{tren_badge}</div>", unsafe_allow_html=True)
                    
                    with c[5]:
                        st.markdown('<span class="btn-expand-marker"></span>', unsafe_allow_html=True)
                        icon_arah = ":material/keyboard_arrow_up:" if is_expanded else ":material/keyboard_arrow_down:"
                        if st.button("", icon=icon_arah, key=f"exp_t1_{row['tahun']}"):
                            st.session_state.expanded_t1 = None if is_expanded else str(row['tahun'])
                            st.rerun()

                    if is_expanded:
                        with st.container():
                            st.markdown(f'<span class="mobile-action-marker table-t1-marker {kelas_akhir}"></span>', unsafe_allow_html=True)
                            st.markdown(f'''
                            <div class="expanded-row-container">
                                <div class="expanded-row-item"><span>Tahun:</span> <strong>{row['tahun']}</strong></div>
                                <div class="expanded-row-item"><span>Produktivitas:</span> <strong>{row['produktivitas']:.2f} Ton/Ha</strong></div>
                                <div class="expanded-row-item"><span>Estimasi Pesimis:</span> <strong>{val_pesimis} {'' if val_pesimis=='-' else 'Ton/Ha'}</strong></div>
                                <div class="expanded-row-item"><span>Estimasi Optimis:</span> <strong>{val_optimis} {'' if val_optimis=='-' else 'Ton/Ha'}</strong></div>
                                <div class="expanded-row-item no-mb"><span>Tren YoY:</span> {tren_badge}</div>
                            </div>
                            ''', unsafe_allow_html=True)
            
            # Pagination Footer Tab 1
            col_info, col_pag = st.columns([1, 1], vertical_alignment="center")
            with col_info:
                if total_data_tampil > 0:
                    st.markdown(f'<div class="footer-info-text">Menampilkan {start_idx + 1} - {end_idx} dari {total_data_tampil} data</div>', unsafe_allow_html=True)
            with col_pag:
                if total_pages > 1:
                    st.markdown('<span class="pagination-marker"></span>', unsafe_allow_html=True)
                    max_visible = 3
                    start_page = max(1, min(st.session_state.page_arima_t1 - 1, total_pages - max_visible + 1)) if total_pages > max_visible else 1
                    end_page = min(start_page + max_visible - 1, total_pages)
                    
                    visible_pages = list(range(start_page, end_page + 1))
                    p_cols = st.columns(len(visible_pages) + 2)
                    
                    with p_cols[0]: 
                        if st.button("❮", key="prev_t1", disabled=(st.session_state.page_arima_t1 == 1)):
                            st.session_state.page_arima_t1 -= 1; st.rerun()
                    for idx, i in enumerate(visible_pages):
                        with p_cols[idx + 1]:
                            btn_type = "primary" if (i == st.session_state.page_arima_t1) else "secondary"
                            if st.button(str(i), key=f"pg_t1_{i}", type=btn_type):
                                st.session_state.page_arima_t1 = i; st.rerun()
                    with p_cols[-1]: 
                        if st.button("❯", key="next_t1", disabled=(st.session_state.page_arima_t1 == total_pages)):
                            st.session_state.page_arima_t1 += 1; st.rerun()

        # ==========================================
        # TAB 2: RIWAYAT AKTUAL
        # ==========================================
        with tab2:
            if "expanded_t2" not in st.session_state: st.session_state.expanded_t2 = None
            
            df_t2 = [r for r in tabel_data if r['keterangan'] == 'Data Aktual']
            
            with st.container():
                st.markdown('<span class="table-wrapper-marker" style="display:none;"></span>', unsafe_allow_html=True)
                hc_ratios_t2 = [0.8, 1.8, 1.5, 0.4] 
                hc = st.columns(hc_ratios_t2)
                
                # --- HEADER TABEL TAB 2 ---
                hc[0].markdown("<div class='header-text center table-header-marker table-t2-marker'>Tahun</div>", unsafe_allow_html=True)        
                hc[1].markdown("<div class='header-text center'><div class='th-wrapper'>Produktivitas Aktual<br><span class='th-sub'>(Ton/Ha)</span></div></div>", unsafe_allow_html=True)
                hc[2].markdown("<div class='header-text center'><div class='th-wrapper'>Tren YoY<br><span class='th-sub'>(Year over Year)</span></div></div>", unsafe_allow_html=True)
                hc[3].markdown("<div class='header-text center'></div>", unsafe_allow_html=True)
                
                pageSize = 10 
                total_data_tampil = len(df_t2)
                
                if total_data_tampil > 0:
                    total_pages = math.ceil(total_data_tampil / pageSize)
                    if "page_arima_t2" not in st.session_state: st.session_state.page_arima_t2 = 1
                    if st.session_state.page_arima_t2 > total_pages: st.session_state.page_arima_t2 = 1
                        
                    start_idx = (st.session_state.page_arima_t2 - 1) * pageSize
                    end_idx = min(start_idx + pageSize, total_data_tampil)
                    tabel_paged = df_t2[start_idx:end_idx]
                else:
                    tabel_paged = []
                    total_pages = 1
                
                for idx, row in enumerate(tabel_paged):
                    is_expanded = (st.session_state.expanded_t2 == str(row['tahun']))
                    kelas_akhir = "baris-terakhir" if idx == len(tabel_paged)-1 else ""
                    kelas_expanded = "row-expanded" if is_expanded else ""
                    tren_badge = get_tren_badge(row['status'])
                    
                    # --- BARIS DATA TAB 2 ---
                    c = st.columns(hc_ratios_t2)
                    c[0].markdown(f"<div class='row-text center table-row-marker table-t2-marker {kelas_akhir} {kelas_expanded} fw-500'>{row['tahun']}</div>", unsafe_allow_html=True)                
                    c[1].markdown(f"<div class='row-text center'>{row['produktivitas']:.2f}</div>", unsafe_allow_html=True)
                    c[2].markdown(f"<div class='row-text center'>{tren_badge}</div>", unsafe_allow_html=True)
                    
                    with c[3]:
                        st.markdown('<span class="btn-expand-marker"></span>', unsafe_allow_html=True)
                        icon_arah = ":material/keyboard_arrow_up:" if is_expanded else ":material/keyboard_arrow_down:"
                        if st.button("", icon=icon_arah, key=f"exp_t2_{row['tahun']}"):
                            st.session_state.expanded_t2 = None if is_expanded else str(row['tahun'])
                            st.rerun()

                    if is_expanded:
                        with st.container():
                            st.markdown(f'<span class="mobile-action-marker table-t2-marker {kelas_akhir}"></span>', unsafe_allow_html=True)
                            st.markdown(f'''
                            <div class="expanded-row-container">
                                <div class="expanded-row-item"><span>Tahun:</span> <strong>{row['tahun']}</strong></div>
                                <div class="expanded-row-item"><span>Produktivitas Aktual:</span> <strong>{row['produktivitas']:.2f} Ton/Ha</strong></div>
                                <div class="expanded-row-item no-mb"><span>Tren YoY:</span> {tren_badge}</div>
                            </div>
                            ''', unsafe_allow_html=True)
            
            # Pagination Footer Tab 2
            col_info, col_pag = st.columns([1, 1], vertical_alignment="center")
            with col_info:
                if total_data_tampil > 0:
                    st.markdown(f'<div class="footer-info-text">Menampilkan {start_idx + 1} - {end_idx} dari {total_data_tampil} data</div>', unsafe_allow_html=True)
            with col_pag:
                if total_pages > 1:
                    st.markdown('<span class="pagination-marker"></span>', unsafe_allow_html=True)
                    max_visible = 3
                    start_page = max(1, min(st.session_state.page_arima_t2 - 1, total_pages - max_visible + 1)) if total_pages > max_visible else 1
                    end_page = min(start_page + max_visible - 1, total_pages)
                    
                    visible_pages = list(range(start_page, end_page + 1))
                    p_cols = st.columns(len(visible_pages) + 2)
                    
                    with p_cols[0]: 
                        if st.button("❮", key="prev_t2", disabled=(st.session_state.page_arima_t2 == 1)):
                            st.session_state.page_arima_t2 -= 1; st.rerun()
                    for idx, i in enumerate(visible_pages):
                        with p_cols[idx + 1]:
                            btn_type = "primary" if (i == st.session_state.page_arima_t2) else "secondary"
                            if st.button(str(i), key=f"pg_t2_{i}", type=btn_type):
                                st.session_state.page_arima_t2 = i; st.rerun()
                    with p_cols[-1]: 
                        if st.button("❯", key="next_t2", disabled=(st.session_state.page_arima_t2 == total_pages)):
                            st.session_state.page_arima_t2 += 1; st.rerun()

        # ==========================================
        # TAB 3: GABUNGAN KESELURUHAN
        # ==========================================
        with tab3:
            if "expanded_t3" not in st.session_state: st.session_state.expanded_t3 = None

            with st.container():
                st.markdown('<span class="table-wrapper-marker" style="display:none;"></span>', unsafe_allow_html=True)
                hc_ratios_t3 = [0.6, 1.0, 1.2, 1.2, 1.2, 1.0, 0.4] 
                hc = st.columns(hc_ratios_t3)
                
                # --- HEADER TABEL TAB 3 ---
                hc[0].markdown("<div class='header-text center table-header-marker table-t3-marker'>Tahun</div>", unsafe_allow_html=True)        
                hc[1].markdown("<div class='header-text center'>Konteks Data</div>", unsafe_allow_html=True)
                hc[2].markdown("<div class='header-text center'><div class='th-wrapper'>Produktivitas<br><span class='th-sub'>(Ton/Ha)</span></div></div>", unsafe_allow_html=True)
                hc[3].markdown("<div class='header-text center'><div class='th-wrapper'>Batas Bawah<br><span class='th-sub'>(Ton/Ha)</span></div></div>", unsafe_allow_html=True)
                hc[4].markdown("<div class='header-text center'><div class='th-wrapper'>Batas Atas<br><span class='th-sub'>(Ton/Ha)</span></div></div>", unsafe_allow_html=True)
                hc[5].markdown("<div class='header-text center'>Tren YoY</div>", unsafe_allow_html=True)
                hc[6].markdown("<div class='header-text center'></div>", unsafe_allow_html=True)
                
                pageSize = 10 
                total_data_tampil = len(tabel_data)
                
                if total_data_tampil > 0:
                    total_pages = math.ceil(total_data_tampil / pageSize)
                    if "page_arima_t3" not in st.session_state: st.session_state.page_arima_t3 = 1
                    if st.session_state.page_arima_t3 > total_pages: st.session_state.page_arima_t3 = 1
                        
                    start_idx = (st.session_state.page_arima_t3 - 1) * pageSize
                    end_idx = min(start_idx + pageSize, total_data_tampil)
                    tabel_paged = tabel_data[start_idx:end_idx]
                else:
                    tabel_paged = []
                    total_pages = 1
                
                for idx, row in enumerate(tabel_paged):
                    is_expanded = (st.session_state.expanded_t3 == str(row['tahun']))
                    kelas_akhir = "baris-terakhir" if idx == len(tabel_paged)-1 else ""
                    kelas_expanded = "row-expanded" if is_expanded else ""
                    
                    val_pesimis = f"{row['pesimis']:.2f}" if isinstance(row['pesimis'], (int, float)) else str(row['pesimis'])
                    val_optimis = f"{row['optimis']:.2f}" if isinstance(row['optimis'], (int, float)) else str(row['optimis'])
                    tren_badge = get_tren_badge(row['status'])
                    konteks_badge = get_konteks_badge(row['keterangan'])
                    
                    # --- BARIS DATA TAB 3 ---
                    c = st.columns(hc_ratios_t3)
                    c[0].markdown(f"<div class='row-text center table-row-marker table-t3-marker {kelas_akhir} {kelas_expanded} fw-500'>{row['tahun']}</div>", unsafe_allow_html=True)                
                    c[1].markdown(f"<div class='row-text center'>{konteks_badge}</div>", unsafe_allow_html=True)
                    c[2].markdown(f"<div class='row-text center'>{row['produktivitas']:.2f}</div>", unsafe_allow_html=True)
                    c[3].markdown(f"<div class='row-text center'>{val_pesimis}</div>", unsafe_allow_html=True)
                    c[4].markdown(f"<div class='row-text center'>{val_optimis}</div>", unsafe_allow_html=True)
                    c[5].markdown(f"<div class='row-text center'>{tren_badge}</div>", unsafe_allow_html=True)
                    
                    with c[6]:
                        st.markdown('<span class="btn-expand-marker"></span>', unsafe_allow_html=True)
                        icon_arah = ":material/keyboard_arrow_up:" if is_expanded else ":material/keyboard_arrow_down:"
                        if st.button("", icon=icon_arah, key=f"exp_t3_{row['tahun']}"):
                            st.session_state.expanded_t3 = None if is_expanded else str(row['tahun'])
                            st.rerun()

                    if is_expanded:
                        with st.container():
                            # PERBAIKAN: Menambahkan table-t3-marker agar bisa di-target oleh CSS khusus Tab 3
                            st.markdown(f'<span class="mobile-action-marker table-t3-marker {kelas_akhir}"></span>', unsafe_allow_html=True)
                            st.markdown(f'''
                            <div class="expanded-row-container">
                                <div class="expanded-row-item"><span>Tahun:</span> <strong>{row['tahun']}</strong></div>
                                <div class="expanded-row-item"><span>Konteks Data:</span> {konteks_badge}</div>
                                <div class="expanded-row-item"><span>Produktivitas:</span> <strong>{row['produktivitas']:.2f} Ton/Ha</strong></div>
                                <div class="expanded-row-item"><span>Batas Bawah:</span> <strong>{val_pesimis} {'' if val_pesimis=='-' else 'Ton/Ha'}</strong></div>
                                <div class="expanded-row-item"><span>Batas Atas:</span> <strong>{val_optimis} {'' if val_optimis=='-' else 'Ton/Ha'}</strong></div>
                                <div class="expanded-row-item no-mb"><span>Tren YoY:</span> {tren_badge}</div>
                            </div>
                            ''', unsafe_allow_html=True)
            
            # Pagination Footer Tab 3
            col_info, col_pag = st.columns([1, 1], vertical_alignment="center")
            with col_info:
                if total_data_tampil > 0:
                    st.markdown(f'<div class="footer-info-text">Menampilkan {start_idx + 1} - {end_idx} dari {total_data_tampil} data</div>', unsafe_allow_html=True)
            with col_pag:
                if total_pages > 1:
                    st.markdown('<span class="pagination-marker"></span>', unsafe_allow_html=True)
                    max_visible = 3
                    start_page = max(1, min(st.session_state.page_arima_t3 - 1, total_pages - max_visible + 1)) if total_pages > max_visible else 1
                    end_page = min(start_page + max_visible - 1, total_pages)
                    
                    visible_pages = list(range(start_page, end_page + 1))
                    p_cols = st.columns(len(visible_pages) + 2)
                    
                    with p_cols[0]: 
                        if st.button("❮", key="prev_t3", disabled=(st.session_state.page_arima_t3 == 1)):
                            st.session_state.page_arima_t3 -= 1; st.rerun()
                    for idx, i in enumerate(visible_pages):
                        with p_cols[idx + 1]:
                            btn_type = "primary" if (i == st.session_state.page_arima_t3) else "secondary"
                            if st.button(str(i), key=f"pg_t3_{i}", type=btn_type):
                                st.session_state.page_arima_t3 = i; st.rerun()
                    with p_cols[-1]: 
                        if st.button("❯", key="next_t3", disabled=(st.session_state.page_arima_t3 == total_pages)):
                            st.session_state.page_arima_t3 += 1; st.rerun()

else:
    # ==========================================
    # TAMPILAN EMPTY STATE
    # ==========================================
    st.markdown("""
    <div class="empty-state-container">
        <div class="empty-state-icon">
            <span class="material-symbols-rounded">insights</span>
        </div>
        <div class="empty-state-title">Belum Ada Prediksi yang Dijalankan</div>
        <div class="empty-state-desc">Pilih komoditas yang tersedia dan klik tombol <strong>Jalankan ARIMA</strong> untuk mengevaluasi proyeksi produktivitas.</div>
    </div>
    """, unsafe_allow_html=True)