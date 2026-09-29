# components/maps.py
import streamlit as st
import plotly.express as px
import os
import json

def render_peta_zonasi(df_detail, tahun_basis_data=""):
    if df_detail.empty:
        st.warning("Data kosong, tidak dapat menampilkan peta.")
        return

    try:
        # 1. Baca File JSON 
        current_dir = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.join(current_dir, "../assets/Banyumas.geojson") 
        
        if not os.path.exists(file_path):
            file_path = os.path.join(os.getcwd(), "assets", "Banyumas.geojson")
        
        with open(file_path, "r", encoding="utf-8") as f:
            geojson_banyumas = json.load(f)

        # 2. Proses Pembersihan 
        df_detail['Kecamatan_Clean'] = df_detail['Kecamatan'].str.upper() \
                                        .str.replace("KECAMATAN", "", regex=False) \
                                        .str.replace("KEC.", "", regex=False) \
                                        .str.replace(" ", "")
        
        json_kecamatan_list = []
        for feature in geojson_banyumas['features']:
            if 'properties' in feature and 'kecamatan' in feature['properties']:
                nama_asli = str(feature['properties']['kecamatan']) 
                nama_bersih = nama_asli.upper().replace("KECAMATAN", "").replace("KEC.", "").replace(" ", "")
                
                feature['properties']['KECAMATAN_CLEAN'] = nama_bersih
                feature['id'] = nama_bersih 
                
                if nama_bersih not in json_kecamatan_list:
                    json_kecamatan_list.append(nama_bersih)

        # 3. Detektor Error
        kec_db = df_detail['Kecamatan_Clean'].unique().tolist()
        cocok = [k for k in kec_db if k in json_kecamatan_list]
        if len(cocok) == 0:
            st.error("Gagal mewarnai peta! Nama di Database TIDAK SAMA dengan nama di File Peta.")
            return

        # 4. Buat dan Tampilkan Peta
        fig_map = px.choropleth_mapbox(
            df_detail, 
            geojson=geojson_banyumas, 
            locations='Kecamatan_Clean',           
            color='Klaster',                       
            color_discrete_map={                   
                'Klaster 1': '#ef4444',  # Merah (Prioritas 1)
                'Klaster 2': '#3b82f6',  # Biru  (Prioritas 2)
                'Klaster 3': '#10b981',  # Hijau (Prioritas 3)
                'Klaster 4': '#f59e0b',  # Kuning (Prioritas 4)
                'Klaster 5': '#8b5cf6',  # Ungu  (Prioritas 5)
                'Klaster 6': '#14b8a6',  # Teal (Hijau Kebiruan)
                'Klaster 7': '#f97316',  # Oranye
                'Klaster 8': '#ec4899',  # Pink
                'Klaster 9': '#0ea5e9',  # Biru Langit
                'Klaster 10': '#64748b'  # Abu-abu Biru
            },
            mapbox_style="open-street-map",         
            zoom=9.2,                               
            center={"lat": -7.4500, "lon": 109.1500}, 
            opacity=0.65,                           
            hover_name='Kecamatan', 
            hover_data={
                'Klaster': True, 
                'Status': True,            
                'Luas Lahan (Ha)': True,   
                'Produktivitas (Ku/Ha)': True, 
                'Ketinggian (mdpl)': True,
                'Kecamatan_Clean': False, 
                'Kecamatan': False
            },
            height=520,
        )
        
        fig_map.update_layout(margin=dict(l=0, r=0, t=20, b=20), showlegend=False)
        
        if tahun_basis_data:
            nama_file_download = f'Peta_Zonasi_Banyumas({tahun_basis_data})'
        else:
            nama_file_download = 'Peta_Zonasi_Banyumas'

        # 5. Konfigurasi Hasil Download
        peta_config = {
            'displayModeBar': True,
            'toImageButtonOptions': {
                'format': 'png', 
                'filename': nama_file_download,
                'height': 600, 
                'width': 1000, 
                'scale': 2     
            }
        }
        
        st.plotly_chart(fig_map, use_container_width=True, config=peta_config)
        
    except Exception as e:
        st.error(f"Komponen Peta gagal dimuat. Error: {e}")