# app.py
import streamlit as st
import os
import base64
import extra_streamlit_components as stx

# =========================
# HELPER: FUNGSI LOGO & TITLE
# =========================
def get_image_base64(img_path):
    with open(img_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode()

def set_browser_title_and_favicon(custom_title="SITAPAK Banyumas"):
    logo_path = "assets/images/logo.png"
    
    # Menyiapkan elemen favicon untuk tab browser
    if os.path.exists(logo_path):
        logo_base64 = get_image_base64(logo_path)
        favicon_html = f'<link rel="icon" type="image/png" href="data:image/png;base64,{logo_base64}">'
    else:
        # Fallback SVG icon jika file logo.png tidak ditemukan
        favicon_svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#2a7c44" stroke-width="1.5"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>'
        favicon_base64 = base64.b64encode(favicon_svg.encode()).decode()
        favicon_html = f'<link rel="icon" type="image/svg+xml" href="data:image/svg+xml;base64,{favicon_base64}">'

    # Suntikkan judul tab dan favicon secara dinamis ke header HTML halaman
    st.markdown(f"""
        <script>
            document.title = "{custom_title}";
            var link = document.querySelector("link[rel*='icon']") || document.createElement('link');
            link.type = 'image/x-icon';
            link.rel = 'shortcut icon';
            link.href = {f"'data:image/png;base64,{logo_base64}'" if os.path.exists(logo_path) else "''"};
            document.getElementsByTagName('head')[0].appendChild(link);
        </script>
        {favicon_html}
    """, unsafe_allow_html=True)

# Konfigurasi halaman dasar Streamlit
st.set_page_config(
    page_title="SITAPAK - Sistem Informasi Tanaman Pangan", 
    layout="wide", 
    initial_sidebar_state="expanded"
)

# Panggil fungsi pengatur judul/favicon agar langsung tereksekusi
set_browser_title_and_favicon("SITAPAK - Kabupaten Banyumas")

# Import tambahan
from components.styles import load_sidebar_css
from components.sidebar import render_sidebar_header, render_logout_button

# =========================
# CONFIG & SETUP COOKIE
# =========================
cookie_manager = stx.CookieManager(key="sistem_cookie_manager")
raw_cookies = cookie_manager.get_all()

# --- BLOK ANTI-REFRESH (Penyelamat URL) ---
# Saat F5, kita butuh jeda 1 detik agar JS membaca cookie. Selama jeda itu,
# kita WAJIB mendaftarkan rute sementara agar Streamlit tidak me-reset URL ke '/'
if "cookie_initialized" not in st.session_state:
    st.session_state["cookie_initialized"] = True
    
    # 1. Daftarkan halaman publik
    temp_pages = [
        st.Page("views/landing/beranda.py", title="Beranda", url_path="/", default=True),
        st.Page("views/landing/komoditas.py", title="Data Komoditas", url_path="komoditas"),
        st.Page("views/landing/zonasi.py", title="Peta Zonasi", url_path="zonasi"),
        st.Page("views/landing/prediksi.py", title="Prediksi", url_path="prediksi"),
        st.Page("auth/login.py", title="Login", url_path="login")
    ]
    
    # 2. Daftarkan halaman privat dari DB (Abaikan hak akses, ini HANYA untuk menyelamatkan URL)
    try:
        conn = st.connection('mysql', type='sql')
        # Ambil semua URL yang aktif di sistem
        df_all = conn.query("SELECT url, title FROM tb_user_sub_menu WHERE is_active = 1")
        for _, row in df_all.iterrows():
            u = row['url']
            # Normalisasi penulisan path URL
            u_path = u.replace("-", "/") if "-" in u and "/" not in u else u
            url_browser = u_path.replace("/", "-")
            file_path = f"views/{u_path}.py"
            
            # Cek apakah file fisik ada, lalu masukkan ke daftar sementara
            if os.path.exists(file_path):
                temp_pages.append(st.Page(file_path, title=row['title'], url_path=url_browser))
    except Exception:
        pass
        
    # 3. Lempar list halaman ini ke Router Streamlit agar URL di address bar disahkan
    st.navigation(temp_pages, position="hidden")
    
    # 4. Tampilkan layar loading dan HENTIKAN eksekusi
    st.markdown("""
        <div style='display: flex; justify-content: center; align-items: center; height: 80vh; color: #2a7c44; font-family: sans-serif; font-size: 18px; font-weight: bold;'>
            <div style='text-align: center;'>Menyelaraskan Sesi... Mohon Tunggu.</div>
        </div>
    """, unsafe_allow_html=True)
    
    st.stop() # Berhenti di sini. Halaman tidak di-render. JS akan mengirim cookie dan merestart script.

# --- BACA COOKIE SETELAH SINKRONISASI ---
cookie_logged_in = raw_cookies.get("logged_in")
cookie_role = raw_cookies.get("role")
cookie_role_id = raw_cookies.get("role_id")

# Inisialisasi default session state 
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = (cookie_logged_in == "true")
    if st.session_state['logged_in']:
        st.session_state['role'] = cookie_role
        st.session_state['role_id'] = int(cookie_role_id) if cookie_role_id else 0
        
elif st.session_state['logged_in'] and cookie_logged_in != "true":
    cookie_manager.set("logged_in", "true", key="set_cookie_login")
    cookie_manager.set("role", st.session_state.get('role', ''), key="set_cookie_role")
    cookie_manager.set("role_id", str(st.session_state.get('role_id', 0)), key="set_cookie_role_id")

# =========================
# PUBLIC AREA
# =========================
if not st.session_state['logged_in']:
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
        conn = st.connection('mysql', type='sql')
        role_id = st.session_state.get('role_id', 0)
        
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
        
        df_menus = conn.query(query_menus, params={"role_id": role_id})
        
        if df_menus.empty:
            st.error("Akses ditolak: Akun Anda tidak memiliki hak akses ke halaman mana pun.")
            st.stop()
            
        admin_pages = {}
        
        dummy_page = st.Page("views/landing/beranda.py", title="Beranda", url_path="/", default=True)
        admin_pages["HIDDEN_SYSTEM"] = [dummy_page]
        
        # 1. SIAPKAN VARIABEL UNTUK MENYIMPAN OBJEK HALAMAN PERTAMA
        first_page_obj = None
        
        for index, row in df_menus.iterrows():
            category = str(row['menu_category']).strip().upper() 
            title = row['page_title']
            url = row['page_url']    
            
            # PROTEKSI: Jika di database terlanjur tertulis 'admin-dashboard', kembalikan jadi 'admin/dashboard'
            if "-" in url and "/" not in url:
                url = url.replace("-", "/")
                
            file_path = f"views/{url}.py"
            url_path_browser = url.replace("/", "-") 
            
            db_icon = row['page_icon']   
            if db_icon and isinstance(db_icon, str):
                db_icon = db_icon.strip()
                final_icon = db_icon if db_icon.startswith(":material/") or len(db_icon) <= 2 else None
            else:
                final_icon = None
            
            page = st.Page(
                file_path, 
                title=title, 
                url_path=url_path_browser, 
                icon=final_icon,
                default=False  
            )
            
            # 2. TANGKAP OBJEK HALAMAN PERTAMA (Untuk Redirect Login)
            if first_page_obj is None:
                first_page_obj = page
            
            if category not in admin_pages:
                admin_pages[category] = []
            admin_pages[category].append(page)
            
        pg = st.navigation(admin_pages, position="hidden")
        
        load_sidebar_css()
        render_sidebar_header() 
        
        for category, pages in admin_pages.items():
            if category == "HIDDEN_SYSTEM":
                continue
                
            st.sidebar.markdown(f'<div class="sidebar-category">{category}</div>', unsafe_allow_html=True)
            for page in pages:
                st.sidebar.page_link(page, label=page.title, icon=page.icon)
        
        render_logout_button(cookie_manager)
        
        # 3. REDIRECT MENGGUNAKAN OBJEK (Bukan String path file)
        if st.session_state.get('login_success', False):
            st.session_state['login_success'] = False
            # Ini jauh lebih aman dan dijamin Streamlit tidak akan error mencari nama file
            st.switch_page(first_page_obj)

    except Exception as e:
        st.error(f"Gagal memuat menu dari database: {e}")
        st.stop()

# =========================
# EKSEKUSI HALAMAN
# =========================
pg.run()