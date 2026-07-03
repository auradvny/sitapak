import streamlit as st


def show_footer():

    st.markdown(
        """
        <div class="footer">
            © 2026 SIPANGAN - Sistem Informasi Tanaman Pangan Kabupaten Banyumas
        </div>
        """,
        unsafe_allow_html=True
    )