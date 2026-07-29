import streamlit as st
import pandas as pd
import os
import base64
import io
from sqlalchemy import text

try:
    from st_keyup import st_keyup
except ImportError:
    st.error("Silakan install library st_keyup terlebih dahulu: pip install streamlit-keyup")

# ==========================================
# 0. DEKLARASI MODAL / DIALOG (Streamlit >= 1.34)
# ==========================================
@st.dialog("Tambah Data Kecamatan")
def modal_tambah():
    nama_baru = st.text_input("Nama Kecamatan")
    ketinggian_baru = st.number_input("Ketinggian (mdpl)", value=None, min_value=0.0, step=1.0, placeholder="Kosongkan jika belum tahu")
    
    if st.button("Simpan Data", use_container_width=True, type="primary"):
        if nama_baru.strip() == "":
            st.error("Nama kecamatan tidak boleh kosong!")
        else:
            try:
                conn = st.connection("mysql", type="sql")
                with conn.session as s:
                    s.execute(
                        text("INSERT INTO tb_kecamatan (nama, ketinggian_mdpl, is_banned) VALUES (:nama, :ket, 0)"),
                        {"nama": nama_baru, "ket": ketinggian_baru}
                    )
                    s.commit()
                st.success("Data berhasil ditambahkan!")
                st.rerun()
            except Exception as e:
                st.error(f"Gagal menyimpan data: {e}")

@st.dialog("Edit Data Kecamatan")
def modal_edit(id_kec, nama_lama, ket_lama):
    nama_edit = st.text_input("Nama Kecamatan", value=nama_lama)
    nilai_awal_ket = float(ket_lama) if pd.notna(ket_lama) else None
    
    ket_edit = st.number_input("Ketinggian (mdpl)", value=nilai_awal_ket, min_value=0.0, step=1.0, placeholder="Kosongkan jika belum tahu")
    
    if st.button("Update Data", use_container_width=True, type="primary"):
        if nama_edit.strip() == "":
            st.error("Nama kecamatan tidak boleh kosong!")
        else:
            try:
                conn = st.connection("mysql", type="sql")
                with conn.session as s:
                    s.execute(
                        text("UPDATE tb_kecamatan SET nama=:nama, ketinggian_mdpl=:ket WHERE id=:id"),
                        {"nama": nama_edit, "ket": ket_edit, "id": id_kec}
                    )
                    s.commit()
                st.success("Data berhasil diupdate!")
                st.rerun()
            except Exception as e:
                st.error(f"Gagal mengupdate data: {e}")

@st.dialog("Hapus Data Kecamatan")
def modal_hapus(id_kec, nama_kec):
    st.warning(f"Apakah Anda yakin ingin menghapus kecamatan **{nama_kec}**?")
    
    if st.button("Ya, Hapus!", use_container_width=True, type="primary"):
        try:
            conn = st.connection("mysql", type="sql")
            with conn.session as s:
                s.execute(
                    text("UPDATE tb_kecamatan SET is_banned=1 WHERE id=:id"),
                    {"id": id_kec}
                )
                s.commit()
            st.success("Data berhasil dihapus!")
            st.rerun()
        except Exception as e:
            st.error(f"Gagal menghapus data: {e}")


