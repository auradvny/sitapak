import streamlit as st
import pandas as pd
import os
import base64
import io
from sqlalchemy import text
from components.styles import load_kecamatan_css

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
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Simpan Data", use_container_width=True, type="primary", icon=":material/save:"):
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
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

@st.dialog("Edit Data Kecamatan")
def modal_edit(id_kec, nama_lama, ket_lama):
    nama_edit = st.text_input("Nama Kecamatan", value=nama_lama)
    nilai_awal_ket = float(ket_lama) if pd.notna(ket_lama) else None
    
    ket_edit = st.number_input("Ketinggian (mdpl)", value=nilai_awal_ket, min_value=0.0, step=1.0, placeholder="Kosongkan jika belum tahu")
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Update Data", use_container_width=True, type="primary", icon=":material/update:"):
            if nama_edit.strip() == "":
                st.error("Nama kecamatan tidak boleh kosong!")
            else:
                try:
                    conn = st.connection("mysql", type="sql")
                    with conn.session as s:
                        s.execute(
                            text("UPDATE tb_kecamatan SET nama=:nama, ketinggian_mdpl=:ket WHERE id=:id"),
                            {"nama": nama_edit, "ket": ket_edit, "id": int(id_kec)}
                        )
                        s.commit()
                    st.success("Data berhasil diupdate!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Gagal mengupdate data: {e}")
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

@st.dialog("Hapus Data Kecamatan")
def modal_hapus(id_kec, nama_kec):
    st.warning(f"Apakah Anda yakin ingin menghapus kecamatan **{nama_kec}**?")
    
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
                st.success("Data berhasil dihapus!")
                st.rerun()
            except Exception as e:
                st.error(f"Gagal menghapus data: {e}")
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

# ==========================================
# 1. LOAD CSS KHUSUS HALAMAN INI
# ==========================================


load_kecamatan_css()

# ==========================================
# 2. BREADCRUMB & WELCOME BANNER (DINAMIS DARI DB)
# ==========================================
# Menangkap path lengkap dari file yang sedang dijalankan
current_filepath = os.path.abspath(__file__)

# Mengambil bagian path setelah folder 'views' (menyesuaikan struktur app.py Anda)
# Misalnya dari ".../views/kelola_data/kecamatan.py" menjadi "kelola_data/kecamatan"
if "views" in current_filepath:
    # Menangani pemisah folder baik di Windows (\) maupun Mac/Linux (/)
    relative_path = current_filepath.split(f"views{os.sep}")[-1].replace('.py', '')
    url_db_slash = relative_path.replace("\\", "/")      # Format DB: kelola_data/kecamatan
    url_db_dash = relative_path.replace("\\", "-").replace("/", "-") # Format DB: kelola_data-kecamatan
else:
    # Fallback jika file tidak ada di dalam folder views
    url_db_slash = os.path.basename(__file__).replace('.py', '')
    url_db_dash = url_db_slash

# Nilai default jika data benar-benar gagal diambil
menu_category = "Menu"
page_title = "Sub Menu"
page_icon = ""

# Query ke database untuk mengambil nama menu, sub menu (title), dan icon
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
        # Mencocokkan 3 kemungkinan format URL yang ada di DB Anda
        result = s.execute(query_bc, {
            "url1": url_db_slash, 
            "url2": url_db_dash,
            "url3": os.path.basename(__file__).replace('.py', '')
        }).fetchone()
        
        if result:
            menu_category = result[0] # Mengambil m.menu
            page_title = result[1]    # Mengambil sm.title
            page_icon = result[2]     # Mengambil sm.icon
        else:
            # Opsional: Jika ingin mengecek URL apa yang sebenarnya dibaca sistem, hapus tanda # di bawah ini:
            # st.warning(f"Data tidak cocok. Sistem membaca URL: {url_db_slash}")
            pass
except Exception as e:
    # st.error(f"Error DB: {e}") # Hapus tanda # di awal jika ingin melihat pesan error dari database
    pass

# Tentukan Icon (Dari DB atau Default SVG)
if page_icon and str(page_icon).strip() != "":
    # Bersihkan format streamlit icon (misal: ":material/map:" menjadi "map")
    icon_clean = str(page_icon).replace(":material/", "").replace(":", "").strip()
    logo_html = f'<span class="material-symbols-rounded banner-icon">{icon_clean}</span>'
else:
    # Fallback SVG bawaan jika icon di database kosong/null
    logo_html = '<svg xmlns="http://www.w3.org/2000/svg" class="welcome-img" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 8v8"/><path d="M12 12c-2 0-3-1-3-3"/><path d="M12 16c-2.5 0-4-1.5-4-3"/></svg>'

