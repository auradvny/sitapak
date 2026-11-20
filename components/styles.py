# styles.py
import streamlit as st

# LANDING PAGE
def load_navbar_css():
    try:
        with open("assets/navbar.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError: pass

def load_footer_css():
    try:
        with open("assets/footer.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError: pass

def load_css():
    try:
        with open("assets/style.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError: pass

def load_beranda_css():
    try:
        with open("assets/beranda.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError: pass

def load_zonasi_css():
    try:
        with open("assets/zonasi.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError: pass

def load_prediksi_css():
    try:
        with open("assets/prediksi.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError: pass

def load_login_css():
    try:
        with open("assets/login.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError: pass

def load_footer2_css():
    try:
        with open("assets/footer2.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError: pass

def load_user_navbar_css():
    try:
        with open("assets/user_navbar.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        st.warning("File assets/user_navbar.css tidak ditemukan.")

def load_user_sidebar_css():
    try:
        with open("assets/user_sidebar.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

# USER:ADMIN
def load_admin_beranda_css():
    try:
        with open("assets/admin_beranda.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        st.warning("File assets/admin_beranda.css tidak ditemukan.")

def load_kecamatan_css():
    try:
        with open("assets/kelola_data/kecamatan.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

def load_komoditas_css():
    try:
        with open("assets/kelola_data/komoditas.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

def load_panen_css():
    try:
        with open("assets/kelola_data/panen.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

def load_lahan_css():
    try:
        with open("assets/kelola_data/lahan.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

def load_kmedoids_css():
    try:
        with open("assets/analisis/zonasi-simulasi.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

def load_zonasi_riwayat_css():
    try:
        with open("assets/analisis/zonasi-riwayat.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

def load_arima_css():
    try:
        with open("assets/analisis/prediksi-simulasi.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

def load_prediksi_riwayat_css():
    try:
        with open("assets/analisis/prediksi-riwayat.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

def load_profil_css():
    try:
        with open("assets/profil.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

def load_user_global_css():
    try:
        with open("assets/user_global.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

# USER:KABID
def load_kabid_beranda_css():
    try:
        with open("assets/kabid_beranda.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        st.warning("File assets/kabid_beranda.css tidak ditemukan.")

def load_persetujuan_zonasi_css():
    try:
        with open("assets/persetujuan/zonasi.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

def load_persetujuan_prediksi_css():
    try:
        with open("assets/persetujuan/prediksi.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

def load_publikasi_zonasi_css():
    try:
        with open("assets/publikasi/zonasi.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

def load_publikasi_prediksi_css():
    try:
        with open("assets/publikasi/prediksi.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

# USER:SUPER ADMIN
def load_pengguna_css():
    try:
        with open("assets/user/pengguna.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass
