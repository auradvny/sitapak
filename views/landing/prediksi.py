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

    with col_filter:
        st.markdown("<div class='filter-title'>Filter Prediksi</div>", unsafe_allow_html=True)
        
        # --- KOLOM KIRI ---
        komoditas = st.selectbox(
            "Pilih Komoditas", 
            ["🌿 Total Seluruh Tanaman Pangan", "Padi Sawah", "Jagung", "Kedelai", "Ubi Kayu", "Ubi Jalar", "Padi Ladang"]
        )
        
        # Ganti <br> dengan class spacer agar bisa dikontrol via CSS
        st.markdown("<div class='spacer-radio'></div>", unsafe_allow_html=True)
        
        target_tahun = st.radio(
            "Target Tahun Prediksi",
            ["1 Tahun ke depan (2025)", "2 Tahun ke depan (2026)", "3 Tahun ke depan (2027)"],
            index=2
        )
        
        st.markdown("""
        <div class="info-box-wrapper">
            <div class="info-box">
                <div class="info-icon-wrapper">
                    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M9 18h6"/>
                        <path d="M10 22h4"/>
                        <path d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1 .23 2.23 1.5 3.5A4.61 4.61 0 0 1 8.91 14"/>
                    </svg>
                </div>
                <div class="info-text">Prediksi dihitung berdasarkan data historis produksi serta model ARIMA terbaik.</div>
            </div>
        </div>
        """, unsafe_allow_html=True)


    # --- KOLOM KANAN (KPI & GRAFIK) ---
    with col_main:
        st.markdown("""
            <div class="kpi-grid-marker"></div>
            <div class="kpi-grid">
                <div class="kpi-card">
                    <div class="kpi-icon-wrapper actual">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                            <rect x="3" y="14" width="4" height="6"></rect>
                            <rect x="10" y="10" width="4" height="10"></rect>
                            <rect x="17" y="4" width="4" height="16"></rect>
                            <polyline points="2 12 10 6 16 9 22 2"></polyline>
                        </svg>
                    </div>
                    <div class="kpi-content">
                        <div class="kpi-label">Produksi Aktual 2024</div>
                        <div class="kpi-value">1,220,000 <span class="unit">Ton</span></div>    
                        <div class="kpi-trend" style="visibility: hidden;">
                            <span class="trend-neutral">sejajar</span>
                        </div>                        
                    </div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-icon-wrapper pred">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                            <polyline points="22 7 13.5 15.5 8.5 10.5 2 17"></polyline>
                            <polyline points="16 7 22 7 22 13"></polyline>
                        </svg>
                    </div>
                    <div class="kpi-content">
                        <div class="kpi-label">Prediksi 2025</div>
                        <div class="kpi-value">1,283,000 <span class="unit">Ton</span></div>
                        <div class="kpi-trend">
                            <span class="trend-up">▲ 5.2%</span> 
                            <span class="trend-neutral">dari 2024</span>
                        </div>
                    </div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-icon-wrapper pred">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                            <polyline points="22 7 13.5 15.5 8.5 10.5 2 17"></polyline>
                            <polyline points="16 7 22 7 22 13"></polyline>
                        </svg>
                    </div>
                    <div class="kpi-content">
                        <div class="kpi-label">Prediksi 2026</div>
                        <div class="kpi-value">1,350,000 <span class="unit">Ton</span></div>
                        <div class="kpi-trend">
                            <span class="trend-up">▲ 10.6%</span> 
                            <span class="trend-neutral">dari 2024</span>
                        </div>
                    </div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-icon-wrapper pred">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                            <polyline points="22 7 13.5 15.5 8.5 10.5 2 17"></polyline>
                            <polyline points="16 7 22 7 22 13"></polyline>
                        </svg>
                    </div>
                    <div class="kpi-content">
                        <div class="kpi-label">Prediksi 2027</div>
                        <div class="kpi-value">1,418,000 <span class="unit">Ton</span></div>
                        <div class="kpi-trend">
                            <span class="trend-up">▲ 16.2%</span> 
                            <span class="trend-neutral">dari 2024</span>
                        </div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        # Buat kolom bersarang khusus untuk grafik agar bisa di-style persis seperti peta zonasi
        chart_col, = st.columns(1)
        
        with chart_col:
            st.markdown("<div class='chart-card-marker'></div>", unsafe_allow_html=True)
            st.markdown("<div class='chart-title'>Grafik Prediksi Produksi (2010 - 2027)</div>", unsafe_allow_html=True)
            
            # Dummy data untuk line chart
            chart_data = pd.DataFrame(
                np.random.randn(18, 2) * 100000 + 1000000,
                columns=['Data Aktual', 'Hasil Prediksi'],
                index=[str(y) for y in range(2010, 2028)]
            )
            chart_data.loc['2010':'2023', 'Hasil Prediksi'] = np.nan
            st.line_chart(chart_data, color=["#1b5e20", "#f59e0b"], height=320)

    # ==========================================
    # 3. BOTTOM SECTION (RINGKASAN & INTERPRETASI)
    # ==========================================
    st.markdown("<div class='bottom-marker'></div>", unsafe_allow_html=True)
    
    st.markdown("""
        <div class="bottom-grid">
            <div class="model-card">
                <div class="mc-header">
                    <div class="mc-icon">🧮</div>
                    <div class="mc-title">Ringkasan Model ARIMA</div>
                </div>
                <div class="mc-stats">
                    <div class="stat-item">
                        <p>Model Terbaik</p>
                        <div class="stat-value highlight">ARIMA (1,1,1)</div>
                    </div>
                    <div class="stat-item">
                        <p>AIC</p>
                        <div class="stat-value">2,345.67</div>
                    </div>
                    <div class="stat-item">
                        <p>MAPE</p>
                        <div class="stat-value">6.41%</div>
                    </div>
                    <div class="stat-item">
                        <p>Akurasi Model</p>
                        <div class="stat-value badge-green">93.59%</div>
                    </div>
                </div>
            </div>
            <div class="interpret-card">
                <div class="mc-header">
                    <div class="mc-icon">📊</div>
                    <div class="mc-title">Interpretasi Hasil Prediksi</div>
                </div>
                <ul class="interpret-list">
                    <li>Produksi keseluruhan tanaman pangan diproyeksikan meningkat setiap tahun.</li>
                    <li>Pada tahun 2026, produksi diprediksi mencapai 1,350,000 Ton (+10.6% dibanding 2024).</li>
                    <li>Hasil prediksi dapat digunakan sebagai acuan perencanaan dan pengambilan kebijakan pertanian.</li>
                </ul>
            </div>
        </div>
        """, unsafe_allow_html=True)
    # ==========================================
    # 3. BOTTOM SECTION (RINGKASAN & INTERPRETASI)
    # ==========================================
    st.markdown("<div class='bottom-marker'></div>", unsafe_allow_html=True)
    
    st.markdown("""
        <div class="bottom-grid">
            <div class="model-card">
                <div class="mc-header">
                    <div class="mc-icon">🧮</div>
                    <div class="mc-title">Ringkasan Model ARIMA</div>
                </div>
                <div class="mc-stats">
                    <div class="stat-item">
                        <p>Model Terbaik</p>
                        <div class="stat-value highlight">ARIMA (1,1,1)</div>
                    </div>
                    <div class="stat-item">
                        <p>AIC</p>
                        <div class="stat-value">2,345.67</div>
                    </div>
                    <div class="stat-item">
                        <p>MAPE</p>
                        <div class="stat-value">6.41%</div>
                    </div>
                    <div class="stat-item">
                        <p>Akurasi Model</p>
                        <div class="stat-value badge-green">93.59%</div>
                    </div>
                </div>
            </div>
            <div class="interpret-card">
                <div class="mc-header">
                    <div class="mc-icon">📊</div>
                    <div class="mc-title">Interpretasi Hasil Prediksi</div>
                </div>
                <ul class="interpret-list">
                    <li>Produksi keseluruhan tanaman pangan diproyeksikan meningkat setiap tahun.</li>
                    <li>Pada tahun 2026, produksi diprediksi mencapai 1,350,000 Ton (+10.6% dibanding 2024).</li>
                    <li>Hasil prediksi dapat digunakan sebagai acuan perencanaan dan pengambilan kebijakan pertanian.</li>
                </ul>
            </div>
        </div>
        
        <div class="catatan-card">
            <div class="catatan-icon">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                    <circle cx="12" cy="12" r="10"></circle>
                    <line x1="12" y1="16" x2="12" y2="12"></line>
                    <line x1="12" y1="8" x2="12.01" y2="8"></line>
                </svg>
            </div>
            <div class="catatan-content">
                <p class="catatan-title">Catatan</p>
                <p class="catatan-text">Prediksi ini bersifat estimasi berdasarkan pola data historis dan dapat berubah sesuai kondisi faktual di lapangan seperti cuaca, luas tanam, dan kebijakan pemerintah.</p>
            </div>
        </div>
        """, unsafe_allow_html=True)

    show_footer()

if __name__ == "__main__":
    show_prediksi()