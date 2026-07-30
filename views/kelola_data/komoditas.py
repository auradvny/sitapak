import streamlit as st
import pandas as pd
import os
import io
from sqlalchemy import text
from components.styles import load_komoditas_css

try:
    from st_keyup import st_keyup
except ImportError:
    st.error("Silakan install library st_keyup terlebih dahulu: pip install streamlit-keyup")

# ==========================================
# 0. DEKLARASI MODAL / DIALOG (Streamlit >= 1.34)
# ==========================================
@st.dialog("Tambah Data Komoditas")
def modal_tambah():
    nama_baru = st.text_input("Nama Komoditas")
    icon_baru = st.text_input("Icon (Emoji)", placeholder="Contoh: 🌾, 🌽, 🥜")
    deskripsi_baru = st.text_area("Deskripsi Singkat")
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Simpan Data", use_container_width=True, type="primary", icon=":material/save:"):
            if nama_baru.strip() == "":
                st.error("Nama komoditas tidak boleh kosong!")
            else:
                try:
                    conn = st.connection("mysql", type="sql")
                    with conn.session as s:
                        # Asumsi kolom di tb_komoditas: nama, icon, deskripsi, is_banned
                        s.execute(
                            text("INSERT INTO tb_komoditas (nama, icon, deskripsi, is_banned) VALUES (:nama, :icon, :desc, 0)"),
                            {"nama": nama_baru, "icon": icon_baru, "desc": deskripsi_baru}
                        )
                        s.commit()
                    st.success("Data berhasil ditambahkan!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Gagal menyimpan data: {e}")
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

@st.dialog("Edit Data Komoditas")
def modal_edit(id_kom, nama_lama, icon_lama, deskripsi_lama):
    nama_edit = st.text_input("Nama Komoditas", value=nama_lama)
    icon_edit = st.text_input("Icon (Emoji)", value=icon_lama)
    deskripsi_edit = st.text_area("Deskripsi Singkat", value=deskripsi_lama)
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Update Data", use_container_width=True, type="primary", icon=":material/update:"):
            if nama_edit.strip() == "":
                st.error("Nama komoditas tidak boleh kosong!")
            else:
                try:
                    conn = st.connection("mysql", type="sql")
                    with conn.session as s:
                        s.execute(
                            text("UPDATE tb_komoditas SET nama=:nama, icon=:icon, deskripsi=:desc WHERE id=:id"),
                            {"nama": nama_edit, "icon": icon_edit, "desc": deskripsi_edit, "id": int(id_kom)}
                        )
                        s.commit()
                    st.success("Data berhasil diupdate!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Gagal mengupdate data: {e}")
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

@st.dialog("Hapus Data Komoditas")
def modal_hapus(id_kom, nama_kom):
    st.warning(f"Apakah Anda yakin ingin menghapus komoditas **{nama_kom}**?")
    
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
load_komoditas_css()

# ==========================================
# 2. BREADCRUMB & WELCOME BANNER (DINAMIS DARI DB)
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

# ==========================================
# 3. AMBIL DATA DARI DATABASE (REALTIME)
# ==========================================
df_komoditas = pd.DataFrame()
try:
    conn = st.connection("mysql", type="sql")
    query_table = "SELECT id, nama, icon, deskripsi FROM tb_komoditas WHERE is_banned = 0"
    df_komoditas = conn.query(query_table, ttl=0)
except Exception as e:
    st.error(f"Terjadi kesalahan koneksi/query: {e}")

