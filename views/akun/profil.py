# views/akun/profil.py
import streamlit as st
import os
import base64
import time
from datetime import datetime
from sqlalchemy import text
from components.styles import load_profil_css

# ==========================================
# LOAD CSS
# ==========================================
load_profil_css()

# ==========================================
# 1. FETCH DATA USER DARI DATABASE
# ==========================================
user_id = st.session_state.get('user_id', 1) 

user_data = {}
try:
    conn = st.connection("mysql", type="sql")
    query_user = text("SELECT * FROM tb_user WHERE id = :user_id LIMIT 1")
    with conn.session as s:
        result = s.execute(query_user, {"user_id": user_id}).mappings().fetchone()
        if result:
            user_data = dict(result)
except Exception as e:
    st.error(f"Error fetching user data: {e}")

# Mapping Data
nama = user_data.get('nama', 'User') if user_data.get('nama') else 'User'
username = user_data.get('username', '') if user_data.get('username') else ''
email = user_data.get('email', '') if user_data.get('email') else ''
telp = user_data.get('telp', '') if user_data.get('telp') else ''
nik = user_data.get('nik', '') if user_data.get('nik') else ''
nip = user_data.get('nip', '') if user_data.get('nip') else ''
jabatan = user_data.get('jabatan', '') if user_data.get('jabatan') else ''
foto = user_data.get('foto', '')
is_active = user_data.get('is_active', 1)
status_akun = "Aktif" if is_active == 1 else "Tidak Aktif"
role_name = st.session_state.get('role', 'Administrator')

# Format Tanggal Bergabung
created_at = user_data.get('created_at')
if created_at and isinstance(created_at, datetime):
    bulan_indo = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
    tgl_bergabung = f"{created_at.day} {bulan_indo[created_at.month - 1]} {created_at.year}"
else:
    tgl_bergabung = "-"

# ==========================================
# LOGIKA FOTO PROFIL BERLAPIS
# ==========================================
img_src = ""
def get_b64_image(file_path):
    try:
        ext = os.path.splitext(file_path)[1].lower()
        mime_type = "image/jpeg" if ext in ['.jpg', '.jpeg'] else "image/png"
        with open(file_path, "rb") as img_file:
            foto_b64 = base64.b64encode(img_file.read()).decode()
        return f"data:{mime_type};base64,{foto_b64}"
    except Exception:
        return None

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir)) 

# A. Cek foto asli
if foto and str(foto).strip() != "" and str(foto).lower() != "none":
    foto_filename = str(foto).strip()
    path_1 = os.path.join(os.getcwd(), "assets", "images", "profile", foto_filename)
    path_2 = os.path.join(project_root, "assets", "images", "profile", foto_filename)
    
    if os.path.exists(path_1):
        img_src = get_b64_image(path_1)
    elif os.path.exists(path_2):
        img_src = get_b64_image(path_2)

# B. Cek default.png
if not img_src:
    default_path_1 = os.path.join(os.getcwd(), "assets", "images", "profile", "default.png")
    default_path_2 = os.path.join(project_root, "assets", "images", "profile", "default.png")
    
    if os.path.exists(default_path_1):
        img_src = get_b64_image(default_path_1)
    elif os.path.exists(default_path_2):
        img_src = get_b64_image(default_path_2)

# C. Fallback Inisial
if not img_src:
    safe_name = nama.replace(' ', '+')
    img_src = f"https://ui-avatars.com/api/?name={safe_name}&background=10b981&color=fff&bold=true"

# ==========================================
# FUNGSI MODAL (DIALOG) UNTUK FOTO
# ==========================================
# ==========================================
# FUNGSI MODAL (DIALOG) UNTUK FOTO
# ==========================================
@st.dialog("Tampilan Foto Profil")
def modal_lihat_foto(img_b64):
    # Menambahkan margin-bottom: 20px; pada style gambar
    st.markdown(f'<img src="{img_b64}" style="width:100%; border-radius:12px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); margin-bottom: 20px;">', unsafe_allow_html=True)
    if st.button("Tutup", use_container_width=True):
        st.rerun()

