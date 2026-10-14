# landing/beranda.py
import sys
import os
import pandas as pd
import streamlit as st
import numpy as np

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from components.styles import load_css, load_beranda_css, load_footer_css
from components.navbar import show_navbar
from components.footer import show_footer

def format_angka(number):
    if pd.isna(number):
        return "0"
    num_str = f"{float(number):,.2f}"
    if num_str.endswith(".00"):
        num_str = f"{int(number):,}"
    return num_str.replace(',', 'X').replace('.', ',').replace('X', '.')

def show_beranda():
    load_css()
    load_beranda_css()
    load_footer_css() 
    show_navbar()

    # ==========================================
    # LOGIKA TAHUN ACUAN
    # ==========================================
    conn = st.connection('mysql', type='sql')

    # Mencari Tahun Acuan (Tahun terakhir dari simulasi Zonasi yang Disetujui)
    query_tahun = """
        SELECT tahun_basis_data 
        FROM tb_simulasi_zonasi 
        WHERE is_banned = 0 
          AND is_published = 1 
          AND status_persetujuan = 'Disetujui'
        ORDER BY updated_at DESC 
        LIMIT 1
    """
    df_tahun = conn.query(query_tahun, ttl=0)

    tahun_acuan_str = None
    tahun_acuan_int = None

    if not df_tahun.empty:
        rentang = str(df_tahun.iloc[0]['tahun_basis_data']).split('-')
        tahun_acuan_str = rentang[-1].strip()
        try:
            tahun_acuan_int = int(tahun_acuan_str)
        except:
            tahun_acuan_int = None

    # FALLBACK JIKA BELUM ADA DATA SIMULASI
    if not tahun_acuan_int:
        st.markdown("""
            <div class="hero-wrapper hero-fallback">
                <div class="hero-left">
                    <div class="hero-title">SITAPAK<br><span class="subtitle">Sistem Informasi Tanaman Pangan Kabupaten Banyumas</span></div>
                    <p class="hero-desc">Platform digital untuk memetakan karakteristik wilayah dan memprediksi tren produktivitas tanaman pangan guna mendukung strategi ketahanan pangan daerah.</p>                
                </div>
            </div>
        """, unsafe_allow_html=True)
        
        col_main, = st.columns(1)
        with col_main:
            st.markdown("""
                <div class='empty-card-marker'></div>
                <div class='fallback-title'>Ringkasan Analisis</div>
                <div class='fallback-alert'>
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <circle cx="12" cy="12" r="10"></circle>
                        <line x1="12" y1="16" x2="12" y2="12"></line>
                        <line x1="12" y1="8" x2="12.01" y2="8"></line>
                    </svg>
                    <span>Belum ada data analisis yang dipublikasikan. Silakan kembali lagi nanti atau login sebagai Admin untuk memproses data.</span>
                </div>
            """, unsafe_allow_html=True)
            
        show_footer()
        return

    # ==========================================
    # KUMPULKAN DATA METRIK BERDASARKAN TAHUN ACUAN
    # ==========================================
    
    # 1. Kueri: Agregasi Total Panen per Komoditas di Tahun Acuan
    query_agregat_komoditas = f"""
        SELECT 
            k.nama as komoditas, 
            SUM(dp.jumlah_produksi) as total_produksi,
            SUM(dp.luas_panen) as total_lahan
        FROM tb_data_panen dp
        JOIN tb_komoditas k ON dp.komoditas_id = k.id
        JOIN tb_kecamatan kec ON dp.kecamatan_id = kec.id
        WHERE dp.tahun = {tahun_acuan_int} 
        AND dp.is_banned = 0 
        AND k.is_banned = 0
        AND kec.is_banned = 0
        GROUP BY k.id
    """
    
    try:
        df_agregat = conn.query(query_agregat_komoditas, ttl=0)
    except Exception as e:
        st.error(f"Gagal memuat data komoditas. Error Database: {e}")
        df_agregat = pd.DataFrame()

    # Metrik Global (KPI Cards)
    total_produksi_daerah = df_agregat['total_produksi'].sum() if not df_agregat.empty else 0
    total_luas_panen = df_agregat['total_lahan'].sum() if not df_agregat.empty else 0
    rata_produktivitas = (total_produksi_daerah / total_luas_panen) if total_luas_panen > 0 else 0

    # 2. Kueri: Menghitung Total Luas Lahan 
    query_lahan_fisik = f"""
        SELECT 
            SUM(ll.sawah_irigasi + ll.sawah_tadah_hujan + ll.bksawah_tegalan_ladang) as total_lahan_fisik
        FROM tb_luas_lahan ll
        JOIN tb_kecamatan kec ON ll.kecamatan_id = kec.id
        WHERE ll.tahun = {tahun_acuan_int} 
          AND ll.is_banned = 0
          AND kec.is_banned = 0
    """
    try:
        df_lahan = conn.query(query_lahan_fisik, ttl=0)
        total_lahan_fisik = df_lahan.iloc[0]['total_lahan_fisik'] if not df_lahan.empty and pd.notna(df_lahan.iloc[0]['total_lahan_fisik']) else 0
    except Exception as e:
        st.error(f"Gagal memuat data luas lahan. Error Database: {e}")
        total_lahan_fisik = 0

    # Kalkulasi Komoditas Utama (Berdasarkan produksi terbesar)
    komoditas_utama = "Belum Ada"
    persen_komoditas = 0
    if not df_agregat.empty:
        df_agregat_sorted = df_agregat.sort_values(by='total_produksi', ascending=False)
        komoditas_utama = df_agregat_sorted.iloc[0]['komoditas']
        if total_produksi_daerah > 0:
            persen_komoditas = (df_agregat_sorted.iloc[0]['total_produksi'] / total_produksi_daerah) * 100

    # ==========================================
    # HERO SECTION
    # ==========================================
    st.markdown("""
        <div class="hero-wrapper">
            <div class="hero-left">
                <div class="hero-title">SITAPAK<br><span class="subtitle">Sistem Informasi Tanaman Pangan Kabupaten Banyumas</span></div>
                <p class="hero-desc">Platform digital untuk memetakan karakteristik wilayah dan memprediksi tren produktivitas tanaman pangan guna mendukung strategi ketahanan pangan daerah.</p>                
                <a href="/zonasi" class="hero-btn" target="_self">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>
                    Eksplorasi Zonasi
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-left: 4px;"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
                </a>
            </div>
        </div>
    """, unsafe_allow_html=True)

    # ==========================================
    # METRICS CARDS
    # ==========================================
    st.markdown(f"""
        <div class="metrics-grid">
            <div class="metric-card">
                <div class="metric-icon icon-green">
                    <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <polyline points="23 6 13.5 15.5 8.5 10.5 1 18"></polyline>
                        <polyline points="17 6 23 6 23 12"></polyline>
                    </svg>
                </div>
                <div class="metric-info">
                    <p class="metric-title">Rata-rata Produktivitas {tahun_acuan_int}</p>
                    <p class="metric-value">{format_angka(rata_produktivitas)} <span>Ton/Ha</span></p>
                    <div class="metric-trend trend-neutral">Angka agregat kab. Banyumas</div>
                </div>
            </div>    
            <div class="metric-card">
                <div class="metric-icon icon-green">
                    <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <polygon points="1 6 1 22 8 18 16 22 23 18 23 2 16 6 8 2 1 6"></polygon>
                        <line x1="8" y1="2" x2="8" y2="18"></line>
                        <line x1="16" y1="6" x2="16" y2="22"></line>
                    </svg>
                </div>
                <div class="metric-info">
                    <p class="metric-title">Total Luas Lahan Fisik {tahun_acuan_int}</p>
                    <p class="metric-value">{format_angka(total_lahan_fisik)} <span>Ha</span></p>
                    <div class="metric-trend trend-neutral">Sawah Irigasi, Tadah Hujan & Tegalan</div>
                </div>
            </div>
            <div class="metric-card">
                <div class="metric-icon icon-orange">
                    <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
                    </svg>
                </div>
                <div class="metric-info">
                    <p class="metric-title">Komoditas Utama</p>
                    <p class="metric-value">{komoditas_utama}</p>
                    <div class="metric-trend trend-neutral">{format_angka(persen_komoditas)}% dari total produksi daerah</div>
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    # ==========================================
    # MAIN GRID (Chart & Top List)
    # ==========================================
    col_chart, col_list = st.columns([1.5, 1])

    with col_chart:
        st.markdown(f'<div class="chart-column-marker"></div>\n<div class="card-title">Perbandingan Produktivitas Komoditas ({tahun_acuan_int})</div>', unsafe_allow_html=True)
        
        if not df_agregat.empty:
            df_agregat['Produktivitas (Ton/Ha)'] = np.where(
                df_agregat['total_lahan'] > 0, 
                df_agregat['total_produksi'] / df_agregat['total_lahan'], 
                0
            )
            
            import altair as alt
            
            colors = [
                "#16a34a", "#eab308", "#22c55e", "#ea580c", "#f97316", 
                "#dc2626", "#2563eb", "#8b5cf6", "#06b6d4", "#ec4899"
            ]
            
            jumlah_komoditas = len(df_agregat)
            label_angle = 0 if jumlah_komoditas <= 5 else -45
                        
            download_filename = f"Produktivitas_Komoditas_Banyumas_{tahun_acuan_int}"
            
            chart = alt.Chart(df_agregat).mark_bar(size=55).encode(
                x=alt.X(
                    'komoditas:N',
                    title=None,
                    sort=None,
                    axis=alt.Axis(labelAngle=label_angle),
                    scale=alt.Scale(paddingInner=0.2, paddingOuter=0.15) 
                ),
                y=alt.Y('Produktivitas (Ton/Ha):Q', title='Produktivitas (Ton/Ha)'),
                color=alt.Color('komoditas:N', scale=alt.Scale(range=colors), legend=None),
                tooltip=[
                    alt.Tooltip('komoditas:N', title='Komoditas'),
                    alt.Tooltip('Produktivitas (Ton/Ha):Q', title='Produktivitas (Ton/Ha)', format=',.2f')
                ]
            ).properties(
                height=340,
                width=alt.Step(80), 
                usermeta={
                    "embedOptions": {
                        "downloadFileName": download_filename
                    }
                }
            ).configure_axis(
                grid=False
            )

            st.altair_chart(chart, use_container_width=False)
        else:
            st.info("Data komoditas belum tersedia.")

    with col_list:
        st.markdown(f"""
            <div class="dashboard-card">
                <div class="card-title">Top 5 Kecamatan Produktif ({tahun_acuan_int})</div>
                <div class="top-list">
        """, unsafe_allow_html=True)
        
        # Kueri: Top 5 Kecamatan berdasarkan Produktivitas Agregat (Semua Komoditas)
        query_top_kec = f"""
            SELECT 
                kec.nama, 
                SUM(dp.jumlah_produksi) as tot_prod,
                SUM(dp.luas_panen) as tot_lahan
            FROM tb_data_panen dp
            JOIN tb_kecamatan kec ON dp.kecamatan_id = kec.id
            JOIN tb_komoditas kom ON dp.komoditas_id = kom.id
            WHERE dp.tahun = {tahun_acuan_int} 
            AND dp.is_banned = 0 
            AND kec.is_banned = 0
            AND kom.is_banned = 0
            GROUP BY kec.id
        """
        
        try:
            df_kec = conn.query(query_top_kec, ttl=0)
        except Exception as e:
            st.error(f"Gagal memuat data kecamatan. Error Database: {e}")
            df_kec = pd.DataFrame()
        
        if not df_kec.empty:
            df_kec['produktivitas'] = np.where(df_kec['tot_lahan'] > 0, df_kec['tot_prod'] / df_kec['tot_lahan'], 0)
            df_top5 = df_kec.sort_values(by='produktivitas', ascending=False).head(5)
            
            html_list = ""
            for i, row in df_top5.reset_index().iterrows():
                rank = i + 1
                nama_kec = row['nama']
                prod_val = format_angka(row['produktivitas'])
                
                rank_class = f"rank-{rank}" if rank <= 3 else ("rank-4" if rank == 4 else "rank-5")
                
                html_list += f"""
                    <div class="list-item">
                        <div class="list-left">
                            <div class="rank-circle {rank_class}">{rank}</div>
                            <div class="kec-info">
                                <p class="kec-name">{nama_kec}</p>
                            </div>
                        </div>
                        <div class="list-right-group">
                            <div class="list-score">{prod_val}</div>
                            <div class="list-unit">Ton/Hektar</div>
                        </div>
                    </div>
                """
            st.markdown(html_list, unsafe_allow_html=True)
        else:
            st.markdown("<p class='empty-state-text'>Belum ada data kecamatan.</p>", unsafe_allow_html=True)
            
        st.markdown("""
                </div>
            </div>
        """, unsafe_allow_html=True)

    # ==========================================
    # ALERT SECTION 
    # ==========================================
    st.markdown("""
        <div class="alert-card-wrapper">
            <div class="unified-bottom-card">
                <div class="interpretasi-section">
                    <div class="section-header">
                        <div class="icon-circle green-light">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                                <polyline points="14 2 14 8 20 8"></polyline>
                                <line x1="16" y1="13" x2="8" y2="13"></line>
                                <line x1="16" y1="17" x2="8" y2="17"></line>
                                <polyline points="10 9 9 9 8 9"></polyline>
                            </svg>
                        </div>
                        <div class="section-title">Informasi Analisis</div>
                    </div>
                    <p class="catatan-text">Dashboard ini menyajikan ringkasan data produktivitas tanaman pangan Kabupaten Banyumas.</p>
                    <p class="catatan-text catatan-margin">Gunakan menu <b><a href="/zonasi" target="_self">Zonasi Wilayah</a></b> 
                    untuk melihat hasil pengelompokan wilayah menggunakan algoritma K-Medoids, dan menu 
                    <b><a href="/prediksi" target="_self">Prediksi</a></b> 
                    untuk memantau peramalan tingkat produktivitas di masa depan menggunakan pemodelan ARIMA.</p>
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    show_footer()

if __name__ == "__main__":
    show_beranda()