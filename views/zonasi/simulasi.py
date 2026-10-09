# zonasi/simulasi.py
import streamlit as st
import pandas as pd
import numpy as np
import os
import plotly.express as px
import plotly.graph_objects as go
from sqlalchemy import text
import io
from datetime import datetime

# --- IMPORT ALGORITMA & PENGUKUR JARAK ---
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score, davies_bouldin_score
from sklearn.metrics.pairwise import euclidean_distances

# --- IMPORT ST_KEYUP UNTUK SEARCH REALTIME ---
try:
    from st_keyup import st_keyup
except ImportError:
    st.error("Silakan install library st_keyup terlebih dahulu: pip install streamlit-keyup")

# --- IMPORT FPDF UNTUK EXPORT PDF ---
try:
    from fpdf import FPDF
except ImportError:
    FPDF = None
    st.warning("Silakan install library fpdf untuk mengaktifkan export PDF: pip install fpdf")

from components.styles import load_kmedoids_css 

# Load CSS
load_kmedoids_css()

# ==========================================
# FUNGSI EXPORT (PDF & EXCEL)
# ==========================================
def generate_excel(df, page_title_val, thn_text, k_val, sil_score, filter_teks):
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    output = io.BytesIO()
    
    df_export = df[['Kecamatan', 'Total_Luas_Lahan', 'Produktivitas', 'Ketinggian_mdpl', 'Klaster', 'Status']].copy()
    df_export['Klaster'] = 'Klaster ' + df_export['Klaster'].astype(str)
    df_export['Status'] = df_export['Status'].apply(lambda x: "Pusat Klaster" if x != 'Anggota' else "Anggota")
    df_export.columns = ['Kecamatan', 'Luas Lahan (Ha)', 'Indeks Produktivitas', 'Ketinggian (mdpl)', 'Klaster', 'Status']
    
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        offset = 1 if filter_teks != "" else 0
        
        df_export.to_excel(writer, index_label="No", startrow=5 + offset, sheet_name='Draft Simulasi')
        workbook = writer.book
        worksheet = writer.sheets['Draft Simulasi']
        
        title_format = workbook.add_format({'bold': True, 'font_size': 13})
        filter_format = workbook.add_format({'font_size': 11, 'color': '#0369a1', 'italic': True}) 
        param_format = workbook.add_format({'font_size': 11, 'color': '#0f172a', 'bold': True})
        date_format = workbook.add_format({'italic': True, 'font_size': 10, 'color': '#64748b'})
        warning_format = workbook.add_format({'italic': True, 'font_size': 10, 'color': '#dc2626'})
        header_format = workbook.add_format({'bold': True, 'border': 1, 'bg_color': '#f8fafc', 'align': 'center'})
        cell_format = workbook.add_format({'border': 1})
        
        worksheet.write('A1', 'DRAFT SEMENTARA: HASIL SIMULASI ZONASI KECAMATAN', title_format)
        
        row_idx = 1
        if filter_teks:
            worksheet.write(row_idx, 0, filter_teks, filter_format)
            row_idx += 1
            
        worksheet.write(row_idx, 0, f'Parameter: Basis Data {thn_text} | Model k={k_val} | Silhouette: {sil_score:.3f}', param_format)
        row_idx += 1
        worksheet.write(row_idx, 0, f'Ditarik pada: {waktu_sekarang}', date_format)
        row_idx += 1
        worksheet.write(row_idx, 0, '* CATATAN: Dokumen ini adalah hasil percobaan (draft) dan belum disimpan ke sistem resmi.', warning_format)
        
        worksheet.set_column('B:B', 20)
        worksheet.set_column('C:E', 18)
        worksheet.set_column('F:G', 15)
        
        for col_num, value in enumerate(df_export.columns.insert(0, 'No')):
            worksheet.write(5 + offset, col_num, value, header_format)
            
        for row_num in range(len(df_export)):
            worksheet.write(row_num + 6 + offset, 0, row_num + 1, cell_format)
            for c in range(len(df_export.columns)):
                val = df_export.iloc[row_num, c]
                if pd.isna(val) or val is None or str(val).strip() == "" or str(val).strip().lower() == "nan":
                    val_export = "-"
                else:
                    if c in [1, 2, 3]: 
                        try:
                            vf = float(val)
                            val_export = int(vf) if vf.is_integer() else vf
                        except Exception:
                            val_export = str(val)
                    else:
                        val_export = str(val)
                worksheet.write(row_num + 6 + offset, c + 1, val_export, cell_format)
                
    return output.getvalue()

def generate_pdf(df, page_title_val, thn_text, k_val, sil_score, filter_teks):
    if FPDF is None:
        return None
        
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    
    df_export = df[['Kecamatan', 'Total_Luas_Lahan', 'Produktivitas', 'Ketinggian_mdpl', 'Klaster', 'Status']].copy()
    df_export['Klaster'] = 'Klaster ' + df_export['Klaster'].astype(str)
    
    class PDF(FPDF):
        def header(self):
            self.set_font('Arial', 'B', 13)
            self.set_text_color(15, 23, 42)
            self.cell(0, 6, 'DRAFT SEMENTARA: HASIL SIMULASI ZONASI KECAMATAN', ln=1, align='L')
            
            if filter_teks:
                self.set_font('Arial', 'I', 11)
                self.set_text_color(3, 105, 161) # Biru elegan
                self.cell(0, 6, filter_teks, ln=1, align='L')
                self.ln(2)
            else:
                self.ln(1)
            
            self.set_font('Arial', 'B', 10)
            self.set_text_color(15, 23, 42)
            self.cell(0, 6, f'Parameter: Basis Data {thn_text}   |   Model k={k_val}   |   Silhouette Score: {sil_score:.3f}', ln=1, align='L')
            
            self.set_font('Arial', 'I', 9)
            self.set_text_color(100, 116, 139) 
            self.cell(0, 5, f'Ditarik pada: {waktu_sekarang}', ln=1, align='L')
            self.set_text_color(220, 38, 38) 
            self.cell(0, 5, '* CATATAN: Dokumen ini adalah hasil percobaan (draft) dan belum disimpan ke sistem resmi.', ln=1, align='L')
            self.ln(6)
            
    pdf = PDF(orientation='L', unit='mm', format='A4')
    pdf.add_page()
    pdf.set_fill_color(248, 250, 252) 
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", 'B', 9)
    
    columns = ['No', 'Kecamatan', 'Luas Lahan (Ha)', 'Indeks Produktivitas', 'Ketinggian (mdpl)', 'Klaster', 'Status']
    col_widths = [10, 50, 40, 45, 35, 30, 45] 
    
    total_width = sum(col_widths)
    margin_left = (297 - total_width) / 2
    pdf.set_x(margin_left)
    
    for i, col in enumerate(columns):
        pdf.cell(col_widths[i], 8, col, border=1, fill=True, align='C')
    pdf.ln()
    
    pdf.set_font("Arial", '', 9)
    
    def get_pdf_val(val, is_numeric=False):
        if pd.isna(val) or str(val).strip() in ["", "nan"]: return "-"
        if is_numeric:
            try:
                vf = float(val)
                if vf.is_integer(): return f"{int(vf):,}".replace(",", ".")
                else: return f"{vf:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
            except: return str(val)
        return str(val)

    for i, row in df_export.reset_index(drop=True).iterrows():
        pdf.set_x(margin_left) 
        pdf.cell(col_widths[0], 8, str(i+1), border=1, align='C')
        pdf.cell(col_widths[1], 8, str(row['Kecamatan']), border=1)
        pdf.cell(col_widths[2], 8, get_pdf_val(row['Total_Luas_Lahan'], True), border=1, align='R')
        pdf.cell(col_widths[3], 8, get_pdf_val(row['Produktivitas'], True), border=1, align='R')
        pdf.cell(col_widths[4], 8, get_pdf_val(row['Ketinggian_mdpl'], True), border=1, align='C')
        pdf.cell(col_widths[5], 8, str(row['Klaster']), border=1, align='C')
        status = "Pusat Klaster" if row['Status'] != 'Anggota' else "Anggota"
        pdf.cell(col_widths[6], 8, status, border=1, align='C')
        pdf.ln()
        
    pdf_out = pdf.output(dest='S')
    return pdf_out.encode('latin-1') if isinstance(pdf_out, str) else bytes(pdf_out)