# ==========================================
# 1. LOAD CSS KHUSUS HALAMAN INI
# ==========================================
def load_kecamatan_css():
    try:
        with open("assets/kelola_data/kecamatan.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

load_kecamatan_css()

# ==========================================
# 2. WELCOME BANNER 
# ==========================================
def get_image_base64(image_path):
    try:
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode('utf-8')
    except Exception:
        return ""

logo_path = "assets/images/logo.png"
logo_base64 = get_image_base64(logo_path) if os.path.exists(logo_path) else ""

if logo_base64:
    logo_html = f'<img src="data:image/png;base64,{logo_base64}" class="welcome-img" alt="Logo">'
else:
    logo_html = '<svg xmlns="http://www.w3.org/2000/svg" class="welcome-img" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 8v8"/><path d="M12 12c-2 0-3-1-3-3"/><path d="M12 16c-2.5 0-4-1.5-4-3"/></svg>'

st.markdown(f"""
<div class="welcome-banner">
    <div class="welcome-logo-container">
        {logo_html}
    </div>
    <div class="welcome-text">
        <div class="welcome-title">Kelola Kecamatan</div>
        <div class="welcome-subtitle">Kelola data kecamatan yang digunakan sebagai referensi wilayah dalam sistem.</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# 3. AMBIL DATA DARI DATABASE
# ==========================================
total_kecamatan = 0
rata_ketinggian = None
min_ketinggian = None
max_ketinggian = None
df_kecamatan = pd.DataFrame()

try:
    conn = st.connection("mysql", type="sql")
    
    # Ambil Statistik
    query_stats = """
        SELECT COUNT(id) as total_kecamatan, AVG(ketinggian_mdpl) as rata_ketinggian, 
               MIN(ketinggian_mdpl) as min_ketinggian, MAX(ketinggian_mdpl) as max_ketinggian
        FROM tb_kecamatan WHERE is_banned = 0
    """
    df_stats = conn.query(query_stats)
    if not df_stats.empty:
        total_kecamatan = int(df_stats.iloc[0]['total_kecamatan']) if pd.notna(df_stats.iloc[0]['total_kecamatan']) else 0
        rata_ketinggian = df_stats.iloc[0]['rata_ketinggian']
        min_ketinggian = df_stats.iloc[0]['min_ketinggian']
        max_ketinggian = df_stats.iloc[0]['max_ketinggian']

    # Ambil Data Tabel (Default urut berdasarkan ID)
    query_table = "SELECT id, nama, ketinggian_mdpl FROM tb_kecamatan WHERE is_banned = 0"
    df_kecamatan = conn.query(query_table)

except Exception as e:
    st.error(f"Terjadi kesalahan koneksi/query: {e}")

# ==========================================
# 3.5. HANDLE KLIK TOMBOL (QUERY PARAMS) & SORTING
# ==========================================
# Inisialisasi state untuk sorting jika belum ada
if 'sort_col' not in st.session_state:
    st.session_state.sort_col = 'nama'
if 'sort_asc' not in st.session_state:
    st.session_state.sort_asc = True

action = st.query_params.get("action")
item_id = st.query_params.get("id")
sort_param = st.query_params.get("sort")

if sort_param:
    # Update state sorting berdasarkan klik
    if sort_param == 'nama':
        if st.session_state.sort_col == 'nama':
            st.session_state.sort_asc = not st.session_state.sort_asc
        else:
            st.session_state.sort_col = 'nama'
            st.session_state.sort_asc = True
    elif sort_param == 'ket':
        if st.session_state.sort_col == 'ketinggian_mdpl':
            st.session_state.sort_asc = not st.session_state.sort_asc
        else:
            st.session_state.sort_col = 'ketinggian_mdpl'
            st.session_state.sort_asc = True
    
    st.query_params.clear()
    st.rerun()

elif action:
    st.query_params.clear()
    if action == "add":
        modal_tambah()
    elif action in ["edit", "delete"] and item_id:
        try:
            item_data = df_kecamatan[df_kecamatan['id'] == int(item_id)]
            if not item_data.empty:
                nama_target = item_data.iloc[0]['nama']
                ket_target = item_data.iloc[0]['ketinggian_mdpl']
                if action == "edit":
                    modal_edit(item_id, nama_target, ket_target)
                elif action == "delete":
                    modal_hapus(item_id, nama_target)
        except ValueError:
            pass

# ==========================================
# 4. FUNGSI FORMAT DATA (HANDLING NULL)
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
# 5. RENDER TAMPILAN STATISTIK & TABEL 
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
    
    col_search, col_action = st.columns([1, 1])
    with col_search:
        try:
            search_query = st_keyup("", placeholder="Cari kecamatan...", label_visibility="collapsed", key="search_kecamatan")
        except NameError:
            search_query = st.text_input("", placeholder="Cari kecamatan... (Tekan Enter)", label_visibility="collapsed", key="search_kecamatan")
            
    # Copy Data & Apply Sorting
    df_filtered = df_kecamatan.copy()
    
    # Pastikan data ada sebelum disort
    if not df_filtered.empty:
        # Lakukan sorting berdasarkan state
        df_filtered = df_filtered.sort_values(by=st.session_state.sort_col, ascending=st.session_state.sort_asc, na_position='last')

    # Apply Pencarian
    if search_query:
        df_filtered = df_filtered[df_filtered['nama'].str.contains(search_query, case=False, na=False)]

    # Generate Excel (Ubah NaN jadi '-')
    excel_href = "#"
    if not df_filtered.empty:
        excel_buffer = io.BytesIO()
        df_export = df_filtered[['nama', 'ketinggian_mdpl']].copy()
        df_export.columns = ['Nama Kecamatan', 'Ketinggian (mdpl)']
        df_export['Ketinggian (mdpl)'] = df_export['Ketinggian (mdpl)'].fillna('-')
        
        df_export.index += 1
        df_export.to_excel(excel_buffer, index_label="No")
        
        b64_excel = base64.b64encode(excel_buffer.getvalue()).decode()
        excel_href = f"data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,{b64_excel}"
    
    # Render Toolbar Actions
    with col_action:
        st.markdown(f"""
        <div class="toolbar-right-actions">
            <a href="?action=add" target="_self" class="btn-solid" style="text-decoration:none;"><i class="fa-solid fa-plus"></i> Tambah Kecamatan</a>
            <a href="{excel_href}" download="Data_Kecamatan.xlsx" class="btn-outline" style="text-decoration:none;"><i class="fa-regular fa-file-excel"></i> Export Excel</a>
        </div>
        """, unsafe_allow_html=True)

    # Menyiapkan Ikon Sorting untuk Header HTML
    icon_nama = '<i class="fa-solid fa-sort" style="color: #cbd5e1; margin-left: 6px;"></i>'
    icon_ket = '<i class="fa-solid fa-sort" style="color: #cbd5e1; margin-left: 6px;"></i>'
    
    if st.session_state.sort_col == 'nama':
        if st.session_state.sort_asc:
            icon_nama = '<i class="fa-solid fa-sort-up" style="color: #166534; margin-left: 6px;"></i>'
        else:
            icon_nama = '<i class="fa-solid fa-sort-down" style="color: #166534; margin-left: 6px;"></i>'
            
    if st.session_state.sort_col == 'ketinggian_mdpl':
        if st.session_state.sort_asc:
            icon_ket = '<i class="fa-solid fa-sort-up" style="color: #166534; margin-left: 6px;"></i>'
        else:
            icon_ket = '<i class="fa-solid fa-sort-down" style="color: #166534; margin-left: 6px;"></i>'


    # Render Baris Tabel HTML
    rows_html = ""
    if not df_filtered.empty:
        # Menambahkan nomor urut (idx) secara manual agar nomor tetap berurutan meski disort
        nomor_urut = 1
        for _, row in df_filtered.iterrows():
            rows_html += f"""<tr>
<td class="text-center">{nomor_urut}</td>
<td style="font-weight: 600; color: #0f172a;">{row['nama']}</td>
<td>{format_ketinggian_ui(row['ketinggian_mdpl'])}</td>
<td>
<div class="action-btns">
<a href="?action=edit&id={row['id']}" target="_self" class="btn-icon btn-edit" title="Edit" style="text-decoration: none; display: flex;"><i class="fa-solid fa-pen"></i></a>
<a href="?action=delete&id={row['id']}" target="_self" class="btn-icon btn-delete" title="Hapus" style="text-decoration: none; display: flex;"><i class="fa-solid fa-trash"></i></a>
</div>
</td>
</tr>"""
            nomor_urut += 1
    else:
        if search_query:
            rows_html = f'<tr><td colspan="4" class="text-center" style="padding: 30px; color: #64748b;">Tidak ada data kecamatan yang mengandung kata "<b>{search_query}</b>"</td></tr>'
        else:
            rows_html = '<tr><td colspan="4" class="text-center" style="padding: 30px; color: #64748b;">Belum ada data kecamatan aktif.</td></tr>'

    total_data_tampil = len(df_filtered)
    total_data_sebenarnya = len(df_kecamatan)

    st.markdown(f"""
<div class="table-wrapper">
<div style="overflow-x: auto;">
<table class="table-kecamatan">
<thead>
<tr>
<th class="text-center" width="60">No.</th>
<th style="cursor: pointer;" title="Urutkan"><a href="?sort=nama" target="_self" style="text-decoration:none; color:inherit;">Nama Kecamatan {icon_nama}</a></th>
<th style="cursor: pointer;" title="Urutkan"><a href="?sort=ket" target="_self" style="text-decoration:none; color:inherit;">Ketinggian (mdpl) {icon_ket}</a></th>
<th class="text-center" width="120">Aksi</th>
</tr>
</thead>
<tbody>
{rows_html}
</tbody>
</table>
</div>
<div class="pagination-container" style="border-top: none; padding-bottom: 0;">
<div class="pagination-info">Menampilkan {total_data_tampil} dari {total_data_sebenarnya} data kecamatan</div>
<div class="pagination-pages">
<a href="#" class="page-item"><i class="fa-solid fa-chevron-left"></i></a>
<a href="#" class="page-item active">1</a>
<a href="#" class="page-item"><i class="fa-solid fa-chevron-right"></i></a>
</div>
</div>
</div>
""", unsafe_allow_html=True)