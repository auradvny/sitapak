# login.py
import streamlit as st
import os
import base64
import bcrypt
import time
import extra_streamlit_components as stx 

from components.styles import load_login_css, load_footer2_css
from components.footer2 import render_login_footer

def get_image_base64(image_path):
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode('utf-8')

def authenticate_user(username, password):
    try:
        conn = st.connection('mysql', type='sql')
        query = """
            SELECT u.id, u.nama, u.username, u.password, u.role_id, r.role as role_name, u.foto
            FROM tb_user u
            JOIN tb_user_role r ON u.role_id = r.id
            WHERE u.username = :username 
              AND u.is_banned = 0 
              AND r.is_banned = 0
        """
        df_user = conn.query(query, params={"username": username}, ttl=0)
        
        if not df_user.empty:
            db_password = df_user.iloc[0]['password']
            user_id = df_user.iloc[0]['id']
            user_nama = df_user.iloc[0]['nama']
            role_name = df_user.iloc[0]['role_name']
            role_id = df_user.iloc[0]['role_id']
            user_foto = df_user.iloc[0]['foto'] 
            
            password_match = False
            
            if password == db_password:
                password_match = True
            else:
                try:
                    if bcrypt.checkpw(password.encode('utf-8'), db_password.encode('utf-8')):
                        password_match = True
                except ValueError:
                    pass
            
            if password_match:
                return {
                    "status": "success", 
                    "user_id": int(user_id), 
                    "nama": user_nama, 
                    "role": role_name, 
                    "role_id": int(role_id),
                    "foto": user_foto
                }
            else:
                return {"status": "error", "message": "Password salah!"}
        else:
            return {"status": "error", "message": "Username tidak ditemukan!"}
            
    except Exception as e:
        return {"status": "error", "message": f"Terjadi kesalahan database: {e}"}

def auto_hide_alert():
    """Menyuntikkan animasi CSS dinamis agar browser selalu mereset notifikasi tiap kemunculan"""
    anim_id = int(time.time() * 1000)
    st.markdown(f"""
        <style>
        @keyframes fadeOutAlertContainer_{anim_id} {{
            0% {{ opacity: 1; max-height: 200px; }}
            80% {{ opacity: 1; max-height: 200px; }}
            99% {{ opacity: 0; max-height: 0px; margin: 0 !important; padding: 0 !important; position: relative; }}
            100% {{ opacity: 0; max-height: 0px; margin: 0 !important; padding: 0 !important; border: 0 !important; overflow: hidden !important; position: absolute !important; visibility: hidden; }}
        }}
        div[data-testid="stElementContainer"]:has(div[data-testid="stAlert"]) {{
            animation: fadeOutAlertContainer_{anim_id} 3s forwards !important;
        }}
        </style>
    """, unsafe_allow_html=True)


def run_login():
    load_login_css()
    load_footer2_css()
    
    cm = st.session_state.get('cookie_manager')
    
    saved_usr = cm.get('sitapak_usr')
    saved_pwd = cm.get('sitapak_pwd')
    
    if 'login_error_msg' in st.session_state:
        st.error(st.session_state['login_error_msg'], icon=":material/error:")
        auto_hide_alert() 
        del st.session_state['login_error_msg'] 
    
    # =========================================================
    
    logo_path = "assets/images/logo.png"

    if os.path.exists(logo_path):
        logo_base64 = get_image_base64(logo_path)
        logo_html = f'<img src="data:image/png;base64,{logo_base64}" height="65" style="object-fit: contain;">'
    else:
        logo_html = '<svg xmlns="http://www.w3.org/2000/svg" width="65" height="65" viewBox="0 0 24 24" fill="none" stroke="#2a7c44" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 8v8"/><path d="M12 12c-2 0-3-1-3-3"/><path d="M12 16c-2.5 0-4-1.5-4-3"/></svg>'
    
    st.markdown(f"""
        <div class="login-header">
            <div class="logo-container">
                <div class="logo-icon-wrapper">{logo_html}</div>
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
    
    with st.form("login_form", clear_on_submit=True):
        username = st.text_input("Username", placeholder="Masukkan username", value=saved_usr if saved_usr else "")
        password = st.text_input("Password", placeholder="Masukkan password", type="password", value=saved_pwd if saved_pwd else "")
        
        col1, col2 = st.columns([1, 1])
        with col1:
            is_remembered = st.checkbox("Ingat saya", value=True if saved_usr else False)
        with col2:
            st.markdown('<div class="forgot-pwd"><a href="#">Lupa password?</a></div>', unsafe_allow_html=True)
            
        submitted = st.form_submit_button("MASUK", type="primary", use_container_width=True)

        if submitted:
            # Buat wadah sementara
            notif_placeholder = st.empty() 
            
            if username and password:
                auth_result = authenticate_user(username, password)
                
                if auth_result["status"] == "success":
                    if is_remembered:
                        cm.set('sitapak_usr', username, key='set_u')
                        cm.set('sitapak_pwd', password, key='set_p')
                    else:
                        try: cm.delete('sitapak_usr', key='del_u')
                        except KeyError: pass
                        
                        try: cm.delete('sitapak_pwd', key='del_p')
                        except KeyError: pass
                    # =========================
                    
                    st.session_state['logged_in'] = True
                    st.session_state['username'] = username
                    st.session_state['user_id'] = auth_result['user_id']
                    st.session_state['user_nama'] = auth_result['nama'] 
                    st.session_state['role'] = auth_result['role']
                    st.session_state['role_id'] = auth_result['role_id'] 
                    st.session_state['user_foto'] = auth_result['foto'] 
                    st.session_state['login_success'] = True 
                    
                    st.rerun() 
                else:
                    # Munculkan error di wadah sementara
                    notif_placeholder.error(auth_result["message"])
                    time.sleep(3) # Tunggu 3 detik
                    notif_placeholder.empty() # Hapus total dari layout (dijamin 100% bersih tanpa jeda spasi)
            else:
                notif_placeholder.warning("Silakan isi username dan password terlebih dahulu.")
                time.sleep(3)
                notif_placeholder.empty()
        
    st.markdown('<div class="divider"><span>atau</span></div>', unsafe_allow_html=True)
    
    if st.button("Kembali ke Landing Page", type="secondary", use_container_width=True):
        st.markdown('<meta http-equiv="refresh" content="0; url=/">', unsafe_allow_html=True)
        
    st.markdown("""
        <div class="info-box">
            <div class="info-icon">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#2a7c44" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22C12 22 20 18 20 12V5L12 2L4 5V12C4 18 12 22 12 22Z"/><path d="M9 12L11 14L15 10"/></svg>
            </div>
            <div class="info-text">
                <span class="info-title">Akses terbatas</span><br>
                Halaman ini hanya untuk pengguna terdaftar.
            </div>
        </div>
    """, unsafe_allow_html=True)

    render_login_footer()

if __name__ == "__main__":
    run_login()