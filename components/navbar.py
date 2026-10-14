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
    st.session_state["landing_drawer_open"] = False
    if "zonasi" in page_path:
        st.session_state["active_page"] = "zonasi"
    elif "prediksi" in page_path:
        st.session_state["active_page"] = "prediksi"
    else:
        st.session_state["active_page"] = "beranda"
    st.switch_page(page_path)

def show_navbar(current_path=None):
    if not current_path:
        try:
            current_path = st.context.url.path.lower()
        except Exception:
            current_path = ""
    else:
        current_path = str(current_path).lower()

    query_str = str(st.query_params).lower()

    # Deteksi halaman aktif secara akurat dari URL, query params, atau session state
    if "zonasi" in current_path or "zonasi" in query_str:
        active_page = "zonasi"
        st.session_state["active_page"] = "zonasi"
    elif "prediksi" in current_path or "prediksi" in query_str:
        active_page = "prediksi"
        st.session_state["active_page"] = "prediksi"
    elif current_path in ["/", ""] and not ("zonasi" in query_str or "prediksi" in query_str):
        if "active_page" not in st.session_state:
            active_page = "beranda"
            st.session_state["active_page"] = "beranda"
        else:
            active_page = st.session_state.get("active_page", "beranda")
    else:
        active_page = st.session_state.get("active_page", "beranda")

    if "landing_drawer_open" not in st.session_state:
        st.session_state["landing_drawer_open"] = False

    active_desktop_css = ""

    # PENGATURAN CSS HALAMAN AKTIF (Desktop & Mobile Drawer)
    if active_page == "beranda":
        active_desktop_css = """
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) div.st-key-beranda button[kind="secondary"],
        div[data-testid="stColumns"]:has(.navbar-logo) div.st-key-beranda button[kind="secondary"],
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo-container) div.st-key-beranda button[kind="secondary"],
        .st-key-beranda button, div.st-key-beranda button {
            background: #3C7051 !important;
            background-color: #3C7051 !important;
            color: #FFFFFF !important;
            border-radius: 20px !important;
            border: 1px solid #3C7051 !important;
            font-weight: 700 !important;
            padding: 6px 18px !important;
        }
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) div.st-key-beranda button[kind="secondary"] *,
        div[data-testid="stColumns"]:has(.navbar-logo) div.st-key-beranda button[kind="secondary"] *,
        .st-key-beranda button *, div.st-key-beranda button * {
            color: #FFFFFF !important;
            font-weight: 700 !important;
        }
        .st-key-landing_drawer_beranda button, div.st-key-landing_drawer_beranda button,
        .st-key-landing_drawer_beranda button *, div.st-key-landing_drawer_beranda button * {
            background-color: #EAF5F0 !important;
            color: #163A2E !important; 
            font-weight: 700 !important;
            border: none !important;
        }
        """
    elif active_page == "zonasi":
        active_desktop_css = """
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) div.st-key-zonasi button[kind="secondary"],
        div[data-testid="stColumns"]:has(.navbar-logo) div.st-key-zonasi button[kind="secondary"],
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo-container) div.st-key-zonasi button[kind="secondary"],
        .st-key-zonasi button, div.st-key-zonasi button {
            background: #3C7051 !important;
            background-color: #3C7051 !important;
            color: #FFFFFF !important;
            border-radius: 20px !important;
            border: 1px solid #3C7051 !important;
            font-weight: 700 !important;
            padding: 6px 18px !important;
        }
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) div.st-key-zonasi button[kind="secondary"] *,
        div[data-testid="stColumns"]:has(.navbar-logo) div.st-key-zonasi button[kind="secondary"] *,
        .st-key-zonasi button *, div.st-key-zonasi button * {
            color: #FFFFFF !important;
            font-weight: 700 !important;
        }
        .st-key-landing_drawer_zonasi button, div.st-key-landing_drawer_zonasi button,
        .st-key-landing_drawer_zonasi button *, div.st-key-landing_drawer_zonasi button * {
            background-color: #EAF5F0 !important;
            color: #163A2E !important; 
            font-weight: 700 !important;
            border: none !important;
        }
        """
    elif active_page == "prediksi":
        active_desktop_css = """
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) div.st-key-prediksi button[kind="secondary"],
        div[data-testid="stColumns"]:has(.navbar-logo) div.st-key-prediksi button[kind="secondary"],
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo-container) div.st-key-prediksi button[kind="secondary"],
        .st-key-prediksi button, div.st-key-prediksi button {
            background: #3C7051 !important;
            background-color: #3C7051 !important;
            color: #FFFFFF !important;
            border-radius: 20px !important;
            border: 1px solid #3C7051 !important;
            font-weight: 700 !important;
            padding: 6px 18px !important;
        }
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) div.st-key-prediksi button[kind="secondary"] *,
        div[data-testid="stColumns"]:has(.navbar-logo) div.st-key-prediksi button[kind="secondary"] *,
        .st-key-prediksi button *, div.st-key-prediksi button * {
            color: #FFFFFF !important;
            font-weight: 700 !important;
        }
        .st-key-landing_drawer_prediksi button, div.st-key-landing_drawer_prediksi button,
        .st-key-landing_drawer_prediksi button *, div.st-key-landing_drawer_prediksi button * {
            background-color: #EAF5F0 !important;
            color: #163A2E !important; 
            font-weight: 700 !important;
            border: none !important;
        }
        """

    st.markdown(
        f"""
        <style>
        /* ==========================================
           PENGATURAN TAMPILAN DESKTOP (>= 769px)
           ========================================== */
        @media (min-width: 769px) {{
            .st-key-landing_drawer,
            .st-key-landing_drawer:has(.landing-drawer-state-open) {{
                display: none !important;
                visibility: hidden !important;
                transform: translateX(110%) !important;
            }}
            
            .st-key-landing_menu_toggle {{
                display: none !important;
            }}
        }}

        /* ==========================================
           NAVBAR DESKTOP (Tinggi 85px, Presisi Center)
           ========================================== */
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo),
        div[data-testid="stColumns"]:has(.navbar-logo),
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo-container),
        div[data-testid="stColumns"]:has(.navbar-logo-container) {{
            background-color: #163A2E !important;
            padding: 0 60px !important;
            height: 85px !important; 
            min-height: 85px !important; 
            max-height: 85px !important;
            border-bottom: 1px solid rgba(255,255,255,.08) !important;
            box-shadow: 0 4px 15px rgba(0,0,0,.08) !important;
            margin-top: 0 !important;
            margin-bottom: 0px !important; 
            align-items: center !important;
            justify-content: center !important;
            border-radius: 0 !important;
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            gap: 8px !important; /* Jarak dasar antar kolom dibuat rapat */
            position: fixed !important;
            top: 0;
            left: 0;
            width: 100%;
            z-index: 999999;
            box-sizing: border-box !important;
        }}

        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) > div[data-testid="stColumn"],
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) > div[data-testid="column"],
        div[data-testid="stColumns"]:has(.navbar-logo) > div[data-testid="stColumn"],
        div[data-testid="stColumns"]:has(.navbar-logo) > div[data-testid="column"] {{
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            height: 85px !important;
            padding-top: 0 !important;
            padding-bottom: 0 !important;
            margin-top: 0 !important;
            margin-bottom: 0 !important;
        }}

        /* Logo ke paling kiri sejajar dengan padding 60px */
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) > div[data-testid="stColumn"]:first-child,
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) > div[data-testid="column"]:first-child,
        div[data-testid="stColumns"]:has(.navbar-logo) > div[data-testid="stColumn"]:first-child,
        div[data-testid="stColumns"]:has(.navbar-logo) > div[data-testid="column"]:first-child {{
            flex: 0 0 auto !important;
            width: max-content !important;
            min-width: max-content !important;
            max-width: max-content !important;
            justify-content: flex-start !important;
        }}

        /* Tombol Login Admin ke paling kanan sejajar dengan padding 60px */
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) > div[data-testid="stColumn"]:last-child,
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) > div[data-testid="column"]:last-child,
        div[data-testid="stColumns"]:has(.navbar-logo) > div[data-testid="stColumn"]:last-child,
        div[data-testid="stColumns"]:has(.navbar-logo) > div[data-testid="column"]:last-child {{
            flex: 0 0 auto !important;
            width: max-content !important;
            min-width: max-content !important;
            max-width: max-content !important;
            justify-content: flex-end !important;
        }}

        /* Spacer (Kolom 2 & 6) menyerap seluruh ruang kosong agar jarak ke Logo & Login jauh */
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) > div[data-testid="stColumn"]:nth-child(2),
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) > div[data-testid="column"]:nth-child(2),
        div[data-testid="stColumns"]:has(.navbar-logo) > div[data-testid="stColumn"]:nth-child(2),
        div[data-testid="stColumns"]:has(.navbar-logo) > div[data-testid="column"]:nth-child(2),
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) > div[data-testid="stColumn"]:nth-child(6),
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) > div[data-testid="column"]:nth-child(6),
        div[data-testid="stColumns"]:has(.navbar-logo) > div[data-testid="stColumn"]:nth-child(6),
        div[data-testid="stColumns"]:has(.navbar-logo) > div[data-testid="column"]:nth-child(6) {{
            flex: 1 1 0% !important;
            width: auto !important;
            min-width: 10px !important;
        }}
        
        /* Tombol Navbar (Beranda, Zonasi, Prediksi) dikunci rapat & ukurannya selalu tetap */
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) > div[data-testid="stColumn"]:nth-child(n+3):nth-child(-n+5),
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) > div[data-testid="column"]:nth-child(n+3):nth-child(-n+5),
        div[data-testid="stColumns"]:has(.navbar-logo) > div[data-testid="stColumn"]:nth-child(n+3):nth-child(-n+5),
        div[data-testid="stColumns"]:has(.navbar-logo) > div[data-testid="column"]:nth-child(n+3):nth-child(-n+5) {{
            flex: 0 0 auto !important;
            width: max-content !important;
            min-width: max-content !important;
            max-width: max-content !important;
            padding: 0 2px !important;
        }}

        /* Pastikan wrapper internal Streamlit di dalam kolom mengikuti ukuran konten */
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) [data-testid="stVerticalBlockBorderWrapper"],
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) [data-testid="stVerticalBlock"],
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) [data-testid="stElementContainer"],
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) .element-container,
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) [data-testid="stButton"],
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) .stButton,
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) .stMarkdown,
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) [data-testid="stMarkdownContainer"] {{
            margin: 0 !important;
            padding: 0 !important;
            width: max-content !important;
            display: flex !important;
            align-items: center !important;
            height: auto !important;
        }}

        .navbar-logo {{
            color: white !important;
            font-size: 26px !important;
            font-weight: 700 !important;    
            margin: 0 !important;
            padding: 0 !important;
            line-height: 1 !important;
            white-space: nowrap !important;
            display: flex !important;
            align-items: center !important; 
        }}

        .navbar-logo-circle {{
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
        }}

        .logo-img {{
            width: 42px !important;
            height: 42px !important;
            object-fit: contain !important;
            display: block !important;
            flex-shrink: 0 !important;
        }}

        .logo-title {{
            color: #FFFFFF !important;
            font-size: 24px !important;
            font-weight: 700 !important;
            margin: 0 !important;
            padding: 0 !important;
            line-height: 1.1 !important;
            display: block !important;
        }}

        .logo-subtitle {{
            color: #A7F3D0 !important;
            font-size: 12px !important;
            font-weight: 500 !important;
            margin: 2px 0 0 0 !important;
            padding: 0 !important;
            line-height: 1.1 !important;
            display: block !important;
        }}

        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) button[kind="secondary"],
        div[data-testid="stColumns"]:has(.navbar-logo) button[kind="secondary"] {{
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
            padding: 6px 18px !important;
            width: max-content !important;
        }}

        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) button[kind="secondary"] p,
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) button[kind="secondary"] span,
        div[data-testid="stColumns"]:has(.navbar-logo) button[kind="secondary"] p,
        div[data-testid="stColumns"]:has(.navbar-logo) button[kind="secondary"] span {{
            color: #E5E7EB !important;
            font-size: 15px !important;
            font-weight: 600 !important;
            margin: 0 !important;
            white-space: nowrap !important;
        }}

        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) button[kind="secondary"]:hover p,
        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) button[kind="secondary"]:hover span,
        div[data-testid="stColumns"]:has(.navbar-logo) button[kind="secondary"]:hover p,
        div[data-testid="stColumns"]:has(.navbar-logo) button[kind="secondary"]:hover span {{
            color: white !important;
        }}

        {active_desktop_css}

        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) button[kind="primary"],
        div[data-testid="stColumns"]:has(.navbar-logo) button[kind="primary"] {{
            background-color: #D4A017 !important;
            border: none !important;
            border-radius: 6px !important;
            padding: 8px 18px !important; 
            font-size: 14px !important;
            box-shadow: 0 2px 5px rgba(0,0,0,0.15) !important;
            width: max-content !important;
            display: inline-flex !important;
            align-items: center !important;
            gap: 6px !important;
        }}

        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) button[kind="primary"] p,
        div[data-testid="stColumns"]:has(.navbar-logo) button[kind="primary"] p {{
            color: white !important;
            font-weight: 700 !important;
            font-size: 15px !important;
            margin: 0 !important;
            white-space: nowrap !important; 
        }}

        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) button[kind="primary"] [data-testid="stIconMaterial"],
        div[data-testid="stColumns"]:has(.navbar-logo) button[kind="primary"] [data-testid="stIconMaterial"] {{
            color: white !important;
            font-size: 18px !important;
            margin: 0 !important;
        }}

        div[data-testid="stHorizontalBlock"]:has(.navbar-logo) button[kind="primary"]:hover,
        div[data-testid="stColumns"]:has(.navbar-logo) button[kind="primary"]:hover {{
            background-color: #B88A12 !important;
            transform: translateY(-2px) !important;
        }}

        header[data-testid="stHeader"],
        [data-testid="stExpandSidebarButton"],
        [data-testid="collapsedControl"],
        [data-testid="stSidebarCollapsedControl"] {{
            display: none !important;
        }}

        section[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"],
        section[data-testid="stSidebar"] a[aria-current="page"] {{
            background-color: #163A2E !important;
            color: #FFFFFF !important;
            border-radius: 8px !important;
            font-weight: 700 !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"] span,
        section[data-testid="stSidebar"] a[aria-current="page"] p {{
            color: #FFFFFF !important;
        }}

        .landing-mobile-brand {{
            display: none !important;
        }}

        .st-key-landing_menu_toggle {{
            display: none !important;
        }}

        .st-key-landing_menu_toggle button {{
            width: 44px !important;
            height: 44px !important;
            min-height: 44px !important;
            padding: 0 !important;
            border-radius: 10px !important;
            border: 1px solid rgba(255,255,255,0.28) !important;
            background: rgba(255,255,255,0.12) !important;
            color: #FFFFFF !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
        }}

        .st-key-landing_menu_toggle button [data-testid="stIconMaterial"] {{
            color: #FFFFFF !important;
            font-size: 24px !important;
            margin: 0 !important;
        }}

        /* Drawer Manual Sisi Kanan */
        .st-key-landing_drawer {{
            position: fixed !important;
            top: 0 !important;
            right: 0 !important;
            bottom: 0 !important;
            width: min(340px, 88vw) !important;
            height: 100vh !important;
            padding: 24px 22px !important;
            background: #FFFFFF !important; 
            box-shadow: -12px 0 35px rgba(0,0,0,0.12) !important;
            z-index: 10000005 !important;
            transform: translateX(110%) !important;
            visibility: hidden !important;
            transition: transform 0.28s ease-in-out, visibility 0.28s ease-in-out !important;
        }}

        .st-key-landing_drawer:has(.landing-drawer-state-open) {{
            transform: translateX(0) !important;
            visibility: visible !important;
        }}

        .landing-drawer-state-open,
        .landing-drawer-state-closed {{
            display: none !important;
        }}

        .drawer-header-container {{
            display: flex !important;
            align-items: center !important;
            width: 100% !important;
            margin-bottom: 28px !important;
        }}

        /* Styling Tombol Menu Biasa di Drawer */
        .st-key-landing_drawer button {{
            width: 100% !important;
            min-height: 46px !important;
            justify-content: flex-start !important;
            text-align: left !important;
            padding: 10px 16px !important;
            border-radius: 12px !important;
            background: transparent !important;
            color: #163A2E !important; 
            border: none !important;
            font-weight: 600 !important;
            font-size: 16px !important;
            margin-bottom: 4px !important;
            box-shadow: none !important;
        }}

        /* Styling Tombol Login Admin di Drawer */
        .st-key-landing_drawer button[kind="primary"] {{
            background: #D4A017 !important;
            border: none !important;
            color: #FFFFFF !important;
            justify-content: center !important; 
            text-align: center !important;
            font-weight: 700 !important;
            margin-top: 10px !important;
            gap: 6px !important;
        }}

        .st-key-landing_drawer button[kind="primary"] [data-testid="stIconMaterial"] {{
            color: #FFFFFF !important;
            font-size: 18px !important;
        }}

        /* Responsive Mobile Layout */
        @media (max-width: 768px) {{
            div[data-testid="stHorizontalBlock"]:has(.navbar-logo),
            div[data-testid="stColumns"]:has(.navbar-logo) {{
                display: none !important;
            }}

            .landing-mobile-bar {{
                display: block !important;
                position: fixed !important;
                top: 0 !important;
                left: 0 !important;
                right: 0 !important;
                height: 85px !important;
                background-color: #163A2E !important;
                border-bottom: 1px solid rgba(255,255,255,.08) !important;
                box-shadow: 0 4px 15px rgba(0,0,0,.08) !important;
                z-index: 10000002 !important;
                pointer-events: none !important;
            }}

            .landing-mobile-brand {{
                display: flex !important;
                align-items: center !important;
                position: fixed !important;
                top: 0 !important;
                left: 20px !important;
                height: 85px !important;
                z-index: 10000003 !important;
            }}

            .mobile-brand-title {{
                font-size: 24px !important;
                font-weight: 700 !important;
                color: #FFFFFF !important;
                line-height: 1.1 !important;
                margin: 0 !important;
                padding: 0 !important;
                display: block !important;
            }}

            .mobile-brand-subtitle {{
                font-size: 12px !important;
                font-weight: 500 !important;
                color: #A7F3D0 !important;
                margin: 2px 0 0 0 !important;
                padding: 0 !important;
                line-height: 1.1 !important;
                display: block !important;
            }}

            .st-key-landing_menu_toggle {{
                display: block !important;
                position: fixed !important;
                top: 20px !important;
                right: 20px !important;
                z-index: 10000006 !important;
            }}
            
            /* ==========================================
               EFEK OVERLAY GELAP & KUNCI SCROLL 
               ========================================== */
            
            body:has(.landing-drawer-state-open),
            body:has(.landing-drawer-state-open) [data-testid="stApp"],
            body:has(.landing-drawer-state-open) [data-testid="stMain"] {{
                overflow: hidden !important;
            }}

            body::after {{
                content: "";
                position: fixed;
                top: 0;
                left: 0;
                width: 100vw;
                height: 100vh;
                background-color: rgba(0, 0, 0, 0.45);
                z-index: 10000004;
                opacity: 0;
                visibility: hidden;
                transition: opacity 0.3s ease-in-out, visibility 0.3s ease-in-out;
                pointer-events: none;
            }}

            body:has(.landing-drawer-state-open)::after {{
                opacity: 1;
                visibility: visible;
                pointer-events: auto;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    logo_path = "assets/images/logo.png"
    if os.path.exists(logo_path):
        logo_base64 = get_image_base64(logo_path)
        logo_html = f'<img width="42" height="42" class="logo-img" src="data:image/png;base64,{logo_base64}" alt="Logo SITAPAK">'
    else:
        logo_html = '<svg width="42" height="42" class="logo-img" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#0f291e" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>'

    logo_with_circle = f'<div class="navbar-logo-circle">{logo_html}</div>'

    # Mobile bar & brand
    st.markdown(
        f'''
        <div class="landing-mobile-bar"></div>
        <div class="landing-mobile-brand">
            {logo_with_circle}
            <div style="display: flex; flex-direction: column; justify-content: center;">
                <span class="mobile-brand-title">SITAPAK</span>
                <span class="mobile-brand-subtitle">Kabupaten Banyumas</span>
            </div>
        </div>
        ''',
        unsafe_allow_html=True,
    )

    # Drawer Menu Mobile (Menggunakan Material Icon, tanpa karakter emoji/simbol teks)
    drawer_open = st.session_state["landing_drawer_open"]
    menu_icon = ":material/close:" if drawer_open else ":material/menu:"

    if drawer_open:
        st.markdown(
            """
            <style>
            .st-key-landing_menu_toggle button,
            .st-key-landing_menu_toggle button [data-testid="stIconMaterial"] {
                color: #163A2E !important;
                background: transparent !important;
                border: none !important;
                box-shadow: none !important;
                font-size: 24px !important;
                padding: 0 !important;
            }
            .st-key-landing_menu_toggle button:hover, 
            .st-key-landing_menu_toggle button:focus,
            .st-key-landing_menu_toggle button:hover [data-testid="stIconMaterial"],
            .st-key-landing_menu_toggle button:focus [data-testid="stIconMaterial"] {
                background: transparent !important;
                color: #163A2E !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

    st.button(
        "",
        key="landing_menu_toggle",
        icon=menu_icon,
        on_click=_toggle_landing_drawer,
        type="secondary",
    )

    with st.container(key="landing_drawer"):
        if st.session_state["landing_drawer_open"]:
            st.markdown('<div class="landing-drawer-state-open"></div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="landing-drawer-state-closed"></div>', unsafe_allow_html=True)

        # Header Drawer 
        st.markdown(
            f'''
            <div class="drawer-header-container">
                {logo_with_circle}
                <div style="display: flex; flex-direction: column; justify-content: center;">
                    <span style="font-size: 18px; font-weight: 800; color: #163A2E; line-height: 1.1; margin: 0;">SITAPAK</span>
                    <span style="font-size: 11px; font-weight: 600; color: #52796F; line-height: 1.1; margin-top: 2px;">Kabupaten Banyumas</span>
                </div>
            </div>
            ''',
            unsafe_allow_html=True,
        )

        if st.button("Beranda", key="landing_drawer_beranda", use_container_width=True):
            _go_to_page("views/landing/beranda.py")
        if st.button("Zonasi", key="landing_drawer_zonasi", use_container_width=True):
            _go_to_page("views/landing/zonasi.py")
        if st.button("Prediksi", key="landing_drawer_prediksi", use_container_width=True):
            _go_to_page("views/landing/prediksi.py")

        st.markdown('<div style="height: 1px; background-color: rgba(0,0,0,0.08); margin: 12px 0 24px 0;"></div>', unsafe_allow_html=True)

        if st.button("Login Admin", key="landing_drawer_login", icon=":material/account_circle:", type="primary", use_container_width=True):
            _go_to_page("auth/login.py")

    # Navbar Desktop
    col_logo, spacer1, col_m1, col_m2, col_m3, spacer2, col_login = st.columns(
        [1, 1, 1, 1, 1, 1, 1],
        vertical_alignment="center",
    )

    with col_logo:
        st.markdown(
            f'''
            <div class="navbar-logo navbar-logo-container" data-active-page="{active_page}">
                {logo_with_circle}
                <div style="display: flex; flex-direction: column; justify-content: center;">
                    <span class="logo-title">SITAPAK</span>
                    <span class="logo-subtitle">Kabupaten Banyumas</span>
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
        if st.button("Login Admin", key="login", icon=":material/account_circle:", type="primary", use_container_width=True):
            _go_to_page("auth/login.py")

def render_navbar(current_path=None):
    return show_navbar(current_path)