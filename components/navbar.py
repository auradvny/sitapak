# components/navbar.py
import streamlit as st
import base64
import os

@st.cache_data 
def get_image_base64(img_path):
    with open(img_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode()

def show_navbar():
    # 1. SUNTIKKAN CSS LANGSUNG (Menjamin style selalu dimuat bersama navbar)
    st.markdown("""
        <style>
        /* TAMBAHAN: Class baru untuk bundaran putih di belakang logo */
        .navbar-logo-circle {
            background-color: white !important;
            width: 48px !important;
            height: 48px !important;
            border-radius: 50% !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            margin-right: 12px !important;
            flex-shrink: 0 !important;
            box-shadow: 0 2px 4px rgba(0,0,0,0.15) !important;
        }
        
        .logo-img {
            width: 42px !important;  
            height: 42px !important;
            min-width: 42px !important;
            max-width: 42px !important;
            min-height: 42px !important;
            max-height: 42px !important;
            object-fit: contain !important;
            display: block !important;
            flex-shrink: 0 !important;
        }

        /* Mempercantik tombol di dalam Sidebar Mobile agar rata kiri mirip menu navigasi */
        section[data-testid="stSidebar"] .stButton button {
            justify-content: flex-start !important;
            padding-left: 15px !important;
            border: 1px solid rgba(0,0,0,0.1);
        }
        </style>
    """, unsafe_allow_html=True)

    # ==========================================
    # LOGIKA LOGO DINAMIS
    # ==========================================
    logo_path = "assets/images/logo.png"

    if os.path.exists(logo_path):
        logo_base64 = get_image_base64(logo_path)
        logo_html = f'<img width="42" height="42" class="logo-img" src="data:image/png;base64,{logo_base64}">'
    else:
        logo_html = '<svg width="42" height="42" class="logo-img" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#0f291e" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 8v8"/><path d="M12 12c-2 0-3-1-3-3"/><path d="M12 16c-2.5 0-4-1.5-4-3"/></svg>'

    logo_with_circle = f'<div class="navbar-logo-circle">{logo_html}</div>'

    # ==========================================
    # 1. NAVBAR DESKTOP
    # ==========================================
    col_logo, spacer1, col_m1, col_m2, col_m3, spacer2, col_login = st.columns(
        [3, 2, 1.5, 1.5, 1.5, 1, 1.8], 
        vertical_alignment="center"
    )

    with col_logo:
        st.markdown(f'''
            <div class="navbar-logo-container">
                <div class="navbar-logo">
                    {logo_with_circle}
                    <div class="logo-text-wrapper">
                        <span class="logo-title">SITAPAK</span>
                        <span class="logo-subtitle">Kabupaten Banyumas</span>
                    </div>
                </div>
            </div>
        ''', unsafe_allow_html=True)
        
    with spacer1:
        st.empty() 

    with col_m1:
        if st.button("Beranda", key="beranda", use_container_width=True):
            st.switch_page("views/landing/beranda.py")

    with col_m2:
        if st.button("Zonasi", key="zonasi", use_container_width=True):
            st.switch_page("views/landing/zonasi.py")

    with col_m3:
        if st.button("Prediksi", key="prediksi", use_container_width=True):
            st.switch_page("views/landing/prediksi.py")
            
    with spacer2:
        st.empty() 

    with col_login:
        if st.button("Login Admin", key="login", type="primary", use_container_width=True):
            st.switch_page("auth/login.py")

    # ==========================================
    # 2. HAMBURGER MENU (MOBILE SIDEBAR)
    # ==========================================
    with st.sidebar:
        # Menampilkan logo berbundaran
        st.markdown(f"<h2 style='color:#163A2E; margin-bottom:20px; display:flex; align-items:center;'>{logo_with_circle} SITAPAK</h2>", unsafe_allow_html=True)
        
        # Menu Navigasi disusun vertikal ke bawah
        st.write("### Menu Navigasi")
        
        if st.button("🏠 Beranda", key="mob_beranda", use_container_width=True):
            st.switch_page("views/landing/beranda.py")
            
        if st.button("🗺️ Zonasi", key="mob_zonasi", use_container_width=True):
            st.switch_page("views/landing/zonasi.py")
            
        if st.button("📈 Prediksi", key="mob_prediksi", use_container_width=True):
            st.switch_page("views/landing/prediksi.py")
            
        st.markdown("<hr style='margin: 15px 0;'>", unsafe_allow_html=True)
        
        if st.button("🔐 Login Admin", key="mob_login", type="primary", use_container_width=True):
            st.switch_page("auth/login.py")