import streamlit as st
import os
import base64

from components.styles import load_login_css, load_footer2_css
from components.footer2 import render_login_footer

def get_image_base64(image_path):
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode('utf-8')

def authenticate_user(username, password):
    """Fungsi untuk mengecek username dan password ke database MySQL"""
    try:
        # Menghubungkan ke database menggunakan st.connection (membaca secrets.toml)
        conn = st.connection('mysql', type='sql')
        
        # Query disesuaikan: mengambil kolom 'role' dari tabel tb_user_role
        query = """
            SELECT u.username, u.password, r.role as role_name
            FROM tb_user u
            JOIN tb_user_role r ON u.role_id = r.id
            WHERE u.username = :username
        """
        
        # Mengeksekusi query dan mengubahnya menjadi dataframe
        df_user = conn.query(query, params={"username": username})
        
        # Mengecek apakah username ditemukan
        if not df_user.empty:
            db_password = df_user.iloc[0]['password']
            role_name = df_user.iloc[0]['role_name']
            
            # Cek kecocokan password
            if password == db_password:
                return {"status": "success", "role": role_name}
            else:
                return {"status": "error", "message": "Password salah!"}
        else:
            return {"status": "error", "message": "Username tidak ditemukan!"}
            
    except Exception as e:
        return {"status": "error", "message": f"Terjadi kesalahan database: {e}"}

def run_login():
    load_login_css()
    load_footer2_css()
    
    logo_path = "assets/images/logo.png"

    if os.path.exists(logo_path):
        logo_base64 = get_image_base64(logo_path)
        logo_html = f'<img src="data:image/png;base64,{logo_base64}" height="65" style="object-fit: contain;">'
    else:
        logo_html = '<svg xmlns="http://www.w3.org/2000/svg" width="65" height="65" viewBox="0 0 24 24" fill="none" stroke="#2a7c44" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 8v8"/><path d="M12 12c-2 0-3-1-3-3"/><path d="M12 16c-2.5 0-4-1.5-4-3"/></svg>'
    
    # --- HEADER & LOGO ---
    st.markdown(f"""
        <div class="login-header">
            <div class="logo-container">
                <div class="logo-icon-wrapper">
                    {logo_html}
                </div>
                <div class="logo-text-block">
                    <span class="logo-title">SITAPAK</span>
                    <span class="logo-subtitle">BANYUMAS</span>
                </div>
            </div>
            <div class="welcome-title">Selamat Datang Kembali!</div>
            <div class="welcome-subtitle">
                Silakan masuk untuk mengakses Sistem Informasi<br>Tanaman Pangan Kabupaten Banyumas.
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    # --- FORM INPUT ---
    with st.form("login_form", clear_on_submit=False):
        username = st.text_input("Username", placeholder="Masukkan username")
        password = st.text_input("Password", placeholder="Masukkan password", type="password")
        
        # --- CHECKBOX & LUPA PASSWORD ---
        col1, col2 = st.columns([1, 1])
        with col1:
            st.checkbox("Ingat saya")
        with col2:
            st.markdown('<div class="forgot-pwd"><a href="#">Lupa password?</a></div>', unsafe_allow_html=True)
            
        # --- TOMBOL ---
        submitted = st.form_submit_button("MASUK", type="primary", use_container_width=True)

        if submitted:
            if username and password:
                # Memanggil fungsi autentikasi
                auth_result = authenticate_user(username, password)
                
                if auth_result["status"] == "success":
                    # Menyimpan session state
                    st.session_state['logged_in'] = True
                    st.session_state['username'] = username
                    st.session_state['role'] = auth_result['role']
                    
                    role_user = auth_result['role'].lower().strip()
                    if role_user in ['admin', 'kabid']:
                        # Berikan sinyal ke app.py untuk mengubah URL
                        st.session_state['login_success'] = True 
                        st.rerun()
                    else:
                        st.error("Role tidak dikenali atau belum memiliki halaman dashboard.")
                else:
                    st.error(auth_result["message"])
            else:
                st.warning("Silakan isi username dan password terlebih dahulu.")
        
    st.markdown('<div class="divider"><span>atau</span></div>', unsafe_allow_html=True)
    
    if st.button("Kembali ke Landing Page", type="secondary", use_container_width=True):
        st.markdown('<meta http-equiv="refresh" content="0; url=/">', unsafe_allow_html=True)
        
    # --- INFO BOX ---
    st.markdown("""
        <div class="info-box">
            <div class="info-icon">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M12 22C12 22 20 18 20 12V5L12 2L4 5V12C4 18 12 22 12 22Z" stroke="#2a7c44" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                    <path d="M9 12L11 14L15 10" stroke="#2a7c44" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
            </div>
            <div class="info-text">
                <span class="info-title">Akses terbatas</span><br>
                Halaman ini hanya untuk pengguna terdaftar. Pastikan Anda memiliki akun aktif
            </div>
        </div>
    """, unsafe_allow_html=True)

    render_login_footer()

if __name__ == "__main__":
    run_login()