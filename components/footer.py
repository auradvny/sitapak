# footer.py
import streamlit as st
import base64
import os

def get_image_base64(img_path):
    with open(img_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode()

def show_footer():
    logo_path = "assets/images/logo.png"

    if os.path.exists(logo_path):
        logo_base64 = get_image_base64(logo_path)
        logo_html = f'<img src="data:image/png;base64,{logo_base64}" width="32" height="32" style="object-fit: contain;">'
    else:
        logo_html = '<svg xmlns="http://www.w3.org/2000/svg" width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#0f291e" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 8v8"/><path d="M12 12c-2 0-3-1-3-3"/><path d="M12 16c-2.5 0-4-1.5-4-3"/></svg>'
    
    st.markdown(f"""
        <div class="footer-container">
            <div class="footer-top">
                <div class="footer-col branding-col">
                    <div class="footer-logo">
                        <div class="logo-circle">
                            {logo_html}
                        </div>
                        <div>
                            <span class="logo-title">SITAPAK</span><br>
                            <span class="logo-subtitle">Sistem Informasi Tanaman Pangan Kabupaten Banyumas</span>
                        </div>
                    </div>
                    <p class="footer-desc">
                        Mendukung pemetaan potensi wilayah dan prediksi produktivitas tanaman pangan untuk perencanaan pertanian yang lebih baik
                    </p>
                </div>
                <div class="footer-col">
                    <div class="footer-heading-inline">METODE</div>
                    <div class="footer-item">
                        <div class="item-icon">
                            <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#a3e635" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/></svg>
                        </div>
                        <div class="item-text">
                            <strong>K-Medoids</strong>
                            <p>Pengelompokan wilayah berdasarkan berbagai indikator data pertanian</p>
                        </div>
                    </div>
                    <div class="footer-item">
                        <div class="item-icon">
                            <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#a3e635" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>
                        </div>
                        <div class="item-text">
                            <strong>ARIMA</strong>
                            <p>Prediksi tingkat produktivitas di masa depan berdasarkan data historis</p>
                        </div>
                    </div>
                </div>
                <div class="footer-col">
                    <div class="footer-heading-inline">HUBUNGI KAMI</div>
                    <div class="footer-contact">
                        <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#a3e635" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg>
                        <span>(0281) 641069 <br>(0281) 636931</span>
                    </div>
                    <div class="footer-contact">
                        <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#a3e635" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/></svg>
                        <span>dinpertankp@banyumaskab.go.id</span>
                    </div>
                    <div class="footer-contact align-start">
                        <svg style="margin-top:4px;" xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#a3e635" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>
                        <span>Jl. Prof. Dr. Soeharso (Komplek GOR Satria) No. 45<br>Purwokerto, Banyumas</span>
                    </div>
                </div>
            </div>
            <div class="footer-bottom">
                © 2026 Dinas Pertanian Kabupaten Banyumas. All rights reserved. 
            </div>
        </div>
        """, unsafe_allow_html=True)