# prediksi/simulasi.py
import streamlit as st
import pandas as pd
import numpy as np
import os
import io
import plotly.graph_objects as go
from sqlalchemy import text
from datetime import datetime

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
def generate_arima_excel(df_export, komoditas_name, min_year, max_year):
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    output = io.BytesIO()
    
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df_export.to_excel(writer, index_label="No", startrow=4, sheet_name='Hasil Peramalan')
        workbook = writer.book
        worksheet = writer.sheets['Hasil Peramalan']
        
        title_format = workbook.add_format({'bold': True, 'font_size': 14})
        subtitle_format = workbook.add_format({'bold': True, 'font_size': 11, 'color': '#334155'})
        date_format = workbook.add_format({'italic': True, 'font_size': 10, 'color': '#64748b'})
        header_format = workbook.add_format({'bold': True, 'border': 1, 'bg_color': '#f8fafc', 'align': 'center'})
        cell_format = workbook.add_format({'border': 1, 'align': 'center'})
        
        teks_komoditas = "AGREGAT KESELURUHAN KOMODITAS PANGAN" if komoditas_name == "Semua Komoditas" else f"KOMODITAS {komoditas_name.upper()}"
        
        worksheet.write('A1', f'DATA HASIL PERAMALAN PRODUKTIVITAS', title_format)
        worksheet.write('A2', f'Fokus Analisis : {teks_komoditas}', subtitle_format)
        worksheet.write('A3', f'Periode Historis: {min_year} - {max_year} | Tanggal Tarikan: {waktu_sekarang}', date_format)
        
        for col_num, value in enumerate(df_export.columns.insert(0, 'No')):
            worksheet.write(4, col_num, value, header_format)
            
        for row_num in range(len(df_export)):
            worksheet.write(row_num + 5, 0, row_num + 1, cell_format)
            for c in range(len(df_export.columns)):
                val = df_export.iloc[row_num, c]
                if isinstance(val, (int, float)):
                    worksheet.write(row_num + 5, c + 1, round(val, 2), cell_format)
                else:
                    worksheet.write(row_num + 5, c + 1, str(val), cell_format)
                
    return output.getvalue()

def generate_arima_pdf(df_export, komoditas_name, min_year, max_year):
    if FPDF is None: return None
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    teks_komoditas = "AGREGAT KESELURUHAN KOMODITAS PANGAN" if komoditas_name == "Semua Komoditas" else f"KOMODITAS {komoditas_name.upper()}"
    
    class PDF(FPDF):
        def header(self):
            self.set_font('Arial', 'B', 14)
            self.cell(0, 8, f'DATA HASIL PERAMALAN PRODUKTIVITAS', ln=1, align='L')
            self.set_font('Arial', 'B', 11)
            self.set_text_color(51, 65, 85)
            self.cell(0, 6, f'Fokus Analisis : {teks_komoditas}', ln=1, align='L')
            self.set_font('Arial', 'I', 10)
            self.set_text_color(100, 116, 139) 
            self.cell(0, 6, f'Periode Historis: {min_year} - {max_year} | Tanggal Tarikan: {waktu_sekarang}', ln=1, align='L')
            self.ln(4)
            
    pdf = PDF(orientation='P', unit='mm', format='A4')
    pdf.add_page()
    pdf.set_fill_color(248, 250, 252) 
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", 'B', 8)
    
    # Kolom dan Lebar PDF diubah untuk 7 kolom (Total 190)
    columns = ['No', 'Tahun', 'Produktivitas', 'Batas Bawah', 'Batas Atas', 'Tren YoY', 'Keterangan']
    col_widths = [10, 15, 30, 28, 28, 35, 44]
    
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
        pdf.cell(col_widths[3], 8, format_val(row['Estimasi Pesimis (Batas Bawah)']), border=1, align='C')
        pdf.cell(col_widths[4], 8, format_val(row['Estimasi Optimis (Batas Atas)']), border=1, align='C')
        pdf.cell(col_widths[5], 8, str(row['Tren Pertumbuhan']), border=1, align='C')
        pdf.cell(col_widths[6], 8, str(row['Keterangan']), border=1, align='C')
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
    if 'k_komoditas' in st.session_state:
        del st.session_state['k_komoditas']
    if 'k_durasi' in st.session_state:
        del st.session_state['k_durasi']

