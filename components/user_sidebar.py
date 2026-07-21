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
    
    if os.path.exists(logo_path):
        logo_base64 = get_image_base64(logo_path)
    else:
        logo_base64 = ""
    
    if logo_base64:
        logo_html = f'<img src="data:image/png;base64,{logo_base64}" class="sidebar-logo" alt="Logo">'
    else:
        logo_html = '<svg xmlns="http://www.w3.org/2000/svg" class="sidebar-logo" viewBox="0 0 24 24" fill="none" stroke="#a3e635" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 8v8"/><path d="M12 12c-2 0-3-1-3-3"/><path d="M12 16c-2.5 0-4-1.5-4-3"/></svg>'

    header_html = f'<div class="sidebar-header-container">{logo_html}<div><p class="sidebar-title">SITAPAK</p><p class="sidebar-subtitle">Sistem Informasi Tanaman Pangan<br>Kabupaten Banyumas</p></div></div>'
    st.sidebar.markdown(header_html, unsafe_allow_html=True)

def render_logout_button(cookie_manager):
    """Render tombol logout profesional di bawah sidebar"""
    st.sidebar.markdown('<hr class="sidebar-divider">', unsafe_allow_html=True)
    
    if st.sidebar.button("Keluar", icon=":material/logout:", use_container_width=True):
        st.session_state['logged_in'] = False
        st.session_state['role'] = ''
        st.session_state['role_id'] = 0
        cookie_manager.delete("logged_in", key="del_login")
        cookie_manager.delete("role", key="del_role")
        cookie_manager.delete("role_id", key="del_role_id")
        st.rerun()