# ==========================================
# 4. RENDER TAMPILAN CARD UNIFIED & TABEL
# ==========================================
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)
    
    # TOOLBAR (Search, Add, Export) - Disesuaikan komposisinya
    c_search, c_empty, c_add, c_exp = st.columns([3, 1, 1.2, 1.2], vertical_alignment="bottom")
    
    with c_search:
        try:
            search_query = st_keyup("", placeholder="Cari komoditas...", label_visibility="collapsed", key="search_komoditas")
        except NameError:
            search_query = st.text_input("", placeholder="Cari komoditas... (Tekan Enter)", label_visibility="collapsed", key="search_komoditas")
            
    df_filtered = df_komoditas.copy()
    if search_query and not df_filtered.empty:
        df_filtered = df_filtered[df_filtered['nama'].str.contains(search_query, case=False, na=False)]

    with c_add:
        if st.button("Tambah Komoditas", use_container_width=True, type="primary", icon=":material/add:"):
            modal_tambah()
            
    with c_exp:
        if not df_filtered.empty:
            excel_buffer = io.BytesIO()
            df_export = df_filtered[['nama', 'deskripsi']].copy()
            df_export.columns = ['Nama Komoditas', 'Deskripsi']
            df_export.index = range(1, len(df_export) + 1)
            df_export.to_excel(excel_buffer, index_label="No")
            
            st.download_button("Export Excel", data=excel_buffer, file_name="Data_Komoditas.xlsx", use_container_width=True, icon=":material/download:")
        else:
            st.button("Export Excel", disabled=True, use_container_width=True, icon=":material/download:")

    st.markdown("<br>", unsafe_allow_html=True)

    # --- HEADER TABEL BERSIH ---
    st.markdown("""
        <div style="display: flex; color: #475569; font-weight: 600; padding-bottom: 12px; border-bottom: 2px solid #e2e8f0; margin-bottom: 8px; font-size: 13.5px;">
            <div style="flex: 0.5; text-align: center;">No.</div>
            <div style="flex: 1; text-align: center;">Icon</div>
            <div style="flex: 2;">Nama Komoditas</div>
            <div style="flex: 4;">Deskripsi</div>
            <div style="flex: 1; text-align: center;">Aksi</div>
        </div>
    """, unsafe_allow_html=True)

    # --- ISI TABEL DENGAN TOMBOL ICON KECIL ---
    if not df_filtered.empty:
        nomor_urut = 1
        for _, row in df_filtered.reset_index(drop=True).iterrows():
            # Proporsi kolom diatur menyerupai gambar (Icon lebih kecil, Deskripsi luas)
            c1, c2, c3, c4, c5 = st.columns([0.5, 1, 2, 4, 1], vertical_alignment="center")
            
            # 1. Kolom No
            c1.markdown(f"<div style='text-align: center; color: #334155; font-weight: 500; font-size: 13.5px;'>{nomor_urut}</div>", unsafe_allow_html=True)
            
            # 2. Kolom Icon (menampilkan emoji besar)
            icon_val = row.get('icon', '')
            c2.markdown(f"<div class='komoditas-icon-display'>{icon_val if pd.notna(icon_val) else '🌱'}</div>", unsafe_allow_html=True)
            
            # 3. Kolom Nama Komoditas
            c3.markdown(f"<span style='color: #0f172a; font-weight: 600; font-size: 14px;'>{row['nama']}</span>", unsafe_allow_html=True)
            
            # 4. Kolom Deskripsi
            desc_val = row.get('deskripsi', '')
            c4.markdown(f"<div class='komoditas-desc'>{desc_val if pd.notna(desc_val) else '-'}</div>", unsafe_allow_html=True)
            
            # 5. Kolom Aksi
            with c5:
                b1, b2 = st.columns(2)
                with b1:
                    if st.button("", icon=":material/edit:", key=f"edit_{row['id']}", help="Edit Data Komoditas"):
                        modal_edit(row['id'], row['nama'], row.get('icon', ''), row.get('deskripsi', ''))
                with b2:
                    if st.button("", icon=":material/delete:", key=f"del_{row['id']}", help="Hapus Data Komoditas"):
                        modal_hapus(row['id'], row['nama'])
                        
            st.markdown("<hr style='margin: 0.5rem 0; padding: 0; border-color: #f1f5f9;'>", unsafe_allow_html=True)
            nomor_urut += 1
            
        total_data_tampil = len(df_filtered)
        total_data_sebenarnya = len(df_komoditas)
        st.markdown(f"""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 16px;">
            <div style="font-size: 13px; color: #64748b;">Menampilkan 1 - {total_data_tampil} dari {total_data_sebenarnya} data</div>
            <div style="display: flex; gap: 4px;">
                <button style="border: 1px solid #e2e8f0; background: white; border-radius: 6px; width: 32px; height: 32px; color: #64748b; cursor: pointer;">&lt;</button>
                <button style="border: 1px solid #166534; background: #166534; border-radius: 6px; width: 32px; height: 32px; color: white; font-weight: bold; cursor: pointer;">1</button>
                <button style="border: 1px solid #e2e8f0; background: white; border-radius: 6px; width: 32px; height: 32px; color: #64748b; cursor: pointer;">&gt;</button>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
    else:
        if search_query:
            st.info(f'Tidak ada komoditas yang mengandung kata "{search_query}"')
        else:
            st.info('Belum ada data komoditas aktif.')