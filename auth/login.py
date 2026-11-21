# login.py
import streamlit as st
import os
import base64
import bcrypt
import time
import random
import smtplib
import re
import datetime 
from email.message import EmailMessage
from sqlalchemy import text
import extra_streamlit_components as stx 

from components.styles import load_login_css, load_footer2_css
from components.footer2 import render_login_footer

# ==========================================
# FUNGSI HELPER
# ==========================================
def get_image_base64(image_path):
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode('utf-8')

def authenticate_user(username, password):
    try:
        conn = st.connection('mysql', type='sql')
        query = """
            SELECT u.id, u.nama, u.username, u.password, u.role_id, r.role as role_name, u.foto, u.is_active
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
            is_active = int(df_user.iloc[0]['is_active']) if df_user.iloc[0]['is_active'] is not None else 0
            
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
                if is_active != 1:
                    return {
                        "status": "error",
                        "message": "Akun Anda sedang tidak aktif. Silakan hubungi administrator."
                    }
                return {
                    "status": "success", "user_id": int(user_id), "nama": user_nama, 
                    "role": role_name, "role_id": int(role_id), "foto": user_foto
                }
            else:
                return {"status": "error", "message": "Password salah!"}
        else:
            return {"status": "error", "message": "Username tidak ditemukan!"}
            
    except Exception as e:
        return {"status": "error", "message": f"Terjadi kesalahan database: {e}"}

# ==========================================
# FUNGSI LUPA PASSWORD
# ==========================================
def send_otp_email(email_penerima, otp_code):
    try:
        email_pengirim = "auradvny14@gmail.com"
        password_app = "ayftalivvirqvpzy"

        msg = EmailMessage()
        msg['Subject'] = 'Kode OTP Reset Password SITAPAK'
        msg['From'] = email_pengirim
        msg['To'] = email_penerima
        
        pesan = f"""Halo,
        
Anda telah meminta untuk mereset kata sandi pada Sistem SITAPAK Banyumas.
Berikut adalah kode OTP Anda: 

{otp_code}

Kode ini hanya berlaku selama 5 menit. Jika Anda tidak meminta reset kata sandi, abaikan email ini.

