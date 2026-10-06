import streamlit as st
import pandas as pd
import os
import io
from sqlalchemy import text
from datetime import datetime
from components.styles import load_komoditas_css

try:
    from st_keyup import st_keyup
except ImportError:
    st.error("Silakan install library st_keyup terlebih dahulu: pip install streamlit-keyup")

try:
    from fpdf import FPDF
except ImportError:
    st.error("Silakan install library fpdf terlebih dahulu: pip install fpdf")

# ==========================================
# FORMATTER
# ==========================================
def format_deskripsi_ui(teks):
    if pd.isna(teks) or teks is None or str(teks).strip() == "" or str(teks).lower() == "nan":
        return '<span style="color: #94a3b8; font-style: italic; font-size: 13px;">Belum diisi</span>'
    return str(teks)

def format_deskripsi_value(teks):
    if pd.isna(teks) or teks is None or str(teks).lower() == "nan":
        return ""
    return str(teks)

# ==========================================
# MODAL
# ==========================================

@st.dialog("Tambah Data Komoditas")
def modal_tambah():
    nama_baru = st.text_input("Nama Komoditas")
    deskripsi_baru = st.text_area("Deskripsi Singkat")
    
    pesan_notif = st.empty()
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Simpan Data", use_container_width=True, type="primary", icon=":material/save:"):
            nama_bersih = nama_baru.strip()
            
            if nama_bersih == "":
                pesan_notif.error("Nama komoditas tidak boleh kosong!", icon=":material/error:")
            else:
                try:
                    conn = st.connection("mysql", type="sql")
                    with conn.session as s:
                        cek_duplikat = s.execute(
                            text("SELECT id, is_banned FROM tb_komoditas WHERE LOWER(nama) = LOWER(:nama) LIMIT 1"),
                            {"nama": nama_bersih}
                        ).fetchone()
                        
                        if cek_duplikat:
                            # Jika is_banned = 1 (data pernah dihapus)
                            if cek_duplikat[1] == 1:
                                s.execute(
                                    text("UPDATE tb_komoditas SET nama=:nama, deskripsi=:desc, is_banned=0 WHERE id=:id"),
                                    {
                                        "nama": nama_bersih, 
                                        "desc": deskripsi_baru if deskripsi_baru.strip() != "" else None,
                                        "id": cek_duplikat[0]
                                    }
                                )
                                s.commit()
                                st.session_state.notif_toast = {"pesan": "Data komoditas berhasil ditambahkan!", "icon": ":material/check_circle:"}
                                st.rerun()
                            else:
                                pesan_notif.warning(f"Komoditas '{nama_bersih}' sudah terdaftar di database!", icon=":material/warning:")
                        else:
                            # Jika data benar-benar baru
                            s.execute(
                                text("INSERT INTO tb_komoditas (kategori_id, nama, deskripsi, is_banned) VALUES (1, :nama, :desc, 0)"),
                                {"nama": nama_bersih, "desc": deskripsi_baru if deskripsi_baru.strip() != "" else None}
                            )
                            s.commit()
                            st.session_state.notif_toast = {"pesan": "Data komoditas berhasil ditambahkan!", "icon": ":material/check_circle:"}
                            st.rerun()
                except Exception as e:
                    error_str = str(e).lower()
                    if "duplicate" in error_str or "1062" in error_str:
                        pesan_notif.warning(f"Komoditas '{nama_bersih}' sudah terdaftar di database!", icon=":material/warning:")
                    else:
                        pesan_notif.error(f"Gagal menyimpan data: {e}", icon=":material/error:")
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

