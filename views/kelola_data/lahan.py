# lahan.py
import streamlit as st
import pandas as pd
import os
import io
import time
from sqlalchemy import text
from datetime import datetime
from components.styles import load_lahan_css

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
@st.dialog("Tambah Data Lahan")
def modal_tambah():
    conn = st.connection("mysql", type="sql")
    
    # Generate list tahun dari (tahun sekarang + 3) sampai 1990
    tahun_sekarang = datetime.now().year
    batas_atas = tahun_sekarang + 3
    batas_bawah = 1990
    list_tahun = list(range(batas_atas, batas_bawah - 1, -1))
    idx_default = list_tahun.index(tahun_sekarang) if tahun_sekarang in list_tahun else 0

    tahun_val = st.selectbox("Tahun Data", options=list_tahun, index=idx_default)
    
    # Menampilkan daftar kecamatan yang belum ada datanya (is_banned = 0) di tahun yang dipilih
    if tahun_val:
        try:
            with conn.session as s:
                query_kec = text("""
                    SELECT id, nama FROM tb_kecamatan 
                    WHERE is_banned = 0 
                    AND id NOT IN (
                        SELECT kecamatan_id FROM tb_luas_lahan 
                        WHERE tahun = :thn AND is_banned = 0
                    )
                    ORDER BY nama ASC
                """)
                raw_kec = s.execute(query_kec, {"thn": tahun_val}).fetchall()
                df_kec = pd.DataFrame(raw_kec, columns=['id', 'nama'])
        except Exception:
            df_kec = pd.DataFrame(columns=['id', 'nama'])
    else:
        df_kec = pd.DataFrame(columns=['id', 'nama'])

    if not df_kec.empty:
        kec_id = st.selectbox("Kecamatan", options=df_kec['id'].tolist(), format_func=lambda x: df_kec[df_kec['id']==x]['nama'].values[0])
    else:
        st.info(f"Semua kecamatan untuk tahun {tahun_val} sudah terdata.")
        kec_id = None
    
    st.markdown("**Lahan Sawah (Ha)**")
    c_s1, c_s2 = st.columns(2)
    val_swh_iri = c_s1.number_input("Sawah Irigasi", min_value=0.0, step=0.1, value=None)
    val_swh_tdh = c_s2.number_input("Sawah Tadah Hujan", min_value=0.0, step=0.1, value=None)

    st.markdown("**Lahan Bukan Sawah (Ha)**")
    val_bks_tgl = st.number_input("Tegalan / Ladang", min_value=0.0, step=0.1, value=None)
    
    pesan_notif = st.empty()
    
    c1, c2 = st.columns(2)
    with c1:
        btn_disabled = (kec_id is None)
        if st.button("Simpan Data", use_container_width=True, type="primary", icon=":material/save:", disabled=btn_disabled):
            try:
                with conn.session as s:
                    cek = s.execute(
                        text("SELECT id, is_banned FROM tb_luas_lahan WHERE kecamatan_id=:kec AND tahun=:thn LIMIT 1"), 
                        {"kec": kec_id, "thn": tahun_val}
                    ).fetchone()
                    
                    if cek:
                        if cek.is_banned == 0:
                            pesan_notif.warning(f"Data lahan untuk kecamatan tersebut pada tahun {tahun_val} sudah terdaftar!", icon=":material/warning:")
                        else:
                            s.execute(
                                text("""UPDATE tb_luas_lahan 
                                        SET is_banned=0, sawah_irigasi=:i1, sawah_tadah_hujan=:t1, bksawah_tegalan_ladang=:b1 
                                        WHERE id=:id"""),
                                {"i1": val_swh_iri, "t1": val_swh_tdh, "b1": val_bks_tgl, "id": cek.id}
                            )
                            s.commit()
                            st.session_state.flash_msg = "Data lahan berhasil ditambahkan!"
                            st.session_state.flash_icon = ":material/check_circle:"
                            st.rerun()
                    else:
                        s.execute(
                            text("""INSERT INTO tb_luas_lahan 
                                    (kecamatan_id, tahun, sawah_irigasi, sawah_tadah_hujan, bksawah_tegalan_ladang, is_banned) 
                                    VALUES (:kec, :thn, :i1, :t1, :b1, 0)"""),
                            {"kec": kec_id, "thn": tahun_val, "i1": val_swh_iri, "t1": val_swh_tdh, "b1": val_bks_tgl}
                        )
                        s.commit()
                        st.session_state.flash_msg = "Data lahan berhasil ditambahkan!"
                        st.session_state.flash_icon = ":material/check_circle:"
                        st.rerun()
            except Exception as e:
                pesan_notif.error(f"Gagal menyimpan data: {e}", icon=":material/error:")
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

