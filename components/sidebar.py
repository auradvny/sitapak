# components/sidebar.py
import streamlit as st
import base64
import os

def get_image_base64(image_path):
    try:
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode('utf-8')
    except Exception:
        return ""

def render_sidebar_header():
    """Merender Header Logo di bagian atas Sidebar"""
    logo_path = "assets/images/logo.png"
    logo_base64 = get_image_base64(logo_path)
    
    if logo_base64:
        img_src = f"data:image/png;base64,{logo_base64}"
    else:
        # Fallback transparan jika logo tidak ditemukan
        img_src = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"

    header_html = f"""
        <div class="sidebar-header-container">
            <img src="{img_src}" class="sidebar-logo" alt="Logo">
            <div>
                <p class="sidebar-title">SITAPAK</p>
                <p class="sidebar-subtitle">Sistem Informasi Tanaman Pangan<br>Kabupaten Banyumas</p>
            </div>
        </div>
    """
    st.sidebar.markdown(header_html, unsafe_allow_html=True)

def render_logout_button(cookie_manager):
    """Render tombol logout profesional di bawah sidebar"""
    # Garis pembatas (divider) sebelum tombol logout
    st.sidebar.markdown("<hr style='border: none; border-top: 1px solid rgba(255,255,255,0.1); margin-top: 20px; margin-bottom: 10px;'>", unsafe_allow_html=True)
    
    # Menggunakan Material Icon asli dari Streamlit
    if st.sidebar.button("Logout", icon=":material/logout:", use_container_width=True):
        st.session_state['logged_in'] = False
        st.session_state['role'] = ''
        st.session_state['role_id'] = 0
        cookie_manager.delete("logged_in", key="del_login")
        cookie_manager.delete("role", key="del_role")
        cookie_manager.delete("role_id", key="del_role_id")
        st.rerun()