@st.dialog("Edit Data Komoditas")
def modal_edit(id_kom, nama_lama, deskripsi_lama):
    nama_edit = st.text_input("Nama Komoditas", value=nama_lama)
    nilai_awal_deskripsi = format_deskripsi_value(deskripsi_lama)
    deskripsi_edit = st.text_area("Deskripsi Singkat", value=nilai_awal_deskripsi)
    
    pesan_notif = st.empty()
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Update Data", use_container_width=True, type="primary", icon=":material/update:"):
            nama_bersih = nama_edit.strip()
            
            if nama_bersih == "":
                pesan_notif.error("Nama komoditas tidak boleh kosong!", icon=":material/error:")
            else:
                try:
                    conn = st.connection("mysql", type="sql")
                    with conn.session as s:
                        cek_duplikat = s.execute(
                            text("SELECT id FROM tb_komoditas WHERE LOWER(nama) = LOWER(:nama) AND id != :id LIMIT 1"),
                            {"nama": nama_bersih, "id": int(id_kom)}
                        ).fetchone()
                        
                        if cek_duplikat:
                            pesan_notif.warning(f"Komoditas '{nama_bersih}' sudah terdaftar pada data lain!", icon=":material/warning:")
                        else:
                            s.execute(
                                text("UPDATE tb_komoditas SET nama=:nama, deskripsi=:desc WHERE id=:id"),
                                {
                                    "nama": nama_bersih, 
                                    "desc": deskripsi_edit if deskripsi_edit.strip() != "" else None, 
                                    "id": int(id_kom)
                                }
                            )
                            s.commit()
                            st.session_state.notif_toast = {"pesan": "Data komoditas berhasil diupdate!", "icon": ":material/check_circle:"}
                            st.rerun()
                except Exception as e:
                    error_str = str(e).lower()
                    if "duplicate" in error_str or "1062" in error_str:
                        pesan_notif.warning(f"Komoditas '{nama_bersih}' sudah terdaftar pada data lain!", icon=":material/warning:")
                    else:
                        pesan_notif.error(f"Gagal mengupdate data: {e}", icon=":material/error:")
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

@st.dialog("Hapus Data Komoditas")
def modal_hapus(id_kom, nama_kom):
    st.markdown('<span class="modal-hapus-marker" style="display:none;"></span>', unsafe_allow_html=True)
    st.warning(f"Apakah Anda yakin ingin menghapus komoditas **{nama_kom}**?")
    pesan_notif = st.empty()
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Ya, Hapus", use_container_width=True, type="primary", icon=":material/delete:"):
            try:
                conn = st.connection("mysql", type="sql")
                with conn.session as s:
                    s.execute(
                        text("UPDATE tb_komoditas SET is_banned=1 WHERE id=:id"),
                        {"id": int(id_kom)}
                    )
                    s.commit()
                st.session_state.notif_toast = {"pesan": f"Komoditas {nama_kom} berhasil dihapus!", "icon": ":material/delete_sweep:"}
                st.rerun()
            except Exception as e:
                pesan_notif.error(f"Gagal menghapus data: {e}", icon=":material/error:")
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

def generate_excel_komoditas(df_export_data, page_title_val, filter_teks=""):
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    excel_buffer = io.BytesIO()
    
    with pd.ExcelWriter(excel_buffer, engine='xlsxwriter') as writer:
        workbook = writer.book
        
        title_format = workbook.add_format({'bold': True, 'font_size': 14})
        filter_format = workbook.add_format({'font_size': 11, 'color': '#0369a1', 'italic': True})
        date_format = workbook.add_format({'italic': True, 'font_size': 11, 'color': '#64748b'})
        header_format = workbook.add_format({'bold': True, 'border': 1, 'bg_color': '#f8fafc', 'align': 'center'})
        cell_format = workbook.add_format({'border': 1, 'text_wrap': True, 'valign': 'top'})
        
        row_idx = 1
        offset = 0
        
        # Header Info
        worksheet = workbook.add_worksheet('Data')
        worksheet.write('A1', f'DATA {page_title_val.upper()}', title_format)
        
        if filter_teks:
            worksheet.write(row_idx, 0, filter_teks, filter_format)
            row_idx += 1
            offset += 1
            
        worksheet.write(row_idx, 0, f'Tanggal Tarikan: {waktu_sekarang}', date_format)
        
        # Table Headers
        header_row = 3 + offset
        for col_num, value in enumerate(df_export_data.columns.insert(0, 'No')):
            worksheet.write(header_row, col_num, value, header_format)
            
        # Table Data
        for row_num in range(len(df_export_data)):
            worksheet.write(row_num + header_row + 1, 0, df_export_data.index[row_num], cell_format)
            worksheet.write(row_num + header_row + 1, 1, str(df_export_data.iloc[row_num, 0]), cell_format)
            
            desc_excel = str(df_export_data.iloc[row_num, 1])
            if pd.isna(df_export_data.iloc[row_num, 1]) or desc_excel.lower() == 'nan' or desc_excel.strip() == "":
                desc_excel = "-"
                
            worksheet.write(row_num + header_row + 1, 2, desc_excel, cell_format)
            
        worksheet.set_column('A:A', 6)
        worksheet.set_column('B:B', 30)
        worksheet.set_column('C:C', 50)
        
    return excel_buffer.getvalue()