def run_arima_calculation(komoditas_terpilih, durasi_str, min_year, max_year):
    try:
        # Ekstrak angka tahun dari string (misal: "3 Tahun ke depan" -> 3)
        n_periods = int(durasi_str.split(" ")[0])
        
        conn = st.connection("mysql", type="sql")
        
        # Penyesuaian Query Berdasarkan Agregat vs Spesifik
        if komoditas_terpilih == "Semua Komoditas":
            query = """
                SELECT tahun, SUM(jumlah_produksi) AS prod, SUM(luas_panen) AS luas 
                FROM tb_data_panen 
                WHERE is_banned=0 
                AND kecamatan_id IN (SELECT id FROM tb_kecamatan WHERE is_banned=0)
                AND komoditas_id IN (SELECT id FROM tb_komoditas WHERE is_banned=0)
                AND tahun BETWEEN :min_y AND :max_y
                GROUP BY tahun ORDER BY tahun ASC
            """
            params = {"min_y": min_year, "max_y": max_year}
        else:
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
            
        # Hitung produktivitas
        df_raw['Produktivitas'] = df_raw['prod'] / df_raw['luas']
        df_raw.set_index('tahun', inplace=True)
        
        # Reindex untuk memastikan rentang tahun lengkap (agar yang kosong jadi NaN lalu diinterpolasi)
        full_index = pd.Index(range(min_year, max_year + 1), name='tahun')
        df_ts = df_raw.reindex(full_index)
        
        # Interpolasi (KONDISI 2: Menambal data bolong)
        df_ts['Produktivitas'] = df_ts['Produktivitas'].interpolate(method='linear', limit_direction='both')
        
        # Eksekusi Auto-ARIMA
        model_arima = auto_arima(df_ts['Produktivitas'], seasonal=False, stepwise=True, suppress_warnings=True, error_action="ignore", trace=False)
        
        # Evaluasi
        pred_hist = model_arima.predict_in_sample()
        actual = df_ts['Produktivitas'].values
        
        mape_val = mean_absolute_percentage_error(actual, pred_hist) * 100
        rmse_val = np.sqrt(mean_squared_error(actual, pred_hist))
        
        # Peramalan Masa Depan
        pred_future, conf_int = model_arima.predict(n_periods=n_periods, return_conf_int=True)
        
        # Evaluasi Tren Makro (Dari ujung historis ke ujung masa depan)
        trend_diff = pred_future.iloc[-1] - actual[-1]
        if trend_diff > 0.05:
            macro_trend = ("Cenderung Naik", "trending_up", "text-green", "bg-green-light")
        elif trend_diff < -0.05:
            macro_trend = ("Cenderung Turun", "trending_down", "text-red", "bg-red-light")
        else:
            macro_trend = ("Cenderung Stabil", "trending_flat", "text-orange", "bg-orange-light")
            
        # Persiapan Data Tabel (Historis + Proyeksi)
        tabel_data = []
        last_val = None 
        
        # 1. Loop Data Historis
        for year, val in df_ts['Produktivitas'].items():
            # Jika tahun pertama tidak ada data pembanding tahun lalunya, set jadi strip (-)
            if last_val is None:
                status, color, icon = "-", "#64748b", "remove"
            elif val > last_val:
                status, color, icon = "Naik", "#10b981", "trending_up"
            elif val < last_val:
                status, color, icon = "Turun", "#ef4444", "trending_down"
            else:
                status, color, icon = "Stabil", "#64748b", "trending_flat"
                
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
            
        # 2. Loop Data Proyeksi
        for i, (year, val) in enumerate(pred_future.items()):
            if val > last_val:
                status, color, icon = "Naik", "#10b981", "trending_up"
            elif val < last_val:
                status, color, icon = "Turun", "#ef4444", "trending_down"
            else:
                status, color, icon = "Stabil", "#64748b", "trending_flat"
                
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
            "pred_x": pred_future.index.tolist(),
            "pred_y": pred_future.tolist(),
            "upper_y": [c[1] for c in conf_int],
            "lower_y": [c[0] for c in conf_int],
            "order": model_arima.order,
            "mape": mape_val,
            "rmse": rmse_val,
            "macro_trend": macro_trend,
            "tabel_data": tabel_data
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
# PRE-FETCH KOMODITAS VALID (Jika Sudah Diproses)
# ==========================================
komoditas_list = ["Semua Komoditas"]
if st.session_state.is_arima_processed:
    try:
        conn = st.connection("mysql", type="sql")
        with conn.session as s:
            jml_kec_temp = s.execute(text("SELECT COUNT(id) FROM tb_kecamatan WHERE is_banned=0")).scalar() or 0
            kom_rows = s.execute(text("SELECT id, nama FROM tb_komoditas WHERE is_banned=0")).fetchall()
            all_pub_years_temp = [r[0] for r in s.execute(text("SELECT tahun FROM tb_periode_publikasi WHERE is_banned=0 ORDER BY tahun ASC")).fetchall()]
            
            for k_id, k_nama in kom_rows:
                valid_k_years = []
                for thn in all_pub_years_temp:
                    panen_count = s.execute(text("""
                        SELECT COUNT(id) FROM tb_data_panen 
                        WHERE tahun = :thn AND is_banned = 0
                        AND luas_panen IS NOT NULL AND jumlah_produksi IS NOT NULL
                        AND kecamatan_id IN (SELECT id FROM tb_kecamatan WHERE is_banned = 0)
                        AND komoditas_id = :k_id
                    """), {"thn": thn, "k_id": k_id}).scalar() or 0
                    
                    if panen_count == jml_kec_temp and jml_kec_temp > 0:
                        valid_k_years.append(thn)
                
                # Cek apakah komoditas ini punya rentang >= 5 tahun
                if valid_k_years:
                    valid_k_years.sort()
                    latest_segment = [valid_k_years[0]]
                    for i in range(1, len(valid_k_years)):
                        if valid_k_years[i] - valid_k_years[i-1] >= 4:
                            latest_segment = [valid_k_years[i]]
                        else:
                            latest_segment.append(valid_k_years[i])
                    
                    if (latest_segment[-1] - latest_segment[0] + 1) >= 5:
                        komoditas_list.append(k_nama)
    except Exception:
        pass
        
    if len(komoditas_list) == 1:
        komoditas_list = ["Semua Komoditas", "(Tidak Ada Komoditas Individu Valid)"]

