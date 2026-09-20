import streamlit as st
import folium
from streamlit_folium import st_folium
import pandas as pd
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from components.styles import load_css, load_zonasi_css, load_footer_css
from components.navbar import show_navbar
from components.footer import show_footer

def show_zonasi():
    load_css()
    load_zonasi_css()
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
                        <polygon points="12 2 2 7 12 12 22 7 12 2"></polygon>
                        <polyline points="2 17 12 22 22 17"></polyline>
                        <polyline points="2 12 12 17 22 12"></polyline>
                    </svg> 
                    PEMETAAN ZONASI
                </div>
                <div class="hero-title">Peta Zonasi<br><span class="subtitle">Potensi Pertanian</span></div>
                <p class="hero-desc">"Eksplorasi pengelompokan wilayah kecamatan berdasarkan kemiripan karakteristik luas lahan, tingkat produktivitas, dan elevasi geografis menggunakan algoritma K-Medoids</p>                
            </div>
        </div>
    """, unsafe_allow_html=True)

    # ==========================================
    # 2. FILTER SECTION
    # ==========================================
    col1, col2, col3, col4 = st.columns([1.2, 1.2, 1.2, 1])

    with col1:
        komoditas = st.selectbox("Filter Komoditas", ["Semua Komoditas","Padi Sawah", "Jagung", "Kedelai", "Ubi Kayu", "Ubi Jalar", "Padi Ladang"])
    with col2:
        tahun = st.selectbox("Pilih Tahun", ["2025", "2024", "2023", "2022", "2021"])
    with col3:
        zona = st.selectbox("Pilih Zona", ["Semua Zona", "Zona Potensial Tinggi", "Zona Potensial Rendah"])
    with col4:
        st.button("Terapkan Filter", icon=":material/filter_alt:", use_container_width=True, type="primary")    
        
    # ==========================================
    # 3. MAIN LAYOUT
    # ==========================================
    map_col, summary_col = st.columns([5.6, 4.4], gap="small")

    with map_col:
        st.markdown(f'''
            <div class="map-card-marker"></div>
            <div class="map-title">Distribusi Zonasi Potensi {komoditas} Tahun {tahun}</div>
        ''', unsafe_allow_html=True)
        
        m = folium.Map(location=[-7.4500, 109.1667], zoom_start=10.5, tiles="CartoDB positron")
        st_folium(m, width="100%", height=310)

    with summary_col:
        st.markdown(f"""
            <div class="summary-wrapper">
                <div class="summary-main-card">
                    <div class="summary-title">Ringkasan Zona</div>
                    <p class="summary-subtitle">Komoditas: {komoditas} • Tahun: {tahun}</p>
                    <div class="summary-item">
                        <div class="item-left">
                            <div class="icon-circle bg-tinggi">
                                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="18 15 12 9 6 15"></polyline></svg>
                            </div>
                            <div class="item-text">
                                <div class="zona-name">Zona Potensi Tinggi</div>
                                <p>9 Kecamatan (33.33%)</p>
                            </div>
                        </div>
                        <div class="item-value">
                            <p class="lbl">Produksi</p>
                            <p class="val">512.300 Ton</p>
                        </div>
                    </div>
                    <div class="summary-item">
                        <div class="item-left">
                            <div class="icon-circle bg-rendah">
                                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
                            </div>
                            <div class="item-text">
                                <div class="zona-name">Zona Potensi Rendah</div>
                                <p>18 Kecamatan (66.67%)</p>
                            </div>
                        </div>
                        <div class="item-value">
                            <p class="lbl">Produksi</p>
                            <p class="val">300.900 Ton</p>
                        </div>
                    </div>
                    <div class="info-card">
                        <div class="info-header">
                            <div class="info-icon">
                                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="16" x2="12" y2="12"></line><line x1="12" y1="8" x2="12.01" y2="8"></line></svg>
                            </div>
                            <div class="info-title">Informasi</div>
                        </div>
                        <p class="info-text">Zona potensi diperoleh dari hasil clustering menggunakan metode K-Medoids berdasarkan variabel produksi, luas panen, dan produktivitas.</p>
                        <div class="info-bg-plant">
                            <svg width="55" height="55" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                                <path d="M12 22C12 22 12 14 17 11C17 11 19 16 12 22Z" fill="#c8e6c9" stroke="#a5d6a7" stroke-width="1"/>
                                <path d="M12 22C12 22 12 14 7 11C7 11 5 16 12 22Z" fill="#c8e6c9" stroke="#a5d6a7" stroke-width="1"/>
                                <path d="M12 22V9" stroke="#a5d6a7" stroke-width="1.5" stroke-linecap="round"/>
                                <path d="M12 14C12 14 17 11 16 7C16 7 12 9 12 14Z" fill="#c8e6c9" stroke="#a5d6a7" stroke-width="1"/>
                                <path d="M12 14C12 14 7 11 8 7C8 7 12 9 12 14Z" fill="#c8e6c9" stroke="#a5d6a7" stroke-width="1"/>
                            </svg>
                        </div>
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
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>
        </div>
        <div class="alert-content">
            <p class="alert-title">Catatan Visualisasi</p>
            <p class="alert-text">Warna pada area menunjukkan tingkat potensi produksi tanaman pangan. <br>Klik pada wilayah kecamatan untuk melihat detail data dan karakteristik pada zona tersebut.</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    show_footer()

if __name__ == "__main__":
    show_zonasi()