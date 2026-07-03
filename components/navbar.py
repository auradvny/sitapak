import streamlit as st

def show_navbar():
    # ==========================================
    # 1. NAVBAR DESKTOP (Rata Kanan & Anti-Pecah)
    # ==========================================
    # Mengurangi ukuran col_space dan menambah ukuran col_login dkk
    # agar teks "Login Admin" tidak turun ke baris bawah
    col_logo, col_space, col_menu1, col_menu2, col_menu3, col_login = st.columns(
        [3.5, 1.5, 1.2, 1.5, 1.2, 1.8], 
        vertical_alignment="center"
    )

    with col_logo:
        st.markdown('<div class="navbar-logo">🌾 SIPANGAN</div>', unsafe_allow_html=True)
        
    with col_space:
        st.empty()

    with col_menu1:
        if st.button("Beranda", key="beranda", use_container_width=True):
            st.session_state.public_page = "beranda"
            st.rerun()

    with col_menu2:
        if st.button("Peta Zonasi", key="zonasi", use_container_width=True):
            st.session_state.public_page = "zonasi"
            st.rerun()

    with col_menu3:
        if st.button("Prediksi Produksi", key="prediksi", use_container_width=True):
            st.session_state.public_page = "prediksi"
            st.rerun()

    with col_login:
        if st.button("Login Admin", key="login", type="primary", use_container_width=True):
            st.session_state.public_page = "login"
            st.rerun()

    # ==========================================
    # 2. HAMBURGER MENU (Khusus Layar Mobile)
    # ==========================================
    with st.sidebar:
        st.markdown("<h2 style='color:#163A2E; margin-bottom:20px;'>🌾 SIPANGAN</h2>", unsafe_allow_html=True)
        
        if st.button("🏠 Beranda", key="mob_beranda", use_container_width=True):
            st.session_state.public_page = "beranda"
            st.rerun()
            
        if st.button("🗺️ Peta Zonasi", key="mob_zonasi", use_container_width=True):
            st.session_state.public_page = "zonasi"
            st.rerun()
            
        if st.button("📈 Prediksi Produksi", key="mob_prediksi", use_container_width=True):
            st.session_state.public_page = "prediksi"
            st.rerun()
            
        st.markdown("<hr style='margin: 15px 0;'>", unsafe_allow_html=True)
        
        if st.button("🔒 Login Admin", key="mob_login", type="primary", use_container_width=True):
            st.session_state.public_page = "login"
            st.rerun()