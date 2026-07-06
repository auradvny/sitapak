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
                    ANALISIS CLUSTERING
                </div>
                <div class="hero-title">Visualisasi Zonasi<br><span class="subtitle">Potensi Pertanian</span></div>
                <p class="hero-desc">Eksplorasi pengelompokan wilayah berdasarkan tingkat produktivitas komoditas pangan menggunakan algoritma K-Medoids.</p>                
            </div>
        </div>
    """, unsafe_allow_html=True)

    # ==========================================
    # 2. FILTER SECTION
    # ==========================================
    col1, col2, col3, col4 = st.columns([1.2, 1.2, 1.2, 1])

    with col1:
        komoditas = st.selectbox("Filter Komoditas", ["Padi Sawah", "Jagung", "Kedelai", "Ubi Kayu", "Ubi Jalar", "Padi Ladang"])
    with col2:
        tahun = st.selectbox("Pilih Tahun", ["2023", "2022", "2021"])
    with col3:
        zona = st.selectbox("Pilih Zona", ["Semua Zona", "Zona Potensial Tinggi", "Zona Potensial Rendah"])
    with col4:
        st.button("Terapkan Filter", icon=":material/filter_alt:", use_container_width=True, type="primary")    
        
    # ==========================================
    # 3. MAIN LAYOUT
    # ==========================================
    map_col, summary_col = st.columns([7, 3], gap="large")

    with map_col:
        st.markdown(f"#### Visualisasi Zonasi Potensi {komoditas} Tahun {tahun}")
        
        m = folium.Map(location=[-7.4500, 109.1667], zoom_start=10.5, tiles="CartoDB positron")
        
        st_folium(m, width="100%", height=450)
        
        st.info("💡 **Catatan:** Warna pada area menunjukkan tingkat potensi produksi tanaman pangan. Klik pada wilayah kecamatan untuk melihat detail data luas panen dan produktivitas.")

    with summary_col:
        st.markdown("#### Ringkasan Zona")
        st.caption(f"Komoditas: {komoditas} • Tahun: {tahun}")
        
        st.markdown("""
        <div class="summary-card tinggi">
            <div class="card-header">
                <span class="icon-tinggi">🟢</span>
                <h4>Zona Potensial Tinggi</h4>
            </div>
            <p>9 Kecamatan (33.33%)</p>
            <div class="produksi-text">Produksi<br><b>512.300 Ton</b></div>
        </div>
        
        <div class="summary-card sedang">
            <div class="card-header">
                <span class="icon-sedang">🟡</span>
                <h4>Zona Potensial Sedang</h4>
            </div>
            <p>10 Kecamatan (37.04%)</p>
            <div class="produksi-text">Produksi<br><b>436.800 Ton</b></div>
        </div>

        <div class="summary-card rendah">
            <div class="card-header">
                <span class="icon-rendah">🟠</span>
                <h4>Zona Potensial Rendah</h4>
            </div>
            <p>5 Kecamatan (18.52%)</p>
            <div class="produksi-text">Produksi<br><b>202.100 Ton</b></div>
        </div>
        
        <div class="summary-card sangat-rendah">
            <div class="card-header">
                <span class="icon-sangat-rendah">🔴</span>
                <h4>Zona Potensial Sangat Rendah</h4>
            </div>
            <p>3 Kecamatan (11.11%)</p>
            <div class="produksi-text">Produksi<br><b>98.800 Ton</b></div>
        </div>
        """, unsafe_allow_html=True)

    show_footer()

if __name__ == "__main__":
    show_zonasi()