# components/charts.py
import streamlit as st
import plotly.graph_objects as go
import pandas as pd

def render_grafik_prediksi(df_detail, komoditas=""):
    if df_detail is None or df_detail.empty:
        st.warning("Data tidak tersedia untuk ditampilkan dalam grafik.")
        return

    # Ambil copy data dan pastikan Tahun menjadi numerik untuk pengurutan
    df = df_detail.copy()
    
    # Ubah kembali string '-' menjadi '0' (atau NaN) lalu konversi ke integer
    df['Tahun_Num'] = pd.to_numeric(df['Tahun'].replace('-', '0'), errors='coerce').fillna(0).astype(int)
    
    # Urutkan berdasarkan Tahun_Num yang sudah berupa angka
    df = df.sort_values(by="Tahun_Num")

    # Pisahkan data aktual dan prediksi berdasarkan 'Keterangan / Konteks Data'
    df_aktual = df[df['Keterangan / Konteks Data'] == 'Data Aktual']
    df_prediksi = df[df['Keterangan / Konteks Data'] == 'Proyeksi ARIMA']

    # Buat figure
    fig = go.Figure()

    # Warna
    color_aktual = '#3b82f6'  # Biru
    color_prediksi = '#f59e0b' # Kuning/Orange
    color_area = 'rgba(245, 158, 11, 0.2)' # Kuning transparan untuk rentang batas

    # 1. Plot Rentang Batas Atas & Bawah (Hanya untuk data prediksi)
    if not df_prediksi.empty and 'Batas Bawah (Pessimistic)' in df.columns and 'Batas Atas (Optimistic)' in df.columns:
        # Filter nilai NaN untuk batas
        df_pred_valid = df_prediksi.dropna(subset=['Batas Bawah (Pessimistic)', 'Batas Atas (Optimistic)'])
        
        if not df_pred_valid.empty:
            x_rentang = list(df_pred_valid['Tahun_Num'])
            y_batas_atas = list(df_pred_valid['Batas Atas (Optimistic)'])
            y_batas_bawah = list(df_pred_valid['Batas Bawah (Pessimistic)'])

            if not df_aktual.empty:
                last_aktual_row = df_aktual.iloc[-1]
                x_rentang.insert(0, last_aktual_row['Tahun_Num'])
                y_batas_atas.insert(0, last_aktual_row['Produktivitas'])
                y_batas_bawah.insert(0, last_aktual_row['Produktivitas'])

            fig.add_trace(go.Scatter(
                x=x_rentang + x_rentang[::-1], 
                y=y_batas_atas + y_batas_bawah[::-1],
                fill='toself',
                fillcolor=color_area,
                line=dict(color='rgba(255,255,255,0)'),
                hoverinfo="skip",
                showlegend=True,
                name='Rentang Estimasi'
            ))

    # 2. Plot Garis Data Aktual
    if not df_aktual.empty:
        fig.add_trace(go.Scatter(
            x=df_aktual['Tahun_Num'],
            y=df_aktual['Produktivitas'],
            mode='lines+markers',
            name='Data Aktual',
            line=dict(color=color_aktual, width=3),
            marker=dict(size=8, color=color_aktual),
            hovertemplate='<b>Tahun:</b> %{x}<br><b>Aktual:</b> %{y:.2f} Ton/Ha<extra></extra>'
        ))

    # 3. Plot Garis Data Prediksi
    if not df_prediksi.empty:
        x_pred = list(df_prediksi['Tahun_Num'])
        y_pred = list(df_prediksi['Produktivitas'])
        
        # --- PERBAIKAN DI SINI ---
        if not df_aktual.empty:
             last_aktual_row = df_aktual.iloc[-1]
             
             # Buat trace khusus HANYA untuk garis penghubung dari aktual terakhir ke prediksi pertama.
             # Trace ini tidak memiliki marker dan disembunyikan dari hover (hoverinfo='skip').
             fig.add_trace(go.Scatter(
                 x=[last_aktual_row['Tahun_Num'], x_pred[0]],
                 y=[last_aktual_row['Produktivitas'], y_pred[0]],
                 mode='lines',
                 line=dict(color=color_prediksi, width=3, dash='dash'),
                 showlegend=False, 
                 hoverinfo='skip'
             ))

        # Plot trace prediksi murni (hanya berisi tahun-tahun prediksi saja, misal 2026 ke atas).
        fig.add_trace(go.Scatter(
            x=x_pred,
            y=y_pred,
            mode='lines+markers',
            name='Proyeksi ARIMA',
            line=dict(color=color_prediksi, width=3, dash='dash'),
            marker=dict(size=8, color=color_prediksi),
            hovertemplate='<b>Tahun:</b> %{x}<br><b>Proyeksi:</b> %{y:.2f} Ton/Ha<extra></extra>'
        ))

    # Layout dan Formatting
    fig.update_layout(
        margin=dict(l=20, r=20, t=50, b=20),
        xaxis=dict(
            title='',
            showgrid=False,
            zeroline=False,
            tickformat="d",
            # PERBAIKAN: Paksa Plotly untuk selalu melompat 1 angka (tahun) agar tidak ada nilai ganda
            dtick=1 
        ),
        yaxis=dict(
            title='Produktivitas (Ton/Ha)',
            showgrid=True,
            gridcolor='#e2e8f0',
            zeroline=False,
        ),
        plot_bgcolor='white',
        paper_bgcolor='white',
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        hovermode="x unified"
    )

    # PERBAIKAN: Hapus patokan width dan height statis. Gunakan scale tinggi agar gambar 
    # di-render sesuai rasio kontainer responsif aslinya tanpa terpotong (terutama di layar sempit).
    nama_file = f"Grafik_Prediksi_{komoditas.replace(' ', '_')}" if komoditas else "Grafik_Prediksi"
    grafik_config = {
        'displayModeBar': True,
        'toImageButtonOptions': {
            'format': 'png', 
            'filename': nama_file,
            'scale': 3 
        }
    }

    # Tampilkan di Streamlit dengan konfigurasi baru
    st.plotly_chart(fig, use_container_width=True, config=grafik_config)