@st.dialog("Ganti Foto Profil")
def modal_ganti_foto(user_id, current_root):
    st.info("Pilih foto baru Anda. (Format: JPG, JPEG, PNG)")
    uploaded_file = st.file_uploader("Unggah Gambar", type=['jpg', 'jpeg', 'png'], label_visibility="collapsed")
    
    if uploaded_file is not None:
        st.image(uploaded_file, caption="Pratinjau Foto Baru", use_column_width=True)
        if st.button("Simpan Foto", type="primary", use_container_width=True):
            ext = uploaded_file.name.split('.')[-1].lower()
            new_filename = f"user_{user_id}_{int(time.time())}.{ext}"
            
            target_dir = os.path.join(current_root, "assets", "images", "profile")
            os.makedirs(target_dir, exist_ok=True)
            save_path = os.path.join(target_dir, new_filename)
            
            with open(save_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
                
            try:
                conn_db = st.connection("mysql", type="sql")
                with conn_db.session as s:
                    s.execute(text("UPDATE tb_user SET foto = :foto WHERE id = :id"), {"foto": new_filename, "id": user_id})
                    s.commit()
                
                st.session_state['user_foto'] = new_filename
                st.success("Foto profil berhasil diperbarui!")
                time.sleep(1)
                st.rerun()
            except Exception as e:
                st.error(f"Gagal menyimpan ke database: {e}")

@st.dialog("Konfirmasi Hapus Foto")
def modal_hapus_foto(user_id, current_filename, current_root):
    st.warning("Apakah Anda yakin ingin menghapus foto profil ini? Foto akan dikembalikan ke default.")
    if st.button("Ya, Hapus Foto", type="primary", use_container_width=True):
        try:
            # 1. Hapus file fisik jika bukan default.png dan tidak kosong
            if current_filename and str(current_filename).strip() != "" and str(current_filename).lower() != "default.png" and str(current_filename).lower() != "none":
                file_path_1 = os.path.join(os.getcwd(), "assets", "images", "profile", current_filename)
                file_path_2 = os.path.join(current_root, "assets", "images", "profile", current_filename)
                
                if os.path.exists(file_path_1):
                    os.remove(file_path_1)
                elif os.path.exists(file_path_2):
                    os.remove(file_path_2)

            # 2. Update Database menjadi NULL
            conn_db = st.connection("mysql", type="sql")
            with conn_db.session as s:
                s.execute(text("UPDATE tb_user SET foto = NULL WHERE id = :id"), {"id": user_id})
                s.commit()
                
            st.session_state['user_foto'] = ""
            st.success("Foto berhasil dihapus!")
            time.sleep(1)
            st.rerun()
        except Exception as e:
            st.error(f"Gagal menghapus foto: {e}")

# ==========================================
# 2. BREADCRUMB & WELCOME BANNER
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
    query_bc = text("""
        SELECT m.menu, sm.title, sm.icon 
        FROM tb_user_sub_menu sm
        JOIN tb_user_menu m ON sm.menu_id = m.id
        WHERE (sm.url = :url1 OR sm.url = :url2 OR sm.url = :url3)
          AND sm.is_active = 1 AND sm.is_banned = 0 LIMIT 1
    """)
    with conn.session as s:
        result = s.execute(query_bc, {
            "url1": url_db_slash, "url2": url_db_dash, "url3": os.path.basename(__file__).replace('.py', '')
        }).fetchone()
        
        if result:
            menu_category = result[0] 
            page_title = result[1]    
            page_icon = result[2]     
except Exception:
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
        <div class="welcome-title">{page_title}</div>
        <div class="welcome-subtitle">Halaman {page_title.lower()} untuk memperbarui data diri dan kredensial akses Anda.</div>    
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# LAYOUT UTAMA (Kiri: Profil Singkat | Kanan: Form)
# ==========================================
# Penanda untuk CSS Responsive Layout
st.markdown('<div class="main-profil-layout"></div>', unsafe_allow_html=True)
col_kiri, col_kanan = st.columns([1, 2.5], gap="small")

# ------------------------------------------
# KOLOM KIRI (Informasi Singkat Profil)
# ------------------------------------------
with col_kiri:
    with st.container():
        st.markdown('<span class="card-left-marker"></span>', unsafe_allow_html=True)
        
        st.markdown(f"""
        <div class="profile-avatar-wrapper">
            <img src="{img_src}" class="profile-avatar" alt="Profile Picture">
        </div>
        <div class="profile-name">{nama}</div>
        <div class="profile-role-badge">
            <i class="fa-solid fa-shield-halved"></i> {role_name}
        </div>
        """, unsafe_allow_html=True)

        # Gunakan nama class yang lebih spesifik untuk tiap tombol
        st.markdown('<span class="btn-lihat-marker"></span>', unsafe_allow_html=True)
        if st.button("Lihat Foto", icon=":material/visibility:", use_container_width=True):
            modal_lihat_foto(img_src)
            
        st.markdown('<span class="btn-ganti-marker"></span>', unsafe_allow_html=True)
        if st.button("Ganti Foto", icon=":material/upload:", use_container_width=True):
            modal_ganti_foto(user_id, project_root)
        
        st.markdown('<span class="btn-hapus-marker"></span>', unsafe_allow_html=True)
        if st.button("Hapus Foto", icon=":material/delete:", use_container_width=True):
            modal_hapus_foto(user_id, foto, project_root)

        st.markdown(f"""
        <div class="profile-summary-box">
            <div class="summary-item">
                <i class="fa-regular fa-calendar summary-icon"></i>
                <div class="summary-text">
                    <span class="summary-label">Bergabung Sejak</span>
                    <span class="summary-value">{tgl_bergabung}</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

# ------------------------------------------
# KOLOM KANAN (Formulir Informasi)
# ------------------------------------------
with col_kanan:
    
    # --- CARD 1: INFORMASI AKUN ---
    with st.container():
        st.markdown('<span class="card-right-marker"></span>', unsafe_allow_html=True)
        
        c_head1, c_btn1 = st.columns([3, 1], vertical_alignment="center")
        with c_head1:
            st.markdown("""
            <div class="section-header-custom">
                <div class="sh-icon-box"><i class="fa-solid fa-user"></i></div>
                <div>
                    <div class="sh-title">Informasi Akun</div>
                    <div class="sh-desc">Perbarui informasi dasar akun yang Anda gunakan untuk login ke sistem.</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        with c_btn1:
            st.markdown('<span class="btn-simpan-marker"></span>', unsafe_allow_html=True)
            if st.button("Simpan Perubahan", key="btn_simpan_akun", icon=":material/save:", use_container_width=True):
                st.toast("Perubahan informasi akun berhasil disimpan!", icon="✅")
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        ca1, ca2 = st.columns(2)
        with ca1:
            st.text_input("Nama Lengkap *", value=nama)
            st.text_input("Email *", value=email)
        with ca2:
            st.text_input("Username *", value=username)
            st.text_input("Nomor Telepon", value=telp)

    # --- CARD 2: INFORMASI PEGAWAI ---
    with st.container():
        st.markdown('<span class="card-right-marker"></span>', unsafe_allow_html=True)
        
        c_head2, c_btn2 = st.columns([3, 1], vertical_alignment="center")
        with c_head2:
            st.markdown("""
            <div class="section-header-custom">
                <div class="sh-icon-box"><i class="fa-regular fa-id-badge"></i></div>
                <div>
                    <div class="sh-title">Informasi Pegawai</div>
                    <div class="sh-desc">Informasi identitas pegawai sesuai data kepegawaian.</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        with c_btn2:
            st.markdown('<span class="btn-simpan-marker"></span>', unsafe_allow_html=True)
            if st.button("Simpan Perubahan", key="btn_simpan_pegawai", icon=":material/save:", use_container_width=True):
                st.toast("Perubahan data pegawai berhasil disimpan!", icon="✅")
                
        st.markdown("<br>", unsafe_allow_html=True)
        
        cp1, cp2 = st.columns(2)
        with cp1:
            st.text_input("NIK", value=nik)
            st.text_input("Jabatan", value=jabatan)
        with cp2:
            st.text_input("NIP", value=nip)
            
            st.markdown(f"""
            <div class="custom-readonly-field">
                <label>Role</label>
                <div class="readonly-box">
                    <span class="material-symbols-rounded text-green-focus" style="font-size: 18px;">admin_panel_settings</span>
                    <span class="text-green-focus">{role_name}</span>
                    <span class="text-muted-small">(tidak dapat diubah)</span>
                </div>
            </div>
            <div class="custom-readonly-field">
                <label>Status Akun</label>
                <div class="readonly-box">
                    <span class="material-symbols-rounded text-green-focus" style="font-size: 18px;">check_circle</span>
                    <span class="text-green-focus">{status_akun}</span>
                    <span class="text-muted-small">(tidak dapat diubah)</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

    # --- CARD 3: KEAMANAN AKUN ---
    with st.container():
        st.markdown('<span class="card-right-marker"></span>', unsafe_allow_html=True)
        
        st.markdown("""
        <div class="section-header-custom">
            <div class="sh-icon-box"><i class="fa-solid fa-lock"></i></div>
            <div>
                <div class="sh-title">Keamanan Akun</div>
                <div class="sh-desc">Ubah kata sandi akun Anda secara berkala untuk menjaga keamanan data.</div>
            </div>
        </div>
        <br>
        """, unsafe_allow_html=True)
        
        show_pass = st.checkbox("Tampilkan password", key="show_password_toggle")
        pwd_type = "default" if show_pass else "password"
        
        ck1, ck2 = st.columns(2)
        with ck1:
            st.text_input("Password Lama *", placeholder="Masukkan password lama", type=pwd_type)
            st.text_input("Konfirmasi Password Baru *", placeholder="Masukkan ulang password baru", type=pwd_type)
            
        with ck2:
            st.text_input("Password Baru *", placeholder="Masukkan password baru", type=pwd_type)
            
            st.markdown("""
            <div class="password-rules-box">
                <div class="pr-title">Ketentuan Password:</div>
                <ul class="pr-list">
                    <li><i class="fa-solid fa-check"></i> Minimal 8 karakter</li>
                    <li><i class="fa-solid fa-check"></i> Kombinasi huruf besar dan huruf kecil</li>
                    <li><i class="fa-solid fa-check"></i> Mengandung angka dan simbol (disarankan)</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown('<br>', unsafe_allow_html=True)
            
            _, btn_col = st.columns([1, 1.2])
            with btn_col:
                st.markdown('<span class="btn-simpan-marker"></span>', unsafe_allow_html=True)
                if st.button("Ubah Password", key="btn_ubah_password", icon=":material/lock:", use_container_width=True):
                    st.toast("Password berhasil diperbarui!", icon="✅")