@st.dialog("Edit Data Lahan")
def modal_edit(id_lahan, kec_awal, tahun_awal):
    conn = st.connection("mysql", type="sql")
    df_kec = conn.query("SELECT id, nama FROM tb_kecamatan WHERE is_banned=0", ttl=0)

    idx_kec = df_kec.index[df_kec['id'] == kec_awal].tolist()[0] if kec_awal in df_kec['id'].values else 0
    
    # Generate list tahun
    tahun_sekarang = datetime.now().year
    batas_atas = tahun_sekarang + 3
    list_tahun = list(range(batas_atas, 1989, -1))
    idx_thn = list_tahun.index(int(tahun_awal)) if int(tahun_awal) in list_tahun else 0

    # Posisi Tahun ditaruh di atas Kecamatan
    tahun_val = st.selectbox("Tahun Data", options=list_tahun, index=idx_thn, disabled=True)
    kec_id = st.selectbox("Kecamatan", options=df_kec['id'].tolist(), index=idx_kec, format_func=lambda x: df_kec[df_kec['id']==x]['nama'].values[0], disabled=True)
    
    st.markdown("**Lahan Sawah (Ha)**")
    
    k_iri = f"edit_iri_{id_lahan}"
    k_tdh = f"edit_tdh_{id_lahan}"
    k_bks = f"edit_bks_{id_lahan}"

    c_s1, c_s2 = st.columns(2)
    val_swh_iri = c_s1.number_input("Sawah Irigasi", min_value=0.0, step=0.1, value=None, key=k_iri)
    val_swh_tdh = c_s2.number_input("Sawah Tadah Hujan", min_value=0.0, step=0.1, value=None, key=k_tdh)

    st.markdown("**Lahan Bukan Sawah (Ha)**")
    val_bks_tgl = st.number_input("Tegalan / Ladang", min_value=0.0, step=0.1, value=None, key=k_bks)
    
    pesan_notif = st.empty()
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Update Data", use_container_width=True, type="primary", icon=":material/update:"):
            try:
                with conn.session as s:
                    s.execute(
                        text("UPDATE tb_luas_lahan SET sawah_irigasi=:i1, sawah_tadah_hujan=:t1, bksawah_tegalan_ladang=:b1 WHERE id=:id"),
                        {"i1": val_swh_iri, "t1": val_swh_tdh, "b1": val_bks_tgl, "id": int(id_lahan)}
                    )
                    s.commit()
                st.session_state.flash_msg = "Data lahan berhasil diupdate!"
                st.session_state.flash_icon = ":material/check_circle:"
                # Membersihkan key temporary session edit
                st.session_state.pop(k_iri, None)
                st.session_state.pop(k_tdh, None)
                st.session_state.pop(k_bks, None)
                st.rerun()
            except Exception as e:
                pesan_notif.error(f"Gagal mengupdate data: {e}", icon=":material/error:")
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            # Membersihkan key temporary session edit
            st.session_state.pop(k_iri, None)
            st.session_state.pop(k_tdh, None)
            st.session_state.pop(k_bks, None)
            st.rerun()

@st.dialog("Hapus Data Lahan")
def modal_hapus(id_lahan):
    st.markdown('<span class="modal-hapus-marker" style="display:none;"></span>', unsafe_allow_html=True)
    st.warning("Apakah Anda yakin ingin menghapus data lahan ini?")
    pesan_notif = st.empty()
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Ya, Hapus", use_container_width=True, type="primary", icon=":material/delete:"):
            try:
                conn = st.connection("mysql", type="sql")
                with conn.session as s:
                    s.execute(text("UPDATE tb_luas_lahan SET is_banned=1 WHERE id=:id"), {"id": int(id_lahan)})
                    s.commit()
                st.session_state.flash_msg = "Data berhasil dihapus!"
                st.session_state.flash_icon = ":material/check_circle:"
                st.rerun()
            except Exception as e:
                pesan_notif.error(f"Gagal menghapus data: {e}", icon=":material/error:")
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