# Tentukan komoditas terpilih saat ini untuk dievaluasi di Kartu Status
selected_kom = "Semua Komoditas"
if st.session_state.is_arima_processed:
    if "k_komoditas" in st.session_state:
        selected_kom = st.session_state.k_komoditas


# ==========================================
# SECTION 0: STATUS KESIAPAN DERET WAKTU
# ==========================================
jml_kec = 0
jml_kom = 0
valid_years = []

try:
    conn = st.connection("mysql", type="sql")
    with conn.session as s:
        jml_kec = s.execute(text("SELECT COUNT(id) FROM tb_kecamatan WHERE is_banned=0")).scalar() or 0
        
        if selected_kom == "Semua Komoditas":
            jml_kom = s.execute(text("SELECT COUNT(id) FROM tb_komoditas WHERE is_banned=0")).scalar() or 0
            kom_filter = "AND komoditas_id IN (SELECT id FROM tb_komoditas WHERE is_banned = 0)"
            params_sql = {}
        else:
            jml_kom = 1
            kom_filter = "AND komoditas_id = (SELECT id FROM tb_komoditas WHERE nama = :selected_kom AND is_banned = 0 LIMIT 1)"
            params_sql = {"selected_kom": selected_kom}
            
        target_panen = jml_kec * jml_kom
        
        if target_panen > 0:
            all_years_rows = s.execute(text("""
                SELECT tahun FROM tb_periode_publikasi WHERE is_banned=0 ORDER BY tahun ASC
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
condition = 3
min_year = 0
max_year = 0
rentang = 0
jeda_count = 0
is_valid_for_arima = False

if valid_years:
    valid_years.sort()
    latest_segment = [valid_years[0]]
    
    for i in range(1, len(valid_years)):
        diff = valid_years[i] - valid_years[i-1]
        if diff >= 4: 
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
            condition = 2 # Diinterpolasi (bolong 1 atau 2)
            jeda_count = rentang - jumlah_baris
    else:
        condition = 3 # Rentang data terlalu singkat (< 5 tahun)
else:
    condition = 3 # Tidak ada data

# --- SETUP TEMA & TEKS KARTU ---
if condition == 1:
    card_bg = "#f0fdf4"; card_border = "#a7f3d0"; divider_color = "#a7f3d0"; title_color = "#065f46"    
    icon_bg = "#059669"; icon_border = "#d1fae5"; icon_name = "check"
    status_title = "Status Kesiapan Deret Waktu"
    status_desc = "Sistem mendeteksi riwayat data berurutan tanpa jeda. Model memiliki titik waktu historis yang memadai untuk mengenali pola tren peramalan secara akurat."
    stat1_val = f"{min_year} - {max_year}"; stat1_sub = f"({rentang} Tahun)"
    stat2_val = "Tidak Ada Jeda"; stat2_sub = "(Valid)"
    
elif condition == 2:
    card_bg = "#fffbeb"; card_border = "#fde68a"; divider_color = "#fde68a"; title_color = "#92400e"    
    icon_bg = "#d97706"; icon_border = "#fef3c7"; icon_name = "warning"
    status_title = "Status Kesiapan Deret Waktu"
    status_desc = "Sistem melakukan penyesuaian otomatis. Ditemukan jeda pada rentang historis. Sistem menerapkan metode Interpolasi Linear untuk menambal kekosongan agar keutuhan deret waktu tetap terjaga."
    stat1_val = f"{min_year} - {max_year}"; stat1_sub = f"({rentang} Tahun)"
    stat2_val = f"Terdeteksi {jeda_count} Jeda"; stat2_sub = "(Diinterpolasi)"
    
else:
    card_bg = "#fef2f2"; card_border = "#fecaca"; divider_color = "#fecaca"; title_color = "#991b1b"    
    icon_bg = "#dc2626"; icon_border = "#fee2e2"; icon_name = "error"
    status_title = "Status Kesiapan Deret Waktu"
    status_desc = "Data historis terlalu singkat. Model peramalan deret waktu membutuhkan minimal 5 tahun data berurutan untuk dapat diproses."
    if valid_years:
        stat1_val = f"{min_year} - {max_year}" if rentang > 0 else "-"
        stat1_sub = f"(Hanya {rentang} Tahun)" if rentang > 0 else "(0 Tahun)"
        stat2_val = "Jeda Melebihi Batas" if (rentang > 0 and rentang != jumlah_baris) else "Terlalu Singkat"
    else:
        stat1_val = "-"; stat1_sub = "(0 Tahun)"; stat2_val = "Belum Ada Data"
    stat2_sub = "(Invalid)"

teks_komoditas_val = f"{jml_kom} Komoditas" if selected_kom == "Semua Komoditas" else "1 Komoditas"
teks_komoditas_sub = "(Semua Aktif)" if selected_kom == "Semua Komoditas" else "(Terpilih)"

st.markdown(f"""
<div class="status-card-container" style="background-color: {card_bg}; border-color: {card_border};">
    <div class="status-left">
        <div class="status-icon-large" style="background-color: {icon_bg}; border-color: {icon_border};">
            <span class="material-symbols-rounded">{icon_name}</span>
        </div>
        <div class="status-text-area">
            <div class="status-title" style="color: {title_color};">{status_title}</div>
            <div class="status-desc">{status_desc}</div>
        </div>
    </div>
    <div class="status-divider" style="background-color: {divider_color};"></div>
    <div class="status-right">
        <div class="status-stat">
            <span class="material-symbols-rounded stat-icon" style="color: {icon_bg};">calendar_month</span>
            <div class="stat-title">Periode Historis</div>
            <div class="stat-value">{stat1_val}</div>
            <div class="stat-sub">{stat1_sub}</div>
        </div>
        <div class="status-stat">
            <span class="material-symbols-rounded stat-icon" style="color: {icon_bg};">format_list_bulleted</span>
            <div class="stat-title">Status Urutan</div>
            <div class="stat-value">{stat2_val}</div>
            <div class="stat-sub">{stat2_sub}</div>
        </div>
        <div class="status-stat">
            <span class="material-symbols-rounded stat-icon" style="color: {icon_bg};">eco</span>
            <div class="stat-title">Dievaluasi Untuk</div>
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
    st.markdown('<div class="section-title"><span class="material-symbols-rounded">settings</span>Konfigurasi Parameter</div>', unsafe_allow_html=True)
    
    c1, c2, c_spacer, c3, c4 = st.columns([2, 2, 0.4, 1.2, 2.0], vertical_alignment="bottom")
    
    with c1:
        if not st.session_state.is_arima_processed:
            komoditas = st.selectbox("Pilih Komoditas", ["Semua Komoditas"], disabled=True, key="k_komoditas_disabled")
            active_komoditas = "Semua Komoditas"
        else:
            komoditas = st.selectbox("Pilih Komoditas", komoditas_list, key="k_komoditas")
            active_komoditas = komoditas
            
    with c2:
        if not st.session_state.is_arima_processed:
            durasi = st.selectbox("Durasi Prediksi", ["3 Tahun ke depan"], disabled=True, key="k_durasi_disabled")
            active_durasi = "3 Tahun ke depan"
        else:
            durasi = st.selectbox("Durasi Prediksi", [
                "1 Tahun ke depan", 
                "2 Tahun ke depan", 
                "3 Tahun ke depan"
            ], index=2, key="k_durasi")
            active_durasi = durasi
    
    with c_spacer:
        st.markdown('<span class="spacer-marker"></span>', unsafe_allow_html=True)
        
    with c3:
        st.markdown('<span class="btn-outline-marker"></span>', unsafe_allow_html=True)
        st.button("Reset", icon=":material/refresh:", use_container_width=True, on_click=reset_arima_process)
        
    with c4:
        st.markdown('<span class="btn-run-marker"></span>', unsafe_allow_html=True)
        st.button("Jalankan Prediksi ARIMA", type="primary", icon=":material/play_arrow:", use_container_width=True, 
                  on_click=run_arima_calculation, args=(active_komoditas, active_durasi, min_year, max_year), disabled=not is_valid_for_arima)
        
    st.markdown("""
    <div class="info-box-arima">
        <span class="material-symbols-rounded icon-bulb">lightbulb</span>
        <div>
            Model ARIMA akan menganalisis pola historis produktivitas komoditas yang dipilih dan memberikan prediksi sesuai durasi yang Anda tentukan.
        </div>
    </div>
    """, unsafe_allow_html=True)


# ==========================================
# CONDITIONAL RENDERING (Hasil & Evaluasi)
# ==========================================
if st.session_state.is_arima_processed and st.session_state.arima_result is not None:
    res = st.session_state.arima_result
    
    # Penentuan Badge MAPE
    if res['mape'] < 10: mape_badge, mape_class = "Sangat Baik", "badge-green"
    elif res['mape'] < 20: mape_badge, mape_class = "Baik", "badge-green"
    elif res['mape'] < 50: mape_badge, mape_class = "Cukup", "badge-orange"
    else: mape_badge, mape_class = "Buruk", "badge-red"

    # --- 2. RINGKASAN EVALUASI ---
    with st.container():
        st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title title-evaluasi"><span class="material-symbols-rounded">assignment_turned_in</span>Ringkasan Evaluasi</div>', unsafe_allow_html=True)
        
        m1, m2, m3, m4 = st.columns(4)
        
        m1.markdown(f"""
        <div class="metric-card">
            <div class="metric-icon bg-blue-light text-blue"><span class="material-symbols-rounded">workspace_premium</span></div>
            <div class="metric-content">
                <div class="metric-title">Model Terbaik</div>
                <div class="metric-value">ARIMA {res['order']}</div>
                <div class="metric-desc">Orde parameter paling optimal</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        m2.markdown(f"""
        <div class="metric-card">
            <div class="metric-icon bg-green-light text-green"><span class="material-symbols-rounded">track_changes</span></div>
            <div class="metric-content">
                <div class="metric-title">Tingkat Error (MAPE)</div>
                <div class="metric-value">{res['mape']:.2f}% <span class="badge {mape_class}">{mape_badge}</span></div>
                <div class="metric-desc">Rata-rata persentase penyimpangan</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        m3.markdown(f"""
        <div class="metric-card">
            <div class="metric-icon bg-green-light text-green"><span class="material-symbols-rounded">query_stats</span></div>
            <div class="metric-content">
                <div class="metric-title">Evaluasi Teknis (RMSE)</div>
                <div class="metric-value">{res['rmse']:.3f} <span style="font-size: 14px; color: #64748b; font-weight: normal; margin-left: 4px;">Ton/Ha</span></div>
                <div class="metric-desc">Penyimpangan absolut data latih</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        mt = res['macro_trend']
        m4.markdown(f"""
        <div class="metric-card">
            <div class="metric-icon {mt[3]} {mt[2]}"><span class="material-symbols-rounded">{mt[1]}</span></div>
            <div class="metric-content">
                <div class="metric-title">Proyeksi Tren Makro</div>
                <div class="metric-value">{mt[0]}</div>
                <div class="metric-desc">Secara agregat ke masa depan</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # --- 3. DETAIL PROSES ALGORITMA ---
    with st.container():
        st.markdown('<div class="unified-card-marker p-0"></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title"><span class="material-symbols-rounded">memory</span>Detail Proses Algoritma</div>', unsafe_allow_html=True)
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
                        <div class="step-desc">Prediksi sukses dihitung</div>
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # --- 4. VISUALISASI PERAMALAN ---
    with st.container():
        st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
        
        # Penyesuaian Teks Subtitle Grafik
        if res['komoditas'] == "Semua Komoditas":
            teks_grafik = "Agregat Keseluruhan Komoditas"
        else:
            teks_grafik = f"Komoditas {res['komoditas']}"
            
        st.markdown(f'<div class="section-title"><span class="material-symbols-rounded">insights</span>Visualisasi Peramalan ({teks_grafik})</div>', unsafe_allow_html=True)
        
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
        
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
        
        st.markdown("""
        <div style="display:flex; justify-content:center; gap: 20px; margin-top: -10px; margin-bottom: 10px;">
            <div style="background-color: #eff6ff; color: #1d4ed8; padding: 4px 20px; border-radius: 4px; font-size: 13px; font-weight: 500;">Data Historis</div>
            <div style="background-color: #fef2f2; color: #b91c1c; padding: 4px 20px; border-radius: 4px; font-size: 13px; font-weight: 500;">Data Proyeksi</div>
        </div>
        """, unsafe_allow_html=True)

    # --- 5. HASIL PROYEKSI TAHUNAN ---
    with st.container():
        st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title"><span class="material-symbols-rounded">table_chart</span>Hasil Proyeksi Tahunan</div>', unsafe_allow_html=True)
        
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
            
        # --- PERBAIKAN: Fungsi Simpan Prediksi ---
        with c_save:
            st.markdown('<span class="btn-save-marker"></span>', unsafe_allow_html=True)
            if st.button("Simpan Prediksi", type="primary", icon=":material/save:", use_container_width=True):
                try:
                    conn = st.connection("mysql", type="sql")
                    with conn.session as s:
                        id_user = st.session_state.get('user_id', 1) 
                        
                        # 1. Cari komoditas_id jika spesifik (Bukan Semua Komoditas)
                        kom_id = None
                        if res['komoditas'] != "Semua Komoditas":
                            kom_result = s.execute(
                                text("SELECT id FROM tb_komoditas WHERE nama = :nama LIMIT 1"),
                                {"nama": res['komoditas']}
                            ).fetchone()
                            if kom_result:
                                kom_id = kom_result[0]
                                
                        # 2. Format Periode Historis & Prediksi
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
                        
                        # 3. Insert Tabel Header (tb_simulasi_prediksi)
                        insert_simulasi = text("""
                            INSERT INTO tb_simulasi_prediksi 
                            (id_user_pengaju, komoditas_id, periode_historis, periode_prediksi, model_arima, mape, rmse, proyeksi_tren, status_persetujuan, catatan_kabid, created_at, updated_at, is_banned) 
                            VALUES (:id_user, :kom_id, :p_hist, :p_pred, :model, :mape, :rmse, :tren, 'menunggu', NULL, NOW(), NOW(), 0)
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
                        
                        # 4. Insert Tabel Detail (tb_detail_prediksi)
                        # PERBAIKAN: Menambahkan field produktivitas ke dalam query INSERT
                        insert_detail = text("""
                            INSERT INTO tb_detail_prediksi 
                            (simulasi_id, tahun, produktivitas, batas_bawah, batas_atas, jenis_data, created_at, updated_at, is_banned) 
                            VALUES (:sim_id, :tahun, :prod, :b_bawah, :b_atas, :jenis, NOW(), NOW(), 0)
                        """)
                        
                        for row_data in res['tabel_data']:
                            # Handle strip "-" menjadi None untuk MySQL (NULL)
                            b_bawah = row_data['pesimis'] if row_data['pesimis'] != "-" else None
                            b_atas = row_data['optimis'] if row_data['optimis'] != "-" else None
                            
                            # Ekstrak nilai produktivitas yang ada pada row_data
                            prod_val = row_data['produktivitas']
                            
                            s.execute(insert_detail, {
                                "sim_id": id_simulasi,
                                "tahun": int(row_data['tahun']),
                                "prod": float(prod_val), # Memasukkan nilai produktivitas
                                "b_bawah": float(b_bawah) if b_bawah is not None else None,
                                "b_atas": float(b_atas) if b_atas is not None else None,
                                "jenis": row_data['keterangan']
                            })
                            
                        s.commit()
                        
                    # Berhasil disimpan, buat Notif/Modal pojok kanan atas lewat session dan rerun
                    st.session_state.notif_toast = {"pesan": "Hasil simulasi prediksi berhasil disimpan ke database!", "icon": ":material/check_circle:"}
                    st.rerun()
                except Exception as e:
                    st.error(f"Gagal menyimpan data simulasi: {e}")
            
        with c_export:
            st.markdown('<span class="btn-export-marker"></span>', unsafe_allow_html=True)
            if not df_export.empty:
                with st.popover("Export", icon=":material/download:", use_container_width=True):
                    st.markdown("<div style='font-size: 13px; font-weight: 600; color: #475569; margin-bottom: 8px;'>Pilih Format:</div>", unsafe_allow_html=True)
                    
                    excel_data = generate_arima_excel(df_export, res['komoditas'], res['min_year'], res['max_year'])
                    st.download_button(
                        label="📄 Excel (.xlsx)", 
                        data=excel_data, 
                        file_name=f"Hasil_Prediksi_ARIMA.xlsx", 
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                    
                    pdf_data = generate_arima_pdf(df_export, res['komoditas'], res['min_year'], res['max_year'])
                    if pdf_data:
                        st.download_button(
                            label="📄 PDF (.pdf)", 
                            data=pdf_data, 
                            file_name=f"Hasil_Prediksi_ARIMA.pdf", 
                            mime="application/pdf",
                            use_container_width=True
                        )
                    else:
                        st.caption("PDF gagal dimuat (Library FPDF belum diinstal).")
            else:
                st.button("Export", disabled=True, icon=":material/download:", use_container_width=True)

        # --- PEMBAGIAN TAMPILAN KE DALAM 3 TAB ---
        st.markdown("<div style='margin-top: 16px;'></div>", unsafe_allow_html=True)
        tab1, tab2, tab3 = st.tabs(["Khusus Hasil Proyeksi", "Riwayat Aktual", "Gabungan Keseluruhan"])
        
        # TAB 1: KHUSUS PROYEKSI
        with tab1:
            st.markdown("<div style='margin-bottom: 8px;'></div>", unsafe_allow_html=True)
            df_proyeksi = df_export[df_export['Keterangan'] == 'Proyeksi ARIMA'].copy()
            df_proyeksi = df_proyeksi.drop(columns=['Keterangan']).reset_index(drop=True)
            df_proyeksi['Tahun'] = df_proyeksi['Tahun'].astype(str) # Agar tidak muncul pemisah ribuan 2,026
            
            st.dataframe(
                df_proyeksi, 
                use_container_width=True, 
                hide_index=True,
                column_config={
                    "Produktivitas (Ton/Ha)": st.column_config.NumberColumn(format="%.2f"),
                    "Estimasi Pesimis (Batas Bawah)": st.column_config.NumberColumn(format="%.2f"),
                    "Estimasi Optimis (Batas Atas)": st.column_config.NumberColumn(format="%.2f")
                }
            )

        # TAB 2: KHUSUS AKTUAL
        with tab2:
            st.markdown("<div style='margin-bottom: 8px;'></div>", unsafe_allow_html=True)
            df_aktual = df_export[df_export['Keterangan'] == 'Data Aktual'].copy()
            # Drop kolom yang berisi strip (-) agar bersih
            df_aktual = df_aktual.drop(columns=['Estimasi Pesimis (Batas Bawah)', 'Estimasi Optimis (Batas Atas)', 'Keterangan']).reset_index(drop=True)
            df_aktual['Tahun'] = df_aktual['Tahun'].astype(str)
            
            st.dataframe(
                df_aktual, 
                use_container_width=True, 
                hide_index=True,
                column_config={
                    "Produktivitas (Ton/Ha)": st.column_config.NumberColumn(format="%.2f")
                }
            )

        # TAB 3: GABUNGAN (Custom HTML)
        with tab3:
            if "expanded_row_arima" not in st.session_state:
                st.session_state.expanded_row_arima = None

            with st.container():
                st.markdown('<span class="table-wrapper-marker" style="display:none;"></span>', unsafe_allow_html=True)
                hc_ratios = [0.7, 1.3, 1.4, 1.4, 1.4, 1.5, 0.4] 
                hc = st.columns(hc_ratios)
                
                hc[0].markdown("<div class='header-text center table-header-marker'>Tahun</div>", unsafe_allow_html=True)        
                hc[1].markdown("<div class='header-text center'><div style='line-height:1.2;'>Produktivitas<br><span style='font-weight:normal; font-size:11px;'>(Ton/Ha)</span></div></div>", unsafe_allow_html=True)
                hc[2].markdown("<div class='header-text center'><div style='line-height:1.2;'>Estimasi Pesimis<br><span style='font-weight:normal; font-size:11px;'>(Batas Bawah)</span></div></div>", unsafe_allow_html=True)
                hc[3].markdown("<div class='header-text center'><div style='line-height:1.2;'>Estimasi Optimis<br><span style='font-weight:normal; font-size:11px;'>(Batas Atas)</span></div></div>", unsafe_allow_html=True)
                hc[4].markdown("<div class='header-text center'><div style='line-height:1.2;'>Tren Pertumbuhan<br><span style='font-weight:normal; font-size:11px;'>(YoY)</span></div></div>", unsafe_allow_html=True)
                hc[5].markdown("<div class='header-text center'>Keterangan</div>", unsafe_allow_html=True)
                hc[6].markdown("<div class='header-text center'></div>", unsafe_allow_html=True)
                
                # Setup Pagination
                pageSize = 2 
                total_data_tampil = len(tabel_data)
                
                if total_data_tampil > 0:
                    import math
                    total_pages = math.ceil(total_data_tampil / pageSize)
                    
                    if "page_arima" not in st.session_state:
                        st.session_state.page_arima = 1
                    if st.session_state.page_arima > total_pages:
                        st.session_state.page_arima = 1
                        
                    start_idx = (st.session_state.page_arima - 1) * pageSize
                    end_idx = min(start_idx + pageSize, total_data_tampil)
                    
                    tabel_paged = tabel_data[start_idx:end_idx]
                else:
                    tabel_paged = []
                    total_pages = 1
                
                for idx, row in enumerate(tabel_paged):
                    is_expanded = (st.session_state.expanded_row_arima == str(row['tahun']))
                    c = st.columns(hc_ratios)
                    kelas_akhir = "baris-terakhir" if idx == len(tabel_paged)-1 else ""
                    kelas_expanded = "row-expanded" if is_expanded else ""
                    
                    val_pesimis = f"{row['pesimis']:.2f}" if isinstance(row['pesimis'], (int, float)) else str(row['pesimis'])
                    val_optimis = f"{row['optimis']:.2f}" if isinstance(row['optimis'], (int, float)) else str(row['optimis'])
                    
                    if row['keterangan'] == "Data Aktual":
                        ket_html = "<span style='background-color:#eff6ff; color:#1d4ed8; padding:4px 10px; border-radius:12px; font-size:11px; font-weight:600;'>Data Aktual</span>"
                    else:
                        ket_html = "<span style='background-color:#fef2f2; color:#b91c1c; padding:4px 10px; border-radius:12px; font-size:11px; font-weight:600;'>Proyeksi ARIMA</span>"

                    if row['status'] == "-":
                        tren_html = "<div class='row-text center' style='color:#64748b; font-weight:500;'>-</div>"
                    else:
                        tren_html = f"<div class='row-text center' style='color:{row['color']}; font-weight:500;'><span class='material-symbols-rounded' style='font-size:16px; margin-right:4px;'>{row['icon']}</span> {row['status']}</div>"
                    
                    c[0].markdown(f"<div class='row-text center table-row-marker {kelas_akhir} {kelas_expanded}' style='font-weight: 500;'>{row['tahun']}</div>", unsafe_allow_html=True)                
                    c[1].markdown(f"<div class='row-text center'>{row['produktivitas']:.2f}</div>", unsafe_allow_html=True)
                    c[2].markdown(f"<div class='row-text center'>{val_pesimis}</div>", unsafe_allow_html=True)
                    c[3].markdown(f"<div class='row-text center'>{val_optimis}</div>", unsafe_allow_html=True)
                    c[4].markdown(tren_html, unsafe_allow_html=True)
                    c[5].markdown(f"<div class='row-text center'>{ket_html}</div>", unsafe_allow_html=True)
                    
                    with c[6]:
                        st.markdown('<span class="btn-expand-marker"></span>', unsafe_allow_html=True)
                        icon_arah = ":material/keyboard_arrow_up:" if is_expanded else ":material/keyboard_arrow_down:"
                        if st.button("", icon=icon_arah, key=f"exp_arima_{row['tahun']}"):
                            st.session_state.expanded_row_arima = None if is_expanded else str(row['tahun'])
                            st.rerun()

                    if is_expanded:
                        with st.container():
                            st.markdown('<span class="mobile-action-marker"></span>', unsafe_allow_html=True)
                            st.markdown(f'''
                            <div style="padding: 12px 16px 20px 16px; font-size: 13px; color: #475569;">
                                <div style="display:flex; justify-content:space-between; margin-bottom:8px;"><span>Tahun:</span> <strong>{row['tahun']}</strong></div>
                                <div style="display:flex; justify-content:space-between; margin-bottom:8px;"><span>Produktivitas:</span> <strong>{row['produktivitas']:.2f} Ton/Ha</strong></div>
                                <div style="display:flex; justify-content:space-between; margin-bottom:8px;"><span>Estimasi Pesimis:</span> <strong>{val_pesimis} {'' if val_pesimis=='-' else 'Ton/Ha'}</strong></div>
                                <div style="display:flex; justify-content:space-between; margin-bottom:8px;"><span>Estimasi Optimis:</span> <strong>{val_optimis} {'' if val_optimis=='-' else 'Ton/Ha'}</strong></div>
                                <div style="display:flex; justify-content:space-between; margin-bottom:8px;"><span>Tren Pertumbuhan:</span> <strong style="color:{row['color']};">{'' if row['status']=='-' else f'<span class="material-symbols-rounded" style="font-size:16px; vertical-align:middle; margin-right:4px;">{row["icon"]}</span>'}{row['status']}</strong></div>
                                <div style="display:flex; justify-content:space-between;"><span>Keterangan:</span> <strong>{row['keterangan']}</strong></div>
                            </div>
                            ''', unsafe_allow_html=True)
            
            col_info, col_pag = st.columns([1, 1], vertical_alignment="center")
            
            with col_info:
                if total_data_tampil > 0:
                    st.markdown(f'<div class="footer-info-text">Menampilkan {start_idx + 1} - {end_idx} dari {total_data_tampil} tahun</div>', unsafe_allow_html=True)
            
            with col_pag:
                if total_pages > 1:
                    st.markdown('<span class="pagination-marker"></span>', unsafe_allow_html=True)
                    
                    max_visible = 3
                    if total_pages <= max_visible:
                        start_page = 1
                        end_page = total_pages
                    else:
                        if st.session_state.page_arima <= 2:
                            start_page = 1
                            end_page = 3
                        elif st.session_state.page_arima >= total_pages - 1:
                            start_page = total_pages - 2
                            end_page = total_pages
                        else:
                            start_page = st.session_state.page_arima - 1
                            end_page = st.session_state.page_arima + 1
                    
                    visible_pages = list(range(start_page, end_page + 1))
                    total_columns = len(visible_pages) + 2
                    p_cols = st.columns(total_columns)
                    
                    with p_cols[0]: 
                        if st.button("❮", key="prev_arima", disabled=(st.session_state.page_arima == 1)):
                            st.session_state.page_arima -= 1
                            st.rerun()
                    
                    for idx, i in enumerate(visible_pages):
                        with p_cols[idx + 1]:
                            is_active = (i == st.session_state.page_arima)
                            btn_type = "primary" if is_active else "secondary"
                            if st.button(str(i), key=f"pg_arima_{i}", type=btn_type):
                                st.session_state.page_arima = i
                                st.rerun()
                    
                    with p_cols[-1]: 
                        if st.button("❯", key="next_arima", disabled=(st.session_state.page_arima == total_pages)):
                            st.session_state.page_arima += 1
                            st.rerun()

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
        <div class="empty-state-desc">Klik tombol <strong>Jalankan Prediksi ARIMA</strong> terlebih dahulu untuk mengevaluasi data secara agregat makro, dan membuka opsi komoditas spesifik.</div>
    </div>
    """, unsafe_allow_html=True)