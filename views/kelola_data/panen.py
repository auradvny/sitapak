# panen.py
import streamlit as st
import pandas as pd
import os
import io
from sqlalchemy import text
from datetime import datetime
from components.styles import load_panen_css

try:
    from st_keyup import st_keyup
except ImportError:
    st.error("Silakan install library st_keyup terlebih dahulu: pip install streamlit-keyup")

try:
    from fpdf import FPDF
except ImportError:
    st.error("Silakan install library fpdf terlebih dahulu: pip install fpdf")

@st.dialog("Inisialisasi Data Panen Baru")
def modal_tambah():
    st.markdown("<p style='color: #64748b; font-size: 14px; margin-top: -10px; margin-bottom: 20px;'>Sistem akan membuat data awal secara otomatis untuk tahun yang dipilih.</p>", unsafe_allow_html=True)
    
    conn = st.connection("mysql", type="sql")
    
    try:
        df_kec = conn.query("SELECT id FROM tb_kecamatan WHERE is_banned=0", ttl=0)
        df_kom = conn.query("SELECT id FROM tb_komoditas WHERE is_banned=0", ttl=0)
        jml_kec = len(df_kec)
        jml_kom = len(df_kom)
    except:
        jml_kec, jml_kom = 0, 0
        
    total_baris = jml_kec * jml_kom
    
    tahun_sekarang = datetime.now().year
    batas_atas = tahun_sekarang + 2
    batas_bawah = 1990
    list_tahun = list(range(batas_atas, batas_bawah - 1, -1))
    
    idx_default = list_tahun.index(tahun_sekarang) if tahun_sekarang in list_tahun else 0
    tahun_dipilih = st.selectbox("Pilih Tahun", options=list_tahun, index=idx_default)
    
    is_exists = False
    try:
        # Pengecekan pada tb_periode_panen agar tahun yang is_banned=1 dianggap belum eksis
        df_exist = conn.query(f"SELECT id FROM tb_periode_panen WHERE tahun={tahun_dipilih} AND is_banned=0 LIMIT 1", ttl=0)
        is_exists = not df_exist.empty
    except:
        pass
        
    if not is_exists:
        st.markdown(f"""
        <div class="init-box init-box-green">
            <div class="init-icon-wrapper green-icon"><i class="fa-solid fa-check"></i></div>
            <div class="init-content">
                <div class="init-title">Tahun {tahun_dipilih} tersedia untuk diinisialisasi.</div>
                <p class="init-text">Sistem akan men-generate otomatis <strong>{total_baris} baris</strong> data kosong <br>({jml_kec} Kecamatan &times; {jml_kom} Komoditas).</p>
                <div class="init-divider"></div>
                <div class="init-info">
                    <i class="fa-solid fa-circle-info"></i>
                    <span>Anda akan diarahkan ke halaman utama untuk melengkapi angkanya nanti.</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="init-box init-box-red">
            <div class="init-icon-wrapper red-icon"><i class="fa-solid fa-triangle-exclamation"></i></div>
            <div class="init-content">
                <div class="init-title">Data Tahun {tahun_dipilih} sudah ada.</div>
                <p class="init-text">Inisialisasi tidak dapat dilakukan.</p>
                <div class="init-divider"></div>
                <div class="init-info">
                    <i class="fa-solid fa-circle-info"></i>
                    <span>Jika ada kecamatan/komoditas baru yang belum masuk, silakan gunakan fitur <strong style="color: #dc2626;">Sinkronisasi</strong> di halaman utama.</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('<span class="init-btn-marker"></span>', unsafe_allow_html=True)
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Batal", use_container_width=True):
            st.rerun()
            
    with c2:
        if not is_exists and batas_bawah <= tahun_dipilih <= batas_atas:
            if st.button(f"Generate Data {tahun_dipilih}", use_container_width=True, type="primary"):
                try:
                    with conn.session as s:
                        cek_periode = s.execute(text("SELECT id FROM tb_periode_panen WHERE tahun=:thn"), {"thn": tahun_dipilih}).fetchone()
                        if not cek_periode:
                            s.execute(text("INSERT INTO tb_periode_panen (tahun, is_banned) VALUES (:thn, 0)"), {"thn": tahun_dipilih})
                        else:
                            s.execute(text("UPDATE tb_periode_panen SET is_banned=0 WHERE tahun=:thn"), {"thn": tahun_dipilih})
                            
                        existing_data = s.execute(
                            text("SELECT kecamatan_id, komoditas_id FROM tb_data_panen WHERE tahun=:thn"), 
                            {"thn": tahun_dipilih}
                        ).fetchall()
                        existing_set = set((row.kecamatan_id, row.komoditas_id) for row in existing_data)
                        
                        kec_ids = df_kec['id'].tolist()
                        kom_ids = df_kom['id'].tolist()
                        
                        for k_id in kec_ids:
                            for kom_id in kom_ids:
                                if (k_id, kom_id) in existing_set:
                                    s.execute(
                                        text("UPDATE tb_data_panen SET is_banned=0, luas_panen=NULL, jumlah_produksi=NULL WHERE kecamatan_id=:kec AND komoditas_id=:kom AND tahun=:thn"),
                                        {"kec": k_id, "kom": kom_id, "thn": tahun_dipilih}
                                    )
                                else:
                                    s.execute(
                                        text("INSERT INTO tb_data_panen (kecamatan_id, komoditas_id, tahun, is_banned) VALUES (:kec, :kom, :thn, 0)"),
                                        {"kec": k_id, "kom": kom_id, "thn": tahun_dipilih}
                                    )
                        s.commit()
                    
                    st.session_state.notif_toast = {
                        "pesan": f"Data hasil panen tahun {tahun_dipilih} berhasil diinisialisasi!", 
                        "icon": ":material/check_circle:"
                    }
                    st.session_state.global_tahun = str(tahun_dipilih)
                    
                    st.rerun()
                except Exception as e:
                    st.error(f"Gagal generate data: {e}")
        else:
            st.button(f"Generate Data {tahun_dipilih}", use_container_width=True, type="primary", disabled=True)
            
    st.markdown("<p style='color: #94a3b8; font-size: 13px; margin-top: 15px;'><i class='fa-solid fa-circle-info' style='margin-right: 5px;'></i> Inisialisasi hanya perlu dilakukan sekali untuk setiap tahun.</p>", unsafe_allow_html=True)

@st.dialog("Edit Data Panen")
def modal_edit(id_panen, kec_awal, kom_awal, tahun_awal, luas_awal, prod_awal):
    conn = st.connection("mysql", type="sql")
    df_kec = conn.query("SELECT id, nama FROM tb_kecamatan WHERE is_banned=0", ttl=0)
    df_kom = conn.query("SELECT id, nama FROM tb_komoditas WHERE is_banned=0", ttl=0)
    df_per = conn.query("SELECT id, tahun FROM tb_periode_panen WHERE is_banned=0", ttl=0)

    idx_kec = df_kec.index[df_kec['id'] == kec_awal].tolist()[0] if kec_awal in df_kec['id'].values else 0
    idx_kom = df_kom.index[df_kom['id'] == kom_awal].tolist()[0] if kom_awal in df_kom['id'].values else 0
    idx_thn = df_per.index[df_per['tahun'] == tahun_awal].tolist()[0] if tahun_awal in df_per['tahun'].values else 0

    luas_key = f"edit_luas_panen_{id_panen}"
    prod_key = f"edit_prod_panen_{id_panen}"
    
    if luas_key not in st.session_state:
        st.session_state[luas_key] = str(luas_awal) if pd.notna(luas_awal) and str(luas_awal).strip() != "" else ""
        
    if prod_key not in st.session_state:
        st.session_state[prod_key] = str(prod_awal) if pd.notna(prod_awal) and str(prod_awal).strip() != "" else ""

    kec_id = st.selectbox("Kecamatan", options=df_kec['id'].tolist(), index=idx_kec, format_func=lambda x: df_kec[df_kec['id']==x]['nama'].values[0], disabled=True)
    kom_id = st.selectbox("Komoditas", options=df_kom['id'].tolist(), index=idx_kom, format_func=lambda x: df_kom[df_kom['id']==x]['nama'].values[0], disabled=True)
    tahun_val = st.selectbox("Tahun Publikasi", options=df_per['tahun'].tolist(), index=idx_thn, disabled=True)
    
    luas_edit_str = st.text_input("Luas Panen (Ha)", key=luas_key, placeholder="Belum diisi")
    prod_edit_str = st.text_input("Jumlah Produksi (Ton)", key=prod_key, placeholder="Belum diisi")
    
    pesan_notif = st.empty()
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Update Data", use_container_width=True, type="primary", icon=":material/update:"):
            luas_str_bersih = luas_edit_str.strip()
            prod_str_bersih = prod_edit_str.strip()
            
            luas_update = None
            prod_update = None
            is_valid_angka = True
            
            if luas_str_bersih != "" and luas_str_bersih.lower() != "nan":
                try:
                    luas_update = float(luas_str_bersih.replace(",", "."))
                except ValueError:
                    is_valid_angka = False
                    
            if prod_str_bersih != "" and prod_str_bersih.lower() != "nan":
                try:
                    prod_update = float(prod_str_bersih.replace(",", "."))
                except ValueError:
                    is_valid_angka = False

            if not is_valid_angka:
                pesan_notif.error("Luas panen dan jumlah produksi harus berupa angka!", icon=":material/error:")
            elif (luas_update is not None and luas_update < 0) or (prod_update is not None and prod_update < 0):
                pesan_notif.error("Luas panen dan jumlah produksi tidak boleh bernilai negatif!", icon=":material/error:")
            else:
                try:
                    with conn.session as s:
                        s.execute(
                            text("UPDATE tb_data_panen SET kecamatan_id=:kec, komoditas_id=:kom, tahun=:thn, luas_panen=:luas, jumlah_produksi=:prod WHERE id=:id"),
                            {"kec": kec_id, "kom": kom_id, "thn": tahun_val, "luas": luas_update, "prod": prod_update, "id": int(id_panen)}
                        )
                        s.commit()
                    
                    st.session_state.notif_toast = {"pesan": "Data berhasil diupdate!", "icon": ":material/check_circle:"}
                    
                    if luas_key in st.session_state: del st.session_state[luas_key]
                    if prod_key in st.session_state: del st.session_state[prod_key]
                    
                    st.rerun()
                except Exception as e:
                    st.session_state.notif_toast = {"pesan": f"Gagal mengupdate data: {e}", "icon": ":material/error:"}
                    if luas_key in st.session_state: del st.session_state[luas_key]
                    if prod_key in st.session_state: del st.session_state[prod_key]
                    
                    st.rerun()
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            if luas_key in st.session_state: del st.session_state[luas_key]
            if prod_key in st.session_state: del st.session_state[prod_key]
            st.rerun()

@st.dialog("Hapus Data Panen")
def modal_hapus(id_panen):
    st.markdown('<span class="modal-hapus-marker" style="display:none;"></span>', unsafe_allow_html=True)
    st.warning("Apakah Anda yakin ingin menghapus data panen ini?")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Ya, Hapus", use_container_width=True, type="primary", icon=":material/delete:"):
            try:
                conn = st.connection("mysql", type="sql")
                with conn.session as s:
                    s.execute(text("UPDATE tb_data_panen SET is_banned=1 WHERE id=:id"), {"id": int(id_panen)})
                    s.commit()
                
                st.session_state.notif_toast = {"pesan": "Data berhasil dihapus!", "icon": ":material/check_circle:"}
                st.rerun()
            except Exception as e:
                st.session_state.notif_toast = {"pesan": f"Gagal menghapus data: {e}", "icon": ":material/error:"}
                st.rerun()
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

def generate_excel_panen(df_export_data, page_title_val, filter_teks=""):
    def bersihkan_null(val):
        if pd.isna(val) or val is None or str(val).strip().lower() == 'nan' or str(val).strip() == "":
            return "-"
        return val
        
    for col in df_export_data.columns:
        df_export_data[col] = df_export_data[col].apply(bersihkan_null)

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
            worksheet.write(row_num + 4 + offset, 0, df_export_data.index[row_num], cell_format)
            for c in range(len(df_export_data.columns)):
                worksheet.write(row_num + 4 + offset, c + 1, str(df_export_data.iloc[row_num, c]), cell_format)
                
    return excel_buffer.getvalue()

def generate_pdf_panen(df_export_data, page_title_val, filter_teks=""):
    if FPDF is None:
        return None

    def bersihkan_null(val):
        if pd.isna(val) or val is None or str(val).strip().lower() == 'nan' or str(val).strip() == "":
            return "-"
        return val
        
    for col in df_export_data.columns:
        df_export_data[col] = df_export_data[col].apply(bersihkan_null)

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
    
    pdf.cell(10, 8, 'No', border=1, fill=True, align='C')
    pdf.cell(50, 8, 'Kecamatan', border=1, fill=True, align='C')
    pdf.cell(50, 8, 'Komoditas', border=1, fill=True, align='C')
    pdf.cell(30, 8, 'Tahun', border=1, fill=True, align='C')
    pdf.cell(40, 8, 'Luas (Ha)', border=1, fill=True, align='C')
    pdf.cell(40, 8, 'Produksi (Ton)', border=1, fill=True, align='C', ln=1)
    
    pdf.set_font("Arial", size=9)
    for i in range(len(df_export_data)):
        pdf.cell(10, 8, str(df_export_data.index[i]), border=1, align='C')
        pdf.cell(50, 8, str(df_export_data.iloc[i, 0]), border=1)
        pdf.cell(50, 8, str(df_export_data.iloc[i, 1]), border=1)
        pdf.cell(30, 8, str(df_export_data.iloc[i, 2]), border=1, align='C')
        pdf.cell(40, 8, str(df_export_data.iloc[i, 3]), border=1, align='R')
        pdf.cell(40, 8, str(df_export_data.iloc[i, 4]), border=1, align='R', ln=1)
        
    pdf_out = pdf.output(dest='S')
    pdf_bytes = pdf_out.encode('latin-1') if isinstance(pdf_out, str) else bytes(pdf_out)
    return pdf_bytes

# ==========================================
# CSS
# ==========================================
load_panen_css()

if "pesan_sukses" in st.session_state:
    st.toast(st.session_state.pesan_sukses, icon=":material/check_circle:")
    del st.session_state.pesan_sukses

if "notif_toast" in st.session_state:
    st.toast(st.session_state.notif_toast["pesan"], icon=st.session_state.notif_toast["icon"])
    del st.session_state.notif_toast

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
        <div class="welcome-title">Kelola {page_title}</div>
        <div class="welcome-subtitle">Kelola data {page_title.lower()} dari setiap wilayah kecamatan guna memastikan keakuratan analisis klasterisasi dan prediksi hasil tani.</div>
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# FILTER GLOBAL (Tahun)
# ==========================================
try:
    df_thn = conn.query("SELECT id, tahun FROM tb_periode_panen WHERE is_banned=0 ORDER BY tahun DESC", ttl=0)
    list_tahun_dd = df_thn['tahun'].astype(str).tolist() if not df_thn.empty else []
except: list_tahun_dd = []

with st.container():
    st.markdown('<span class="top-filter-marker" style="display:none;"></span>', unsafe_allow_html=True)
    t_col1, t_col2, t_col3 = st.columns([1.5, 2.2, 4], vertical_alignment="bottom")
    
    with t_col1:
        selected_tahun = st.selectbox("Tahun Analisis", ["Semua Tahun"] + list_tahun_dd, key="global_tahun")
        
    with t_col2:
        st.markdown('<span class="btn-sync-marker"></span>', unsafe_allow_html=True)
        help_text = "Tekan tombol ini untuk menambahkan baris kosong secara otomatis jika terdapat penambahan data Kecamatan atau Komoditas baru."
        
        if selected_tahun == "Semua Tahun":
            st.button("Sinkronisasi Data", disabled=True, use_container_width=True, icon=":material/sync:", help="Pilih satu tahun spesifik untuk melakukan sinkronisasi data.")
        else:
            if st.button(f"Sinkronisasi Data {selected_tahun}", use_container_width=True, icon=":material/sync:", help=help_text):
                try:
                    df_kec_sync = conn.query("SELECT id FROM tb_kecamatan WHERE is_banned=0", ttl=0)
                    df_kom_sync = conn.query("SELECT id FROM tb_komoditas WHERE is_banned=0", ttl=0)
                    
                    with conn.session as s:
                        existing_data = s.execute(
                            text("SELECT kecamatan_id, komoditas_id, is_banned FROM tb_data_panen WHERE tahun=:thn"), 
                            {"thn": selected_tahun}
                        ).fetchall()
                        
                    existing_active = set((row.kecamatan_id, row.komoditas_id) for row in existing_data if row.is_banned == 0)
                    existing_banned = set((row.kecamatan_id, row.komoditas_id) for row in existing_data if row.is_banned == 1)
                    
                    target_set = set()
                    for k_id in df_kec_sync['id'].tolist():
                        for kom_id in df_kom_sync['id'].tolist():
                            target_set.add((k_id, kom_id))
                            
                    missing_set = target_set - existing_active
                    
                    if missing_set:
                        with conn.session as s:
                            for kec, kom in missing_set:
                                if (kec, kom) in existing_banned:
                                    s.execute(
                                        text("""
                                            UPDATE tb_data_panen 
                                            SET is_banned=0, luas_panen=NULL, jumlah_produksi=NULL 
                                            WHERE kecamatan_id=:kec AND komoditas_id=:kom AND tahun=:thn
                                        """),
                                        {"kec": kec, "kom": kom, "thn": selected_tahun}
                                    )
                                else:
                                    s.execute(
                                        text("INSERT INTO tb_data_panen (kecamatan_id, komoditas_id, tahun, is_banned) VALUES (:kec, :kom, :thn, 0)"),
                                        {"kec": kec, "kom": kom, "thn": selected_tahun}
                                    )
                            s.commit()
                        
                        st.session_state.pesan_sukses = f"Berhasil menyinkronkan {len(missing_set)} kombinasi baris baru untuk tahun {selected_tahun}."
                        
                        st.rerun()
                    else:
                        st.toast("Tidak ada selisih kombinasi. Seluruh data Kecamatan dan Komoditas sudah tersedia untuk tahun ini.", icon=":material/info:")
                except Exception as e:
                    st.toast(f"Gagal melakukan sinkronisasi data: {e}", icon=":material/error:")

    with t_col3:
        st.markdown('<div class="top-filter-info"></div>', unsafe_allow_html=True)

# ==========================================
# DATABASE
# ==========================================
df_panen = pd.DataFrame()
try:
    query_table = """
        SELECT 
            dp.id, dp.kecamatan_id, dp.komoditas_id, dp.tahun as tahun_id, 
            dp.luas_panen, dp.jumlah_produksi,
            k.nama as nama_kecamatan, kom.nama as nama_komoditas,
            p.tahun as label_tahun
        FROM tb_data_panen dp
        JOIN tb_kecamatan k ON dp.kecamatan_id = k.id AND k.is_banned = 0
        JOIN tb_komoditas kom ON dp.komoditas_id = kom.id AND kom.is_banned = 0
        JOIN tb_periode_panen p ON dp.tahun = p.tahun AND p.is_banned = 0
        WHERE dp.is_banned = 0
        ORDER BY p.tahun DESC, k.nama ASC, kom.nama ASC
    """
    df_panen = conn.query(query_table, ttl=0)
    
    if not df_panen.empty:
        mask_lengkap = (
            pd.notna(df_panen['luas_panen']) & (df_panen['luas_panen'] != "") &
            pd.notna(df_panen['jumlah_produksi']) & (df_panen['jumlah_produksi'] != "")
        )
        
        df_panen['status_data'] = 'Belum Lengkap'
        df_panen.loc[mask_lengkap, 'status_data'] = 'Lengkap'
        
except Exception as e:
    st.error(f"Terjadi kesalahan koneksi/query: {e}")

def format_angka(angka, fallback="<span class='empty-text'>Belum diisi</span>"):
    if pd.isna(angka) or angka is None or str(angka).strip() == "": 
        return fallback
    try:
        angka_float = float(angka)
        if angka_float.is_integer(): return f"{int(angka_float):,}".replace(",", ".")
        else: return f"{angka_float:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except: return fallback

df_filtered_year = df_panen.copy()
if not df_filtered_year.empty and selected_tahun != "Semua Tahun":
    df_filtered_year = df_filtered_year[df_filtered_year['label_tahun'].astype(str) == selected_tahun]
    
# ==========================================
# STATISTIC CARDS
# ==========================================
try:
    total_kec = conn.query("SELECT COUNT(id) as jml FROM tb_kecamatan WHERE is_banned=0", ttl=0).iloc[0]['jml']
    total_kom = conn.query("SELECT COUNT(id) as jml FROM tb_komoditas WHERE is_banned=0", ttl=0).iloc[0]['jml']
    total_tahun = conn.query("SELECT COUNT(id) as jml FROM tb_periode_panen WHERE is_banned=0", ttl=0).iloc[0]['jml']
except:
    total_kec = 27
    total_kom = 6
    total_tahun = 1

if selected_tahun == "Semua Tahun":
    target_record = int(total_kec * total_kom * total_tahun)
    target_footer = f"{total_kec} Kecamatan &times; {total_kom} Komoditas &times; {total_tahun} Tahun"
    target_desc = "Total kombinasi wilayah, komoditas, dan tahun"
else:
    target_record = int(total_kec * total_kom)
    target_footer = f"{total_kec} Kecamatan &times; {total_kom} Komoditas"
    target_desc = "Total kombinasi wilayah dan komoditas"

data_lengkap = 0
if not df_filtered_year.empty:
    mask_lengkap = (
        pd.notna(df_filtered_year['luas_panen']) & (df_filtered_year['luas_panen'] != "") &
        pd.notna(df_filtered_year['jumlah_produksi']) & (df_filtered_year['jumlah_produksi'] != "")
    )
    data_lengkap = len(df_filtered_year[mask_lengkap])

data_belum_lengkap = target_record - data_lengkap
if data_belum_lengkap < 0: 
    data_belum_lengkap = 0

pct_lengkap = (data_lengkap / target_record * 100) if target_record > 0 else 0
pct_belum = (data_belum_lengkap / target_record * 100) if target_record > 0 else 0

st.markdown(f"""
<div class="new-stats-container">
    <div class="n-card n-card-blue">
        <div class="n-card-body">
            <div class="n-icon-wrapper blue-icon"><i class="fa-solid fa-bullseye"></i></div>
            <div class="n-text-wrapper">
                <div class="n-title">Target Data (Total Record Ideal)</div>
                <div class="n-value">{target_record}</div>
                <div class="n-desc">{target_desc}</div>
            </div>
        </div>
        <div class="n-card-footer blue-footer">
            <i class="fa-solid fa-circle-info"></i> {target_footer}
        </div>
    </div>
    <div class="n-card n-card-green">
        <div class="n-card-body">
            <div class="n-icon-wrapper green-icon"><i class="fa-solid fa-check-circle"></i></div>
            <div class="n-text-wrapper">
                <div class="n-title">Data Lengkap</div>
                <div class="n-value">{data_lengkap}</div>
                <div class="n-desc">Luas panen dan produksi terisi (Siap Analisis)</div>
            </div>
        </div>
        <div class="n-card-footer green-footer">
            <i class="fa-solid fa-check-circle"></i> {pct_lengkap:.1f}% dari total target
        </div>
    </div>
    <div class="n-card n-card-red">
        <div class="n-card-body">
            <div class="n-icon-wrapper red-icon"><i class="fa-solid fa-circle-exclamation"></i></div>
            <div class="n-text-wrapper">
                <div class="n-title">Data Belum Lengkap</div>
                <div class="n-value">{data_belum_lengkap}</div>
                <div class="n-desc">Kombinasi data yang masih kosong/belum diinput</div>
            </div>
        </div>
        <div class="n-card-footer red-footer">
            <i class="fa-solid fa-clock"></i> {pct_belum:.1f}% dari total target
        </div>
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# CARD UTAMA (Tabel Data)
# ==========================================
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
    
    # 1. PREPARE COLUMNS SEBELUM FILTER DIPROSES AGAR LAYOUT TETAP KONSISTEN
    c_title, c_space, c_add, c_exp = st.columns([4, 1, 1.2, 1.2], vertical_alignment="bottom")
    
    # 2. PROSES TABLE FILTERS
    st.markdown('<div class="table-filter-marker"></div>', unsafe_allow_html=True)
    cf1, cf2, cf3, cf4 = st.columns(4)
    
    try:
        df_kecamatan = conn.query("SELECT nama FROM tb_kecamatan WHERE is_banned=0 ORDER BY nama ASC", ttl=0)
        list_kecamatan = df_kecamatan['nama'].tolist() if not df_kecamatan.empty else []
    except:
        list_kecamatan = []
        
    try:
        df_komoditas = conn.query("SELECT nama FROM tb_komoditas WHERE is_banned=0 ORDER BY nama ASC", ttl=0)
        list_komoditas = df_komoditas['nama'].tolist() if not df_komoditas.empty else []
    except:
        list_komoditas = []
    
    with cf1: 
        filter_kecamatan = st.selectbox("Kecamatan", ["Semua Kecamatan"] + list_kecamatan)
        st.markdown('<span class="filter-col-marker" style="display:none;"></span>', unsafe_allow_html=True)
    
    with cf2: filter_komoditas = st.selectbox("Komoditas", ["Semua Komoditas"] + list_komoditas)
    with cf3: filter_status = st.selectbox("Status", ["Semua Status", "Lengkap", "Belum Lengkap"])
    with cf4:
        try: search_query = st_keyup("Cari Data", placeholder="Ketik kata kunci...", label_visibility="visible", key="search_panen")
        except NameError: search_query = st.text_input("Cari Data", placeholder="Ketik lalu Enter...", label_visibility="visible")

    # 3. TERAPKAN FILTER KE DATA
    df_table = df_filtered_year.copy()
    active_filters = []
    
    if not df_table.empty:
        if filter_kecamatan != "Semua Kecamatan": 
            df_table = df_table[df_table['nama_kecamatan'] == filter_kecamatan]
            active_filters.append(f"Kecamatan: {filter_kecamatan}")
        if filter_komoditas != "Semua Komoditas": 
            df_table = df_table[df_table['nama_komoditas'] == filter_komoditas]
            active_filters.append(f"Komoditas: {filter_komoditas}")
        if filter_status != "Semua Status": 
            status_series = df_table['status_data'].astype(str).str.lower()
            df_table = df_table[status_series == filter_status.lower()]
            active_filters.append(f"Status: {filter_status}")
        if search_query:
            mask = (
                df_table['nama_kecamatan'].str.contains(search_query, case=False, na=False) |
                df_table['nama_komoditas'].str.contains(search_query, case=False, na=False)
            )
            df_table = df_table[mask]
            active_filters.append(f"Pencarian: '{search_query}'")

    filter_teks = ""
    if active_filters:
        filter_teks = f"(Filter Aktif: {', '.join(active_filters)})"

    # 4. ISI KOLOM ATAS (Title, Tambah, Export) SETELAH FILTER BERJALAN
    with c_title:
        st.markdown('<div class="table-title-container"><i class="fa-solid fa-table-list"></i> Data Hasil Panen</div>', unsafe_allow_html=True)
    with c_add:
        st.markdown('<span class="btn-tambah-marker"></span>', unsafe_allow_html=True)
        if st.button("Tambah", use_container_width=True, type="primary", icon=":material/add:"):
            modal_tambah()
    with c_exp:
        st.markdown('<span class="btn-export-marker"></span>', unsafe_allow_html=True)
        if not df_table.empty:
            with st.popover("Export", icon=":material/download:", use_container_width=True):
                st.markdown("<div style='font-size: 13px; font-weight: 600; color: #475569; margin-bottom: 8px;'>Pilih Format:</div>", unsafe_allow_html=True)
                
                df_export = df_table[['nama_kecamatan', 'nama_komoditas', 'label_tahun', 'luas_panen', 'jumlah_produksi']].copy()
                df_export['nama_kecamatan'] = df_export['nama_kecamatan'].astype(str).str.title()
                df_export['nama_komoditas'] = df_export['nama_komoditas'].astype(str).str.title()
                
                df_export.columns = ['Kecamatan', 'Komoditas', 'Tahun', 'Luas Panen (Ha)', 'Produksi (Ton)']
                df_export.index = range(1, len(df_export) + 1)
                
                # 1. EXCEL EXPORT
                excel_data = generate_excel_panen(df_export, page_title, filter_teks)
                st.download_button(
                    label="Excel (.xlsx)", 
                    icon=":material/table:",
                    data=excel_data, 
                    file_name="Data_Panen.xlsx", 
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
                
                # 2. PDF EXPORT
                pdf_data = generate_pdf_panen(df_export, page_title, filter_teks)
                if pdf_data:
                    st.download_button(
                        label="PDF (.pdf)", 
                        icon=":material/picture_as_pdf:",
                        data=pdf_data, 
                        file_name="Data_Panen.pdf", 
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
        if "page_panen" not in st.session_state: st.session_state.page_panen = 1
        if st.session_state.page_panen > total_pages: st.session_state.page_panen = 1
            
        start_idx = (st.session_state.page_panen - 1) * pageSize
        end_idx = min(start_idx + pageSize, total_data_tampil)
        df_paged = df_table.reset_index(drop=True).iloc[start_idx:end_idx]
        nomor_urut = start_idx + 1
    else:
        df_paged = pd.DataFrame()
        total_pages = 1
        nomor_urut = 1

    if "expanded_row_panen" not in st.session_state: st.session_state.expanded_row_panen = None

    with st.container():
        st.markdown('<span class="table-wrapper-marker" style="display:none;"></span>', unsafe_allow_html=True)
        
        hc_ratios = [0.4, 1.8, 1.5, 0.8, 1.2, 1.2, 1.1, 1.3]
        hc = st.columns(hc_ratios)
        
        hc[0].markdown("<div class='header-text center table-header-marker'>No.</div>", unsafe_allow_html=True)        
        hc[1].markdown("<div class='header-text'>Kecamatan</div>", unsafe_allow_html=True)
        hc[2].markdown("<div class='header-text'>Komoditas</div>", unsafe_allow_html=True)
        hc[3].markdown("<div class='header-text center'>Tahun</div>", unsafe_allow_html=True)
        hc[4].markdown("<div class='header-text right'>Luas Panen (Ha)</div>", unsafe_allow_html=True)
        hc[5].markdown("<div class='header-text right'>Jumlah Produksi (Ton)</div>", unsafe_allow_html=True)
        hc[6].markdown("<div class='header-text center'>Status</div>", unsafe_allow_html=True)
        hc[7].markdown("<div class='header-text center'>Aksi</div>", unsafe_allow_html=True)

        if not df_paged.empty:
            jumlah_baris = len(df_paged)
            iterasi = 0 
            
            for _, row in df_paged.iterrows():
                is_expanded = (st.session_state.expanded_row_panen == row['id'])
                c = st.columns(hc_ratios)
                
                kelas_akhir = "baris-terakhir" if iterasi == (jumlah_baris - 1) and not is_expanded else ""
                kelas_expanded = "row-expanded" if is_expanded else ""
                
                status_val = str(row['status_data']).lower()
                if status_val == 'lengkap':
                    badge = '<span class="status-badge badge-lengkap">Lengkap</span>'
                else:
                    badge = '<span class="status-badge badge-belum">Belum Lengkap</span>'

                c[0].markdown(f"<div class='row-text center table-row-marker {kelas_akhir} {kelas_expanded}'>{nomor_urut}</div>", unsafe_allow_html=True)                
                
                c[1].markdown(f"<div class='row-text bold'>{str(row['nama_kecamatan']).title()}</div>", unsafe_allow_html=True)
                c[2].markdown(f"<div class='row-text'>{str(row['nama_komoditas']).title()}</div>", unsafe_allow_html=True)
                
                c[3].markdown(f"<div class='row-text center'>{int(row['label_tahun']) if pd.notna(row['label_tahun']) else '-'}</div>", unsafe_allow_html=True)
                c[4].markdown(f"<div class='row-text right'>{format_angka(row['luas_panen'])}</div>", unsafe_allow_html=True)
                c[5].markdown(f"<div class='row-text right'>{format_angka(row['jumlah_produksi'])}</div>", unsafe_allow_html=True)
                c[6].markdown(f"<div class='row-text center'>{badge}</div>", unsafe_allow_html=True)

                with c[7]:
                    b1, b2, b3 = st.columns([1, 1, 1])
                    with b1:
                        st.markdown('<span class="btn-edit-marker-desktop"></span>', unsafe_allow_html=True)
                        if st.button("Edit", icon=":material/edit:", key=f"edit_d_{row['id']}", help="Edit Data"):
                            modal_edit(row['id'], row['kecamatan_id'], row['komoditas_id'], row['tahun_id'], row['luas_panen'], row['jumlah_produksi'])
                    with b2:
                        st.markdown('<span class="btn-delete-marker-desktop"></span>', unsafe_allow_html=True)
                        if st.button("Hapus", icon=":material/delete:", key=f"del_d_{row['id']}", help="Hapus Data"):
                            modal_hapus(row['id'])
                    with b3:
                        st.markdown('<span class="btn-expand-marker"></span>', unsafe_allow_html=True)
                        icon_arah = ":material/keyboard_arrow_up:" if is_expanded else ":material/keyboard_arrow_down:"
                        if st.button("", icon=icon_arah, key=f"exp_{row['id']}"):
                            st.session_state.expanded_row_panen = None if is_expanded else row['id']
                            st.rerun()

                # --- PANEL KHUSUS MOBILE ---
                if is_expanded:
                    with st.container():
                        marker_class = "mobile-action-marker expanded-terakhir" if iterasi == (jumlah_baris - 1) else "mobile-action-marker"
                        st.markdown(f'<span class="{marker_class}"></span>', unsafe_allow_html=True)
                        
                        luas_val = format_angka(row['luas_panen'])
                        luas_label = f"{luas_val} Ha" if "Belum diisi" not in luas_val else luas_val
                        
                        prod_val = format_angka(row['jumlah_produksi'])
                        prod_label = f"{prod_val} Ton" if "Belum diisi" not in prod_val else prod_val
                        
                        st.markdown(f"""
                        <div style="padding: 0 0 12px 0; font-size: 13px; color: #475569; border-bottom: 1px solid #e2e8f0; margin-bottom: 12px;">
                            <div style="display:flex; justify-content:space-between; margin-bottom:4px;"><span>Komoditas:</span> <strong>{str(row['nama_komoditas']).title()}</strong></div>
                            <div style="display:flex; justify-content:space-between; margin-bottom:4px;"><span>Tahun:</span> <strong>{row['label_tahun']}</strong></div>
                            <div style="display:flex; justify-content:space-between; margin-bottom:4px;"><span>Luas Panen:</span> <strong>{luas_label}</strong></div>
                            <div style="display:flex; justify-content:space-between; margin-bottom:4px;"><span>Produksi:</span> <strong>{prod_label}</strong></div>
                            <div style="display:flex; justify-content:space-between;"><span>Status:</span> {badge}</div>
                        </div>
                        """, unsafe_allow_html=True)
                        m1, m2 = st.columns(2)
                        with m1:
                            st.markdown('<span class="btn-edit-marker-mobile"></span>', unsafe_allow_html=True)
                            if st.button("Edit", icon=":material/edit:", key=f"edit_m_{row['id']}"):
                                modal_edit(row['id'], row['kecamatan_id'], row['komoditas_id'], row['tahun_id'], row['luas_panen'], row['jumlah_produksi'])
                        with m2:
                            st.markdown('<span class="btn-delete-marker-mobile"></span>', unsafe_allow_html=True)
                            if st.button("Hapus", icon=":material/delete:", key=f"del_m_{row['id']}"):
                                modal_hapus(row['id'])
                            
                iterasi += 1
                nomor_urut += 1
        else:
            st.markdown("<div style='padding: 20px; text-align: center; color: #64748b;'>", unsafe_allow_html=True)
            st.info('Belum ada data panen atau data tidak ditemukan.')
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
                if st.session_state.page_panen <= 2:
                    start_page = 1
                    end_page = 3
                elif st.session_state.page_panen >= total_pages - 1:
                    start_page = total_pages - 2
                    end_page = total_pages
                else:
                    start_page = st.session_state.page_panen - 1
                    end_page = st.session_state.page_panen + 1
            
            visible_pages = list(range(start_page, end_page + 1))
            total_columns = len(visible_pages) + 2
            
            p_cols = st.columns(total_columns)
            
            with p_cols[0]:
                if st.button("", icon=":material/chevron_left:", key="prev_page", disabled=(st.session_state.page_panen == 1)):
                    st.session_state.page_panen -= 1
                    st.rerun()
            
            for idx, i in enumerate(visible_pages):
                with p_cols[idx + 1]:
                    is_active = (i == st.session_state.page_panen)
                    btn_type = "primary" if is_active else "secondary"
                    if st.button(str(i), key=f"page_{i}", type=btn_type):
                        st.session_state.page_panen = i
                        st.rerun()
                        
            with p_cols[-1]:
                if st.button("", icon=":material/chevron_right:", key="next_page", disabled=(st.session_state.page_panen == total_pages)):
                    st.session_state.page_panen += 1
                    st.rerun()