def generate_pdf_komoditas(df_export_data, page_title_val, filter_teks=""):
    if FPDF is None:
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
    pdf.cell(50, 8, 'Nama Komoditas', border=1, fill=True, align='C')
    pdf.cell(125, 8, 'Deskripsi', border=1, fill=True, align='C', ln=1)
    
    def hitung_baris(pdf_obj, text, width):
        baris = 0
        for paragraf in str(text).split('\n'):
            words = paragraf.split(' ')
            baris_paragraf = 1
            baris_saat_ini = ""
            for word in words:
                if baris_saat_ini == "":
                    baris_saat_ini = word
                else:
                    test_line = baris_saat_ini + " " + word
                    if pdf_obj.get_string_width(test_line) > (width - 4): 
                        baris_paragraf += 1
                        baris_saat_ini = word
                    else:
                        baris_saat_ini = test_line
            baris += baris_paragraf
        return max(1, baris)

    # Isi Data Tabel
    pdf.set_font("Arial", size=10)
    for i in range(len(df_export_data)):
        nama_val = str(df_export_data.iloc[i, 0])
        desc_val = str(df_export_data.iloc[i, 1])
        
        if pd.isna(df_export_data.iloc[i, 1]) or desc_val.lower() == 'nan' or desc_val.strip() == "":
            desc_val = "-"
            
        baris_nama = hitung_baris(pdf, nama_val, 50)
        baris_desc = hitung_baris(pdf, desc_val, 125)
        max_baris = max(baris_nama, baris_desc)
        
        tinggi_baris = 6
        tinggi_total = max_baris * tinggi_baris
        
        if pdf.get_y() + tinggi_total > 275:
            pdf.add_page()
            
        pos_x = pdf.get_x()
        pos_y = pdf.get_y()
        
        pdf.rect(pos_x, pos_y, 15, tinggi_total)
        pdf.rect(pos_x + 15, pos_y, 50, tinggi_total)
        pdf.rect(pos_x + 65, pos_y, 125, tinggi_total)
        
        pdf.set_xy(pos_x, pos_y)
        pdf.cell(15, tinggi_total, str(df_export_data.index[i]), align='C')
        
        pdf.set_xy(pos_x + 15, pos_y)
        if baris_nama > 1:
            pdf.multi_cell(50, tinggi_baris, nama_val, align='L')
        else:
            pdf.cell(50, tinggi_total, nama_val, align='L')
            
        pdf.set_xy(pos_x + 65, pos_y)
        if baris_desc > 1:
            pdf.multi_cell(125, tinggi_baris, desc_val, align='L')
        else:
            pdf.cell(125, tinggi_total, desc_val, align='L')
            
        pdf.set_xy(pos_x, pos_y + tinggi_total)
        
    pdf_out = pdf.output(dest='S')
    pdf_bytes = pdf_out.encode('latin-1') if isinstance(pdf_out, str) else bytes(pdf_out)
    return pdf_bytes

