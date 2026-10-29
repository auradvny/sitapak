# zonasi.py
import streamlit as st
import pandas as pd
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from components.styles import load_css, load_zonasi_css, load_footer_css
from components.navbar import show_navbar
from components.footer import show_footer
from components.maps import render_peta_zonasi 

def show_zonasi():
    load_css()
    load_zonasi_css()
    load_footer_css()  

    show_navbar()

    # ==========================================
    # HERO SECTION 
    # ==========================================
    hero_html = f"""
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
        <p class="hero-desc">Pengelompokan wilayah kecamatan berdasarkan kemiripan karakteristik luas lahan, tingkat produktivitas, dan elevasi geografis menggunakan algoritma K-Medoids.</p>                
    </div>
</div>
"""
    st.markdown(hero_html, unsafe_allow_html=True)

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
        col_main, = st.columns(1)
        with col_main:
            st.markdown("""
                <style>
                div[data-testid="stColumn"]:has(.empty-card-marker) {
                    background-color: #ffffff;
                    border-radius: 16px;
                    padding: 30px;
                    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.04);
                    margin: 0 clamp(20px, 4vw, 60px) 50px clamp(20px, 4vw, 60px);
                }
                </style>
                <div class='empty-card-marker'></div>
            """, unsafe_allow_html=True)
            
            st.markdown("<div style='font-size: 20px; font-weight: 800; color: #0b3d17; margin-bottom: 20px;'>Data Zonasi</div>", unsafe_allow_html=True)
            st.info("Belum ada data simulasi zonasi yang diterbitkan saat ini.", icon=":material/info:")

        show_footer()
        return

    simulasi_id = df_simulasi.iloc[0]['id']
    tahun_basis = df_simulasi.iloc[0]['tahun_basis_data']
    
    try:
        tanggal_publish = pd.to_datetime(df_simulasi.iloc[0]['updated_at']).strftime('%d %B %Y')
    except:
        tanggal_publish = str(df_simulasi.iloc[0]['updated_at'])

    # ==========================================
    # MAIN LAYOUT
    # ==========================================
    map_col, summary_col = st.columns([6.8, 3.2], gap="small")

    with map_col:
        map_html = f"""
<div class="map-card-marker"></div>
<div class="map-title">Peta Distribusi Zonasi Wilayah Kabupaten Banyumas</div>
<div class="map-subtitle">Model: K-Medoids | Basis Data Historis: {tahun_basis} | Diterbitkan: {tanggal_publish}</div>
"""
        st.markdown(map_html, unsafe_allow_html=True)
        
        # ==========================================
        # AMBIL DATA DETAIL UNTUK VISUALISASI PETA
        # ==========================================
        detail_query = """
            SELECT 
                k.nama AS Kecamatan,
                dz.nama_klaster AS Klaster,
                dz.luas_lahan AS `Luas Lahan (Ha)`,
                dz.produktivitas AS `Indeks Produktivitas`,
                dz.ketinggian AS `Ketinggian (mdpl)`,
                'Telah Dianalisis' AS Status
            FROM tb_detail_zonasi dz
            JOIN tb_kecamatan k ON dz.kecamatan_id = k.id
            WHERE dz.simulasi_id = :simulasi_id 
              AND dz.is_banned = 0
        """
        
        try:
            df_detail = conn.query(detail_query, params={"simulasi_id": simulasi_id}, ttl=0)
            render_peta_zonasi(df_detail, str(tahun_basis))
        except Exception as e:
            st.error(f"Gagal mengambil detail data kecamatan: {e}", icon=":material/error:")

    with summary_col:
        # ==========================================
        # AGREGASI DATA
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

        # ==========================================
        # DESAIN KLASTER 
        # ==========================================
        peta_colors = {
            'Klaster 1': '#ef4444', 
            'Klaster 2': '#3b82f6', 
            'Klaster 3': '#10b981', 
            'Klaster 4': '#f59e0b', 
            'Klaster 5': '#8b5cf6', 
            'Klaster 6': '#14b8a6', 
            'Klaster 7': '#f97316', 
            'Klaster 8': '#ec4899', 
            'Klaster 9': '#0ea5e9', 
            'Klaster 10': '#64748b' 
        }

        klaster_html_list = ['<div class="cluster-list-wrapper">']
        
        for i, row in df_klaster.iterrows():
            nama_klaster = str(row['nama_klaster'])
            jml_kec = row['jumlah_kecamatan']
            persen = (jml_kec / total_kecamatan * 100) if total_kecamatan > 0 else 0
            rata_prod = row['rata_produktivitas']

            bg_color = peta_colors.get(nama_klaster, '#94a3b8')

            klaster_html_list.append(
                f'<div class="summary-item"><div class="item-left"><div class="color-dot" style="background-color: {bg_color};"></div><div class="item-text"><div class="zona-name">{nama_klaster}</div><p>{jml_kec} Kecamatan ({persen:.1f}%)</p></div></div><div class="item-value"><p class="val">{rata_prod:.2f}</p><p class="lbl">Rata-rata Indeks</p></div></div>'
            )

        klaster_html_list.append('</div>')
        klaster_html = "".join(klaster_html_list)

        summary_html = f"""<div class="summary-wrapper">
<div class="summary-main-card">
<div class="summary-title">Profil Klaster</div>
<p class="summary-subtitle">Total Analisis: {total_kecamatan} Kecamatan</p>
{klaster_html}
</div>
</div>"""
        
        st.markdown(summary_html, unsafe_allow_html=True)
        
    # ==========================================
    # ALERT SECTION
    # ==========================================
    alert_html = """
    <div class="alert-card-wrapper">
        <div class="unified-bottom-card">
            <div class="interpretasi-header">
                <div class="icon-circle green-light">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                        <circle cx="12" cy="12" r="10"></circle>
                        <line x1="12" y1="16" x2="12" y2="12"></line>
                        <line x1="12" y1="8" x2="12.01" y2="8"></line>
                    </svg>
                </div>
                <div class="header-text-content">
                    <div class="section-title">Panduan Interpretasi Peta Zonasi</div>
                    <p class="catatan-text">Warna pada peta membedakan pengelompokan (klaster) wilayah berdasarkan karakteristik potensi pertaniannya.<br>Arahkan kursor (hover) pada peta untuk melihat detail spesifik setiap kecamatan:</p>
                </div>
            </div>
            <div class="interpretasi-grid">
                <div class="grid-item">
                    <div class="item-title">Indeks Produktivitas (0,00 - 1,00)</div>
                    <div class="item-desc">Menunjukkan tingkat efisiensi dan hasil panen. Semakin mendekati nilai 1,00, menandakan hasil pertanian di wilayah tersebut semakin optimal.</div>
                </div>
                <div class="grid-item">
                    <div class="item-title">Luas Lahan</div>
                    <div class="item-desc">Total luas area tanah yang aktif ditanami (dalam satuan Hektar). Wilayah dengan lahan terbatas namun memiliki indeks tinggi menandakan pengelolaan pertanian yang maksimal.</div>
                </div>
                <div class="grid-item border-none">
                    <div class="item-title">Ketinggian (mdpl)</div>
                    <div class="item-desc">Tingkat ketinggian wilayah dari permukaan laut. Data ini digunakan untuk menentukan jenis tanaman yang paling sesuai dengan kondisi lingkungan setempat.</div>
                </div>
            </div>
        </div>
    </div>
    """
    st.markdown(alert_html, unsafe_allow_html=True)

    show_footer()

if __name__ == "__main__":
    show_zonasi()