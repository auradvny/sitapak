import streamlit as st

st.set_page_config(
    page_title="SIPANGAN",
    page_icon="🌾",
    layout="wide"
)

if "page" in st.query_params:
    requested_page = st.query_params["page"]
    # Daftarkan halaman publik yang diperbolehkan diakses via URL parameter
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

    pages = {
        "beranda": st.Page(
            "views/landing/beranda.py",
            title="Beranda",
            default=True
        ),

        "zonasi": st.Page(
            "views/landing/peta_zonasi.py",
            title="Peta Zonasi"
        ),

        "prediksi": st.Page(
            "views/landing/prediksi.py",
            title="Prediksi"
        ),

        "login": st.Page(
            "auth/login.py",
            title="Login"
        ),
    }

    pg = st.navigation([
        pages[st.session_state.public_page]
    ])


# =========================
# ADMIN AREA
# =========================

else:

    pg = st.navigation({

        "Dashboard": [

            st.Page(
                "views/admin/dashboard.py",
                title="Dashboard",
                default=True
            )

        ],

        "Data Master": [

            st.Page(
                "views/admin/data_tanaman.py",
                title="Data Tanaman"
            )

        ],

        "Analisis": [

            st.Page(
                "views/admin/clustering.py",
                title="Clustering"
            ),

            st.Page(
                "views/admin/forecasting.py",
                title="Forecasting"
            )

        ],

        "Laporan": [

            st.Page(
                "views/admin/laporan.py",
                title="Laporan"
            )

        ]

    })

pg.run()