# ==========================================
# CSS
# ==========================================
load_komoditas_css()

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
except Exception as e:
    pass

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
    <div class="welcome-logo-container">
        {logo_html}
    </div>
    <div class="welcome-text">
        <div class="welcome-title">Kelola {page_title}</div>
        <div class="welcome-subtitle">Kelola data {page_title.lower()} tanaman pangan yang digunakan dalam sistem.</div>
    </div>
</div>
""", unsafe_allow_html=True)

if "notif_toast" in st.session_state:
    st.toast(st.session_state.notif_toast["pesan"], icon=st.session_state.notif_toast["icon"])
    del st.session_state.notif_toast

# ==========================================
# DATABASE
# ==========================================
df_komoditas = pd.DataFrame()

try:
    conn = st.connection("mysql", type="sql")
    query_table = "SELECT id, nama, deskripsi FROM tb_komoditas WHERE is_banned = 0"
    df_komoditas = conn.query(query_table, ttl=0)
    
    if not df_komoditas.empty:
        df_komoditas['nama'] = df_komoditas['nama'].str.title()
        
        df_komoditas['deskripsi'] = df_komoditas['deskripsi'].apply(
            lambda x: str(x).strip()[0].upper() + str(x).strip()[1:] if pd.notna(x) and str(x).strip() != "" and str(x).lower() != "nan" else x
        )
        
except Exception as e:
    st.error(f"Terjadi kesalahan koneksi/query: {e}")

# ==========================================
# TABLE SECTION
# ==========================================
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
    
    # TOOLBAR (Pencarian, Filter, Tombol Tambah & Export)
    c_search, c_sort, c_spacer, c_add, c_exp = st.columns([2.5, 1.5, 0.8, 1.2, 1.2], vertical_alignment="bottom")
    
    with c_search:
        try:
            search_query = st_keyup("", placeholder="Cari komoditas...", label_visibility="collapsed", key="search_komoditas")
        except NameError:
            search_query = st.text_input("", placeholder="Cari komoditas... (Tekan Enter)", label_visibility="collapsed", key="search_komoditas")
            
    with c_sort:
        sort_mode = st.selectbox("Urutkan", 
                                 ["Nama (A-Z)", "Nama (Z-A)"], 
                                 label_visibility="collapsed")
            
    df_filtered = df_komoditas.copy()
    filter_list = []
    
    if not df_filtered.empty:
        if sort_mode == "Nama (A-Z)":
            df_filtered = df_filtered.sort_values('nama', ascending=True)
            filter_list.append("Urutan A-Z")
        elif sort_mode == "Nama (Z-A)":
            df_filtered = df_filtered.sort_values('nama', ascending=False)
            filter_list.append("Urutan Z-A")

    if search_query:
        df_filtered = df_filtered[df_filtered['nama'].str.contains(search_query, case=False, na=False)]
        filter_list.append(f"Pencarian '{search_query}'")

    filter_teks = f"(Filter aktif: {', '.join(filter_list)})" if filter_list else ""

    with c_spacer:
        st.markdown('<span class="spacer-marker"></span>', unsafe_allow_html=True)
    
    with c_add:
        st.markdown('<span class="btn-tambah-marker"></span>', unsafe_allow_html=True)
        if st.button("Tambah", use_container_width=True, type="primary", icon=":material/add:"):
            modal_tambah()
            
    # MENGGUNAKAN PLACEHOLDER UNTUK TOMBOL EXPORT AGAR BISA MENGAMBIL DATA FILTER TERAKHIR
    with c_exp:
        st.markdown('<span class="btn-export-marker"></span>', unsafe_allow_html=True)
        export_placeholder = st.empty()

    with export_placeholder.container():
        if not df_filtered.empty:
            with st.popover("Export", icon=":material/download:", use_container_width=True):
                st.markdown("<div style='font-size: 13px; font-weight: 600; color: #475569; margin-bottom: 8px;'>Pilih Format:</div>", unsafe_allow_html=True)
                
                df_export = df_filtered[['nama', 'deskripsi']].copy()
                df_export.columns = ['Nama Komoditas', 'Deskripsi']
                df_export.index = range(1, len(df_export) + 1)
                
                # 1. EXCEL EXPORT
                excel_data = generate_excel_komoditas(df_export, page_title, filter_teks)
                st.download_button(
                    label="Excel (.xlsx)", 
                    icon=":material/table:",
                    data=excel_data, 
                    file_name="Data_Komoditas.xlsx", 
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
                
                # 2. PDF EXPORT
                pdf_data = generate_pdf_komoditas(df_export, page_title, filter_teks)
                if pdf_data:
                    st.download_button(
                        label="PDF (.pdf)", 
                        icon=":material/picture_as_pdf:",
                        data=pdf_data, 
                        file_name="Data_Komoditas.pdf", 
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
    total_data_sebenarnya = len(df_komoditas)
    
    if total_data_tampil > 0:
        import math
        total_pages = math.ceil(total_data_tampil / pageSize)
        
        if "page_komoditas" not in st.session_state:
            st.session_state.page_komoditas = 1
        
        if st.session_state.page_komoditas > total_pages:
            st.session_state.page_komoditas = 1
            
        start_idx = (st.session_state.page_komoditas - 1) * pageSize
        end_idx = min(start_idx + pageSize, total_data_tampil)
        
        df_paged = df_filtered.reset_index(drop=True).iloc[start_idx:end_idx]
        nomor_urut = start_idx + 1
    else:
        df_paged = pd.DataFrame()
        total_pages = 1
        nomor_urut = 1

    # ==========================================
    # STRUKTUR TABEL (HEADER & ISI)
    # ==========================================
    if "expanded_row" not in st.session_state:
        st.session_state.expanded_row = None

    with st.container():
        st.markdown('<span class="table-wrapper-marker"></span>', unsafe_allow_html=True)
        
        # --- HEADER TABEL ---
        hc1, hc2, hc3, hc4 = st.columns([0.35, 1.5, 2.9, 1.45])
        
        hc1.markdown("<div class='header-text center table-header-marker'>No.</div>", unsafe_allow_html=True)        
        hc2.markdown("<div class='header-text'>Nama Komoditas</div>", unsafe_allow_html=True)
        hc3.markdown("<div class='header-text'>Deskripsi</div>", unsafe_allow_html=True)
        hc4.markdown("<div class='header-text center'>Aksi</div>", unsafe_allow_html=True)

        # --- ISI TABEL ---
        if not df_paged.empty:
            jumlah_baris = len(df_paged)
            iterasi = 0 
            
            for _, row in df_paged.iterrows():
                is_expanded = (st.session_state.expanded_row == row['id'])
                
                c1, c2, c3, c4 = st.columns([0.35, 1.5, 2.9, 1.45])
                
                kelas_akhir = "baris-terakhir" if iterasi == (jumlah_baris - 1) and not is_expanded else ""
                kelas_expanded = "row-expanded" if is_expanded else ""
                
                desc_val = format_deskripsi_ui(row['deskripsi'])

                c1.markdown(f"<div class='row-text center table-row-marker {kelas_akhir} {kelas_expanded}'>{nomor_urut}</div>", unsafe_allow_html=True)                
                c2.markdown(f"<div class='row-text bold'>{row['nama']}</div>", unsafe_allow_html=True)
                c3.markdown(f"<div class='row-text deskripsi-text'>{desc_val}</div>", unsafe_allow_html=True)

                with c4:
                    b1, b2, b3 = st.columns([1, 1, 1])
                    with b1:
                        st.markdown('<span class="btn-edit-marker-desktop"></span>', unsafe_allow_html=True)
                        if st.button("Edit", icon=":material/edit:", key=f"edit_d_{row['id']}", help="Edit Data Komoditas"):
                            modal_edit(row['id'], row['nama'], row['deskripsi'])
                    with b2:
                        st.markdown('<span class="btn-delete-marker-desktop"></span>', unsafe_allow_html=True)
                        if st.button("Hapus", icon=":material/delete:", key=f"del_d_{row['id']}", help="Hapus Data Komoditas"):
                            modal_hapus(row['id'], row['nama'])
                    with b3:
                        st.markdown('<span class="btn-expand-marker"></span>', unsafe_allow_html=True)
                        icon_arah = ":material/keyboard_arrow_up:" if is_expanded else ":material/keyboard_arrow_down:"
                        if st.button("", icon=icon_arah, key=f"exp_{row['id']}"):
                            st.session_state.expanded_row = None if is_expanded else row['id']
                            st.rerun()

                # --- PANEL KHUSUS MOBILE ---
                if is_expanded:
                    with st.container():
                        marker_class = "mobile-action-marker expanded-terakhir" if iterasi == (jumlah_baris - 1) else "mobile-action-marker"
                        st.markdown(f'<span class="{marker_class}"></span>', unsafe_allow_html=True)
                        
                        st.markdown(f"""
                        <div style="padding: 0 0 12px 0; font-size: 13px; color: #475569; border-bottom: 1px solid #e2e8f0; margin-bottom: 12px;">
                            <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:4px;">
                                <span style="flex-shrink: 0; margin-right: 12px;">Deskripsi:</span> 
                                <strong style="text-align: right; word-break: break-word;">{desc_val}</strong>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                        m1, m2 = st.columns(2)
                        with m1:
                            st.markdown('<span class="btn-edit-marker-mobile"></span>', unsafe_allow_html=True)
                            if st.button("Edit", icon=":material/edit:", key=f"edit_m_{row['id']}"):
                                modal_edit(row['id'], row['nama'], row['deskripsi'])
                        with m2:
                            st.markdown('<span class="btn-delete-marker-mobile"></span>', unsafe_allow_html=True)
                            if st.button("Hapus", icon=":material/delete:", key=f"del_m_{row['id']}"):
                                modal_hapus(row['id'], row['nama'])
                            
                iterasi += 1
                nomor_urut += 1
        else:
            st.markdown("<div class='empty-state-info'>", unsafe_allow_html=True)
            if search_query:
                st.info(f'Tidak ada data komoditas yang mengandung kata "{search_query}"')
            else:
                st.info('Belum ada data komoditas aktif.')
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
                if st.session_state.page_komoditas <= 2:
                    start_page = 1
                    end_page = 3
                elif st.session_state.page_komoditas >= total_pages - 1:
                    start_page = total_pages - 2
                    end_page = total_pages
                else:
                    start_page = st.session_state.page_komoditas - 1
                    end_page = st.session_state.page_komoditas + 1
            
            visible_pages = list(range(start_page, end_page + 1))
            total_columns = len(visible_pages) + 2
            
            p_cols = st.columns(total_columns)
            
            with p_cols[0]:
                if st.button("", icon=":material/chevron_left:", key="prev_page", disabled=(st.session_state.page_komoditas == 1)):
                    st.session_state.page_komoditas -= 1
                    st.rerun()
            
            for idx, i in enumerate(visible_pages):
                with p_cols[idx + 1]:
                    is_active = (i == st.session_state.page_komoditas)
                    btn_type = "primary" if is_active else "secondary"
                    if st.button(str(i), key=f"page_{i}", type=btn_type):
                        st.session_state.page_komoditas = i
                        st.rerun()
                        
            with p_cols[-1]:
                if st.button("", icon=":material/chevron_right:", key="next_page", disabled=(st.session_state.page_komoditas == total_pages)):
                    st.session_state.page_komoditas += 1
                    st.rerun()