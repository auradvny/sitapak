# zonasi.py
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
    # AMBIL DATA SIMULASI TERBARU (HANYA 1 DATA)
    # ==========================================
    conn = st.connection('mysql', type='sql')

    simulasi_query = """
        SELECT id, tahun_basis_data, updated_at
        FROM tb_simulasi_zonasi
        WHERE is_banned = 0 
          AND is_published = 1 
          AND status_persetujuan = 'Disetujui'
        ORDER BY updated_at DESC
        LIMIT 1
    """
    df_simulasi = conn.query(simulasi_query, ttl=0)

    if df_simulasi.empty:
        st.warning("Belum ada data simulasi zonasi yang diterbitkan.")
        show_footer()
        return

    # Ekstraksi variabel untuk Meta Data Sub-Judul
    simulasi_id = df_simulasi.iloc[0]['id']
    tahun_basis = df_simulasi.iloc[0]['tahun_basis_data']
    
    # Format Tanggal Publish dengan aman
    try:
        tanggal_publish = pd.to_datetime(df_simulasi.iloc[0]['updated_at']).strftime('%d %B %Y')
    except:
        tanggal_publish = str(df_simulasi.iloc[0]['updated_at'])

    # ==========================================
    # 1. HERO SECTION
    # ==========================================
    st.markdown(f"""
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
                <p class="hero-desc">Eksplorasi pengelompokan wilayah kecamatan berdasarkan kemiripan karakteristik luas lahan, tingkat produktivitas, dan elevasi geografis menggunakan algoritma K-Medoids.</p>                
            </div>
        </div>
    """, unsafe_allow_html=True)
        
    # ==========================================
    # 2. MAIN LAYOUT
    # ==========================================
    map_col, summary_col = st.columns([5.6, 4.4], gap="small")

    with map_col:
        st.markdown(f'''
            <div class="map-card-marker"></div>
            <div class="map-title">Peta Distribusi Zonasi Wilayah Kabupaten Banyumas</div>
            <div class="map-subtitle">Model: K-Medoids | Basis Data Historis: {tahun_basis} | Diterbitkan: {tanggal_publish}</div>
        ''', unsafe_allow_html=True)
        
        m = folium.Map(location=[-7.4500, 109.1667], zoom_start=10.5, tiles="CartoDB positron")
        st_folium(m, width="100%", height=310)

    with summary_col:
        # ==========================================
        # AGREGASI DATA TAHAP 3 SQL UNTUK KLASTER
        # ==========================================
        agg_query = """
            SELECT 
                nama_klaster, 
                COUNT(kecamatan_id) as jumlah_kecamatan, 
                AVG(produktivitas) as rata_produktivitas
            FROM tb_detail_zonasi
            WHERE simulasi_id = :simulasi_id AND is_banned = 0
            GROUP BY nama_klaster
            ORDER BY rata_produktivitas DESC
        """
        df_klaster = conn.query(agg_query, params={"simulasi_id": simulasi_id}, ttl=0)
        
        total_kecamatan = df_klaster['jumlah_kecamatan'].sum() if not df_klaster.empty else 0

        # Rendering Data HTML Dinamis berdasarkan Klaster
        klaster_html = ""
        for i, row in df_klaster.iterrows():
            klaster_ke = i + 1
            jml_kec = row['jumlah_kecamatan']
            persen = (jml_kec / total_kecamatan * 100) if total_kecamatan > 0 else 0
            rata_prod = row['rata_produktivitas']

            # Logika Klaster Utama vs Menengah/Rendah
            if klaster_ke == 1:
                label = "Klaster 1 (Potensi Utama)"
                icon_svg = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="18 15 12 9 6 15"></polyline></svg>'
                bg_class = "bg-tinggi"
            else:
                # Cek jika k=3 maka Klaster 2=Menengah, 3=Rendah
                if len(df_klaster) == 3 and klaster_ke == 2:
                    label = "Klaster 2 (Potensi Menengah)"
                    bg_class = "bg-menengah"
                elif len(df_klaster) == 3 and klaster_ke == 3:
                    label = "Klaster 3 (Potensi Rendah)"
                    bg_class = "bg-rendah"
                else:
                    label = f"Klaster {klaster_ke} (Potensi Rendah)"
                    bg_class = "bg-rendah"
                    
                icon_svg = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>'

            klaster_html += f"""
            <div class="summary-item">
                <div class="item-left">
                    <div class="icon-circle {bg_class}">
                        {icon_svg}
                    </div>
                    <div class="item-text">
                        <div class="zona-name">{label}</div>
                        <p>{jml_kec} Kecamatan ({persen:.1f}%)</p>
                    </div>
                </div>
                <div class="item-value">
                    <p class="val">{rata_prod:.2f} Ton/Ha</p>
                    <p class="lbl">Rata-rata Produktivitas</p>
                </div>
            </div>
            """

        # Pembungkus UI Klaster
        st.markdown(f"""
            <div class="summary-wrapper">
                <div class="summary-main-card">
                    <div class="summary-title">Profil Klaster</div>
                    <p class="summary-subtitle">Total Analisis: {total_kecamatan} Kecamatan</p>
                    {klaster_html}
                    <div class="info-card">
                        <div class="info-header">
                            <div class="info-icon">
                                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="16" x2="12" y2="12"></line><line x1="12" y1="8" x2="12.01" y2="8"></line></svg>
                            </div>
                            <div class="info-title">Informasi</div>
                        </div>
                        <p class="info-text">Pengelompokan wilayah ini (clustering) dikalkulasi menggunakan algoritma K-Medoids berdasarkan tiga variabel penentu: Tingkat Produktivitas (Ton/Ha), Total Luas Lahan (Ha), dan Elevasi/Ketinggian Wilayah (mdpl).</p>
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
    # 3. ALERT SECTION
    # ==========================================
    st.markdown("""
    <div class="alert-card">
        <div class="alert-icon">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>
        </div>
        <div class="alert-content">
            <p class="alert-title">Catatan Visualisasi</p>
            <p class="alert-text">Warna pada peta membedakan karakteristik dan tingkat potensi pertanian antar wilayah kecamatan.<br>Silakan arahkan kursor atau klik pada area kecamatan di peta untuk melihat detail metrik (Produktivitas, Luas Lahan, & Ketinggian) serta status klaster wilayah tersebut.</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    show_footer()

if __name__ == "__main__":
    show_zonasi()