Salam,
Tim SITAPAK Banyumas
        """
        msg.set_content(pesan)

        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(email_pengirim, password_app)
            smtp.send_message(msg)
        return True
    except Exception as e:
        st.error(f"Gagal mengirim email: {e}")
        return False

def check_email_exists(email):
    try:
        conn = st.connection('mysql', type='sql')
        query = """
            SELECT u.id, u.email, u.nama, u.is_active
            FROM tb_user u
            JOIN tb_user_role r ON u.role_id = r.id
            WHERE u.email = :email
              AND u.is_banned = 0
              AND r.is_banned = 0
            LIMIT 1
        """
        df = conn.query(query, params={"email": email}, ttl=0)
        
        if not df.empty:
            is_active = int(df.iloc[0]['is_active']) if df.iloc[0]['is_active'] is not None else 0
            if is_active != 1:
                return {
                    "status": "error",
                    "message": "Akun dengan email ini sedang tidak aktif. Silakan hubungi administrator."
                }
            return {"status": "success", "user_id": int(df.iloc[0]['id']), "nama": df.iloc[0]['nama']}
        else:
            return {"status": "error", "message": "Email tidak terdaftar di sistem!"}
    except Exception as e:
        return {"status": "error", "message": f"Database error: {e}"}

def update_new_password(user_id, new_password):
    try:
        conn = st.connection('mysql', type='sql')
        hashed_pw = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        with conn.session as s:
            s.execute(text("UPDATE tb_user SET password = :pw WHERE id = :id"), {"pw": hashed_pw, "id": user_id})
            s.commit()
        return True
    except Exception as e:
        return False

def auto_hide_alert():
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


# ==========================================
# LOGIN
# ==========================================
def run_login():
    load_login_css()
    load_footer2_css()
    
    if 'view_mode' not in st.session_state:
        st.session_state['view_mode'] = 'login' 
    if 'step_lupa_password' not in st.session_state:
        st.session_state['step_lupa_password'] = 1
        
    cm = st.session_state.get('cookie_manager')
    saved_usr = cm.get('sitapak_usr') if cm else None
    saved_pwd = cm.get('sitapak_pwd') if cm else None
    
    if 'login_error_msg' in st.session_state:
        st.error(st.session_state['login_error_msg'], icon=":material/error:")
        auto_hide_alert() 
        del st.session_state['login_error_msg'] 
    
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
            <div class="welcome-title">{"Lupa Password" if st.session_state['view_mode'] == 'forgot_password' else "Selamat Datang Kembali!"}</div>
            <div class="welcome-subtitle">
                {"Ikuti langkah berikut untuk mereset kata sandi." if st.session_state['view_mode'] == 'forgot_password' else "Silakan masuk untuk mengakses Sistem Informasi<br>Tanaman Pangan Kabupaten Banyumas."}
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    # ---------------------------------------------------------
    # FORM LOGIN UTAMA
    # ---------------------------------------------------------
    if st.session_state['view_mode'] == 'login':
        
        with st.form("login_form", clear_on_submit=True):
            username = st.text_input("Username", placeholder="Masukkan username", value=saved_usr if saved_usr else "")
            password = st.text_input("Password", placeholder="Masukkan password", type="password", value=saved_pwd if saved_pwd else "")
            
            submitted = st.form_submit_button("MASUK", type="primary", use_container_width=True)

            col1, col2 = st.columns([1, 1])
            with col1:
                is_remembered = st.checkbox("Ingat saya", value=True if saved_usr else False)
            with col2:
                btn_forgot = st.form_submit_button("Lupa password?", type="tertiary", use_container_width=False)
                
        if btn_forgot:
            st.session_state['view_mode'] = 'forgot_password'
            st.session_state['step_lupa_password'] = 1
            st.rerun()
        
        notif_placeholder = st.empty() 
        
        if submitted:
            if username and password:
                auth_result = authenticate_user(username, password)
                if auth_result["status"] == "success":
                    
                    if is_remembered and cm:
                        # -- Set masa kedaluwarsa cookie menjadi 30 hari ke depan --
                        expire_date = datetime.datetime.now() + datetime.timedelta(days=30)
                        cm.set('sitapak_usr', username, key='set_u_login', expires_at=expire_date)
                        cm.set('sitapak_pwd', password, key='set_p_login', expires_at=expire_date)
                    elif cm:
                        try: cm.delete('sitapak_usr', key='del_u_login')
                        except KeyError: pass
                        try: cm.delete('sitapak_pwd', key='del_p_login')
                        except KeyError: pass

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
                    notif_placeholder.error(auth_result["message"])
                    time.sleep(3)
                    notif_placeholder.empty()
            else:
                notif_placeholder.warning("Silakan isi username dan password terlebih dahulu.")
                time.sleep(3)
                notif_placeholder.empty()

        st.markdown('<div class="divider"><span>atau</span></div>', unsafe_allow_html=True)
        if st.button("Kembali ke Landing Page", type="secondary", use_container_width=True):
            st.markdown('<meta http-equiv="refresh" content="0; url=/">', unsafe_allow_html=True)

    # ---------------------------------------------------------
    # WIZARD LUPA PASSWORD (3-STEP)
    # ---------------------------------------------------------
    elif st.session_state['view_mode'] == 'forgot_password':
        step = st.session_state['step_lupa_password']
        
        st.markdown(f"""
            <div style="display:flex; justify-content:center; gap: 15px; margin-bottom: 15px; font-size:12px; color:var(--text-gray-med); font-weight:600;">
                <span style="color:{'var(--green-primary)' if step>=1 else ''}">Email</span>
                <span>⟶</span>
                <span style="color:{'var(--green-primary)' if step>=2 else ''}">Verifikasi OTP</span>
                <span>⟶</span>
                <span style="color:{'var(--green-primary)' if step>=3 else ''}">Password Baru</span>
            </div>
        """, unsafe_allow_html=True)
        
        notif_area = st.empty()
        
        # Langkah 1: Input Email
        if step == 1:
            with st.form("form_step_1", clear_on_submit=False):
                inp_email = st.text_input("Email", placeholder="Masukkan email terdaftar Anda")
                
                st.markdown('<div style="margin-top: 15px;"></div>', unsafe_allow_html=True)
                
                c1, c2 = st.columns(2)
                with c1:
                    btn_batal = st.form_submit_button("Batal", type="secondary", use_container_width=True)
                with c2:
                    btn_kirim = st.form_submit_button("Kirim OTP", type="primary", use_container_width=True)
            
            if btn_batal:
                st.session_state['view_mode'] = 'login'
                st.rerun()
            
            if btn_kirim:
                if inp_email:
                    email_regex = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
                    if not re.match(email_regex, inp_email):
                        notif_area.warning("Format email tidak valid. Pastikan penulisan email sudah benar.")
                    else:
                        cek = check_email_exists(inp_email)
                        if cek['status'] == 'success':
                            otp = str(random.randint(100000, 999999))
                            
                            st.session_state['temp_otp'] = otp
                            st.session_state['temp_email'] = inp_email
                            st.session_state['temp_user_id'] = cek['user_id']
                            st.session_state['otp_time'] = time.time() 
                            
                            send_otp_email(inp_email, otp)
                            
                            notif_area.success(f"OTP berhasil dikirim ke {inp_email}! Silakan cek kotak masuk atau folder spam Anda.")
                            time.sleep(2)
                            
                            st.session_state['step_lupa_password'] = 2
                            st.rerun()
                        else:
                            notif_area.error(cek['message'])
                else:
                    notif_area.warning("Email tidak boleh kosong.")

        # Langkah 2: Verifikasi OTP
        elif step == 2:
            st.info(f"Kode OTP 6-digit telah dikirim ke **{st.session_state.get('temp_email','')}**.")
            with st.form("form_step_2", clear_on_submit=False):
                inp_otp = st.text_input("Kode OTP", placeholder="Masukkan 6 digit angka", max_chars=6)
                
                st.markdown('<div style="margin-top: 15px;"></div>', unsafe_allow_html=True)
                
                c1, c2 = st.columns(2)
                with c1:
                    btn_kembali = st.form_submit_button("Kembali", type="secondary", use_container_width=True)
                with c2:
                    btn_verif = st.form_submit_button("Verifikasi", type="primary", use_container_width=True)
            
            if btn_kembali:
                st.session_state['step_lupa_password'] = 1
                st.rerun()
            
            if btn_verif:
                waktu_lalu = time.time() - st.session_state.get('otp_time', 0)
                if waktu_lalu > 300:
                    notif_area.error("Kode OTP sudah kedaluwarsa. Silakan minta kode baru.")
                elif inp_otp == st.session_state.get('temp_otp'):
                    notif_area.success("OTP Valid! Mengalihkan...")
                    time.sleep(1)
                    st.session_state['step_lupa_password'] = 3
                    st.rerun()
                else:
                    notif_area.error("Kode OTP salah!")

        # Langkah 3: Ubah Password Baru
        elif step == 3:
            with st.form("form_step_3", clear_on_submit=True):
                st.markdown("""
                <div style="font-size: 13px; color: var(--text-gray-med); margin-bottom: 12px; background-color: var(--input-bg); padding: 10px; border-radius: 8px;">
                    <b>Ketentuan Password:</b> Minimal 8 karakter, serta memiliki kombinasi huruf besar, huruf kecil, dan angka/simbol.
                </div>
                """, unsafe_allow_html=True)
                
                pw_baru = st.text_input("Password Baru", type="password", placeholder="Ketik password baru")
                pw_konfirm = st.text_input("Konfirmasi Password", type="password", placeholder="Ketik ulang password baru")
                
                st.markdown('<div style="margin-top: 15px;"></div>', unsafe_allow_html=True)
                btn_simpan = st.form_submit_button("Simpan Password", type="primary", use_container_width=True)
            
            if btn_simpan:
                is_length_valid = len(pw_baru) >= 8
                has_upper = re.search(r'[A-Z]', pw_baru) is not None
                has_lower = re.search(r'[a-z]', pw_baru) is not None
                has_number_or_symbol = re.search(r'[0-9\W_]', pw_baru) is not None
                
                if pw_baru != pw_konfirm:
                    notif_area.error("Konfirmasi password tidak cocok!")
                elif not (is_length_valid and has_upper and has_lower and has_number_or_symbol):
                    notif_area.error("Password tidak memenuhi ketentuan keamanan! (Cek kembali syarat di atas)")
                else:
                    user_id = st.session_state.get('temp_user_id')
                    sukses = update_new_password(user_id, pw_baru)
                    
                    if sukses:
                        notif_area.success("Password berhasil diubah! Silakan login.")
                        
                        for k in ['temp_otp', 'temp_email', 'temp_user_id', 'otp_time']:
                            if k in st.session_state:
                                del st.session_state[k]
                        
                        time.sleep(2)
                        st.session_state['view_mode'] = 'login'
                        st.session_state['step_lupa_password'] = 1
                        st.rerun()
                    else:
                        notif_area.error("Gagal mengubah password. Terjadi kesalahan sistem.")

    # ---------------------------------------------------------
    # INFO BOX & FOOTER
    # ---------------------------------------------------------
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

    if st.session_state['view_mode'] == 'login':
        render_login_footer()

if __name__ == "__main__":
    run_login()