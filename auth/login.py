import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import streamlit as st
from components.styles import load_login_css

def show_login():
    # Panggil CSS khusus halaman Login
    load_login_css()

    # --- BAGIAN HEADER ---
    st.markdown(
        """
        <div class="login-header">
            <div class="icon-wrapper">
                <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#1b5e20" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>
                    <path d="M12 8v4"></path>
                    <path d="M12 16h.01"></path>
                </svg>
            </div>
            <h1 class="main-title">SIPANGAN</h1>
            <p class="sub-title">Sistem Informasi Tanaman Pangan Kabupaten Banyumas</p>
            <h2 class="login-title">Login Admin</h2>
            <p class="login-desc">Silakan masuk menggunakan akun administrator<br>untuk mengakses sistem.</p>
        </div>
        """, 
        unsafe_allow_html=True
    )

    # --- BAGIAN INPUTAN (Menggunakan Label Asli Streamlit yang Akan Dihias CSS) ---
    username = st.text_input("Username", placeholder="👤 Masukkan username")
    password = st.text_input("Password", type="password", placeholder="🔒 Masukkan password") 

    # --- BAGIAN OPSI (Ingat Saya & Lupa Password) ---
    col1, col2 = st.columns([1, 1])
    with col1:
        st.checkbox("Ingat saya")
    with col2:
        st.markdown("<div style='text-align: right; margin-top: 8px;'><a href='#' class='forgot-link'>Lupa password?</a></div>", unsafe_allow_html=True)

    st.markdown("<div style='margin-top: 10px;'></div>", unsafe_allow_html=True)

    # --- BAGIAN TOMBOL ---
    if st.button("→ Login", type="primary", use_container_width=True):
        if username and password:
            st.success("Sistem autentikasi sedang dibangun...")
        else:
            st.error("Harap isi username dan password!")

    if st.button("Kembali ke Landing Page", use_container_width=True):
        st.session_state.public_page = "beranda"
        st.rerun()

    # --- BAGIAN FOOTER PERINGATAN ---
    st.markdown(
        """
        <div class="login-footer">
            <div class="footer-icon">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#1b5e20" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect>
                    <path d="M7 11V7a5 5 0 0 1 10 0v4"></path>
                </svg>
            </div>
            <div class="footer-text">
                <strong>Akses terbatas</strong><br>
                <span>Halaman ini hanya untuk administrator.</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

if __name__ == "__main__":
    show_login()