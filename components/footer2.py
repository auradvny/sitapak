# footer2.py
import streamlit as st

def render_login_footer():
    footer_html = """
    <div class="login-footer-container">
        <div class="login-footer-content">
            <div class="login-footer-top">
                <span>&copy; 2026 SITAPAK Banyumas</span>
            </div>
            <div class="login-footer-bottom">
                Sistem Informasi Tanaman Pangan Kabupaten Banyumas
            </div>
        </div>
    </div>
    """
    st.markdown(footer_html, unsafe_allow_html=True)