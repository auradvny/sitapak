import streamlit as st
import os

# =========================
# CONFIG & SETUP
# =========================

logo_path = "assets/images/logo.png"
fallback_svg_path = "assets/images/default_icon.svg"

# Ini adalah kode SVG yang kamu berikan
svg_code = """<svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#a3e635" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 8v8"/><path d="M12 12c-2 0-3-1-3-3"/><path d="M12 16c-2.5 0-4-1.5-4-3"/></svg>"""

if os.path.exists(logo_path):
    tab_icon = logo_path
else:
    # 1. Pastikan folder assets/images sudah ada
    os.makedirs(os.path.dirname(fallback_svg_path), exist_ok=True)
    
    # 2. Tulis teks SVG kamu menjadi file fisik bernama default_icon.svg
    if not os.path.exists(fallback_svg_path):
        with open(fallback_svg_path, "w", encoding="utf-8") as f:
            f.write(svg_code)
            
    # 3. Gunakan file SVG tersebut sebagai icon
    tab_icon = fallback_svg_path

st.set_page_config(
    page_title="SITAPAK",
    page_icon=tab_icon,
    layout="wide"
)

# =========================
# ROUTING SETUP
# =========================

if "page" in st.query_params:
    requested_page = st.query_params["page"]
    if requested_page in ["beranda", "zonasi", "prediksi", "login"]:
        st.session_state.public_page = requested_page

# =========================
# SESSION
# =========================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "public_page" not in st.session_state:
    st.session_state.public_page = "beranda"


# =========================
# PUBLIC AREA
# =========================

if not st.session_state.logged_in:
    
    # Daftarkan SEMUA halaman publik dalam satu list
    public_pages = [
        st.Page("views/landing/beranda.py", title="Beranda", url_path="/", default=True),
        st.Page("views/landing/komoditas.py", title="Data Komoditas", url_path="komoditas"), # Pastikan file ini ada
        st.Page("views/landing/zonasi.py", title="Peta Zonasi", url_path="zonasi"),
        st.Page("views/landing/prediksi.py", title="Prediksi", url_path="prediksi"),
        st.Page("auth/login.py", title="Login", url_path="login")
    ]

    # position="hidden" digunakan agar sidebar navigasi default Streamlit tidak muncul, 
    # karena kita sudah pakai navbar custom buatanmu.
    pg = st.navigation(public_pages, position="hidden")

# =========================
# PRIVATE AREA (LOGIN BERHASIL)
# =========================

else:
    # Ambil role dari session_state dan jadikan huruf kecil untuk pencocokan
    user_role = st.session_state.get('role', '').lower().strip()

    if user_role == 'admin':
        pg = st.navigation({
            "Dashboard": [
                st.Page("views/admin/dashboard.py", title="Dashboard", url_path="dashboard", default=True)
            ],
            "Data Master": [
                st.Page("views/admin/data_tanaman.py", title="Data Tanaman", url_path="data-tanaman")
            ],
            "Analisis": [
                st.Page("views/admin/clustering.py", title="Clustering", url_path="clustering"),
                st.Page("views/admin/forecasting.py", title="Forecasting", url_path="forecasting")
            ],
            "Laporan": [
                st.Page("views/admin/laporan.py", title="Laporan", url_path="laporan")
            ]
        })
        
        # Sinyal untuk mengubah URL secara paksa setelah login
        if st.session_state.get('login_success', False):
            st.session_state['login_success'] = False
            st.switch_page("views/admin/dashboard.py")

    elif user_role == 'kabid':
        pg = st.navigation({
            "Dashboard Kabid": [
                st.Page("views/kabid/dashboard.py", title="Dashboard Kabid", url_path="dashboard-kabid", default=True)
            ]
        })
        
        # Sinyal untuk mengubah URL secara paksa setelah login
        if st.session_state.get('login_success', False):
            st.session_state['login_success'] = False
            st.switch_page("views/kabid/dashboard.py")
        
    else:
        st.error("Akses ditolak: Halaman untuk role Anda belum tersedia.")
        st.stop()

# =========================
# EKSEKUSI HALAMAN
# =========================
pg.run()