import streamlit as st



def show_navbar():

    # ==========================================

    # 1. NAVBAR DESKTOP

    # ==========================================

    # Kita menggunakan 8 kolom (Logo, Spacer Kiri, 4 Menu, Spacer Kanan, Login)

    col_logo, spacer1, col_m1, col_m2, col_m3, col_m4, spacer2, col_login = st.columns(

        [2, 2, 1, 1.2, 1, 1.3, 2, 1.5],

        vertical_alignment="center"

    )



    with col_logo:

        st.markdown('<div class="navbar-logo">🌾 SITAPAK</div>', unsafe_allow_html=True)

       

    with spacer1:

        st.empty() # Spacer Kiri (Kolom ke-2)



    with col_m1:

        if st.button("Beranda", key="beranda", use_container_width=True):

            st.session_state.public_page = "beranda"

            st.rerun()

           

    with col_m2:

        if st.button("Data Komoditas", key="komoditas", use_container_width=True):

            st.session_state.public_page = "komoditas" # Pastikan routing 'komoditas' ada di app.py

            st.rerun()



    with col_m3:

        if st.button("Zonasi Wilayah", key="zonasi", use_container_width=True):

            st.session_state.public_page = "zonasi"

            st.rerun()



    with col_m4:

        if st.button("Prediksi Produksi", key="prediksi", use_container_width=True):

            st.session_state.public_page = "prediksi"

            st.rerun()

           

    with spacer2:

        st.empty() # Spacer Kanan (Kolom ke-7)



    with col_login:

        if st.button("Login Admin", key="login", type="primary", use_container_width=True):

            st.session_state.public_page = "login"

            st.rerun()



    # ==========================================

    # 2. HAMBURGER MENU (MOBILE)

    # ==========================================

    with st.sidebar:

        st.markdown("<h2 style='color:#163A2E; margin-bottom:20px;'>🌾 SIPANGAN</h2>", unsafe_allow_html=True)

       

        if st.button("🏠 Beranda", key="mob_beranda", use_container_width=True):

            st.session_state.public_page = "beranda"

            st.rerun()

           

        if st.button("📦 Data Komoditas", key="mob_komoditas", use_container_width=True):

            st.session_state.public_page = "komoditas"

            st.rerun()

           

        if st.button("🗺️ Zonasi Wilayah", key="mob_zonasi", use_container_width=True):

            st.session_state.public_page = "zonasi"

            st.rerun()

           

        if st.button("📈 Prediksi Produksi", key="mob_prediksi", use_container_width=True):

            st.session_state.public_page = "prediksi"

            st.rerun()

           

        st.markdown("<hr style='margin: 15px 0;'>", unsafe_allow_html=True)

       

        if st.button("🔒 Login Admin", key="mob_login", type="primary", use_container_width=True):

            st.session_state.public_page = "login"

            st.rerun()