# ==========================================
# INISIALISASI SESSION STATE
# ==========================================
if 'is_processed' not in st.session_state:
    st.session_state.is_processed = False
if 'clustering_result' not in st.session_state:
    st.session_state.clustering_result = None

def reset_process():
    st.session_state.is_processed = False
    st.session_state.clustering_result = None
    st.session_state.k_selector = "Auto (Cari yang Terbaik)"

# =====================================================================
# FUNGSI K-MEDOIDS
# =====================================================================
def pam_build(dist_matrix, k):
    medoids = [int(np.argmin(dist_matrix.sum(axis=1)))]
    n = dist_matrix.shape[0]
    while len(medoids) < k:
        d_near = np.min(dist_matrix[:, medoids], axis=1)
        best_gain, best_c = -1, None
        for c in range(n):
            if c in medoids:
                continue
            gain = np.maximum(d_near - dist_matrix[:, c], 0).sum()
            if gain > best_gain:
                best_gain, best_c = gain, c
        medoids.append(best_c)
    return np.array(medoids)

def pam_kmedoids_pure(X, k, max_iter=100):
    # 1. Hitung matriks jarak antar semua kecamatan
    dist_matrix = euclidean_distances(X)
    n = X.shape[0]
    
    # 2. Inisialisasi titik awal dengan tahap BUILD (deterministik)
    medoids = pam_build(dist_matrix, k)
    
    # 3. Tahap SWAP (Pertukaran untuk mencari Total Jarak Terkecil)
    for _ in range(max_iter):
        total_cost = np.sum(np.min(dist_matrix[:, medoids], axis=1))
        best_swap = None
        best_cost = total_cost
        
        for m_idx, m in enumerate(medoids):
            for o in range(n):
                if o not in medoids:
                    # Tukar pusat klaster dengan kecamatan lain
                    temp_medoids = medoids.copy()
                    temp_medoids[m_idx] = o
                    temp_cost = np.sum(np.min(dist_matrix[:, temp_medoids], axis=1))
                    
                    # Jika menemukan jarak yang lebih pendek (lebih optimal)
                    if temp_cost < best_cost:
                        best_cost = temp_cost
                        best_swap = (m_idx, o)
        
        if best_swap is None:
            break # Jika tidak ada lagi yang lebih kecil, iterasi berhenti 
        else:
            medoids[best_swap[0]] = best_swap[1] # Update pusat klaster
            
    # 4. Kembalikan hasil pelabelan dan pusat klaster
    labels = np.argmin(dist_matrix[:, medoids], axis=1)
    clusters = [np.where(labels == i)[0].tolist() for i in range(k)]
    
    return labels, medoids, clusters

