import streamlit as st
import pandas as pd
import numpy as np
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from components.styles import load_css, load_prediksi_css, load_footer_css
from components.navbar import show_navbar
from components.footer import show_footer


def show_prediksi():
    load_css()
    load_prediksi_css()
    load_footer_css()
    show_navbar()

    # ==========================================
    # 1. HERO SECTION
    # ==========================================
    st.markdown("""
        <div class="hero-wrapper">
            <div class="hero-left">
                <div class="hero-badge">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                        <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline>
                    </svg> 
                    ANALISIS PREDIKSI
                </div>
                <div class="hero-title">Prediksi Produksi<br><span class="subtitle">Tren Tanaman Pangan</span></div>
                <p class="hero-desc">Proyeksi hasil produksi tanaman pangan di masa depan berdasarkan analisis pola data historis menggunakan pendekatan ARIMA.</p>                
            </div>
        </div>
    """, unsafe_allow_html=True)

    # ==========================================
    # 2. MAIN LAYOUT (FILTER & GRAFIK)
    # ==========================================
    col_filter, col_main = st.columns([1, 3], gap="large")

    # -# --- KOLOM KIRI (FILTER) ---
    with col_filter:
        # Tanda pengenal 'filter-title' ditambahkan langsung ke judul
        st.markdown("<h4 class='filter-title' style='font-size: 16px; font-weight: 700; margin-bottom: 10px;'>Filter Prediksi</h4>", unsafe_allow_html=True)
        
        komoditas = st.selectbox(
            "Pilih Komoditas", 
            ["Total Seluruh Tanaman Pangan", "Padi Sawah", "Jagung", "Kedelai", "Ubi Kayu", "Ubi Jalar", "Padi Ladang"]
        )
        
        st.markdown("<br>", unsafe_allow_html=True)
        target_tahun = st.radio(
            "Target Tahun Prediksi",
            ["1 Tahun ke depan (2025)", "2 Tahun ke depan (2026)", "3 Tahun ke depan (2027)"],
            index=2
        )
        
        st.markdown("""
        <div class="info-box">
            <div class="info-icon">💡</div>
            <div>Prediksi dihitung berdasarkan data historis produksi serta model ARIMA terbaik.</div>
        </div>
        """, unsafe_allow_html=True)


   # --- KOLOM KANAN (KPI & GRAFIK) ---
    with col_main:
        # KPI Cards menggunakan HTML/CSS Custom
        # PERBAIKAN: Teks HTML ditarik mentok ke kiri agar tidak dibaca sebagai "Code Block"
        st.markdown("""
            <div class="kpi-grid">
                <div class="kpi-card">
                    <div class="kpi-header">
                        <span class="icon green-bg">📊</span>
                        <span class="kpi-label">Produksi Aktual 2025</span>
                    </div>
                    <div class="kpi-value">1,220,000 <span class="unit">Ton</span></div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-header">
                        <span class="icon green-bg">📈</span>
                        <span class="kpi-label">Prediksi 2026</span>
                    </div>
                    <div class="kpi-value">1,283,000 <span class="unit">Ton</span></div>
                    <div class="kpi-trend up">▲ 5.2% <span>dari 2024</span></div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-header">
                        <span class="icon green-bg">📈</span>
                        <span class="kpi-label">Prediksi 2027</span>
                    </div>
                    <div class="kpi-value">1,350,000 <span class="unit">Ton</span></div>
                    <div class="kpi-trend up">▲ 10.6% <span>dari 2024</span></div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-header">
                        <span class="icon green-bg">📈</span>
                        <span class="kpi-label">Prediksi 2028</span>
                    </div>
                    <div class="kpi-value">1,418,000 <span class="unit">Ton</span></div>
                    <div class="kpi-trend up">▲ 16.2% <span>dari 2024</span></div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        # Tempat untuk grafik
        # Tempat untuk grafik (Dibungkus dalam container)
        with st.container(border=True):
            st.markdown("<h4 class='chart-title' style='font-size: 16px; font-weight: 700; color: #1e293b; margin-bottom: 15px; margin-top: 5px;'>Grafik Prediksi Produksi (2010 - 2027)</h4>", unsafe_allow_html=True)
            
            # Dummy data untuk line chart
            chart_data = pd.DataFrame(
                np.random.randn(18, 2) * 100000 + 1000000,
                columns=['Data Aktual', 'Hasil Prediksi'],
                index=[str(y) for y in range(2010, 2028)]
            )
            chart_data.loc['2010':'2023', 'Hasil Prediksi'] = np.nan
            st.line_chart(chart_data, color=["#1b5e20", "#f59e0b"], height=300)

    # ==========================================
    # 3. BOTTOM SECTION (RINGKASAN & INTERPRETASI)
    # ==========================================
    st.markdown("<div class='bottom-marker'></div>", unsafe_allow_html=True)
    
    # PERBAIKAN: Tarik mentok ke kiri juga
    st.markdown("""
        <div class="bottom-grid">
            <div class="model-card">
                <div class="mc-header">
                    <div class="mc-icon">🧮</div>
                    <h4>Ringkasan Model ARIMA</h4>
                </div>
                <div class="mc-stats">
                    <div class="stat-item">
                        <p>Model Terbaik</p>
                        <h3 style="color: #16a34a;">ARIMA (1,1,1)</h3>
                    </div>
                    <div class="stat-item">
                        <p>AIC</p>
                        <h3>2,345.67</h3>
                    </div>
                    <div class="stat-item">
                        <p>MAPE</p>
                        <h3>6.41%</h3>
                    </div>
                    <div class="stat-item">
                        <p>Akurasi Model</p>
                        <h3 class="badge-green">93.59%</h3>
                    </div>
                </div>
            </div>
            <div class="interpret-card">
                <div class="mc-header">
                    <div class="mc-icon">📊</div>
                    <h4>Interpretasi Hasil Prediksi</h4>
                </div>
                <ul class="interpret-list">
                    <li>Produksi keseluruhan tanaman pangan diproyeksikan meningkat setiap tahun.</li>
                    <li>Pada tahun 2026, produksi diprediksi mencapai 1,350,000 Ton (+10.6% dibanding 2024).</li>
                    <li>Hasil prediksi dapat digunakan sebagai acuan perencanaan dan pengambilan kebijakan pertanian.</li>
                </ul>
            </div>
        </div>
        <div class="catatan-box">
            <div class="catatan-icon">ℹ️</div>
            <div class="catatan-content">
                <strong>Catatan</strong>
                <p>Prediksi ini bersifat estimasi berdasarkan pola data historis dan dapat berubah sesuai kondisi faktual di lapangan seperti cuaca, luas tanam, dan kebijakan pemerintah.</p>
            </div>
        </div>
        """, unsafe_allow_html=True)

    show_footer()

# Jika dipanggil langsung
if __name__ == "__main__":
    show_prediksi()