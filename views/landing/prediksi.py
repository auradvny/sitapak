# prediksi.py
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
from components.charts import render_grafik_prediksi

# ==========================================
# FUNGSI HELPER FORMAT ANGKA
# ==========================================
def format_id(number):
    if pd.isna(number):
        return "0,00"
    num_str = f"{float(number):,.2f}"
    return num_str.replace(',', 'X').replace('.', ',').replace('X', '.')

def show_prediksi():
    load_css()
    load_prediksi_css()
    load_footer_css()
    show_navbar()

    # ==========================================
    # KONEKSI DATABASE
    # ==========================================
    try:
        conn = st.connection('mysql', type='sql')
    except Exception as e:
        st.error(f"Gagal menghubungkan ke database: {e}", icon=":material/database_off:")
        st.stop()

    # ==========================================
    # AMBIL DATA KOMODITAS
    # ==========================================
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
              AND s.status_persetujuan = 'Disetujui'
              AND k.is_banned = 0
        )
        SELECT * FROM RankedSimulasi WHERE rank_simulasi = 1
    """

    try:
        df_simulasi = conn.query(query_simulasi, ttl=0)
        if not df_simulasi.empty:
            df_simulasi = df_simulasi.drop_duplicates(subset=['nama_komoditas'])
    except Exception as e:
        st.error(f"Gagal mengambil data simulasi: {e}", icon=":material/error:")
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
                    ANALISIS PREDIKSI
                </div>
                <div class="hero-title">PREDIKSI Produktivitas<br><span class="subtitle">Tanaman Pangan</span></div>
                <p class="hero-desc">Peramalan produktivitas komoditas tanaman pangan di masa depan berdasarkan analisis data deret waktu (historis) menggunakan pemodelan algoritma ARIMA.</p>                
            </div>
        </div>
    """, unsafe_allow_html=True)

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

    # ==========================================
    # 2. MAIN LAYOUT
    # ==========================================

    col_main, = st.columns(1)

    with col_main:
        st.markdown("<div class='main-dashboard-marker'></div>", unsafe_allow_html=True)

        # --- BAGIAN 1: FILTER ---
        st.markdown("<div class='filter-title'>Filter Prediksi</div>", unsafe_allow_html=True)

        if not df_simulasi.empty:
            list_komoditas = df_simulasi['nama_komoditas'].tolist()
            komoditas_terpilih = st.selectbox("Pilih Komoditas", list_komoditas, label_visibility="collapsed")

            # Ambil detail simulasi
            sim_info = df_simulasi[df_simulasi['nama_komoditas'] == komoditas_terpilih].iloc[0]
            sim_id = sim_info['simulasi_id']

            hist_years = str(sim_info['periode_historis']).split('-')
            last_hist_year = int(hist_years[1].strip()) if len(hist_years) > 1 else int(hist_years[0].strip())

            pred_years = str(sim_info['periode_prediksi']).split('-')
            start_pred = int(pred_years[0].strip())
            end_pred = int(pred_years[1].strip()) if len(pred_years) > 1 else start_pred

            selected_pred_year = end_pred

            query_detail = """
                SELECT 
                    tahun AS 'Tahun', 
                    produktivitas AS 'Produktivitas', 
                    batas_bawah AS 'Batas Bawah (Pessimistic)', 
                    batas_atas AS 'Batas Atas (Optimistic)', 
                    jenis_data AS 'Keterangan / Konteks Data' 
                FROM tb_detail_prediksi 
                WHERE simulasi_id = :sim_id AND is_banned = 0 
                ORDER BY tahun ASC
            """

            try:
                df_detail = conn.query(query_detail, params={"sim_id": int(sim_id)}, ttl=0)
            except Exception as e:
                st.error(f"Gagal mengambil detail prediksi: {e}", icon=":material/error:")
                df_detail = pd.DataFrame()

            # Persiapan Data KPI
            if not df_detail.empty:
                aktual_row = df_detail[(df_detail['Tahun'] == str(last_hist_year)) & (df_detail['Keterangan / Konteks Data'] == 'Data Aktual')]
                if aktual_row.empty:
                     aktual_row = df_detail[(df_detail['Tahun'] == last_hist_year) & (df_detail['Keterangan / Konteks Data'] == 'Data Aktual')]

                val_aktual = float(aktual_row['Produktivitas'].values[0]) if not aktual_row.empty else 0.0

                pred_row = df_detail[(df_detail['Tahun'] == str(selected_pred_year))]
                if pred_row.empty:
                     pred_row = df_detail[(df_detail['Tahun'] == selected_pred_year)]

                val_pred = float(pred_row['Produktivitas'].values[0]) if not pred_row.empty else 0.0

                if val_aktual > 0:
                    growth = ((val_pred - val_aktual) / val_aktual) * 100.0

                tren_makro = sim_info['proyeksi_tren'] if pd.notna(sim_info['proyeksi_tren']) else "Cenderung Stabil"
                akurasi = 100.0 - float(sim_info['mape']) if pd.notna(sim_info['mape']) else 0.0

            # --- BAGIAN 2: KPI METRICS ---
            growth_text = f"▲ {format_id(growth)}%" if growth >= 0 else f"▼ {format_id(abs(growth))}%"
            trend_class = "trend-up" if growth >= 0 else "trend-down"

            st.markdown(f"""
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

            # --- BAGIAN 3: VISUALISASI CHART ---
            st.markdown(f"<div class='chart-title'>Hasil Prediksi Komoditas {komoditas_terpilih} (Hingga {end_pred})</div>", unsafe_allow_html=True)

            if not df_detail.empty:
                render_grafik_prediksi(df_detail, komoditas_terpilih)
            else:
                st.info("Visualisasi grafik tidak tersedia karena data detail belum ada.", icon=":material/info:")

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
                            <li>Secara agregat, tingkat produktivitas komoditas ini menunjukkan tren <strong>{str(tren_makro).lower()}</strong> hingga akhir periode prediksi.</li>
                            <li>Pada tahun <strong>{selected_pred_year}</strong>, produktivitas diestimasikan berada pada level <strong>{format_id(val_pred)}</strong> Ton/Ha, mengalami <strong>{status_perubahan}</strong> sebesar <strong>{format_id(abs(growth))}%</strong> dibandingkan tahun dasar <strong>{last_hist_year}</strong>.</li>
                            <li>Hasil prediksi ini dapat dijadikan acuan bagi Dinas Pertanian dalam mengevaluasi efisiensi lahan dan ketahanan pangan daerah.</li>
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
                        <p class="catatan-text">Hasil prediksi ini bersifat estimasi statistik berdasarkan analisis rekam jejak data historis (ARIMA). Hasil aktual dapat berfluktuasi menyesuaikan kondisi faktual di lapangan, seperti iklim, ketersediaan pupuk, serangan hama/penyakit, maupun intervensi kebijakan pemerintah daerah.</p>
                    </div>
                </div>
            """, unsafe_allow_html=True)

        else:
            st.info("Data simulasi proyeksi belum tersedia saat ini.", icon=":material/info:")
            st.markdown("<div style='margin-bottom: 50px;'></div>", unsafe_allow_html=True) 

    show_footer()

if __name__ == "__main__":
    show_prediksi()