import streamlit as st
import os

# =========================
# CONFIG & SETUP
# =========================

logo_path = "assets/images/logo.png"
fallback_svg_path = "assets/images/default_icon.svg"
svg_code = """<svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#a3e635" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 8v8"/><path d="M12 12c-2 0-3-1-3-3"/><path d="M12 16c-2.5 0-4-1.5-4-3"/></svg>"""

if os.path.exists(logo_path):
    tab_icon = logo_path
else:
    os.makedirs(os.path.dirname(fallback_svg_path), exist_ok=True)
    if not os.path.exists(fallback_svg_path):
        with open(fallback_svg_path, "w", encoding="utf-8") as f:
            f.write(svg_code)
    tab_icon = fallback_svg_path

st.set_page_config(
    page_title="SITAPAK",
    page_icon=tab_icon,
    layout="wide"
)

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# =========================
# PUBLIC AREA
# =========================

if not st.session_state.logged_in:
    public_pages = [
        st.Page("views/landing/beranda.py", title="Beranda", url_path="/", default=True),
        st.Page("views/landing/komoditas.py", title="Data Komoditas", url_path="komoditas"),
        st.Page("views/landing/zonasi.py", title="Peta Zonasi", url_path="zonasi"),
        st.Page("views/landing/prediksi.py", title="Prediksi", url_path="prediksi"),
        st.Page("auth/login.py", title="Login", url_path="login")
    ]
    pg = st.navigation(public_pages, position="hidden")

# =========================
# PRIVATE AREA (LOGIN BERHASIL)
# =========================

else:
    try:
        # Panggil database untuk mengambil Hak Akses Menu
        conn = st.connection('mysql', type='sql')
        role_id = st.session_state.get('role_id', 0)
        
        # Query yang mengambil Menu Utama dan Sub Menu berdasarkan role pengguna
        query_menus = """
            SELECT 
                m.menu AS menu_category, 
                sm.title AS page_title, 
                sm.url AS page_url,
                sm.icon AS page_icon
            FROM tb_user_access_menu am
            JOIN tb_user_menu m ON am.menu_id = m.id
            JOIN tb_user_sub_menu sm ON m.id = sm.menu_id
            WHERE am.role_id = :role_id 
              AND am.is_banned = 0 
              AND m.is_banned = 0 
              AND sm.is_banned = 0 
              AND sm.is_active = 1
            ORDER BY m.id ASC, sm.id ASC
        """
        
        # Eksekusi Query
        df_menus = conn.query(query_menus, params={"role_id": role_id})
        
        if df_menus.empty:
            st.error("Akses ditolak: Akun Anda tidak memiliki hak akses ke halaman mana pun.")
            st.stop()
            
        # Membangun Dictionary untuk st.navigation secara otomatis
        admin_pages = {}
        first_url_path = None
        
        for index, row in df_menus.iterrows():
            category = row['menu_category']
            title = row['page_title']
            url = row['page_url']     
            db_icon = row['page_icon']   
            
            # --- LOGIKA ICON MATERIAL DARI DATABASE ---
            # Pastikan db_icon berbentuk teks dan diawali :material/ (atau emoji pendek)
            if db_icon and isinstance(db_icon, str):
                db_icon = db_icon.strip()
                if db_icon.startswith(":material/") or len(db_icon) <= 2:
                    final_icon = db_icon
                else:
                    final_icon = None
            else:
                final_icon = None
            
            # Format lokasi file di folder
            file_path = f"views/{url}.py"
            
            # Format url_path untuk browser 
            url_path_browser = url.replace("/", "-") 
            
            # Jadikan halaman pertama dari query sebagai halaman default
            is_default = (index == 0)
            if is_default:
                first_url_path = url_path_browser
                
            page = st.Page(
                file_path, 
                title=title, 
                url_path=url_path_browser, 
                icon=final_icon,  # <--- Mengambil nilai langsung dari database
                default=is_default
            )
            
            # Kelompokkan berdasarkan Menu Category
            if category not in admin_pages:
                admin_pages[category] = []
            admin_pages[category].append(page)
            
        # Jalankan navigasi dinamis
        pg = st.navigation(admin_pages)
        
        # Tangkap sinyal keberhasilan login untuk redirect URL awal
        if st.session_state.get('login_success', False):
            st.session_state['login_success'] = False
            st.switch_page(f"views/{df_menus.iloc[0]['page_url']}.py")

    except Exception as e:
        st.error(f"Gagal memuat menu dari database: {e}")
        st.stop()

# =========================
# EKSEKUSI HALAMAN
# =========================
pg.run()