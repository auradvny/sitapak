import streamlit as st

st.set_page_config(
    page_title="Login Admin",
    page_icon="🌾",
    layout="wide"
)

# =========================
# SESSION
# =========================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# =========================
# CUSTOM CSS
# =========================
st.markdown("""
<style>

/* Hide Streamlit Elements */
#MainMenu,
header,
footer {
    visibility: hidden;
}

/* Hide Sidebar */
section[data-testid="stSidebar"] {
    display: none;
}

/* Remove top padding */
.block-container {
    padding-top: 2rem;
}

/* Background */
.stApp {
    background:
        radial-gradient(circle at top left, #e8f5e9 0%, transparent 40%),
        radial-gradient(circle at bottom right, #c8e6c9 0%, transparent 40%),
        linear-gradient(135deg, #f8faf8 0%, #eef8ef 50%, #dff3e1 100%);
}

/* Login Card */
.login-card {
    background: rgba(255,255,255,0.95);
    padding: 40px;
    border-radius: 28px;
    box-shadow: 0 20px 50px rgba(0,0,0,0.12);
    border: 1px solid rgba(255,255,255,0.6);
}

/* Logo */
.logo-icon {
    text-align:center;
    font-size:60px;
    margin-bottom:10px;
}

/* Title */
.main-title {
    text-align:center;
    font-size:42px;
    font-weight:700;
    color:#167c3a;
    margin-bottom:4px;
}

/* Subtitle */
.subtitle {
    text-align:center;
    color:#6b7280;
    font-size:16px;
    margin-bottom:30px;
}

/* Login Title */
.login-title {
    text-align:center;
    font-size:34px;
    font-weight:700;
    color:#1f2937;
    margin-bottom:8px;
}

.login-desc {
    text-align:center;
    color:#6b7280;
    margin-bottom:25px;
}

/* Footer */
.footer-note {
    text-align:center;
    color:#6b7280;
    font-size:14px;
    margin-top:10px;
}

.security-box {
    background:#f4fbf6;
    border-radius:12px;
    padding:12px;
    margin-top:15px;
    text-align:center;
    color:#2f6d45;
    font-size:14px;
}

/* Button */
.stButton button {
    width:100%;
    height:55px;
    border-radius:12px;
    border:none;
    background:linear-gradient(90deg,#1b8a42,#38a169);
    color:white;
    font-size:18px;
    font-weight:600;
}

.stButton button:hover {
    background:linear-gradient(90deg,#167c3a,#2f855a);
    color:white;
}

</style>
""", unsafe_allow_html=True)

# =========================
# CENTER LAYOUT
# =========================
left, center, right = st.columns([1, 1.1, 1])

with center:

    st.markdown('<div class="login-card">', unsafe_allow_html=True)

    st.markdown(
        '<div class="logo-icon">🌾</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="main-title">SIPANGAN</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Sistem Informasi Tanaman Pangan Kabupaten Banyumas</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="login-title">Login Admin</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="login-desc">Silakan masuk menggunakan akun administrator untuk mengakses sistem.</div>',
        unsafe_allow_html=True
    )

    username = st.text_input(
        "Username",
        placeholder="Masukkan username"
    )

    password = st.text_input(
        "Password",
        type="password",
        placeholder="Masukkan password"
    )

    col1, col2 = st.columns([1,1])

    with col1:
        remember = st.checkbox("Ingat saya")

    with col2:
        st.markdown(
            """
            <div style="text-align:right; margin-top:6px;">
                <a href="#" style="text-decoration:none;color:#1b8a42;font-weight:600;">
                    Lupa password?
                </a>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.write("")

    if st.button("🔐 Login"):

        if username == "admin" and password == "admin123":
            st.session_state.logged_in = True
            st.rerun()

        else:
            st.error("Username atau password salah.")

    st.markdown(
        """
        <div class="security-box">
            🔒 Halaman ini hanya dapat diakses oleh administrator.
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("</div>", unsafe_allow_html=True)