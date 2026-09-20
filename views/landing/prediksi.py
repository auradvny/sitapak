# landing/prediksi.py
import streamlit as st
import pandas as pd
import numpy as np
import sys
import os
import re

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from components.styles import load_css, load_prediksi_css, load_footer_css
from components.navbar import show_navbar
from components.footer import show_footer

# ==========================================
# FUNGSI HELPER FORMAT ANGKA INDONESIA
# ==========================================
def format_id(number):
    """
    Mengubah angka menjadi format Indonesia:
    Float dengan 2 desimal, pemisah ribuan titik (.), pemisah desimal koma (,)
    """
    if pd.isna(number):
        return "0,00"
    # Format ke 2 desimal standar (koma sbg ribuan, titik sbg desimal)
    num_str = f"{float(number):,.2f}"
    # Tukar koma menjadi penanda sementara 'X', ubah titik jadi koma, ubah 'X' jadi titik
    return num_str.replace(',', 'X').replace('.', ',').replace('X', '.')

def show_prediksi():
    load_css()
    load_prediksi_css()
    load_footer_css()
    show_navbar()

    # ==========================================
    # KONEKSI DATABASE VIA SECRETS.TOML
    # ==========================================
    try:
        conn = st.connection('mysql', type='sql')
    except Exception as e:
        st.error(f"Gagal menghubungkan ke database: {e}")
        st.stop()

    # ==========================================
    # AMBIL DATA KOMODITAS DARI DATABASE DENGAN TIE-BREAKER LOGIC
    # ==========================================
    # Logika SQL: Mencari "Juara 1" (ROW_NUMBER = 1) dari tiap komoditas 
    # berdasarkan tanggal pembuatan terbaru, lalu MAPE terkecil (paling akurat).
    query_simulasi = """
        WITH RankedSimulasi AS (
            SELECT 
                s.id as simulasi_id, 
                k.nama as nama_komoditas, 
                s.periode_historis, 
                s.periode_prediksi, 
                s.proyeksi_tren, 
                s.mape,
                ROW_NUMBER() OVER (
                    PARTITION BY s.komoditas_id 
                    ORDER BY DATE(s.created_at) DESC, s.mape ASC
                ) as rank_simulasi
            FROM tb_simulasi_prediksi s
            JOIN tb_komoditas k ON s.komoditas_id = k.id
            WHERE s.is_banned = 0 
              AND s.is_published = 1 
              AND k.is_banned = 0
        )
        SELECT * FROM RankedSimulasi WHERE rank_simulasi = 1
    """
    
    try:
        df_simulasi = conn.query(query_simulasi, ttl=60)
        # Baris drop_duplicates di bawah sudah tidak diperlukan secara teknis karena 
        # ROW_NUMBER() OVER PARTITION BY sudah menjamin 1 komoditas = 1 baris, 
        # tapi tetap disimpan untuk keamanan ganda jika terjadi anomali pandas.
        if not df_simulasi.empty:
            df_simulasi = df_simulasi.drop_duplicates(subset=['nama_komoditas'])
    except Exception as e:
        st.error(f"Gagal mengambil data simulasi: {e}")
        df_simulasi = pd.DataFrame()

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
                    ANALISIS PROYEKSI
                </div>
                <div class="hero-title">Proyeksi Produktivitas<br><span class="subtitle">Tanaman Pangan</span></div>
                <p class="hero-desc">Estimasi tingkat produktivitas (Ton/Hektar) komoditas tanaman pangan di masa depan berdasarkan analisis rekam jejak historis menggunakan model statistik ARIMA.</p>                
            </div>
        </div>
    """, unsafe_allow_html=True)

    # ==========================================
    # 2. MAIN LAYOUT (FILTER & GRAFIK)
    # ==========================================
    col_filter, col_main = st.columns([1, 3], gap="large")

    # Variabel default (Fallback)
    sim_id = None
    df_detail = pd.DataFrame()
    last_hist_year = 2024
    selected_pred_year = 2025
    end_pred = 2025
    val_aktual = 0.0
    val_pred = 0.0
    growth = 0.0
    tren_makro = "Stabil"
    akurasi = 0.0

    # --- KOLOM KIRI (FILTER) ---
    with col_filter:
        st.markdown("<div class='filter-title'>Filter Proyeksi</div>", unsafe_allow_html=True)
        
        if not df_simulasi.empty:
            list_komoditas = df_simulasi['nama_komoditas'].tolist()
            komoditas_terpilih = st.selectbox("Pilih Komoditas", list_komoditas)
            
            # Ambil detail simulasi berdasarkan komoditas yang dipilih
            sim_info = df_simulasi[df_simulasi['nama_komoditas'] == komoditas_terpilih].iloc[0]
            sim_id = sim_info['simulasi_id']
            
            # 1. Parsing Periode Historis (Untuk KPI Aktual)
            hist_years = str(sim_info['periode_historis']).split('-')
            last_hist_year = int(hist_years[1].strip()) if len(hist_years) > 1 else int(hist_years[0].strip())
            
            # 2. Parsing Periode Prediksi (Untuk Radio Button)
            pred_years = str(sim_info['periode_prediksi']).split('-')
            start_pred = int(pred_years[0].strip())
            end_pred = int(pred_years[1].strip()) if len(pred_years) > 1 else start_pred
            
            durasi_options = []
            for i, y in enumerate(range(start_pred, end_pred + 1)):
                durasi_options.append(f"{i+1} Tahun ke depan ({y})")
            
            st.markdown("<div class='spacer-radio'></div>", unsafe_allow_html=True)
            target_tahun = st.radio("Durasi Proyeksi", durasi_options, index=len(durasi_options)-1)
            
            # Ekstrak tahun terpilih dari label radio button (Misal: dari "3 Tahun ke depan (2027)" menjadi 2027)
            match = re.search(r'\((\d{4})\)', target_tahun)
            selected_pred_year = int(match.group(1)) if match else end_pred
            
            # Fetch data dari tb_detail_prediksi untuk chart dan KPI menggunakan st.connection parameters
            query_detail = """
                SELECT tahun, produktivitas, jenis_data 
                FROM tb_detail_prediksi 
                WHERE simulasi_id = :sim_id AND is_banned = 0 
                ORDER BY tahun ASC
            """
            
            try:
                df_detail = conn.query(query_detail, params={"sim_id": int(sim_id)}, ttl=60)
            except Exception as e:
                st.error(f"Gagal mengambil detail prediksi: {e}")
                df_detail = pd.DataFrame()
            
            # Persiapan Data KPI
            if not df_detail.empty:
                # Value Aktual
                aktual_row = df_detail[(df_detail['tahun'] == last_hist_year) & (df_detail['jenis_data'] == 'Data Aktual')]
                val_aktual = float(aktual_row['produktivitas'].values[0]) if not aktual_row.empty else 0.0
                
                # Value Prediksi (Estimasi)
                pred_row = df_detail[(df_detail['tahun'] == selected_pred_year)]
                val_pred = float(pred_row['produktivitas'].values[0]) if not pred_row.empty else 0.0
                
                # Kalkulasi Persentase Pertumbuhan
                if val_aktual > 0:
                    growth = ((val_pred - val_aktual) / val_aktual) * 100.0
                    
                tren_makro = sim_info['proyeksi_tren'] if pd.notna(sim_info['proyeksi_tren']) else "Cenderung Stabil"
                akurasi = 100.0 - float(sim_info['mape']) if pd.notna(sim_info['mape']) else 0.0

        else:
            st.warning("Data simulasi proyeksi belum tersedia.")
            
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
                <div class="info-text">Proyeksi dihitung berdasarkan data historis produktivitas serta model ARIMA yang paling optimal.</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # --- KOLOM KANAN (KPI & GRAFIK) ---
    with col_main:
        # Logika Warna & Text Trend
        growth_text = f"▲ {format_id(growth)}%" if growth >= 0 else f"▼ {format_id(abs(growth))}%"
        trend_class = "trend-up" if growth >= 0 else "trend-down"
        
        st.markdown(f"""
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
                        <div class="kpi-label">Produktivitas Aktual {last_hist_year}</div>
                        <div class="kpi-value">{format_id(val_aktual)} <span class="unit">Ton/Ha</span></div>    
                        <div class="kpi-trend" >
                            <span class="trend-neutral">Data historis terakhir</span>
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
                        <div class="kpi-label">Estimasi Akhir {selected_pred_year}</div>
                        <div class="kpi-value">{format_id(val_pred)} <span class="unit">Ton/Ha</span></div>
                        <div class="kpi-trend">
                            <span class="{trend_class}">{growth_text}</span> 
                            <span class="trend-neutral">dari {last_hist_year}</span>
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
                        <div class="kpi-label">Proyeksi Tren Makro</div>
                        <div class="kpi-value">{tren_makro}</div>
                        <div class="kpi-trend" >
                            <span class="trend-neutral">Secara agregat ke depan</span>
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
                        <div class="kpi-label">Akurasi Model</div>
                        <div class="kpi-value">{format_id(akurasi)} <span class="unit">%</span></div>
                        <div class="kpi-trend" >
                            <span class="trend-neutral">Menggunakan ARIMA</span>
                        </div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        chart_col, = st.columns(1)
        
        with chart_col:
            st.markdown("<div class='chart-card-marker'></div>", unsafe_allow_html=True)
            st.markdown(f"<div class='chart-title'>Hasil Prediksi (Hingga {end_pred})</div>", unsafe_allow_html=True)
            
            if not df_detail.empty:
                # Setup chart dataframe
                df_chart = df_detail.copy()
                # Cast tahun ke string agar tidak muncul koma di axis (misal 2,024 -> 2024)
                df_chart['tahun'] = df_chart['tahun'].astype(str) 
                # Pastikan produktivitas tipe float untuk chart
                df_chart['produktivitas'] = df_chart['produktivitas'].astype(float)
                
                # Pivot data untuk menampilkan 2 garis (Data Aktual dan Proyeksi ARIMA)
                chart_data = df_chart.pivot(index='tahun', columns='jenis_data', values='produktivitas')
                
                # Memastikan keberadaan nama kolom untuk mencegah KeyError
                if 'Data Aktual' not in chart_data.columns: chart_data['Data Aktual'] = np.nan
                if 'Proyeksi ARIMA' not in chart_data.columns: chart_data['Proyeksi ARIMA'] = np.nan
                
                st.line_chart(chart_data[['Data Aktual', 'Proyeksi ARIMA']], color=["#1b5e20", "#f59e0b"], height=320)
            else:
                st.info("Visualisasi grafik tidak tersedia karena data detail belum ada.")

    # ==========================================
    # 3. BOTTOM SECTION (INTERPRETASI & CATATAN)
    # ==========================================
    st.markdown("<div class='bottom-marker'></div>", unsafe_allow_html=True)
    
    status_perubahan = "peningkatan" if growth >= 0 else "penurunan"
    
    st.markdown(f"""
        <div class="unified-bottom-card">
            <div class="interpretasi-section">
                <div class="section-header">
                    <div class="icon-circle green-dark">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                            <line x1="18" y1="20" x2="18" y2="10"></line>
                            <line x1="12" y1="20" x2="12" y2="4"></line>
                            <line x1="6" y1="20" x2="6" y2="14"></line>
                            <polyline points="4 7 10 3 16 7 20 5"></polyline>
                        </svg>
                    </div>
                    <div class="section-title">Interpretasi Hasil Prediksi</div>
                </div>
                <ul class="custom-check-list">
                    <li>Secara agregat, tingkat produktivitas komoditas ini menunjukkan tren <strong>{str(tren_makro).lower()}</strong> hingga akhir periode proyeksi.</li>
                    <li>Pada tahun <strong>{selected_pred_year}</strong>, produktivitas diestimasikan berada pada level <strong>{format_id(val_pred)}</strong> Ton/Ha, mengalami <strong>{status_perubahan}</strong> sebesar <strong>{format_id(abs(growth))}%</strong> dibandingkan tahun dasar <strong>{last_hist_year}</strong>.</li>
                    <li>Angka proyeksi ini dapat dijadikan acuan bagi Dinas Pertanian dalam mengevaluasi efisiensi lahan dan ketahanan pangan daerah.</li>
                </ul>
            </div>
            <div class="vertical-divider"></div>            
            <div class="catatan-section">
                <div class="section-header">
                    <div class="icon-circle green-light">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                            <circle cx="12" cy="12" r="10"></circle>
                            <line x1="12" y1="16" x2="12" y2="12"></line>
                            <line x1="12" y1="8" x2="12.01" y2="8"></line>
                        </svg>
                    </div>
                    <div class="section-title">Catatan</div>
                </div>
                <p class="catatan-text">Proyeksi ini bersifat estimasi statistik berdasarkan analisis rekam jejak data historis (ARIMA). Hasil aktual dapat berfluktuasi menyesuaikan kondisi faktual di lapangan, seperti anomali iklim, ketersediaan pupuk, serangan hama/penyakit, maupun intervensi kebijakan pemerintah daerah.</p>
            </div>
        </div>
    """, unsafe_allow_html=True)

    show_footer()

if __name__ == "__main__":
    show_prediksi()