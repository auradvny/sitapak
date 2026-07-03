import streamlit as st

st.set_page_config(
    page_title="SIPANGAN",
    page_icon="🌾",
    layout="wide"
)

# ======================
# CSS
# ======================
st.markdown("""
<style>

#MainMenu,
header,
footer{
    visibility:hidden;
}

section[data-testid="stSidebar"]{
    display:none;
}

/* Background */
.stApp{
    background: linear-gradient(
        180deg,
        #f8faf8 0%,
        #eef8ef 100%
    );
}

            .block-container {
    padding-top: 0rem !important;
    padding-left: 0rem !important;
    padding-right: 0rem !important;
}
            
/* Navbar */
.navbar{
    background:white;
    padding:18px 40px;
    border-radius:18px;
    box-shadow:0 4px 20px rgba(0,0,0,.05);
    margin-bottom:30px;
}

.logo{
    color:#167c3a;
    font-size:32px;
    font-weight:700;
}

.hero-title{
    font-size:52px;
    font-weight:700;
    color:#183153;
    line-height:1.2;
}

.hero-desc{
    font-size:20px;
    color:#6b7280;
}

.feature-card{
    background:white;
    padding:25px;
    border-radius:20px;
    box-shadow:0 5px 20px rgba(0,0,0,.05);
    text-align:center;
    height:220px;
}

.stat-card{
    background:white;
    padding:25px;
    border-radius:18px;
    box-shadow:0 5px 20px rgba(0,0,0,.05);
    text-align:center;
}

.footer{
    text-align:center;
    color:#777;
    margin-top:50px;
}

</style>
""", unsafe_allow_html=True)

# ======================
# NAVBAR
# ======================

nav1, nav2, nav3, nav4, nav5 = st.columns([3,1,1,1,1])

with nav1:
    st.markdown(
        """
        <div class="logo">
            🌾 SIPANGAN
        </div>
        """,
        unsafe_allow_html=True
    )

with nav2:
    st.button("Beranda", use_container_width=True)

with nav3:
    st.button("Peta Zonasi", use_container_width=True)

with nav4:
    st.button("Prediksi", use_container_width=True)

with nav5:
    if st.button("Login Admin", use_container_width=True):
        st.session_state.page = "login"
        st.rerun()

st.divider()

# ======================
# HERO SECTION
# ======================

left, right = st.columns([1.5,1])

with left:

    st.markdown("""
    <div class="hero-title">
    Sistem Informasi Tanaman Pangan Kabupaten Banyumas
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    st.markdown("""
    <div class="hero-desc">
    Platform berbasis data untuk memantau produksi tanaman pangan,
    melakukan pengelompokan wilayah menggunakan K-Medoids,
    serta memprediksi hasil produksi menggunakan ARIMA guna
    mendukung pengambilan keputusan yang lebih tepat.
    </div>
    """, unsafe_allow_html=True)

    st.write("")
    st.write("")

    col1,col2=st.columns(2)

    with col1:
        st.button("🗺️ Lihat Peta Zonasi", use_container_width=True)

    with col2:
        st.button("📈 Lihat Prediksi", use_container_width=True)

with right:

    st.info("""
    **Fitur Utama**

    ✅ Monitoring Produksi

    ✅ Zonasi Wilayah

    ✅ Clustering K-Medoids

    ✅ Forecasting ARIMA

    ✅ Dashboard Interaktif
    """)

st.write("")
st.write("")

# ======================
# STATISTIK
# ======================

st.subheader("Statistik Tanaman Pangan")

s1,s2,s3,s4 = st.columns(4)

with s1:
    st.markdown("""
    <div class="stat-card">
    <h2>27</h2>
    Kecamatan
    </div>
    """, unsafe_allow_html=True)

with s2:
    st.markdown("""
    <div class="stat-card">
    <h2>15+</h2>
    Tahun Data
    </div>
    """, unsafe_allow_html=True)

with s3:
    st.markdown("""
    <div class="stat-card">
    <h2>3</h2>
    Komoditas Utama
    </div>
    """, unsafe_allow_html=True)

with s4:
    st.markdown("""
    <div class="stat-card">
    <h2>100%</h2>
    Data Terintegrasi
    </div>
    """, unsafe_allow_html=True)

st.write("")
st.write("")

# ======================
# FITUR
# ======================

st.subheader("Fitur Sistem")

c1,c2,c3 = st.columns(3)

with c1:
    st.markdown("""
    <div class="feature-card">
    <h1>🗺️</h1>
    <h3>Peta Zonasi</h3>
    Visualisasi wilayah berdasarkan karakteristik produksi tanaman pangan.
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown("""
    <div class="feature-card">
    <h1>📊</h1>
    <h3>Clustering K-Medoids</h3>
    Pengelompokan wilayah berdasarkan kesamaan pola produksi.
    </div>
    """, unsafe_allow_html=True)

with c3:
    st.markdown("""
    <div class="feature-card">
    <h1>📈</h1>
    <h3>Forecasting ARIMA</h3>
    Prediksi produksi tanaman pangan untuk tahun mendatang.
    </div>
    """, unsafe_allow_html=True)

# ======================
# FOOTER
# ======================

st.markdown("""
<div class="footer">
© 2026 SIPANGAN - Sistem Informasi Tanaman Pangan Kabupaten Banyumas
</div>
""", unsafe_allow_html=True)