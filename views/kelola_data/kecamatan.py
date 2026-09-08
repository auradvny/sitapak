import streamlit as st
import pandas as pd
import os
import base64
import io
from sqlalchemy import text
from datetime import datetime
from components.styles import load_kecamatan_css

try:
    from st_keyup import st_keyup
except ImportError:
    st.error("Silakan install library st_keyup terlebih dahulu: pip install streamlit-keyup")

try:
    from fpdf import FPDF
except ImportError:
    st.error("Silakan install library fpdf terlebih dahulu: pip install fpdf")

# ==========================================
# MODAL
# ==========================================
@st.dialog("Tambah Data Kecamatan")
def modal_tambah():
    nama_baru = st.text_input("Nama Kecamatan")
    ketinggian_baru = st.number_input("Ketinggian (mdpl)", value=None, step=1.0, placeholder="Kosongkan jika belum tahu")
    
    pesan_notif = st.empty()
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Simpan Data", use_container_width=True, type="primary", icon=":material/save:"):
            nama_bersih = nama_baru.strip()
            
            if nama_bersih == "":
                pesan_notif.error("Nama kecamatan tidak boleh kosong!", icon=":material/error:")
            elif ketinggian_baru is not None and ketinggian_baru < 0:
                pesan_notif.error("Ketinggian tidak boleh bernilai negatif!", icon=":material/error:")
            else:
                try:
                    conn = st.connection("mysql", type="sql")
                    with conn.session as s:
                        cek_duplikat = s.execute(
                            text("SELECT id, is_banned FROM tb_kecamatan WHERE LOWER(nama) = LOWER(:nama) LIMIT 1"),
                            {"nama": nama_bersih}
                        ).fetchone()
                        
                        if cek_duplikat:
                            # Jika is_banned = 1 (data pernah dihapus)
                            if cek_duplikat[1] == 1:
                                s.execute(
                                    text("UPDATE tb_kecamatan SET nama=:nama, ketinggian_mdpl=:ket, is_banned=0 WHERE id=:id"),
                                    {
                                        "nama": nama_bersih, 
                                        "ket": ketinggian_baru,
                                        "id": cek_duplikat[0]
                                    }
                                )
                                s.commit()
                                st.session_state.notif_toast = {"pesan": "Data kecamatan berhasil ditambahkan!", "icon": ":material/check_circle:"}
                                st.rerun()
                            else:
                                pesan_notif.warning(f"Kecamatan '{nama_bersih}' sudah terdaftar di database!", icon=":material/warning:")
                        else:
                            # Jika data benar-benar baru
                            s.execute(
                                text("INSERT INTO tb_kecamatan (nama, ketinggian_mdpl, is_banned) VALUES (:nama, :ket, 0)"),
                                {"nama": nama_bersih, "ket": ketinggian_baru}
                            )
                            s.commit()
                            st.session_state.notif_toast = {"pesan": "Data kecamatan berhasil ditambahkan!", "icon": ":material/check_circle:"}
                            st.rerun()
                except Exception as e:
                    error_str = str(e).lower()
                    if "duplicate" in error_str or "1062" in error_str:
                        pesan_notif.warning(f"Kecamatan '{nama_bersih}' sudah terdaftar di database!", icon=":material/warning:")
                    else:
                        pesan_notif.error(f"Gagal menyimpan data: {e}", icon=":material/error:")
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