@st.dialog("Pilih Format Export")
def modal_export(df_export_data, page_title_val):
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    st.write("Pilih format file untuk mengunduh data:")
    c1, c2 = st.columns(2)
    
    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine='xlsxwriter') as writer:
        df_export_data.to_excel(writer, index_label="No", startrow=3, sheet_name='Data')
        workbook = writer.book
        worksheet = writer.sheets['Data']
        title_format = workbook.add_format({'bold': True, 'font_size': 14})
        date_format = workbook.add_format({'italic': True, 'font_size': 11, 'color': '#64748b'})
        header_format = workbook.add_format({'bold': True, 'border': 1, 'bg_color': '#f8fafc', 'align': 'center'})
        cell_format = workbook.add_format({'border': 1})
        
        worksheet.write('A1', f'DATA {page_title_val.upper()}', title_format)
        worksheet.write('A2', f'Tanggal Tarikan: {waktu_sekarang}', date_format)
        for col_num, value in enumerate(df_export_data.columns.insert(0, 'No')):
            worksheet.write(3, col_num, value, header_format)
            
        for row_num in range(len(df_export_data)):
            worksheet.write(row_num + 4, 0, df_export_data.index[row_num], cell_format)
            for c in range(len(df_export_data.columns)):
                val = df_export_data.iloc[row_num, c]
                
                if pd.isna(val) or val is None or str(val).strip() == "" or str(val).strip().lower() == "nan":
                    val_export = "-"
                else:
                    if c > 0: 
                        try:
                            vf = float(val)
                            val_export = int(vf) if vf.is_integer() else vf
                        except Exception:
                            val_export = str(val)
                    else:
                        val_export = str(val)
                        
                worksheet.write(row_num + 4, c + 1, val_export, cell_format)
                
    with c1:
        st.download_button("Unduh Excel", data=excel_buffer, file_name="Data_Lahan.xlsx", use_container_width=True, icon=":material/table_view:")
        
    class PDF(FPDF):
        def header(self):
            self.set_font('Arial', 'B', 14)
            self.cell(0, 8, f'DATA {page_title_val.upper()}', ln=1, align='L')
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
    pdf.cell(60, 8, 'Kecamatan', border=1, fill=True, align='C')
    pdf.cell(20, 8, 'Tahun', border=1, fill=True, align='C')
    pdf.cell(50, 8, 'Sawah Irigasi (Ha)', border=1, fill=True, align='C')
    pdf.cell(50, 8, 'Tadah Hujan (Ha)', border=1, fill=True, align='C')
    pdf.cell(50, 8, 'Tegalan / Ladang (Ha)', border=1, fill=True, align='C', ln=1)
    
    pdf.set_font("Arial", size=9)
    
    def get_pdf_val(val, is_numeric=False):
        if pd.isna(val) or val is None or str(val).strip() == "" or str(val).strip().lower() == "nan":
            return "-"
        if is_numeric:
            try:
                vf = float(val)
                if vf.is_integer(): return f"{int(vf):,}".replace(",", ".")
                else: return f"{vf:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
            except:
                return str(val)
        return str(val)

    for i in range(len(df_export_data)):
        pdf.cell(10, 8, str(df_export_data.index[i]), border=1, align='C')
        pdf.cell(60, 8, get_pdf_val(df_export_data.iloc[i, 0]), border=1) 
        pdf.cell(20, 8, get_pdf_val(df_export_data.iloc[i, 1]), border=1, align='C') 
        pdf.cell(50, 8, get_pdf_val(df_export_data.iloc[i, 2], True), border=1, align='R') 
        pdf.cell(50, 8, get_pdf_val(df_export_data.iloc[i, 3], True), border=1, align='R') 
        pdf.cell(50, 8, get_pdf_val(df_export_data.iloc[i, 4], True), border=1, align='R', ln=1) 
        
    pdf_out = pdf.output(dest='S')
    pdf_bytes = pdf_out.encode('latin-1') if isinstance(pdf_out, str) else bytes(pdf_out)
    
    with c2:
        st.download_button("Unduh PDF", data=pdf_bytes, file_name="Data_Lahan.pdf", mime="application/pdf", use_container_width=True, icon=":material/picture_as_pdf:")