# Perhitungan K-Medoids
def run_kmedoids_process(k_option, valid_years_list):
    current_k = st.session_state.get('k_selector', k_option)

    # 1. VALIDASI TAHUN
    if not valid_years_list:
        st.error("Tidak ada data tahun yang valid untuk diproses! Lengkapi data terlebih dahulu.")
        return

    # 2. AMBIL DAN AGREGASI DATA DARI DATABASE
    try:
        conn = st.connection("mysql", type="sql")
        
        format_strings = ', '.join([f':y{i}' for i in range(len(valid_years_list))])
        params = {f'y{i}': year for i, year in enumerate(valid_years_list)}
        
        query_data = f"""
            WITH ProdPerKomoditas AS (
                -- 1. Hitung produktivitas asli per kecamatan per komoditas
                SELECT 
                    kecamatan_id, 
                    komoditas_id,
                    (SUM(jumlah_produksi) / NULLIF(SUM(luas_panen), 0)) AS prod_asli
                FROM tb_data_panen
                WHERE is_banned = 0 
                  AND tahun IN ({format_strings})
                GROUP BY kecamatan_id, komoditas_id
                HAVING prod_asli IS NOT NULL
            ),
            MaxProdKomoditas AS (
                -- 2. Cari produktivitas TERTINGGI untuk setiap komoditas di seluruh kabupaten
                SELECT 
                    komoditas_id, 
                    MAX(prod_asli) as max_prod
                FROM ProdPerKomoditas
                GROUP BY komoditas_id
            ),
            SkorProduktivitas AS (
                -- 3. Hitung SKOR (0-1) dengan membagi prod_asli dengan max_prod komoditas tersebut
                -- Lalu ambil rata-rata skor dari seluruh komoditas yang ditanam kecamatan tersebut
                SELECT 
                    p.kecamatan_id,
                    AVG(p.prod_asli / NULLIF(m.max_prod, 0)) AS skor_produktivitas_agregat
                FROM ProdPerKomoditas p
                JOIN MaxProdKomoditas m ON p.komoditas_id = m.komoditas_id
                GROUP BY p.kecamatan_id
            )
            
            -- 4. Gabungkan kembali dengan data Lahan dan Ketinggian
            SELECT 
                k.id AS kecamatan_id,
                k.nama AS Kecamatan,
                l.avg_luas AS Total_Luas_Lahan,
                sp.skor_produktivitas_agregat AS Produktivitas,   
                k.ketinggian_mdpl AS Ketinggian_mdpl
            FROM tb_kecamatan k
            LEFT JOIN (                                          
                SELECT kecamatan_id, 
                    AVG(sawah_irigasi + sawah_tadah_hujan + bksawah_tegalan_ladang) AS avg_luas
                FROM tb_luas_lahan
                WHERE is_banned = 0 AND tahun IN ({format_strings})
                GROUP BY kecamatan_id
            ) l ON k.id = l.kecamatan_id
            LEFT JOIN SkorProduktivitas sp ON k.id = sp.kecamatan_id
            WHERE k.is_banned = 0 AND k.ketinggian_mdpl IS NOT NULL
        """
                
        df_semua = conn.query(query_data, params=params, ttl=0)

        if df_semua.empty:
            st.error("Data kosong setelah diagregasi. Pastikan tabel lahan dan panen terisi dengan benar.")
            return

        kolom_fitur = ['Total_Luas_Lahan', 'Produktivitas', 'Ketinggian_mdpl']
        mask_lengkap = df_semua[kolom_fitur].notna().all(axis=1)

        kecamatan_dikeluarkan = df_semua.loc[~mask_lengkap, 'Kecamatan'].tolist()
        df_agregasi = df_semua[mask_lengkap].reset_index(drop=True)

        if len(df_agregasi) < 3:
            st.error("Jumlah kecamatan dengan data lengkap terlalu sedikit untuk diklasterkan.")
            return

    except Exception as e:
        st.error(f"Gagal mengambil data dari database: {e}")
        return

    # 3. STANDARISASI (Z-SCORE)
    variabel_fokus = ['Total_Luas_Lahan', 'Produktivitas', 'Ketinggian_mdpl']
    X_agregasi = df_agregasi[variabel_fokus]
    
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_agregasi)
    data_list = X_scaled.tolist()

    # 4. MENENTUKAN NILAI K
    if current_k == "Auto (Cari yang Terbaik)":
        k_range = range(2, min(8, len(df_agregasi))) 
    else:
        k_manual = int(current_k)
        
        if k_manual >= len(df_agregasi):
            k_manual = max(2, len(df_agregasi) - 1)
            
        k_range = [k_manual]

    best_k = 2
    best_sil_score = -1
    best_dbi_score = float('inf')
    best_clusters = None
    best_medoids_idx = None

    # 5. ITERASI K-MEDOIDS ALGORITHM (MENGGUNAKAN PAM)
    for k in k_range:
        labels, medoids_idx, clusters = pam_kmedoids_pure(X_scaled, k)
        
        # Evaluasi dengan Silhouette dan DBI
        if 1 < k < len(data_list):
            sil_score = silhouette_score(X_scaled, labels)
            davies_score = davies_bouldin_score(X_scaled, labels)
        else:
            sil_score = 0
            davies_score = 0

        if sil_score > best_sil_score or (len(k_range) == 1):
            best_sil_score = sil_score
            best_dbi_score = davies_score
            best_k = k
            best_clusters = clusters
            best_medoids_idx = medoids_idx

    # 6. PELABELAN & PENYIMPANAN KE SESSION STATE 
    labels_temp = np.zeros(len(df_agregasi), dtype=int)
    for cluster_id, cluster_indices in enumerate(best_clusters):
        for index in cluster_indices:
            labels_temp[index] = cluster_id

    df_agregasi['Klaster_Temp'] = labels_temp
    
    # B. PROSES PROFILING: Hitung rata-rata Produktivitas DAN Luas Lahan tiap klaster sementara
    ranking_df = df_agregasi.groupby('Klaster_Temp')[['Produktivitas', 'Total_Luas_Lahan']].mean().reset_index()
    
    # C. Urutkan Prioritas 1: Produktivitas (Tertinggi). Prioritas 2 (Jika Seri): Luas Lahan (Tertinggi)
    ranking_df = ranking_df.sort_values(by=['Produktivitas', 'Total_Luas_Lahan'], ascending=[False, False]).reset_index(drop=True)
    
    # D. Urutan pertama pasti jadi Klaster 1, dst.
    ranking_df['Klaster_Final'] = ranking_df.index + 1
    
    mapping_dict = dict(zip(ranking_df['Klaster_Temp'], ranking_df['Klaster_Final']))
    
    # E. Terapkan nama klaster ke data utama
    df_agregasi['Klaster'] = df_agregasi['Klaster_Temp'].map(mapping_dict)
    df_agregasi = df_agregasi.drop(columns=['Klaster_Temp']) # Buang kolom sementara
    
    # F. Penentuan Status Medoid (Pusat Klaster)
    df_agregasi['Status'] = 'Anggota'
    medoid_names = []
    
    for medoid_idx in best_medoids_idx:
        df_agregasi.loc[medoid_idx, 'Status'] = 'PUSAT KLASTER (MEDOID)'
        medoid_names.append(df_agregasi.loc[medoid_idx, 'Kecamatan'])

    df_agregasi['Luas_Lahan_Scaled'] = X_scaled[:, 0]
    df_agregasi['Produktivitas_Scaled'] = X_scaled[:, 1]
    df_agregasi['Ketinggian_Scaled'] = X_scaled[:, 2]

    st.session_state.clustering_result = {
        'df': df_agregasi.sort_values(by=['Klaster', 'Status', 'Produktivitas', 'Total_Luas_Lahan'], ascending=[True, False, False, False]).reset_index(drop=True),
        'best_k': best_k,
        'sil_score': best_sil_score,
        'dbi_score': best_dbi_score,
        'medoids': ", ".join(medoid_names),
        'excluded': kecamatan_dikeluarkan      
    }
    
    st.session_state.is_processed = True
    
    # --- Notifikasi ---
    if current_k == "Auto (Cari yang Terbaik)":
        st.session_state.notif_toast = {
            "pesan": f"Pencarian otomatis selesai! Sistem menggunakan {best_k} Klaster.", 
            "icon": ":material/auto_awesome:"
        }
    else:
        st.session_state.notif_toast = {
            "pesan": "Simulasi K-Medoids berhasil diperbarui!", 
            "icon": ":material/check_circle:"
        }
    # -----------------------------------------------------

    st.session_state.k_selector = str(best_k)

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
<div class="welcome-subtitle">Lakukan pengelompokan wilayah kecamatan berdasarkan karakteristik dan potensi pertanian menggunakan algoritma K-Medoids.</div>
    </div>