@st.dialog("Edit Data Kecamatan")
def modal_edit(id_kec, nama_lama, ket_lama):
    nama_key = f"edit_nama_{id_kec}"
    ket_key = f"edit_ket_{id_kec}"
    
    if nama_key not in st.session_state:
        st.session_state[nama_key] = nama_lama
        
    if ket_key not in st.session_state:
        st.session_state[ket_key] = str(ket_lama) if pd.notna(ket_lama) else ""

    nama_edit = st.text_input("Nama Kecamatan", key=nama_key)
    
    ket_edit_str = st.text_input("Ketinggian (mdpl)", key=ket_key, placeholder="Kosongkan jika belum tahu")
    
    pesan_notif = st.empty()
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Update Data", use_container_width=True, type="primary", icon=":material/update:"):
            nama_bersih = nama_edit.strip()
            ket_str_bersih = ket_edit_str.strip()
            
            ketinggian_update = None
            is_valid_ket = True
            
            if ket_str_bersih != "" and ket_str_bersih.lower() != "nan":
                try:
                    ketinggian_update = float(ket_str_bersih.replace(",", "."))
                except ValueError:
                    is_valid_ket = False
            
            if nama_bersih == "":
                pesan_notif.error("Nama kecamatan tidak boleh kosong!", icon=":material/error:")
            elif not is_valid_ket:
                pesan_notif.error("Ketinggian harus berupa angka!", icon=":material/error:")
            elif ketinggian_update is not None and ketinggian_update < 0:
                pesan_notif.error("Ketinggian tidak boleh bernilai negatif!", icon=":material/error:")
            else:
                try:
                    conn = st.connection("mysql", type="sql")
                    with conn.session as s:
                        cek_duplikat = s.execute(
                            text("SELECT id FROM tb_kecamatan WHERE LOWER(nama) = LOWER(:nama) AND id != :id LIMIT 1"),
                            {"nama": nama_bersih, "id": int(id_kec)}
                        ).fetchone()
                        
                        if cek_duplikat:
                            pesan_notif.warning(f"Kecamatan '{nama_bersih}' sudah terdaftar pada data lain!", icon=":material/warning:")
                        else:
                            s.execute(
                                text("UPDATE tb_kecamatan SET nama=:nama, ketinggian_mdpl=:ket WHERE id=:id"),
                                {"nama": nama_bersih, "ket": ketinggian_update, "id": int(id_kec)}
                            )
                            s.commit()
                            
                            st.session_state.notif_toast = {"pesan": "Data kecamatan berhasil diupdate!", "icon": ":material/check_circle:"}
                            
                            del st.session_state[nama_key]
                            del st.session_state[ket_key]
                            st.rerun()
                except Exception as e:
                    error_str = str(e).lower()
                    if "duplicate" in error_str or "1062" in error_str:
                        pesan_notif.warning(f"Kecamatan '{nama_bersih}' sudah terdaftar pada data lain!", icon=":material/warning:")
                    else:
                        pesan_notif.error(f"Gagal mengupdate data: {e}", icon=":material/error:")
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            if nama_key in st.session_state: del st.session_state[nama_key]
            if ket_key in st.session_state: del st.session_state[ket_key]
            st.rerun()

@st.dialog("Hapus Data Kecamatan")
def modal_hapus(id_kec, nama_kec):
    st.markdown('<span class="modal-hapus-marker" style="display:none;"></span>', unsafe_allow_html=True)
    st.warning(f"Apakah Anda yakin ingin menghapus kecamatan **{nama_kec}**?")
    
    pesan_notif = st.empty()
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Ya, Hapus", use_container_width=True, type="primary", icon=":material/delete:"):
            try:
                conn = st.connection("mysql", type="sql")
                with conn.session as s:
                    s.execute(
                        text("UPDATE tb_kecamatan SET is_banned=1 WHERE id=:id"),
                        {"id": int(id_kec)}
                    )
                    s.commit()
                st.session_state.notif_toast = {"pesan": f"Kecamatan {nama_kec} berhasil dihapus!", "icon": ":material/delete_sweep:"}
                st.rerun()
            except Exception as e:
                pesan_notif.error(f"Gagal menghapus data: {e}", icon=":material/error:")
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

def generate_excel_kecamatan(df_export_data, page_title_val, filter_teks=""):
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
            worksheet.write(row_num + 4 + offset, 1, str(df_export_data.iloc[row_num, 0]), cell_format)
            worksheet.write(row_num + 4 + offset, 2, str(df_export_data.iloc[row_num, 1]), cell_format)
            
        worksheet.set_column('A:A', 6)
        worksheet.set_column('B:B', 35)
        worksheet.set_column('C:C', 25)
        
    return excel_buffer.getvalue()

def generate_pdf_kecamatan(df_export_data, page_title_val, filter_teks=""):
    if FPDF is None:
        return None
        
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    
    class PDF(FPDF):
        def header(self):
            self.set_font('Arial', 'B', 14)
            self.set_text_color(15, 23, 42)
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
            
    pdf = PDF()
    pdf.add_page()
    
    pdf.set_fill_color(248, 250, 252) 
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", 'B', 10)
    
    # Header Tabel
    pdf.cell(15, 8, 'No', border=1, fill=True, align='C')
    pdf.cell(90, 8, 'Nama Kecamatan', border=1, fill=True, align='C')
    pdf.cell(60, 8, 'Ketinggian (mdpl)', border=1, fill=True, align='C', ln=1)
    
    # Isi Data Tabel
    pdf.set_font("Arial", size=10)
    for i in range(len(df_export_data)):
        pdf.cell(15, 8, str(df_export_data.index[i]), border=1, align='C')
        pdf.cell(90, 8, str(df_export_data.iloc[i, 0]), border=1)
        pdf.cell(60, 8, str(df_export_data.iloc[i, 1]), border=1, align='C', ln=1)
        
    pdf_out = pdf.output(dest='S')
    pdf_bytes = pdf_out.encode('latin-1') if isinstance(pdf_out, str) else bytes(pdf_out)
    return pdf_bytes