# ==========================================
# CSS
# ==========================================
load_lahan_css()

# ==========================================
# MENANGKAP FLASH MESSAGE NOTIFIKASI TOAST
# ==========================================
if "flash_msg" in st.session_state:
    st.toast(st.session_state.flash_msg, icon=st.session_state.flash_icon)
    del st.session_state.flash_msg
    del st.session_state.flash_icon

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
        <div class="welcome-subtitle">Kelola data {page_title.lower()} dari setiap wilayah kecamatan di Kabupaten Banyumas.</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# DATABASE FETCH & PROSES DATA
# ==========================================
df_lahan = pd.DataFrame()
try:
    # PERBAIKAN: Menambahkan ORDER BY agar data diurutkan berdasarkan Tahun terbaru, lalu Kecamatan A-Z
    query_table = """
        SELECT 
            dl.id, dl.kecamatan_id, dl.tahun as tahun_id, 
            dl.sawah_irigasi, dl.sawah_tadah_hujan, dl.bksawah_tegalan_ladang,
            k.nama as nama_kecamatan,
            dl.tahun as label_tahun
        FROM tb_luas_lahan dl
        JOIN tb_kecamatan k ON dl.kecamatan_id = k.id AND k.is_banned = 0
        WHERE dl.is_banned = 0
        ORDER BY dl.tahun DESC, k.nama ASC
    """
    df_lahan = conn.query(query_table, ttl=0)
    
    if not df_lahan.empty:
        df_lahan['sawah_irigasi_val'] = pd.to_numeric(df_lahan['sawah_irigasi']).fillna(0)
        df_lahan['sawah_tadah_hujan_val'] = pd.to_numeric(df_lahan['sawah_tadah_hujan']).fillna(0)
        df_lahan['bksawah_tegalan_ladang_val'] = pd.to_numeric(df_lahan['bksawah_tegalan_ladang']).fillna(0)
        
        # Penentuan Status
        mask_lengkap = pd.notna(df_lahan['sawah_irigasi']) & pd.notna(df_lahan['sawah_tadah_hujan']) & pd.notna(df_lahan['bksawah_tegalan_ladang'])
        df_lahan['status_data'] = 'Belum Lengkap'
        df_lahan.loc[mask_lengkap, 'status_data'] = 'Lengkap'
        
except Exception as e:
    st.error(f"Terjadi kesalahan koneksi/query: {e}")

def format_angka(angka, fallback="<span class='empty-text'>Belum diisi</span>"):
    if pd.isna(angka) or angka is None or str(angka).strip() == "": return fallback
    try:
        angka_float = float(angka)
        if angka_float.is_integer(): return f"{int(angka_float):,}".replace(",", ".")
        else: return f"{angka_float:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except: return fallback
    
