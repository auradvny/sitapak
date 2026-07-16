import streamlit as st

def load_navbar_css():
    # Navbar
    with open("assets/navbar.css", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

def load_footer_css():
    # Footer
    with open("assets/footer.css", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

def load_css():
    # Halaman Landing Page
    with open("assets/style.css", encoding="utf-8") as f:
        st.markdown(
            f"<style>{f.read()}</style>",
            unsafe_allow_html=True
        )

def load_beranda_css():
    # Halaman Beranda
    with open("assets/beranda.css", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

def load_zonasi_css():
    # Halaman Zonasi Wilayah
    with open("assets/zonasi.css", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

def load_prediksi_css():
    # Halaman Prediksi Produksi
    with open("assets/prediksi.css", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

def load_login_css():
    # Halaman Login
    with open("assets/login.css", encoding="utf-8") as f:
        st.markdown(
            f"<style>{f.read()}</style>",
            unsafe_allow_html=True
        )

def load_footer2_css():
    # Footer Halaman Login
    with open("assets/footer2.css", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)