# ==========================================
# CSS
# ==========================================
load_kecamatan_css()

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

# Nilai default 
menu_category = "Menu"
page_title = "Sub Menu"
page_icon = ""

try:
    conn = st.connection("mysql", type="sql")
    query_bc = text("""
        SELECT 
            m.menu, 
            sm.title, 
            sm.icon 
        FROM tb_user_sub_menu sm
        JOIN tb_user_menu m ON sm.menu_id = m.id
        WHERE (sm.url = :url1 OR sm.url = :url2 OR sm.url = :url3)
          AND sm.is_active = 1 
          AND sm.is_banned = 0
        LIMIT 1
    """)
    with conn.session as s:
        result = s.execute(query_bc, {
            "url1": url_db_slash, 
            "url2": url_db_dash,
            "url3": os.path.basename(__file__).replace('.py', '')
        }).fetchone()
        
        if result:
            menu_category = result[0] 
            page_title = result[1]    
            page_icon = result[2]     
        else:
            pass
except Exception as e:
    pass

if page_icon and str(page_icon).strip() != "":
    icon_clean = str(page_icon).replace(":material/", "").replace(":", "").strip()
    logo_html = f'<span class="material-symbols-rounded banner-icon">{icon_clean}</span>'
else:
    logo_html = '<svg xmlns="http://www.w3.org/2000/svg" class="welcome-img" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 8v8"/><path d="M12 12c-2 0-3-1-3-3"/><path d="M12 16c-2.5 0-4-1.5-4-3"/></svg>'

# HTML
st.markdown(f"""
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0" rel="stylesheet" />

<!-- Render Breadcrumb -->
<div class="breadcrumb-container">
    <span class="bc-menu">{menu_category.title()}</span>
    <span class="bc-separator"><i class="fa-solid fa-chevron-right"></i></span>
    <span class="bc-submenu">{page_title}</span>
</div>

<!-- Render Welcome Banner -->
<div class="welcome-banner">
    <div class="welcome-logo-container">
        {logo_html}
    </div>
    <div class="welcome-text">
        <div class="welcome-title">Kelola {page_title}</div>
        <div class="welcome-subtitle">Kelola data {page_title.lower()} di wilayah Kabupaten Banyumas. Data ini merupakan fondasi dalam pembagian zonasi produktivitas secara komputasi.</div>
    </div>
</div>
""", unsafe_allow_html=True)

if "notif_toast" in st.session_state:
    st.toast(st.session_state.notif_toast["pesan"], icon=st.session_state.notif_toast["icon"])
    del st.session_state.notif_toast

# ==========================================
# DATABASE
# ==========================================
total_kecamatan = 0
rata_ketinggian = None
min_ketinggian = None
max_ketinggian = None
df_kecamatan = pd.DataFrame()

try:
    conn = st.connection("mysql", type="sql")
    
    query_stats = """
        SELECT COUNT(id) as total_kecamatan, AVG(ketinggian_mdpl) as rata_ketinggian, 
               MIN(ketinggian_mdpl) as min_ketinggian, MAX(ketinggian_mdpl) as max_ketinggian
        FROM tb_kecamatan WHERE is_banned = 0
    """
    df_stats = conn.query(query_stats, ttl=0) 
    
    if not df_stats.empty:
        total_kecamatan = int(df_stats.iloc[0]['total_kecamatan']) if pd.notna(df_stats.iloc[0]['total_kecamatan']) else 0
        rata_ketinggian = df_stats.iloc[0]['rata_ketinggian']
        min_ketinggian = df_stats.iloc[0]['min_ketinggian']
        max_ketinggian = df_stats.iloc[0]['max_ketinggian']

    query_table = "SELECT id, nama, ketinggian_mdpl FROM tb_kecamatan WHERE is_banned = 0"
    df_kecamatan = conn.query(query_table, ttl=0)
    
    if not df_kecamatan.empty:
        df_kecamatan['nama'] = df_kecamatan['nama'].str.title()