# ==========================================
# CARD UTAMA (Tabel Data)
# ==========================================
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
    
    c_title, c_space, c_add, c_exp = st.columns([4, 1, 1.2, 1.2], vertical_alignment="bottom")
    with c_title:
        st.markdown(f'<div class="table-title-container"><i class="fa-solid fa-table-list"></i> Data Lahan</div>', unsafe_allow_html=True)
    with c_add:
        st.markdown('<span class="btn-tambah-marker"></span>', unsafe_allow_html=True)
        if st.button("Tambah", use_container_width=True, type="primary", icon=":material/add:"):
            modal_tambah()
    with c_exp:
        st.markdown('<span class="btn-export-marker"></span>', unsafe_allow_html=True)
        if not df_lahan.empty:
            if st.button("Export", use_container_width=True, icon=":material/upload:"):
                df_export = df_lahan[['nama_kecamatan', 'label_tahun', 'sawah_irigasi', 'sawah_tadah_hujan', 'bksawah_tegalan_ladang']].copy()
                df_export['nama_kecamatan'] = df_export['nama_kecamatan'].astype(str).str.title()
                df_export.columns = ['Kecamatan', 'Tahun', 'Sawah Irigasi (Ha)', 'Sawah Tadah Hujan (Ha)', 'Tegalan / Ladang (Ha)']
                df_export.index = range(1, len(df_export) + 1)
                modal_export(df_export, page_title)
        else:
            st.button("Export", disabled=True, use_container_width=True, icon=":material/upload:")

    # Table Filters
    st.markdown('<div class="table-filter-marker"></div>', unsafe_allow_html=True)
    cf1, cf2, cf3, cf4 = st.columns(4)
    
    try:
        query_filter_kec = """
            SELECT DISTINCT k.nama 
            FROM tb_luas_lahan dl
            JOIN tb_kecamatan k ON dl.kecamatan_id = k.id 
            WHERE dl.is_banned = 0 AND k.is_banned = 0
            ORDER BY k.nama ASC
        """
        df_kecamatan = conn.query(query_filter_kec, ttl=0)
        list_kecamatan = df_kecamatan['nama'].tolist() if not df_kecamatan.empty else []
    except: list_kecamatan = []
    
    with cf1:
        # Ambil tahun dinamis dari data
        list_tahun = sorted(df_lahan['label_tahun'].unique().tolist(), reverse=True) if not df_lahan.empty else []
        filter_tahun = st.selectbox("Tahun", ["Semua Tahun"] + list_tahun)
    
    with cf2: 
        filter_kecamatan = st.selectbox("Kecamatan", ["Semua Kecamatan"] + list_kecamatan)
        st.markdown('<span class="filter-col-marker"></span>', unsafe_allow_html=True)

    with cf3:
        filter_status = st.selectbox("Status", ["Semua Status", "Lengkap", "Belum Lengkap"])
    
    with cf4:
        try: search_query = st_keyup("Cari kecamatan...", placeholder="Ketik nama...", label_visibility="visible", key="search_lahan")
        except NameError: search_query = st.text_input("Cari kecamatan...", placeholder="Ketik lalu Enter...", label_visibility="visible")

    # Apply Table Filters
    df_table = df_lahan.copy()
    if not df_table.empty:
        if filter_tahun != "Semua Tahun": df_table = df_table[df_table['label_tahun'].astype(str) == str(filter_tahun)]
        if filter_kecamatan != "Semua Kecamatan": df_table = df_table[df_table['nama_kecamatan'] == filter_kecamatan]
        if filter_status != "Semua Status": df_table = df_table[df_table['status_data'] == filter_status]
        if search_query:
            df_table = df_table[df_table['nama_kecamatan'].str.contains(search_query, case=False, na=False)]

    # Pagination Setup
    pageSize = 2 
    total_data_tampil = len(df_table)
    if total_data_tampil > 0:
        import math
        total_pages = math.ceil(total_data_tampil / pageSize)
        if "page_lahan" not in st.session_state: st.session_state.page_lahan = 1
        if st.session_state.page_lahan > total_pages: st.session_state.page_lahan = 1
            
        start_idx = (st.session_state.page_lahan - 1) * pageSize
        end_idx = min(start_idx + pageSize, total_data_tampil)
        df_paged = df_table.reset_index(drop=True).iloc[start_idx:end_idx]
        nomor_urut = start_idx + 1
    else:
        df_paged = pd.DataFrame()
        total_pages = 1
        nomor_urut = 1

    if "expanded_row_lahan" not in st.session_state: st.session_state.expanded_row_lahan = None

    with st.container():
        st.markdown('<span class="table-wrapper-marker"></span>', unsafe_allow_html=True)
        
        hc_ratios = [0.4, 1.6, 0.8, 1.1, 1.1, 1.1, 1.0, 1.3]
        hc = st.columns(hc_ratios)
        
        hc[0].markdown("<div class='header-text center table-header-marker'>No.</div>", unsafe_allow_html=True)        
        hc[1].markdown("<div class='header-text'>Kecamatan</div>", unsafe_allow_html=True)
        hc[2].markdown("<div class='header-text center'>Tahun</div>", unsafe_allow_html=True)
        hc[3].markdown("<div class='header-text right'>Sawah Irigasi (Ha)</div>", unsafe_allow_html=True)
        hc[4].markdown("<div class='header-text right'>Sawah Tadah Hujan (Ha)</div>", unsafe_allow_html=True)
        hc[5].markdown("<div class='header-text right'>Tegalan/Ladang (Ha)</div>", unsafe_allow_html=True)
        hc[6].markdown("<div class='header-text center'>Status</div>", unsafe_allow_html=True)
        hc[7].markdown("<div class='header-text center'>Aksi</div>", unsafe_allow_html=True)

        if not df_paged.empty:
            jumlah_baris = len(df_paged)
            iterasi = 0 
            
            for _, row in df_paged.iterrows():
                is_expanded = (st.session_state.expanded_row_lahan == row['id'])
                c = st.columns(hc_ratios)
                
                kelas_akhir = "baris-terakhir" if iterasi == (jumlah_baris - 1) else ""
                kelas_expanded = "row-expanded" if is_expanded else ""
                
                status_val = str(row['status_data']).lower()
                if status_val == 'lengkap':
                    badge = '<span class="status-badge badge-lengkap">Lengkap</span>'
                else:
                    badge = '<span class="status-badge badge-belum">Belum Lengkap</span>'

                c[0].markdown(f"<div class='row-text center table-row-marker {kelas_akhir} {kelas_expanded}'>{nomor_urut}</div>", unsafe_allow_html=True)                
                c[1].markdown(f"<div class='row-text bold'>{str(row['nama_kecamatan']).title()}</div>", unsafe_allow_html=True)
                c[2].markdown(f"<div class='row-text center'>{int(row['label_tahun']) if pd.notna(row['label_tahun']) else '-'}</div>", unsafe_allow_html=True)
                
                c[3].markdown(f"<div class='row-text right'>{format_angka(row['sawah_irigasi'])}</div>", unsafe_allow_html=True)
                c[4].markdown(f"<div class='row-text right'>{format_angka(row['sawah_tadah_hujan'])}</div>", unsafe_allow_html=True)
                c[5].markdown(f"<div class='row-text right'>{format_angka(row['bksawah_tegalan_ladang'])}</div>", unsafe_allow_html=True)
                c[6].markdown(f"<div class='row-text center'>{badge}</div>", unsafe_allow_html=True)

                with c[7]:
                    b1, b2, b3 = st.columns([1, 1, 1])
                    with b1:
                        st.markdown('<span class="btn-edit-marker-desktop"></span>', unsafe_allow_html=True)
                        if st.button("Edit", icon=":material/edit:", key=f"edit_d_{row['id']}", help="Edit Data"):
                            st.session_state[f"edit_iri_{row['id']}"] = float(row['sawah_irigasi']) if pd.notna(row['sawah_irigasi']) and str(row['sawah_irigasi']).strip() != "" else None
                            st.session_state[f"edit_tdh_{row['id']}"] = float(row['sawah_tadah_hujan']) if pd.notna(row['sawah_tadah_hujan']) and str(row['sawah_tadah_hujan']).strip() != "" else None
                            st.session_state[f"edit_bks_{row['id']}"] = float(row['bksawah_tegalan_ladang']) if pd.notna(row['bksawah_tegalan_ladang']) and str(row['bksawah_tegalan_ladang']).strip() != "" else None
                            modal_edit(row['id'], row['kecamatan_id'], row['tahun_id'])
                    with b2:
                        st.markdown('<span class="btn-delete-marker-desktop"></span>', unsafe_allow_html=True)
                        if st.button("Hapus", icon=":material/delete:", key=f"del_d_{row['id']}", help="Hapus Data"):
                            modal_hapus(row['id'])
                    with b3:
                        st.markdown('<span class="btn-expand-marker"></span>', unsafe_allow_html=True)
                        icon_arah = ":material/keyboard_arrow_up:" if is_expanded else ":material/keyboard_arrow_down:"
                        if st.button("", icon=icon_arah, key=f"exp_{row['id']}"):
                            st.session_state.expanded_row_lahan = None if is_expanded else row['id']
                            st.rerun()

                # --- PANEL EXPANDED KHUSUS MOBILE ---
                if is_expanded:
                    with st.container():
                        st.markdown('<span class="mobile-action-marker"></span>', unsafe_allow_html=True)
                        
                        st.markdown(f"""
                        <div class="mobile-expanded-panel">
                            <div class="me-row mb-10"><span>Tahun Data:</span> <strong>{int(row['label_tahun']) if pd.notna(row['label_tahun']) else '-'}</strong></div>
                            <div class="me-section-title">Lahan Sawah</div>
                            <div class="me-row mb-2"><span>- Irigasi:</span> <strong>{format_angka(row['sawah_irigasi'])}</strong></div>
                            <div class="me-row mb-8"><span>- Tadah Hujan:</span> <strong>{format_angka(row['sawah_tadah_hujan'])}</strong></div>
                            <div class="me-section-title">Lahan Bukan Sawah</div>
                            <div class="me-row mb-8"><span>- Tegalan/Ladang:</span> <strong>{format_angka(row['bksawah_tegalan_ladang'])}</strong></div>
                            <div class="me-row"><span>Status Data:</span> {badge}</div>
                        </div>
                        """, unsafe_allow_html=True)
                        m1, m2 = st.columns(2)
                        with m1:
                            st.markdown('<span class="btn-edit-marker-mobile"></span>', unsafe_allow_html=True)
                            if st.button("Edit", icon=":material/edit:", key=f"edit_m_{row['id']}"):
                                st.session_state[f"edit_iri_{row['id']}"] = float(row['sawah_irigasi']) if pd.notna(row['sawah_irigasi']) and str(row['sawah_irigasi']).strip() != "" else None
                                st.session_state[f"edit_tdh_{row['id']}"] = float(row['sawah_tadah_hujan']) if pd.notna(row['sawah_tadah_hujan']) and str(row['sawah_tadah_hujan']).strip() != "" else None
                                st.session_state[f"edit_bks_{row['id']}"] = float(row['bksawah_tegalan_ladang']) if pd.notna(row['bksawah_tegalan_ladang']) and str(row['bksawah_tegalan_ladang']).strip() != "" else None
                                modal_edit(row['id'], row['kecamatan_id'], row['tahun_id'])
                        with m2:
                            st.markdown('<span class="btn-delete-marker-mobile"></span>', unsafe_allow_html=True)
                            if st.button("Hapus", icon=":material/delete:", key=f"del_m_{row['id']}"):
                                modal_hapus(row['id'])
                            
                iterasi += 1
                nomor_urut += 1
                
        else:
            st.markdown("<div class='empty-state-panel'>", unsafe_allow_html=True)
            st.info('Belum ada data lahan atau data tidak ditemukan.')
            st.markdown("</div>", unsafe_allow_html=True)
            
    # --- FOOTER & KONTROL PAGINATION ---
    col_info, col_pag = st.columns([1, 1], vertical_alignment="center")
    
    with col_info:
        if total_data_tampil > 0:
            st.markdown(f'<div class="footer-info-text">Menampilkan {start_idx + 1} - {end_idx} dari {total_data_tampil} data</div>', unsafe_allow_html=True)
            
    with col_pag:
        if total_pages > 1:
            st.markdown('<span class="pagination-marker"></span>', unsafe_allow_html=True)
            
            max_visible = 3
            if total_pages <= max_visible:
                start_page, end_page = 1, total_pages
            else:
                if st.session_state.page_lahan <= 2:
                    start_page, end_page = 1, 3
                elif st.session_state.page_lahan >= total_pages - 1:
                    start_page, end_page = total_pages - 2, total_pages
                else:
                    start_page = st.session_state.page_lahan - 1
                    end_page = st.session_state.page_lahan + 1
            
            visible_pages = list(range(start_page, end_page + 1))
            total_columns = len(visible_pages) + 2
            p_cols = st.columns(total_columns)
            
            with p_cols[0]:
                if st.button("❮", key="prev_page", disabled=(st.session_state.page_lahan == 1)):
                    st.session_state.page_lahan -= 1
                    st.rerun()
            for idx, i in enumerate(visible_pages):
                with p_cols[idx + 1]:
                    is_active = (i == st.session_state.page_lahan)
                    btn_type = "primary" if is_active else "secondary"
                    if st.button(str(i), key=f"page_{i}", type=btn_type):
                        st.session_state.page_lahan = i
                        st.rerun()
            with p_cols[-1]:
                if st.button("❯", key="next_page", disabled=(st.session_state.page_lahan == total_pages)):
                    st.session_state.page_lahan += 1
                    st.rerun()