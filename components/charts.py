# charts.py
import streamlit as st
import plotly.graph_objects as go
import pandas as pd

def render_grafik_prediksi(df_detail, komoditas=""):
    if df_detail is None or df_detail.empty:
        st.warning("Data tidak tersedia untuk ditampilkan dalam grafik.")
        return

    df = df_detail.copy()
    
    df['Tahun_Num'] = pd.to_numeric(df['Tahun'].replace('-', '0'), errors='coerce').fillna(0).astype(int)
    
    df = df.sort_values(by="Tahun_Num")

    df_aktual = df[df['Keterangan / Konteks Data'] == 'Data Aktual']
    df_prediksi = df[df['Keterangan / Konteks Data'] == 'Proyeksi ARIMA']

    fig = go.Figure()

    color_aktual = '#3b82f6' 
    color_prediksi = '#f59e0b'
    color_area = 'rgba(245, 158, 11, 0.2)'

    # 1. Plot Rentang Batas Atas & Bawah (Hanya untuk data prediksi)
    if not df_prediksi.empty and 'Batas Bawah (Pessimistic)' in df.columns and 'Batas Atas (Optimistic)' in df.columns:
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
            hovertemplate='Data Aktual: %{y:.2f} Ton/Ha<extra></extra>'
        ))

    # 3. Plot Garis Data Prediksi
    if not df_prediksi.empty:
        x_pred = list(df_prediksi['Tahun_Num'])
        y_pred = list(df_prediksi['Produktivitas'])
        
        if not df_aktual.empty:
             last_aktual_row = df_aktual.iloc[-1]
             
             fig.add_trace(go.Scatter(
                 x=[last_aktual_row['Tahun_Num'], x_pred[0]],
                 y=[last_aktual_row['Produktivitas'], y_pred[0]],
                 mode='lines',
                 line=dict(color=color_prediksi, width=3, dash='dash'),
                 showlegend=False, 
                 hoverinfo='skip'
             ))

        if 'Batas Atas (Optimistic)' in df_prediksi.columns and 'Batas Bawah (Pessimistic)' in df_prediksi.columns:
            customdata_pred = list(zip(df_prediksi['Batas Atas (Optimistic)'], df_prediksi['Batas Bawah (Pessimistic)']))
            hovertemplate_pred = (
                'Batas Atas (Optimis): %{customdata[0]:.2f} Ton/Ha<br>'
                'Proyeksi ARIMA: %{y:.2f} Ton/Ha<br>'
                'Batas Bawah (Pesimis): %{customdata[1]:.2f} Ton/Ha<extra></extra>'
            )
        else:
            customdata_pred = None
            hovertemplate_pred = 'Proyeksi ARIMA: %{y:.2f} Ton/Ha<extra></extra>'

        fig.add_trace(go.Scatter(
            x=x_pred,
            y=y_pred,
            mode='lines+markers',
            name='Proyeksi ARIMA',
            line=dict(color=color_prediksi, width=3, dash='dash'),
            marker=dict(size=8, color=color_prediksi),
            customdata=customdata_pred,
            hovertemplate=hovertemplate_pred
        ))

    fig.update_layout(
        margin=dict(l=20, r=20, t=30, b=60), 
        
        xaxis=dict(
            title='',
            showgrid=False,
            zeroline=False,
            tickformat="d",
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
            yanchor="top",   
            y=-0.2,            
            xanchor="center",  
            x=0.5,             
            font=dict(size=10) 
        ),
        
        hovermode="x unified"
    )

    # =========================================================================
    # INJEKSI CSS UNTUK MENYEMBUNYIKAN NOTIFIKASI PLOTLY "Snapshot Succeeded"
    # =========================================================================
    st.markdown(
        """
        <style>
        /* Menyembunyikan seluruh kontainer notifikasi bawaan Plotly */
        .plotly-notifier {
            display: none !important;
            visibility: hidden !important;
            opacity: 0 !important;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

    nama_file = f"Grafik_Prediksi_{komoditas.replace(' ', '_')}" if komoditas else "Grafik_Prediksi"
    
    grafik_config = {
        'displayModeBar': True,
        'toImageButtonOptions': {
            'format': 'png', 
            'filename': nama_file,
            'height': 600,  
            'width': 1000,  
            'scale': 2      
        }
    }

    st.plotly_chart(fig, use_container_width=True, config=grafik_config)