except Exception as e:
    st.error(f"Terjadi kesalahan koneksi/query: {e}")

# ==========================================
# FORMAT DATA
# ==========================================
def format_angka(angka, fallback="-"):
    if pd.isna(angka) or angka is None: 
        return fallback
    try:
        angka_float = float(angka)
        if angka_float.is_integer():
            return f"{int(angka_float):,}".replace(",", ".")
        else:
            formatted = f"{angka_float:,.2f}"
            return formatted.replace(",", "X").replace(".", ",").replace("X", ".")
    except:
        return fallback

def format_ketinggian_ui(angka):
    if pd.isna(angka) or angka is None:
        return '<span style="color: #94a3b8; font-style: italic; font-size: 13px;">Belum diisi</span>'
    return format_angka(angka)

# ==========================================
# TAMPILAN STATISTIK & TABEL
# ==========================================
st.markdown(f"""
<div class="stats-container">
    <div class="stat-card card-green">
        <div class="stat-icon icon-total"><i class="fa-solid fa-city"></i></div>
        <div class="stat-info"><span class="stat-title">Total Kecamatan</span>
            <div class="stat-value-group"><span class="stat-value">{format_angka(total_kecamatan, "0")}</span><span class="stat-unit">Kecamatan</span></div>
        </div>
    </div>
    <div class="stat-card card-blue">
        <div class="stat-icon icon-rata"><i class="fa-solid fa-location-dot"></i></div>
        <div class="stat-info"><span class="stat-title">Rata-rata Ketinggian</span>
            <div class="stat-value-group"><span class="stat-value">{format_angka(rata_ketinggian)}</span><span class="stat-unit">mdpl</span></div>
        </div>
    </div>
    <div class="stat-card card-orange">
        <div class="stat-icon icon-min"><i class="fa-solid fa-mountain-sun"></i></div>
        <div class="stat-info"><span class="stat-title">Ketinggian Terendah</span>
            <div class="stat-value-group"><span class="stat-value">{format_angka(min_ketinggian)}</span><span class="stat-unit">mdpl</span></div>
        </div>
    </div>
    <div class="stat-card card-purple">
        <div class="stat-icon icon-max"><i class="fa-solid fa-mountain"></i></div>
        <div class="stat-info"><span class="stat-title">Ketinggian Tertinggi</span>
            <div class="stat-value-group"><span class="stat-value">{format_angka(max_ketinggian)}</span><span class="stat-unit">mdpl</span></div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
    
    # TOOLBAR (Pencarian, Filter, Tombol Tambah & Export)
    c_search, c_sort, c_spacer, c_add, c_exp = st.columns([2.5, 1.5, 0.8, 1.2, 1.2], vertical_alignment="bottom")
    
    with c_search:
        try:
            search_query = st_keyup("", placeholder="Cari kecamatan...", label_visibility="collapsed", key="search_kecamatan")
        except NameError:
            search_query = st.text_input("", placeholder="Cari kecamatan... (Tekan Enter)", label_visibility="collapsed", key="search_kecamatan")
            
    with c_sort:
        sort_mode = st.selectbox("Urutkan", 
                                 ["Nama (A-Z)", "Nama (Z-A)", "Ketinggian (Terendah)", "Ketinggian (Tertinggi)"], 
                                 label_visibility="collapsed")
            
    df_filtered = df_kecamatan.copy()
    if not df_filtered.empty:
        if sort_mode == "Nama (A-Z)":
            df_filtered = df_filtered.sort_values('nama', ascending=True)
        elif sort_mode == "Nama (Z-A)":
            df_filtered = df_filtered.sort_values('nama', ascending=False)
        elif sort_mode == "Ketinggian (Terendah)":
            df_filtered = df_filtered.sort_values('ketinggian_mdpl', ascending=True, na_position='last')
        elif sort_mode == "Ketinggian (Tertinggi)":
            df_filtered = df_filtered.sort_values('ketinggian_mdpl', ascending=False, na_position='last')

    if search_query:
        df_filtered = df_filtered[df_filtered['nama'].str.contains(search_query, case=False, na=False)]

    with c_spacer:
        st.markdown('<span class="spacer-marker"></span>', unsafe_allow_html=True)
    
    with c_add:
        st.markdown('<span class="btn-tambah-marker"></span>', unsafe_allow_html=True)
        if st.button("Tambah", use_container_width=True, type="primary", icon=":material/add:"):
            modal_tambah()
            
    with c_exp:
        st.markdown('<span class="btn-export-marker"></span>', unsafe_allow_html=True)
        if not df_filtered.empty:
            with st.popover("Export", icon=":material/download:", use_container_width=True):
                st.markdown("<div style='font-size: 13px; font-weight: 600; color: #475569; margin-bottom: 8px;'>Pilih Format:</div>", unsafe_allow_html=True)
                
                df_export = df_filtered[['nama', 'ketinggian_mdpl']].copy()
                df_export.columns = ['Nama Kecamatan', 'Ketinggian (mdpl)']
                df_export['Ketinggian (mdpl)'] = df_export['Ketinggian (mdpl)'].fillna('-')
                df_export.index = range(1, len(df_export) + 1)
                
                # Identifikasi string filter aktif
                filter_teks = ""
                if search_query:
                    filter_teks = f"(Menampilkan hasil pencarian untuk '{search_query}')"
                
                # 1. EXCEL EXPORT
                excel_data = generate_excel_kecamatan(df_export, page_title, filter_teks)
                st.download_button(
                    label="Excel (.xlsx)", 
                    icon=":material/table:",
                    data=excel_data, 
                    file_name="Data_Kecamatan.xlsx", 
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
                
                # 2. PDF EXPORT
                pdf_data = generate_pdf_kecamatan(df_export, page_title, filter_teks)
                if pdf_data:
                    st.download_button(
                        label="PDF (.pdf)", 
                        icon=":material/picture_as_pdf:",
                        data=pdf_data, 
                        file_name="Data_Kecamatan.pdf", 
                        mime="application/pdf",
                        use_container_width=True
                    )
                else:
                    st.caption("PDF gagal dimuat (Library FPDF belum diinstal).")
        else:
            st.button("Export", disabled=True, use_container_width=True, icon=":material/download:")

    # --- PAGINATION ---
    pageSize = 10  
    total_data_tampil = len(df_filtered)
    total_data_sebenarnya = len(df_kecamatan)
    
    if total_data_tampil > 0:
        import math
        total_pages = math.ceil(total_data_tampil / pageSize)
        
        if "page_kecamatan" not in st.session_state:
            st.session_state.page_kecamatan = 1
        
        if st.session_state.page_kecamatan > total_pages:
            st.session_state.page_kecamatan = 1
            
        start_idx = (st.session_state.page_kecamatan - 1) * pageSize
        end_idx = min(start_idx + pageSize, total_data_tampil)
        
        df_paged = df_filtered.reset_index(drop=True).iloc[start_idx:end_idx]
        nomor_urut = start_idx + 1
    else:
        df_paged = pd.DataFrame()
        total_pages = 1
        nomor_urut = 1

    # ==========================================
    # STRUKTUR TABEL
    # ==========================================
    if "expanded_row" not in st.session_state:
        st.session_state.expanded_row = None

    with st.container():
        st.markdown('<span class="table-wrapper-marker" style="display:none;"></span>', unsafe_allow_html=True)
        
        # --- HEADER TABEL ---
        hc1, hc2, hc3, hc4 = st.columns([0.35, 2.7, 1.7, 1.45])
        
        hc1.markdown("<div class='header-text center table-header-marker'>No.</div>", unsafe_allow_html=True)        
        hc2.markdown("<div class='header-text'>Nama Kecamatan</div>", unsafe_allow_html=True)
        hc3.markdown("<div class='header-text'>Ketinggian (mdpl)</div>", unsafe_allow_html=True)
        hc4.markdown("<div class='header-text center'>Aksi</div>", unsafe_allow_html=True)

        # --- ISI TABEL ---
        if not df_paged.empty:
            jumlah_baris = len(df_paged)
            iterasi = 0 
            
            for _, row in df_paged.iterrows():
                is_expanded = (st.session_state.expanded_row == row['id'])
                
                c1, c2, c3, c4 = st.columns([0.35, 2.7, 1.7, 1.45])
                
                kelas_akhir = "baris-terakhir" if iterasi == (jumlah_baris - 1) else ""
                kelas_expanded = "row-expanded" if is_expanded else ""
                
                c1.markdown(f"<div class='row-text center table-row-marker {kelas_akhir} {kelas_expanded}'>{nomor_urut}</div>", unsafe_allow_html=True)                
                c2.markdown(f"<div class='row-text bold'>{row['nama']}</div>", unsafe_allow_html=True)
                c3.markdown(f"<div class='row-text'>{format_ketinggian_ui(row['ketinggian_mdpl'])}</div>", unsafe_allow_html=True)

                with c4:
                    b1, b2, b3 = st.columns([1, 1, 1])
                    with b1:
                        st.markdown('<span class="btn-edit-marker-desktop" style="display:none;"></span>', unsafe_allow_html=True)
                        if st.button("Edit", icon=":material/edit:", key=f"edit_d_{row['id']}", help="Edit Data Kecamatan"):
                            modal_edit(row['id'], row['nama'], row['ketinggian_mdpl'])
                    with b2:
                        st.markdown('<span class="btn-delete-marker-desktop" style="display:none;"></span>', unsafe_allow_html=True)
                        if st.button("Hapus", icon=":material/delete:", key=f"del_d_{row['id']}", help="Hapus Data Kecamatan"):
                            modal_hapus(row['id'], row['nama'])
                    with b3:
                        st.markdown('<span class="btn-expand-marker" style="display:none;"></span>', unsafe_allow_html=True)
                        icon_arah = ":material/keyboard_arrow_up:" if is_expanded else ":material/keyboard_arrow_down:"
                        if st.button("", icon=icon_arah, key=f"exp_{row['id']}"):
                            st.session_state.expanded_row = None if is_expanded else row['id']
                            st.rerun()

                # --- PANEL KHUSUS MOBILE ---
                if is_expanded:
                    with st.container():
                        kelas_panel = " panel-terakhir" if iterasi == (jumlah_baris - 1) else ""
                        st.markdown(f'<span class="mobile-action-marker{kelas_panel}" style="display:none;"></span>', unsafe_allow_html=True)
                        
                        st.markdown(f"""
                        <div class="mobile-expanded-panel">
                            <div class="me-row">
                                <span class="me-label">Ketinggian (mdpl):</span>
                                <span class="me-value">{format_ketinggian_ui(row['ketinggian_mdpl'])}</span>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                        m1, m2 = st.columns(2)
                        with m1:
                            st.markdown('<span class="btn-edit-marker-mobile" style="display:none;"></span>', unsafe_allow_html=True)
                            if st.button("Edit", icon=":material/edit:", key=f"edit_m_{row['id']}"):
                                modal_edit(row['id'], row['nama'], row['ketinggian_mdpl'])
                        with m2:
                            st.markdown('<span class="btn-delete-marker-mobile" style="display:none;"></span>', unsafe_allow_html=True)
                            if st.button("Hapus", icon=":material/delete:", key=f"del_m_{row['id']}"):
                                modal_hapus(row['id'], row['nama'])
                            
                iterasi += 1
                nomor_urut += 1
        else:
            st.markdown("<div style='padding: 20px; text-align: center; color: #64748b;'>", unsafe_allow_html=True)
            if search_query:
                st.info(f'Tidak ada data kecamatan yang mengandung kata "{search_query}"')
            else:
                st.info('Belum ada data kecamatan aktif.')
            st.markdown("</div>", unsafe_allow_html=True)
            
    # --- FOOTER & PAGINATION ---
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
                if st.session_state.page_kecamatan <= 2:
                    start_page = 1
                    end_page = 3
                elif st.session_state.page_kecamatan >= total_pages - 1:
                    start_page = total_pages - 2
                    end_page = total_pages
                else:
                    start_page = st.session_state.page_kecamatan - 1
                    end_page = st.session_state.page_kecamatan + 1
            
            visible_pages = list(range(start_page, end_page + 1))
            total_columns = len(visible_pages) + 2
            
            p_cols = st.columns(total_columns)
            
            # Tombol Previous (❮)
            with p_cols[0]:
                if st.button("", icon=":material/chevron_left:", key="prev_page", disabled=(st.session_state.page_kecamatan == 1)):
                    st.session_state.page_kecamatan -= 1
                    st.rerun()
            
            for idx, i in enumerate(visible_pages):
                with p_cols[idx + 1]:
                    is_active = (i == st.session_state.page_kecamatan)
                    btn_type = "primary" if is_active else "secondary"
                    if st.button(str(i), key=f"page_{i}", type=btn_type):
                        st.session_state.page_kecamatan = i
                        st.rerun()
                        
            # Tombol Next (❯)
            with p_cols[-1]:
                if st.button("", icon=":material/chevron_right:", key="next_page", disabled=(st.session_state.page_kecamatan == total_pages)):
                    st.session_state.page_kecamatan += 1
                    st.rerun()