# Render HTML
st.markdown(f"""
<!-- Memuat Font Material Symbols dari Google untuk Icon Database -->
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
        <div class="welcome-subtitle">Kelola data {page_title.lower()} yang digunakan sebagai referensi wilayah Kabupaten Banyumas.</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# 3. AMBIL DATA DARI DATABASE (REALTIME)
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

except Exception as e:
    st.error(f"Terjadi kesalahan koneksi/query: {e}")

# ==========================================
# 4. FUNGSI FORMAT DATA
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
# 5. RENDER TAMPILAN STATISTIK & TABEL (NATIVE SMOOTH UI)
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
    
    # TOOLBAR (Search, Sort, Add, Export)
    c_search, c_sort, c_add, c_exp = st.columns([2, 1.2, 1, 1], vertical_alignment="bottom")
    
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
        # Terapkan fungsi sorting dari Dropdown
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

    with c_add:
        if st.button("Tambah", use_container_width=True, type="primary", icon=":material/add:"):
            modal_tambah()
            
    with c_exp:
        if not df_filtered.empty:
            excel_buffer = io.BytesIO()
            df_export = df_filtered[['nama', 'ketinggian_mdpl']].copy()
            df_export.columns = ['Nama Kecamatan', 'Ketinggian (mdpl)']
            df_export['Ketinggian (mdpl)'] = df_export['Ketinggian (mdpl)'].fillna('-')
            df_export.index = range(1, len(df_export) + 1)
            df_export.to_excel(excel_buffer, index_label="No")
            
            st.download_button("Export", data=excel_buffer, file_name="Data_Kecamatan.xlsx", use_container_width=True, icon=":material/download:")
        else:
            st.button("Export", disabled=True, use_container_width=True, icon=":material/download:")

    st.markdown("<br>", unsafe_allow_html=True)

    # --- HEADER TABEL BERSIH (Tanpa Tombol Kaku) ---
    st.markdown("""
        <div style="display: flex; color: #475569; font-weight: 600; padding-bottom: 12px; border-bottom: 2px solid #e2e8f0; margin-bottom: 8px;">
            <div style="flex: 0.5;">No.</div>
            <div style="flex: 3;">Nama Kecamatan</div>
            <div style="flex: 2;">Ketinggian (mdpl)</div>
            <div style="flex: 1; text-align: center;">Aksi</div>
        </div>
    """, unsafe_allow_html=True)

    # --- ISI TABEL DENGAN TOMBOL ICON KECIL ---
    if not df_filtered.empty:
        nomor_urut = 1
        for _, row in df_filtered.reset_index(drop=True).iterrows():
            # Proporsi kolom diatur ulang agar lega
            c1, c2, c3, c4 = st.columns([0.5, 3, 2, 1], vertical_alignment="center")
            
            c1.write(f"{nomor_urut}")
            c2.markdown(f"<span style='color: #0f172a; font-weight: 500;'>{row['nama']}</span>", unsafe_allow_html=True)
            c3.markdown(format_ketinggian_ui(row['ketinggian_mdpl']), unsafe_allow_html=True)
            
            with c4:
                b1, b2 = st.columns(2)
                with b1:
                    # NATIVE ICON BUTTON: Teks dihilangkan (hanya tooltip saat disorot)
                    if st.button("", icon=":material/edit:", key=f"edit_{row['id']}", help="Edit Data Kecamatan"):
                        modal_edit(row['id'], row['nama'], row['ketinggian_mdpl'])
                with b2:
                    if st.button("", icon=":material/delete:", key=f"del_{row['id']}", help="Hapus Data Kecamatan"):
                        modal_hapus(row['id'], row['nama'])
                        
            st.markdown("<hr style='margin: 0.4rem 0; padding: 0; border-color: #f1f5f9;'>", unsafe_allow_html=True)
            nomor_urut += 1
            
        total_data_tampil = len(df_filtered)
        total_data_sebenarnya = len(df_kecamatan)
        st.markdown(f'<div style="font-size: 13px; color: #64748b; margin-top: 16px;">Menampilkan {total_data_tampil} dari {total_data_sebenarnya} data kecamatan</div>', unsafe_allow_html=True)
        
    else:
        if search_query:
            st.info(f'Tidak ada data kecamatan yang mengandung kata "{search_query}"')
        else:
            st.info('Belum ada data kecamatan aktif.')