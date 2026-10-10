# navbar.py
import base64
import os
import streamlit as st


@st.cache_data
def get_image_base64(img_path):
    with open(img_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode()


def _toggle_landing_drawer():
    st.session_state["landing_drawer_open"] = not st.session_state.get(
        "landing_drawer_open", False
    )


def _go_to_page(page_path):
    # Pastikan drawer kembali tertutup sebelum berpindah halaman.
    st.session_state["landing_drawer_open"] = False
    st.switch_page(page_path)


def show_navbar():
    if "landing_drawer_open" not in st.session_state:
        st.session_state["landing_drawer_open"] = False

    # CSS khusus navbar publik dan drawer manual. Tidak menggunakan st.sidebar.
    st.markdown(
        """
        <style>
        /* Logo */
        .navbar-logo-circle {
            background-color: #FFFFFF !important;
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

        /* Halaman publik memakai tombol dan drawer manual, bukan sidebar native. */
        header[data-testid="stHeader"] {
            display: none !important;
        }

        section[data-testid="stSidebar"],
        [data-testid="stExpandSidebarButton"],
        [data-testid="collapsedControl"],
        [data-testid="stSidebarCollapsedControl"] {
            display: none !important;
        }

        /* Brand khusus mobile: berada di bar hijau sebelah kiri. */
        .landing-mobile-brand {
            display: none !important;
        }

        /* Tombol hamburger custom. */
        .st-key-landing_menu_toggle {
            display: none !important;
        }

        .st-key-landing_menu_toggle button {
            width: 44px !important;
            min-width: 44px !important;
            height: 44px !important;
            padding: 0 !important;
            border-radius: 10px !important;
            border: 1px solid rgba(255,255,255,0.28) !important;
            background: rgba(255,255,255,0.12) !important;
            box-shadow: none !important;
            color: #FFFFFF !important;
        }

        .st-key-landing_menu_toggle button:hover {
            background: rgba(255,255,255,0.24) !important;
            border-color: rgba(255,255,255,0.42) !important;
        }

        .st-key-landing_menu_toggle button p {
            color: #FFFFFF !important;
            font-size: 25px !important;
            font-weight: 500 !important;
            line-height: 1 !important;
            margin: 0 !important;
        }

        /* Drawer manual di sisi kanan dengan warna ijo muda (#E8F5E9) */
        .st-key-landing_drawer {
            position: fixed !important;
            top: 0 !important;
            right: 0 !important;
            bottom: 0 !important;
            left: auto !important;
            width: min(340px, 88vw) !important;
            min-width: min(340px, 88vw) !important;
            max-width: 88vw !important;
            height: 100vh !important;
            height: 100dvh !important;
            box-sizing: border-box !important;
            padding: 6px 22px 24px !important;
            overflow-x: hidden !important;
            overflow-y: auto !important;
            background: #E8F5E9 !important;
            box-shadow: -12px 0 35px rgba(0,0,0,0.20) !important;
            z-index: 10000004 !important;
            transform: translateX(110%) !important;
            visibility: hidden !important;
            pointer-events: none !important;
            transition: transform 0.28s ease-in-out, visibility 0.28s ease-in-out !important;
        }

        .st-key-landing_drawer:has(.landing-drawer-state-open) {
            transform: translateX(0) !important;
            visibility: visible !important;
            pointer-events: auto !important;
        }

        /* Saat drawer terbuka: matikan scroll halaman utama (body/html) dan buat tombol silang jadi hitam */
        body:has(.landing-drawer-state-open),
        html:has(.landing-drawer-state-open) {
            overflow: hidden !important;
            height: 100vh !important;
        }

        .st-key-landing_drawer:has(.landing-drawer-state-open) ~ div .st-key-landing_menu_toggle button,
        body:has(.landing-drawer-state-open) .st-key-landing_menu_toggle button {
            background: rgba(22, 58, 46, 0.1) !important;
            border-color: rgba(22, 58, 46, 0.2) !important;
        }
        body:has(.landing-drawer-state-open) .st-key-landing_menu_toggle button p {
            color: #163A2E !important;
        }

        .landing-drawer-state-open,
        .landing-drawer-state-closed {
            display: none !important;
        }

        /* Header Drawer sejajar persis dengan tombol silang di kanan */
        .drawer-header-container {
            display: flex !important;
            justify-content: space-between !important;
            align-items: center !important;
            width: 100% !important;
            margin-bottom: 22px !important;
            min-height: 44px !important;
        }

        .st-key-landing_drawer h3,
        .st-key-landing_drawer h2 {
            color: #163A2E !important;
        }

        .st-key-landing_drawer button {
            width: 100% !important;
            min-height: 43px !important;
            justify-content: flex-start !important;
            text-align: left !important;
            padding: 8px 14px !important;
            border-radius: 9px !important;
            border: 1px solid rgba(22,58,46,0.12) !important;
            background: #FFFFFF !important;
            color: #163A2E !important;
        }

        .st-key-landing_drawer button p {
            color: #163A2E !important;
            font-weight: 600 !important;
        }

        .st-key-landing_drawer button[kind="primary"] {
            background: #D4A017 !important;
            border-color: #D4A017 !important;
        }

        .st-key-landing_drawer button[kind="primary"] p {
            color: #FFFFFF !important;
        }

        @media (max-width: 768px) {
            /* Sembunyikan navbar desktop pada layar kecil. */
            div[data-testid="stHorizontalBlock"]:has(.navbar-logo-container),
            div[data-testid="stColumns"]:has(.navbar-logo-container) {
                display: none !important;
            }

            .landing-mobile-bar {
                display: block !important;
                position: fixed !important;
                top: 0 !important;
                left: 0 !important;
                right: 0 !important;
                height: 85px !important;
                background-color: #163A2E !important;
                border-bottom: 1px solid rgba(255,255,255,.08) !important;
                box-shadow: 0 4px 15px rgba(0,0,0,.08) !important;
                z-index: 10000002 !important;   /* paling bawah di antara elemen navbar mobile */
                pointer-events: none !important;
            }

            .landing-mobile-brand {
                z-index: 10000003 !important;   /* di atas bar */
            }

            .st-key-landing_menu_toggle {
                z-index: 10000005 !important;   /* di atas bar DAN di atas drawer, supaya tetap bisa diklik */
            }

            .landing-mobile-brand .navbar-logo-circle {
                width: 40px !important;
                height: 40px !important;
                margin-right: 9px !important;
            }

            .landing-mobile-brand .logo-img {
                width: 34px !important;
                height: 34px !important;
                min-width: 34px !important;
                max-width: 34px !important;
                min-height: 34px !important;
                max-height: 34px !important;
            }

            .landing-mobile-brand .mobile-brand-title {
                font-size: 18px !important;
                font-weight: 750 !important;
                line-height: 1.1 !important;
                color: #FFFFFF !important;
            }

            .landing-mobile-brand .mobile-brand-subtitle {
                margin-top: 3px !important;
                font-size: 10px !important;
                font-weight: 500 !important;
                line-height: 1.1 !important;
                color: #A7F3D0 !important;
            }

            .st-key-landing_menu_toggle {
                display: block !important;
                position: fixed !important;
                top: 20px !important;
                right: 18px !important;
                width: 44px !important;
                height: 44px !important;
                margin: 0 !important;
                padding: 0 !important;
                z-index: 10000005 !important;
            }

            .block-container {
                padding-top: 85px !important;
                margin-top: 0 !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # ==========================================
    # LOGO DINAMIS
    # ==========================================
    logo_path = "assets/images/logo.png"

    if os.path.exists(logo_path):
        logo_base64 = get_image_base64(logo_path)
        logo_html = (
            f'<img width="42" height="42" class="logo-img" '
            f'src="data:image/png;base64,{logo_base64}" alt="Logo SITAPAK">'
        )
    else:
        logo_html = (
            '<svg width="42" height="42" class="logo-img" '
            'xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
            'fill="none" stroke="#0f291e" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>'
            '<path d="M12 8v8"/><path d="M12 12c-2 0-3-1-3-3"/>'
            '<path d="M12 16c-2.5 0-4-1.5-4-3"/></svg>'
        )

    logo_with_circle = f'<div class="navbar-logo-circle">{logo_html}</div>'

    # Brand untuk navbar mobile.
    st.markdown(
        f'''
    <div class="landing-mobile-bar"></div>
    <div class="landing-mobile-brand">
        {logo_with_circle}
        <div>
            <div class="mobile-brand-title">SITAPAK</div>
            <div class="mobile-brand-subtitle">Kabupaten Banyumas</div>
        </div>
    </div>
    ''',
        unsafe_allow_html=True,
    )

    # ==========================================
    # TOMBOL MENU MANUAL + DRAWER DARI KANAN
    # ==========================================
    drawer_open = st.session_state["landing_drawer_open"]
    menu_label = "×" if drawer_open else "☰"
    st.button(
        menu_label,
        key="landing_menu_toggle",
        on_click=_toggle_landing_drawer,
        type="secondary",
    )

    with st.container(key="landing_drawer"):
        if st.session_state["landing_drawer_open"]:
            st.markdown('<div class="landing-drawer-state-open"></div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="landing-drawer-state-closed"></div>', unsafe_allow_html=True)

        st.markdown(
            '<div class="drawer-header-container">'
            '<div>'
            '<p style="margin: 0 0 2px; font-size: 22px; font-weight: 700; color: #163A2E; line-height: 1.2;">Menu Navigasi</p>'
            '<p style="margin: 0; color: #52796F; font-size: 12px; line-height: 1.2;">Sistem Informasi Tanaman Pangan</p>'
            '</div>'
            '</div>',
            unsafe_allow_html=True,
        )

        if st.button("Beranda", key="landing_drawer_beranda", use_container_width=True):
            _go_to_page("views/landing/beranda.py")

        if st.button("Peta Zonasi", key="landing_drawer_zonasi", use_container_width=True):
            _go_to_page("views/landing/zonasi.py")

        if st.button("Prediksi", key="landing_drawer_prediksi", use_container_width=True):
            _go_to_page("views/landing/prediksi.py")

        st.markdown('<div style="height: 12px;"></div><hr style="border-color: rgba(22,58,46,0.15); margin: 8px 0 16px;">', unsafe_allow_html=True)

        if st.button(
            "Login Admin",
            key="landing_drawer_login",
            type="primary",
            use_container_width=True,
        ):
            _go_to_page("auth/login.py")

    # ==========================================
    # NAVBAR DESKTOP
    # ==========================================
    col_logo, spacer1, col_m1, col_m2, col_m3, spacer2, col_login = st.columns(
        [3, 2, 1.5, 1.5, 1.5, 1, 1.8],
        vertical_alignment="center",
    )

    with col_logo:
        st.markdown(
            f'''
            <div class="navbar-logo-container">
                <div class="navbar-logo">
                    {logo_with_circle}
                    <div class="logo-text-wrapper">
                        <span class="logo-title">SITAPAK</span>
                        <span class="logo-subtitle">Kabupaten Banyumas</span>
                    </div>
                </div>
            </div>
            ''',
            unsafe_allow_html=True,
        )

    with spacer1:
        st.empty()

    with col_m1:
        if st.button("Beranda", key="beranda", use_container_width=True):
            _go_to_page("views/landing/beranda.py")

    with col_m2:
        if st.button("Zonasi", key="zonasi", use_container_width=True):
            _go_to_page("views/landing/zonasi.py")

    with col_m3:
        if st.button("Prediksi", key="prediksi", use_container_width=True):
            _go_to_page("views/landing/prediksi.py")

    with spacer2:
        st.empty()

    with col_login:
        if st.button("Login Admin", key="login", type="primary", use_container_width=True):
            _go_to_page("auth/login.py")