</div>
""", unsafe_allow_html=True)

# --- Notification ---
if "notif_toast" in st.session_state:
    st.toast(st.session_state.notif_toast["pesan"], icon=st.session_state.notif_toast["icon"])
    del st.session_state.notif_toast


# ==========================================
# STATUS DATA
# ==========================================
jml_kec = 0
jml_kom = 0
all_years = []
valid_years = []
skipped_years = []

try:
    conn = st.connection("mysql", type="sql")
    with conn.session as s:
        jml_kec = s.execute(text("SELECT COUNT(id) FROM tb_kecamatan WHERE is_banned=0 AND ketinggian_mdpl IS NOT NULL")).scalar() or 0
        jml_kom = s.execute(text("SELECT COUNT(id) FROM tb_komoditas WHERE is_banned=0")).scalar() or 0
        
        all_years_rows = s.execute(text("""
            SELECT DISTINCT p.tahun 
            FROM tb_periode_panen p
            INNER JOIN tb_luas_lahan l ON p.tahun = l.tahun
            WHERE p.is_banned = 0 AND l.is_banned = 0
            ORDER BY p.tahun ASC
        """)).fetchall()
        
        all_years = [r[0] for r in all_years_rows]
        
        target_panen = jml_kec * jml_kom
        target_lahan = jml_kec
        
        if target_panen > 0 and target_lahan > 0:
            for thn in all_years:
                panen_count = s.execute(text("""
                    SELECT COUNT(id) FROM tb_data_panen 
                    WHERE tahun = :thn 
                    AND is_banned = 0
                    AND luas_panen IS NOT NULL 
                    AND jumlah_produksi IS NOT NULL
                    AND kecamatan_id IN (SELECT id FROM tb_kecamatan WHERE is_banned = 0 AND ketinggian_mdpl IS NOT NULL)
                    AND komoditas_id IN (SELECT id FROM tb_komoditas WHERE is_banned = 0)
                """), {"thn": thn}).scalar() or 0
                
                lahan_count = s.execute(text("""
                    SELECT COUNT(id) FROM tb_luas_lahan 
                    WHERE tahun = :thn 
                    AND is_banned = 0
                    AND sawah_irigasi IS NOT NULL 
                    AND sawah_tadah_hujan IS NOT NULL 
                    AND bksawah_tegalan_ladang IS NOT NULL
                    AND kecamatan_id IN (SELECT id FROM tb_kecamatan WHERE is_banned = 0 AND ketinggian_mdpl IS NOT NULL)
                """), {"thn": thn}).scalar() or 0
                
                if panen_count == target_panen and lahan_count == target_lahan:
                    valid_years.append(thn)
except Exception as e:
    pass

# --- Format Teks Rentang Tahun (Mencegah "2025 - 2025") ---
if all_years:
    jml_valid = len(valid_years)
    skipped_years = [y for y in all_years if y not in valid_years]

    if not valid_years:
        thn_text = "-"
    elif len(valid_years) == 1:
        thn_text = str(valid_years[0])
    elif len(valid_years) <= 3:
        thn_text = ", ".join(map(str, valid_years))
    else:
        thn_text = f"{min(valid_years)} - {max(valid_years)}"
else:
    thn_text = "-"
    jml_valid = 0
    skipped_years = []

# --- Penentuan Variabel Kondisi Berdasarkan Validitas Data ---
if jml_valid > 0 and len(skipped_years) == 0:
    card_bg = "#f0fdf4"; card_border = "#a7f3d0"; divider_color = "#a7f3d0"; title_color = "#065f46" 
    icon_name = "check"; icon_bg = "#059669"; icon_border = "#d1fae5"
    status_title = "Status Kesiapan Data"
    status_desc = "Data siap digunakan. Seluruh catatan pada periode ini sudah terisi penuh. Sistem siap memproses pengelompokan wilayah dengan hasil yang optimal."
    stat1_val = thn_text
    stat1_sub = f"({jml_valid} Tahun)"
    stat3_val = "Tidak Ada"
    stat3_sub = "(Valid)"

elif jml_valid > 0 and len(skipped_years) > 0:
    if len(skipped_years) <= 3:
        skipped_str = ", ".join(map(str, skipped_years))
    else:
        skipped_str = f"{', '.join(map(str, skipped_years[:2]))}, dan {len(skipped_years) - 2} tahun lainnya"

    card_bg = "#fffbeb"; card_border = "#fde68a"; divider_color = "#fde68a"; title_color = "#92400e" 
    icon_name = "warning"; icon_bg = "#d97706"; icon_border = "#fef3c7"
    status_title = "Status Kesiapan Data"
    
    status_desc = f"Sistem melakukan penyesuaian otomatis. Data pada tahun <b>{skipped_str}</b> belum terisi penuh untuk semua kecamatan. Sistem hanya akan memproses rata-rata dari tahun yang datanya sudah lengkap."
    
    stat1_val = thn_text
    stat1_sub = f"(Hanya {jml_valid} Tahun Valid)"
    stat3_val = f"{len(skipped_years)} Tahun Dilewati"
    stat3_sub = "(Diabaikan)"

else:
    card_bg = "#fef2f2"; card_border = "#fecaca"; divider_color = "#fecaca"; title_color = "#991b1b" 
    icon_name = "error"; icon_bg = "#dc2626"; icon_border = "#fee2e2"
    status_title = "Data Belum Siap"
    status_desc = "Sistem belum mendeteksi satupun tahun yang datanya terisi lengkap di semua kecamatan. Silakan lengkapi data lahan dan panen terlebih dahulu agar dapat diproses."
    
    if valid_years:
        stat1_val = thn_text
    else:
        stat1_val = "-"
        
    stat1_sub = "(0 Tahun Valid)"
    stat3_val = "Semua Tahun"
    stat3_sub = "(Tidak Valid)"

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
            <div class="stat-title">Status Data</div>
            <div class="stat-value">{stat3_val}</div>
            <div class="stat-sub">{stat3_sub}</div>
        </div>
        <div class="status-stat">
            <span class="material-symbols-rounded stat-icon" style="color: {icon_bg};">location_on</span>
            <div class="stat-title">Dievaluasi Untuk</div>
            <div class="stat-value">{jml_kec} Kecamatan</div>
            <div class="stat-sub">(Seluruh Wilayah)</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# KONFIGURASI PARAMETER
# ==========================================
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Konfigurasi Parameter</div>', unsafe_allow_html=True)
    
    c1, c_spacer, c2, c3 = st.columns([2, 2.5, 1.2, 1.8], vertical_alignment="bottom")
    
    if not st.session_state.is_processed:
        k_options = ["Auto (Cari yang Terbaik)"]
        is_disabled = True 
        info_html = """
        <div class="info-box-kmedoids">
            <span class="material-symbols-rounded icon-bulb">lightbulb</span>
            <div>
                Sistem akan secara otomatis mencari jumlah cluster (k) dengan Silhouette Score terbaik.<br>
                Anda juga dapat memilih jumlah cluster secara manual sesuai kebutuhan.
            </div>
        </div>
        """
    else:
        if st.session_state.clustering_result is not None:
            jumlah_baris_data = len(st.session_state.clustering_result['df'])
        else:
            jumlah_baris_data = jml_kec 
            
        max_k = min(10, jumlah_baris_data - 1) if jumlah_baris_data > 2 else 2
        
        k_options = ["Auto (Cari yang Terbaik)"]
        if max_k >= 2:
            k_options.extend([str(i) for i in range(2, max_k + 1)])
            
        is_disabled = False 
        info_html = """
        <div class="info-box-kmedoids">
            <span class="material-symbols-rounded icon-bulb">info</span>
            Algoritma akan membagi wilayah kecamatan berdasarkan tingkat kemiripan pada 3 faktor: Total Luas Lahan, Produktivitas Panen, dan Ketinggian Wilayah (mdpl).
        </div>
        """
    
    with c1:
        default_k_index = 0
        if st.session_state.get('is_processed') and st.session_state.get('clustering_result'):
            saved_k = str(st.session_state.clustering_result.get('best_k'))
            if saved_k in k_options:
                default_k_index = k_options.index(saved_k)

        k_val = st.selectbox(
            "Jumlah Klaster (k)", 
            options=k_options, 
            index=default_k_index, 
            disabled=is_disabled, 
            key="k_selector"
        )
        
    with c_spacer:
        st.markdown('<span class="spacer-marker"></span>', unsafe_allow_html=True)
        
    with c2:
        st.markdown('<span class="btn-outline-marker"></span>', unsafe_allow_html=True)
        st.button("Reset", icon=":material/refresh:", use_container_width=True, on_click=reset_process)
        
    with c3:
        st.markdown('<span class="btn-run-marker"></span>', unsafe_allow_html=True)
        st.button("Jalankan K-Medoids", type="primary", icon=":material/play_arrow:", use_container_width=True, 
                  disabled=(jml_valid == 0), 
                  on_click=run_kmedoids_process, args=(st.session_state.get('k_selector', "Auto (Cari yang Terbaik)"), valid_years))

    st.markdown(info_html, unsafe_allow_html=True)


# ------------------------------------------
# CONDITIONAL RENDERING (Tampil jika sudah diproses)
# ------------------------------------------
if st.session_state.is_processed and st.session_state.clustering_result is not None:
    
    res = st.session_state.clustering_result
    df_hasil = res['df']

    if res.get('excluded'):
        st.warning(
            f"{len(res['excluded'])} kecamatan tidak diikutkan karena data lahan atau produktivitas kosong: "
            f"{', '.join(res['excluded'])}"
        )

    # ==========================================
    # RINGKASAN EVALUASI
    # ==========================================
    with st.container():
        st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title">Ringkasan Evaluasi</div>', unsafe_allow_html=True)
        m1, m2, m3, m4 = st.columns(4)

        m1.markdown(f"""
        <div class="metric-card card-green">
            <div class="metric-icon"><span class="material-symbols-rounded">pie_chart</span></div>
            <div class="metric-content">
                <div class="metric-title">Silhouette Score</div>
                <div class="metric-value">{res['sil_score']:.3f}</div>
                <div class="metric-desc">Optimal k = {res['best_k']}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        m2.markdown(f"""
        <div class="metric-card card-blue">
            <div class="metric-icon"><span class="material-symbols-rounded">analytics</span></div>
            <div class="metric-content">
                <div class="metric-title">Davies-Bouldin Index</div>
                <div class="metric-value">{res['dbi_score']:.3f}</div>
                <div class="metric-desc">Semakin kecil semakin baik</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        m3.markdown(f"""
        <div class="metric-card card-orange">
            <div class="metric-icon"><span class="material-symbols-rounded">star</span></div>
            <div class="metric-content">
                <div class="metric-title">Medoid Terpilih</div>
                <div class="metric-value text-sm">{res['medoids']}</div>
                <div class="metric-desc">{res['best_k']} titik pusat klaster</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        cluster_counts = df_hasil['Klaster'].value_counts()
        dominant_cluster_id = cluster_counts.idxmax()
        dominant_count = cluster_counts.max()
        total_kecamatan = len(df_hasil)
        dominant_percentage = (dominant_count / total_kecamatan) * 100

        m4.markdown(f"""
        <div class="metric-card card-teal">
            <div class="metric-icon"><span class="material-symbols-rounded">donut_large</span></div>
            <div class="metric-content">
                <div class="metric-title">Distribusi Dominan</div>
                <div class="metric-value">Klaster {dominant_cluster_id} <span class="metric-value-sub">({dominant_count} Kec)</span></div>
                <div class="metric-desc">{dominant_percentage:.0f}% dari total wilayah</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # ------------------------------------------
    # LOG PROSES ALGORITMA
    # ------------------------------------------
    with st.expander("Klik di sini untuk melihat log detail proses algoritma"):
        st.markdown('<div class="section-title">Detail Proses Algoritma</div>', unsafe_allow_html=True)
        
        st.markdown("""
        <div class="horizontal-stepper-container">
            <div class="horizontal-stepper">
                <div class="step-item">
                    <div class="step-circle">1</div>
                    <div class="step-content">
                        <div class="step-title">Agregasi Data</div>
                        <div class="step-desc">Ekstraksi luas lahan & perhitungan Indeks Produktivitas</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">2</div>
                    <div class="step-content">
                        <div class="step-title">Standarisasi</div>
                        <div class="step-desc">Normalisasi skala data (Z-Score)</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">3</div>
                    <div class="step-content">
                        <div class="step-title">Inisialisasi Medoid</div>
                        <div class="step-desc">Penentuan titik pusat awal</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">4</div>
                    <div class="step-content">
                        <div class="step-title">Iterasi K-Medoids</div>
                        <div class="step-desc">Optimasi jarak ke pusat klaster</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">5</div>
                    <div class="step-content">
                        <div class="step-title">Pemeringkatan Klaster</div>
                        <div class="step-desc">Pengurutan klaster dari tertinggi</div>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-circle">6</div>
                    <div class="step-content">
                        <div class="step-title">Evaluasi Model</div>
                        <div class="step-desc">Pengujian Silhouette & DBI</div>
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)


    # ==========================================
    # VISUALISASI HASIL KLASTERISASI
    # ==========================================
    with st.container():
        st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title">Visualisasi Distribusi Karakteristik</div>', unsafe_allow_html=True)
        
        axis_mapping = {
            "Luas Lahan": ("Total_Luas_Lahan", "Luas_Lahan_Scaled"),
            "Produktivitas": ("Produktivitas", "Produktivitas_Scaled"),
            "Ketinggian": ("Ketinggian_mdpl", "Ketinggian_Scaled")
        }

        t1, t2, t3 = st.columns([1.5, 1.5, 4], vertical_alignment="bottom")
        with t1:
            x_axis = st.selectbox("Pilih Indikator Sumbu X", ["Luas Lahan", "Produktivitas", "Ketinggian"])
            st.markdown('<span class="vis-row-1-marker" style="display:none;"></span>', unsafe_allow_html=True)
        with t2:
            y_axis = st.selectbox("Pilih Indikator Sumbu Y", ["Produktivitas", "Luas Lahan", "Ketinggian"])
        with t3:
            legend_html = '<div class="custom-legend-container">'
            
            colors = [
                '#ef4444', # Klaster 1 (Merah)
                '#3b82f6', # Klaster 2 (Biru)
                '#10b981', # Klaster 3 (Hijau)
                '#f59e0b', # Klaster 4 (Kuning)
                '#8b5cf6', # Klaster 5 (Ungu)
                '#14b8a6', # Klaster 6 (Teal)
                '#f97316', # Klaster 7 (Oranye)
                '#ec4899', # Klaster 8 (Pink)
                '#0ea5e9', # Klaster 9 (Biru Langit)
                '#64748b'  # Klaster 10 (Abu-abu Biru)
            ]
            
            for i in range(1, res['best_k'] + 1):
                c = colors[(i-1) % len(colors)]
                legend_html += f'<div class="legend-item"><span class="dot" style="background-color:{c};"></span> Klaster {i}</div>'
            legend_html += '<div class="legend-item"><span class="material-symbols-rounded icon-star">star</span> Pusat Klaster</div></div>'
            st.markdown(legend_html, unsafe_allow_html=True)

        v1, v2 = st.columns([1.5, 1])
        
        minimal_config = {
            'displayModeBar': True, 
            'displaylogo': False, 
            'modeBarButtonsToRemove': ['zoom2d', 'pan2d', 'select2d', 'lasso2d', 'zoomIn2d', 'zoomOut2d', 'autoScale2d', 'resetScale2d'],
            'toImageButtonOptions': {
                'format': 'png', 
                'filename': 'Visualisasi_Zonasi',
                'height': 600,
                'width': 1000,
                'scale': 2 
            }
        }
        
        with v1:
            st.markdown('<span class="vis-row-2-marker" style="display:none;"></span>', unsafe_allow_html=True)
            st.markdown(f'<div class="chart-title">Distribusi Wilayah: {x_axis} vs {y_axis}</div>', unsafe_allow_html=True)
            
            x_col = axis_mapping[x_axis][1]
            y_col = axis_mapping[y_axis][1]
            
            df_plot = df_hasil.copy()
            df_plot['Nama Klaster'] = 'Klaster ' + df_plot['Klaster'].astype(str)
            df_plot['Lahan (Ha)'] = df_plot['Total_Luas_Lahan'].apply(lambda x: f"{x:,.2f}")
            df_plot['Indeks Prod'] = df_plot['Produktivitas'].apply(lambda x: f"{x:,.2f}")
            df_plot['Tinggi (mdpl)'] = df_plot['Ketinggian_mdpl'].apply(lambda x: f"{x:,.2f}")
            
            color_discrete_map = {f'Klaster {i+1}': colors[i % len(colors)] for i in range(res['best_k'])}

            fig_scatter = px.scatter(
                df_plot, x=x_col, y=y_col, color='Nama Klaster', text='Kecamatan',
                hover_data={
                    x_col: False, y_col: False, 'Nama Klaster': False,
                    'Lahan (Ha)': True, 'Indeks Prod': True, 'Tinggi (mdpl)': True
                },
                color_discrete_map=color_discrete_map, height=450
            )
            
            df_medoids = df_plot[df_plot['Status'] == 'PUSAT KLASTER (MEDOID)']
            fig_scatter.add_trace(go.Scatter(
                x=df_medoids[x_col], y=df_medoids[y_col], mode='markers', 
                marker=dict(symbol='star', size=16, color='#0f172a'), 
                name='Pusat Klaster', showlegend=False,
                hoverinfo='text', text=df_medoids['Kecamatan'] + ' (Pusat Klaster)'
            ))

            fig_scatter.add_hline(y=0, line_dash="dash", line_color="#cbd5e1", line_width=2)
            fig_scatter.add_vline(x=0, line_dash="dash", line_color="#cbd5e1", line_width=2)

            fig_scatter.update_traces(textposition='top center')
            fig_scatter.update_layout(
                margin=dict(l=20, r=20, t=20, b=20), 
                showlegend=False, plot_bgcolor='white',
                hoverlabel=dict(bgcolor="white", font_size=13, font_family="Arial")
            )
            
            fig_scatter.update_xaxes(title_text=f"← Di Bawah Rata-rata   |   {x_axis}   |   Di Atas Rata-rata →", showgrid=True, gridwidth=1, gridcolor='#f8fafc', zeroline=False)
            fig_scatter.update_yaxes(title_text=f"← Di Bawah Rata-rata   |   {y_axis}   |   Di Atas Rata-rata →", showgrid=True, gridwidth=1, gridcolor='#f8fafc', zeroline=False)
            
            st.plotly_chart(fig_scatter, use_container_width=True, config=minimal_config)
            
        with v2:
            st.markdown('<div class="chart-title">Populasi per Klaster</div>', unsafe_allow_html=True)
            
            df_bar = df_plot['Nama Klaster'].value_counts().reset_index()
            df_bar.columns = ['Klaster', 'Jumlah']
            df_bar = df_bar.sort_values(by='Klaster')

            fig_bar = px.bar(df_bar, x='Klaster', y='Jumlah', text='Jumlah', height=450, color='Klaster', color_discrete_map=color_discrete_map)
            fig_bar.update_layout(margin=dict(l=20, r=20, t=20, b=20), plot_bgcolor='white', yaxis_title="Jumlah Kecamatan", xaxis_title="", showlegend=False)
            fig_bar.update_traces(textposition='outside', marker_line_width=0)
            fig_bar.update_yaxes(showgrid=True, gridwidth=1, gridcolor='#f8fafc', range=[0, df_bar['Jumlah'].max() * 1.25])
            
            st.plotly_chart(fig_bar, use_container_width=True, config=minimal_config)

        st.markdown("""
        <div class="chart-footer-note">
            <span><b class="note-bold">Garis Putus (0):</b> Batas rata-rata kabupaten</span>
            <span class="note-item">
                <b class="note-bold note-item-inner">
                    Titik Bintang (<span class="material-symbols-rounded note-icon">star</span>):
                </b> Pusat Klaster (Kecamatan Acuan)
            </span>
        </div>
        """, unsafe_allow_html=True)

    # ==========================================
    # HASIL ZONASI KECAMATAN
    # ==========================================
    if "expanded_row" not in st.session_state:
        st.session_state.expanded_row = None

    with st.container():
        st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
        st.markdown('<div class="section-title">Hasil Zonasi Kecamatan</div>', unsafe_allow_html=True)
        
        c_search, c_filter, c_spacer, c_save, c_exp = st.columns([2.5, 1.5, 0.5, 1.6, 1.2], vertical_alignment="bottom")
        
        with c_search:
            try:
                search_query = st_keyup("", placeholder="Cari kecamatan...", label_visibility="collapsed", key="search_zonasi")
            except NameError:
                search_query = st.text_input("", placeholder="Cari kecamatan... (Tekan Enter)", label_visibility="collapsed", key="search_zonasi")
            
        with c_filter:
            pilihan_cluster = ["Semua Cluster"] + [f"Klaster {i+1}" for i in range(res['best_k'])]
            filter_cluster = st.selectbox("Filter Cluster", pilihan_cluster, label_visibility="collapsed")
            
        df_filtered = df_hasil.copy()
        if filter_cluster != "Semua Cluster":
            c_num = int(filter_cluster.split(" ")[1])
            df_filtered = df_filtered[df_filtered['Klaster'] == c_num]
            
        if search_query:
            df_filtered = df_filtered[df_filtered['Kecamatan'].str.contains(search_query, case=False, na=False)]

        with c_spacer:
            st.markdown('<span class="spacer-marker"></span>', unsafe_allow_html=True)
            
        with c_save:
            st.markdown('<span class="btn-save-marker"></span>', unsafe_allow_html=True)
            
            sim_signature = f"{thn_text}_{res['best_k']}_{res['sil_score']:.4f}"
            is_already_saved_in_ui = (st.session_state.get('saved_sim_signature') == sim_signature)
            
            if st.button("Simpan Simulasi", type="primary", icon=":material/save:", use_container_width=True, disabled=is_already_saved_in_ui):
                try:
                    conn = st.connection("mysql", type="sql")
                    with conn.session as s:
                        cek_duplikat = text("""
                            SELECT id FROM tb_simulasi_zonasi 
                            WHERE tahun_basis_data = :thn 
                                AND jumlah_k = :k 
                                AND ROUND(silhouette_score, 4) = ROUND(:sil, 4)
                                AND status_persetujuan IN ('Draft', 'Menunggu', 'Disetujui')
                                AND is_banned = 0
                            LIMIT 1
                        """)
                        ada_duplikat = s.execute(cek_duplikat, {
                            "thn": thn_text,
                            "k": int(res['best_k']),
                            "sil": float(res['sil_score'])
                        }).fetchone()

                        if ada_duplikat:
                            st.session_state.saved_sim_signature = sim_signature
                            st.session_state.notif_toast = {
                                "pesan": "Dibatalkan: Simulasi identik sudah pernah disimpan di riwayat!", 
                                "icon": ":material/warning:"  
                            }
                            st.rerun()
                        else:
                            id_user = st.session_state.get('user_id', 1) 
                            
                            insert_simulasi = text("""
                                INSERT INTO tb_simulasi_zonasi 
                                (id_user_pengaju, tahun_basis_data, jumlah_k, silhouette_score, davies_bouldin_index, status_persetujuan, catatan_kabid, created_at, updated_at, is_banned) 
                                VALUES (:id_user, :thn, :k, :sil, :dbi, 'Draft', NULL, NOW(), NOW(), 0)
                            """)
                            
                            result_simulasi = s.execute(insert_simulasi, {
                                "id_user": id_user,
                                "thn": thn_text,
                                "k": int(res['best_k']),
                                "sil": float(res['sil_score']),
                                "dbi": float(res['dbi_score'])
                            })
                            
                            simulasi_id = result_simulasi.lastrowid
                            
                            insert_detail = text("""
                                INSERT INTO tb_detail_zonasi 
                                (simulasi_id, kecamatan_id, luas_lahan, produktivitas, ketinggian, nama_klaster, is_medoid, created_at, updated_at, is_banned) 
                                VALUES (:id_sim, :kec_id, :luas, :prod, :ket, :klaster, :is_med, NOW(), NOW(), 0)
                            """)
                            
                            for _, row_hasil in df_hasil.iterrows():
                                is_med = 1 if row_hasil['Status'] == 'PUSAT KLASTER (MEDOID)' else 0
                                nama_klaster = f"Klaster {row_hasil['Klaster']}"
                                
                                s.execute(insert_detail, {
                                    "id_sim": simulasi_id,
                                    "kec_id": int(row_hasil['kecamatan_id']),
                                    "luas": float(row_hasil['Total_Luas_Lahan']),
                                    "prod": float(row_hasil['Produktivitas']),
                                    "ket": float(row_hasil['Ketinggian_mdpl']),
                                    "klaster": nama_klaster,
                                    "is_med": is_med
                                })
                                
                            s.commit()
                            
                            st.session_state.saved_sim_signature = sim_signature
                            st.session_state.notif_toast = {
                                "pesan": "Hasil simulasi zonasi berhasil disimpan ke database!", 
                                "icon": ":material/check_circle:"
                            }
                            st.rerun()
                except Exception as e:
                    st.error(f"Gagal menyimpan data simulasi: {e}")
            
        with c_exp:
            st.markdown('<span class="btn-export-marker"></span>', unsafe_allow_html=True)
            if not df_filtered.empty:
                with st.popover("Export", icon=":material/download:", use_container_width=True):
                    st.markdown("<div class='export-format-label'>Pilih Format:</div>", unsafe_allow_html=True)
                    
                    filter_teks = ""
                    if filter_cluster != "Semua Cluster" and search_query:
                        filter_teks = f"(Menampilkan khusus {filter_cluster} dengan kata pencarian '{search_query}')"
                    elif filter_cluster != "Semua Cluster":
                        filter_teks = f"(Menampilkan khusus {filter_cluster})"
                    elif search_query:
                        filter_teks = f"(Menampilkan hasil pencarian untuk '{search_query}')"
                    
                    excel_data = generate_excel(df_filtered, page_title, thn_text, res['best_k'], res['sil_score'], filter_teks)
                    st.download_button(
                        label="Excel (.xlsx)", 
                        icon=":material/table:",
                        data=excel_data, 
                        file_name="Draft_Simulasi_Zonasi.xlsx", 
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                    
                    pdf_data = generate_pdf(df_filtered, page_title, thn_text, res['best_k'], res['sil_score'], filter_teks)
                    if pdf_data:
                        st.download_button(
                            label="PDF (.pdf)", 
                            icon=":material/picture_as_pdf:",
                            data=pdf_data, 
                            file_name="Draft_Simulasi_Zonasi.pdf", 
                            mime="application/pdf",
                            use_container_width=True
                        )
                    else:
                        st.caption("PDF gagal dimuat (Library FPDF belum diinstal).")
            else:
                st.button("Export", disabled=True, icon=":material/download:", use_container_width=True)
        
        # --- PAGINATION ---
        pageSize = 10  
        total_data_tampil = len(df_filtered)
        
        if total_data_tampil > 0:
            import math
            total_pages = math.ceil(total_data_tampil / pageSize)
            
            if "page_zonasi" not in st.session_state:
                st.session_state.page_zonasi = 1
            
            if st.session_state.page_zonasi > total_pages:
                st.session_state.page_zonasi = 1
                
            start_idx = (st.session_state.page_zonasi - 1) * pageSize
            end_idx = min(start_idx + pageSize, total_data_tampil)
            
            df_paged = df_filtered.reset_index(drop=True).iloc[start_idx:end_idx]
            nomor_urut = start_idx + 1
        else:
            df_paged = pd.DataFrame()
            total_pages = 1
            nomor_urut = 1

        # ------------------------------------------
        # STRUKTUR TABEL (HEADER & ISI)
        # ------------------------------------------
        with st.container():
            st.markdown('<span class="table-wrapper-marker" style="display:none;"></span>', unsafe_allow_html=True)
            
            hc_ratios = [0.4, 1.6, 1.2, 1.2, 1.2, 1.2, 1.5, 0.4]
            hc = st.columns(hc_ratios)
            
            hc[0].markdown("<div class='header-text center table-header-marker'>No.</div>", unsafe_allow_html=True)        
            hc[1].markdown("<div class='header-text'>Kecamatan</div>", unsafe_allow_html=True)
            hc[2].markdown("<div class='header-text center'>Luas Lahan (Ha)</div>", unsafe_allow_html=True)
            hc[3].markdown("<div class='header-text center'>Indeks Produktivitas</div>", unsafe_allow_html=True)
            hc[4].markdown("<div class='header-text center'>Ketinggian (mdpl)</div>", unsafe_allow_html=True)
            hc[5].markdown("<div class='header-text center'>Klaster</div>", unsafe_allow_html=True)
            hc[6].markdown("<div class='header-text center'>Status</div>", unsafe_allow_html=True)
            hc[7].markdown("<div class='header-text center'></div>", unsafe_allow_html=True) 
            
            if not df_paged.empty:
                jumlah_baris = len(df_paged)
                iterasi = 0 
                
                for i, row in df_paged.iterrows():
                    is_expanded = (st.session_state.expanded_row == row['Kecamatan'])
                    s_text_plain = "Pusat Klaster" if row['Status'] != 'Anggota' else "Anggota"

                    c = st.columns(hc_ratios)
                    kelas_akhir = "baris-terakhir" if iterasi == (jumlah_baris - 1) else ""
                    kelas_expanded = "row-expanded" if is_expanded else ""
                    
                    c[0].markdown(f"<div class='row-text center table-row-marker {kelas_akhir} {kelas_expanded}'>{nomor_urut}</div>", unsafe_allow_html=True)                
                    c[1].markdown(f"<div class='row-text bold'>{row['Kecamatan']}</div>", unsafe_allow_html=True)
                    c[2].markdown(f"<div class='row-text center'>{row['Total_Luas_Lahan']:,.2f}</div>", unsafe_allow_html=True)
                    c[3].markdown(f"<div class='row-text center'>{row['Produktivitas']:,.2f}</div>", unsafe_allow_html=True)
                    c[4].markdown(f"<div class='row-text center'>{row['Ketinggian_mdpl']}</div>", unsafe_allow_html=True)
                    c[5].markdown(f"<div class='row-text center'>Klaster {row['Klaster']}</div>", unsafe_allow_html=True)
                    c[6].markdown(f"<div class='row-text center'>{s_text_plain}</div>", unsafe_allow_html=True)
                    
                    with c[7]:
                        st.markdown('<span class="btn-expand-marker"></span>', unsafe_allow_html=True)
                        icon_arah = ":material/keyboard_arrow_up:" if is_expanded else ":material/keyboard_arrow_down:"
                        if st.button("", icon=icon_arah, key=f"exp_{row['Kecamatan']}"):
                            st.session_state.expanded_row = None if is_expanded else row['Kecamatan']
                            st.rerun()

                    if is_expanded:
                        with st.container():
                            st.markdown(f'<span class="mobile-action-marker {kelas_akhir}"></span>', unsafe_allow_html=True)
                            st.markdown(f"""
                            <div class="expanded-row-container">
                                <div class="expanded-row-item"><span>Luas Lahan:</span> <strong>{row['Total_Luas_Lahan']:,.2f} Ha</strong></div>
                                <div class="expanded-row-item"><span>Indeks Produktivitas:</span> <strong>{row['Produktivitas']:,.2f}</strong></div>
                                <div class="expanded-row-item"><span>Ketinggian:</span> <strong>{row['Ketinggian_mdpl']} mdpl</strong></div>
                                <div class="expanded-row-item"><span>Klaster:</span> <strong>Klaster {row['Klaster']}</strong></div>
                                <div class="expanded-row-item no-mb"><span>Status:</span> <strong>{s_text_plain}</strong></div>
                            </div>
                            """, unsafe_allow_html=True)
                            
                    iterasi += 1
                    nomor_urut += 1
            else:
                st.markdown("<div class='empty-filter-msg'>", unsafe_allow_html=True)
                if search_query:
                    st.info(f'Tidak ada data yang mengandung kata "{search_query}"')
                else:
                    st.info('Tidak ada data pada filter cluster ini.')
                st.markdown("</div>", unsafe_allow_html=True)
                
        # --- FOOTER & PAGINATION ---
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
                    if st.session_state.page_zonasi <= 2:
                        start_page = 1
                        end_page = 3
                    elif st.session_state.page_zonasi >= total_pages - 1:
                        start_page = total_pages - 2
                        end_page = total_pages
                    else:
                        start_page = st.session_state.page_zonasi - 1
                        end_page = st.session_state.page_zonasi + 1
                
                visible_pages = list(range(start_page, end_page + 1))
                total_columns = len(visible_pages) + 2
                
                p_cols = st.columns(total_columns)
                
                with p_cols[0]:
                    if st.button("", icon=":material/chevron_left:", key="prev_page", disabled=(st.session_state.page_zonasi == 1)):
                        st.session_state.page_zonasi -= 1
                        st.rerun()
                
                for idx, i in enumerate(visible_pages):
                    with p_cols[idx + 1]:
                        is_active = (i == st.session_state.page_zonasi)
                        btn_type = "primary" if is_active else "secondary"
                        if st.button(str(i), key=f"page_{i}", type=btn_type):
                            st.session_state.page_zonasi = i
                            st.rerun()
                            
                with p_cols[-1]:
                    if st.button("", icon=":material/chevron_right:", key="next_page", disabled=(st.session_state.page_zonasi == total_pages)):
                        st.session_state.page_zonasi += 1
                        st.rerun()

else:
    # ------------------------------------------
    # TAMPILAN EMPTY STATE
    # ------------------------------------------
    st.markdown("""
    <div class="empty-state-container">
        <div class="empty-state-icon">
            <span class="material-symbols-rounded">analytics</span>
        </div>
        <div class="empty-state-title">Belum Ada Analisis yang Berjalan</div>
        <div class="empty-state-desc">Silakan klik tombol <strong>Jalankan K-Medoids</strong>, kemudian ringkasan evaluasi dan hasil klasterisasi akan ditampilkan di sini.</div>
    </div>
    """, unsafe_allow_html=True)