import sys
import os
import pandas as pd
import streamlit as st

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from components.styles import load_css, load_beranda_css, load_footer_css
from components.navbar import show_navbar
from components.footer import show_footer

def show_beranda():
    load_css()
    load_beranda_css()
    load_footer_css() 
    show_navbar()

    # ==========================================
    # 1. HERO SECTION
    # ==========================================
    st.markdown("""
        <div class="hero-wrapper">
            <div class="hero-left">
                <div class="hero-badge">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22c4.97-4.97 8-9.68 8-14a8 8 0 1 0-16 0c0 4.32 3.03 9.03 8 14z"/><path d="M12 22c-4.97-4.97-8-9.68-8-14a8 8 0 1 1 16 0c0 4.32-3.03 9.03-8 14z"/><path d="M12 12v10"/></svg> 
                    SISTEM INFORMASI TANAMAN PANGAN
                </div>
                <div class="hero-title">SITAPAK<br><span class="subtitle">Kabupaten Banyumas</span></div>
                <p class="hero-desc">Platform digital untuk memvisualisasikan potensi pertanian dan memproyeksikan tren produksi komoditas pangan mendatang guna mendukung kebijakan strategis pemerintah daerah.</p>                
                <a href="/zonasi" class="hero-btn" target="_self">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>
                    Eksplorasi Zonasi
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-left: 4px;"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
                </a>
            </div>
        </div>
    """, unsafe_allow_html=True)

    # ==========================================
    # 2. METRICS CARDS
    # ==========================================
    st.markdown("""
        <div class="metrics-grid">
            <div class="metric-card">
                <div class="metric-icon icon-green">
                    <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <ellipse cx="12" cy="5" rx="9" ry="3"/>
                        <path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/>
                        <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>
                    </svg>
                </div>
                <div class="metric-info">
                    <p class="metric-title">Total Produksi 2025</p>
                    <p class="metric-value">1,250,000 <span>Ton</span></p>
                    <div class="metric-trend">
                        <span class="trend-up">▲ 2.5%</span> 
                        <span class="trend-neutral">dari 2023</span>
                    </div>
                </div>
            </div>    
            <div class="metric-card">
                <div class="metric-icon icon-green">
                    <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/>
                        <path d="M12 4v16M2 12h20M8 7l4 4 4-4M8 17l4-4 4 4"/>
                    </svg>
                </div>
                <div class="metric-info">
                    <p class="metric-title">Total Luas Panen</p>
                    <p class="metric-value">340,000 <span>Ha</span></p>
                    <div class="metric-trend">
                        <span class="trend-down">▼ 1.2%</span> 
                        <span class="trend-neutral">dari 2023</span>
                    </div>
                </div>
            </div>
            <div class="metric-card">
                <div class="metric-icon icon-orange">
                    <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M12 22V2"/>
                        <path d="M12 2c-3 0-5 3-5 5v10c0 3 2 5 5 5z"/>
                        <path d="M12 2c3 0 5 3 5 5v10c0 3-2 5-5 5z"/>
                        <path d="M12 6l-2 2M12 6l2 2M12 10l-2 2M12 10l2 2M12 14l-2 2M12 14l2 2"/>
                    </svg>
                </div>
                <div class="metric-info">
                    <p class="metric-title">Komoditas Utama</p>
                    <p class="metric-value">Padi</p>
                    <div class="metric-trend trend-neutral">66% dari total produksi</div>
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    # ==========================================
    # 3. MAIN GRID (Chart & Top List)
    # ==========================================
    col_chart, col_list = st.columns([1.5, 1])

    with col_chart:
        st.markdown('<div class="chart-column-marker"></div>\n<div class="card-title">Komposisi Panen (2024)</div>', unsafe_allow_html=True)
        
        df_panen = pd.DataFrame({
            "Komoditas": ["Padi Sawah", "Padi Ladang", "Jagung", "Ketela Pohon", "Ubi Jalar", "Kedelai"],
            "Produksi (Ton)": [850000, 100000, 450000, 400000, 150000, 300000],
            "Warna": ["#16a34a", "#22c55e", "#eab308", "#ea580c", "#f97316", "#dc2626"] 
        })
        
        st.bar_chart(
            data=df_panen, 
            x="Komoditas", 
            y="Produksi (Ton)", 
            color="Warna", 
            use_container_width=True,
            height=340  
        )

    with col_list:
        st.markdown("""
            <div class="dashboard-card">
                <div class="card-title">Top 5 Kecamatan Produktif (2024)</div>
                <div class="top-list">
                    <div class="list-item">
                        <div class="list-left">
                            <div class="rank-circle rank-1">1</div>
                            <div class="kec-info">
                                <p class="kec-name">Rawalo</p>
                                <div class="kec-trend trend-up">▲ 62,500 Ton</div>
                            </div>
                        </div>
                        <div class="list-right">62,500 Ton <span class="arrow-icon">›</span></div>
                    </div>
                    <div class="list-item">
                        <div class="list-left">
                            <div class="rank-circle rank-2">2</div>
                            <div class="kec-info">
                                <p class="kec-name">Sumbang</p>
                                <div class="kec-trend trend-down">▼ 57,200 Ton</div>
                            </div>
                        </div>
                        <div class="list-right">57,200 Ton <span class="arrow-icon">›</span></div>
                    </div>
                    <div class="list-item">
                        <div class="list-left">
                            <div class="rank-circle rank-3">3</div>
                            <div class="kec-info">
                                <p class="kec-name">Kembaran</p>
                                <div class="kec-trend trend-up">▲ 51,800 Ton</div>
                            </div>
                        </div>
                        <div class="list-right">51,800 Ton <span class="arrow-icon">›</span></div>
                    </div>
                    <div class="list-item">
                        <div class="list-left">
                            <div class="rank-circle rank-4">4</div>
                            <div class="kec-info">
                                <p class="kec-name">Wangon</p>
                                <div class="kec-trend trend-down">▼ 48,100 Ton</div>
                            </div>
                        </div>
                        <div class="list-right">48,100 Ton <span class="arrow-icon">›</span></div>
                    </div>
                    <div class="list-item">
                        <div class="list-left">
                            <div class="rank-circle rank-5">5</div>
                            <div class="kec-info">
                                <p class="kec-name">Sokaraja</p>
                                <div class="kec-trend trend-up">▲ 45,300 Ton</div>
                            </div>
                        </div>
                        <div class="list-right">45,300 Ton <span class="arrow-icon">›</span></div>
                    </div>
                </div>
            </div>
        """, unsafe_allow_html=True)

    # ==========================================
    # 4. ALERT SECTION
    # ==========================================
    st.markdown("""
        <div class="alert-card">
            <div class="alert-icon">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line><polyline points="10 9 9 9 8 9"></polyline></svg>
            </div>
            <div class="alert-content">
                <p class="alert-title">Informasi Analisis</p>
                <p class="alert-text">Dashboard ini menyajikan ringkasan data produksi tanaman pangan Kabupaten Banyumas. 
                <br>Gunakan menu <b><a href="/zonasi" target="_self" style="color:#166534; font-weight:800;">Zonasi Wilayah</a></b> 
                untuk melihat hasil pengelompokan wilayah menggunakan K-Medoids dan menu 
                <b><a href="/prediksi" target="_self" style="color:#166534; font-weight:800;">Prediksi Produksi</a></b> 
                untuk memperkirakan produksi pada periode berikutnya menggunakan metode ARIMA.</p>
            </div>
        </div>
    """, unsafe_allow_html=True)

    show_footer()

if __name__ == "__main__":
    show_beranda()