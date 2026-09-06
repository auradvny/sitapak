# app.py
import streamlit as st
import os
import base64
import extra_streamlit_components as stx
import urllib.parse

# =========================
# HELPER: FUNGSI LOGO & TITLE
# =========================
def get_image_base64(img_path):
    with open(img_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode()

def set_browser_title_and_favicon(custom_title="SITAPAK Banyumas"):
    logo_path = "assets/images/logo.png"
    
    if os.path.exists(logo_path):
        logo_base64 = get_image_base64(logo_path)
        favicon_html = f'<link rel="icon" type="image/png" href="data:image/png;base64,{logo_base64}">'
        href_js = f"'data:image/png;base64,{logo_base64}'"
    else:
        # Menggunakan SVG lengkap yang sama persis dengan yang di sidebar
        favicon_svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#a3e635" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 8v8"/><path d="M12 12c-2 0-3-1-3-3"/><path d="M12 16c-2.5 0-4-1.5-4-3"/></svg>'
        favicon_base64 = base64.b64encode(favicon_svg.encode()).decode()
        favicon_html = f'<link rel="icon" type="image/svg+xml" href="data:image/svg+xml;base64,{favicon_base64}">'
        href_js = f"'data:image/svg+xml;base64,{favicon_base64}'"

    st.markdown(f"""
<script>
    document.title = "{custom_title}";
    var link = document.querySelector("link[rel*='icon']") || document.createElement('link');
    link.type = 'image/x-icon';
    link.rel = 'shortcut icon';
    link.href = {href_js};
    document.getElementsByTagName('head')[0].appendChild(link);
</script>
{favicon_html}
""", unsafe_allow_html=True)

# =========================
# KONFIGURASI HALAMAN DASAR
# =========================
logo_file_path = "assets/images/logo.png"
page_icon_config = logo_file_path if os.path.exists(logo_file_path) else None

st.set_page_config(
    page_title="SITAPAK - Sistem Informasi Tanaman Pangan", 
    page_icon=page_icon_config,
    layout="wide", 
    initial_sidebar_state="expanded"
)

set_browser_title_and_favicon("SITAPAK - Kabupaten Banyumas")

# --- TAMBAHAN IMPORT UNTUK NAVBAR DI SINI ---
from components.styles import load_user_sidebar_css, load_user_navbar_css
from components.user_sidebar import render_sidebar_header, render_logout_button
from components.user_navbar import render_navbar

# =========================
# 1. BACA COOKIE SECARA INSTAN
# =========================
cookie_manager = stx.CookieManager(key="sistem_cookie_manager")
st.session_state['cookie_manager'] = cookie_manager

# --- TANGKAP KLIK LOGOUT DARI NAVBAR HTML ---
if st.query_params.get("action") == "logout":
    # 1. Hapus Session State
    st.session_state['logged_in'] = False
    st.session_state['role'] = ''
    st.session_state['role_id'] = 0
    st.session_state['user_nama'] = ''
    st.session_state['user_foto'] = ''
    
    # 2. Hapus Cookie dengan penanganan error (try-except)
    try: cookie_manager.delete("logged_in", key="del_login_nav")
    except KeyError: pass
    try: cookie_manager.delete("role", key="del_role_nav")
    except KeyError: pass
    try: cookie_manager.delete("role_id", key="del_role_id_nav")
    except KeyError: pass
    try: cookie_manager.delete("user_nama", key="del_nama_nav")
    except KeyError: pass
    try: cookie_manager.delete("user_foto", key="del_foto_nav")
    except KeyError: pass
    
    # 3. Bersihkan URL dan muat ulang halaman
    st.query_params.clear()
    st.rerun()

try:
    instan_cookies = st.context.cookies
except AttributeError:
    instan_cookies = cookie_manager.get_all() or {}

cookie_logged_in = instan_cookies.get("logged_in")
cookie_role = instan_cookies.get("role")
cookie_role_id = instan_cookies.get("role_id")
cookie_user_id = instan_cookies.get("user_id")

# AMBIL DAN DECODE NAMA & FOTO DARI COOKIE
cookie_user_nama = instan_cookies.get("user_nama") 
if cookie_user_nama:
    cookie_user_nama = urllib.parse.unquote(cookie_user_nama) # <-- Mengubah %20 kembali menjadi spasi

cookie_user_foto = instan_cookies.get("user_foto")
if cookie_user_foto:
    cookie_user_foto = urllib.parse.unquote(cookie_user_foto)

# =========================
# 2. INISIALISASI SESI 
# =========================
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = (cookie_logged_in == "true")
    if st.session_state['logged_in']:
        st.session_state['role'] = cookie_role
        st.session_state['role_id'] = int(cookie_role_id) if cookie_role_id else 0
        st.session_state['user_id'] = int(cookie_user_id) if cookie_user_id else None
        # TAMBAHAN: Kembalikan nama dan foto dari cookie ke session state saat refresh
        st.session_state['user_nama'] = cookie_user_nama if cookie_user_nama else "User"
        st.session_state['user_foto'] = cookie_user_foto if cookie_user_foto else ""

# =========================
# 3. SINKRONISASI COOKIE 
# =========================
if st.session_state['logged_in'] and cookie_logged_in != "true":
    cookie_manager.set("logged_in", "true", key="set_cookie_login")
    cookie_manager.set("role", st.session_state.get('role', ''), key="set_cookie_role")
    cookie_manager.set("role_id", str(st.session_state.get('role_id', 0)), key="set_cookie_role_id")
    cookie_manager.set("user_id", str(st.session_state.get('user_id', '')), key="set_cookie_user_id")
    # TAMBAHAN: Simpan nama dan foto ke cookie saat pertama kali login
    cookie_manager.set("user_nama", st.session_state.get('user_nama', 'User'), key="set_cookie_nama")
    cookie_manager.set("user_foto", st.session_state.get('user_foto', ''), key="set_cookie_foto")
    
elif not st.session_state['logged_in'] and cookie_logged_in == "true":
    try: cookie_manager.delete("logged_in", key="del_cookie_login")
    except KeyError: pass
    try: cookie_manager.delete("role", key="del_cookie_role")
    except KeyError: pass
    try: cookie_manager.delete("role_id", key="del_cookie_role_id")
    except KeyError: pass
    try: cookie_manager.delete("user_id", key="del_cookie_user_id") 
    except KeyError: pass
    try: cookie_manager.delete("user_nama", key="del_cookie_nama")
    except KeyError: pass
    try: cookie_manager.delete("user_foto", key="del_cookie_foto")
    except KeyError: pass

# =========================
# 4. ROUTING HALAMAN
# =========================
if not st.session_state['logged_in']:
    # --- AREA PUBLIK (Belum Login) ---
    public_pages = [
        st.Page("views/landing/beranda.py", title="Beranda", url_path="/", default=True),
        # st.Page("views/landing/komoditas.py", title="Data Komoditas", url_path="komoditas"),
        st.Page("views/landing/zonasi.py", title="Peta Zonasi", url_path="zonasi"),
        st.Page("views/landing/prediksi.py", title="Prediksi", url_path="prediksi"),
        st.Page("auth/login.py", title="Login", url_path="login")
    ]
    pg = st.navigation(public_pages, position="hidden")

else:
    # --- AREA PRIVAT (Sudah Login) ---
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
        
        df_menus = conn.query(query_menus, params={"role_id": role_id}, ttl=0)
        
        if df_menus.empty:
            # 1. Simpan pesan error ke session state untuk dibaca oleh login.py
            st.session_state['login_error_msg'] = "Akses ditolak: Akun Anda belum memiliki hak akses ke sistem."
            
            # 2. Batalkan status login secara paksa
            st.session_state['logged_in'] = False
            
            # 3. Hapus cookie agar tidak nyangkut saat di-refresh
            try: cookie_manager.delete("logged_in", key="del_login_empty")
            except KeyError: pass
            try: cookie_manager.delete("role", key="del_role_empty")
            except KeyError: pass
            try: cookie_manager.delete("role_id", key="del_role_id_empty")
            except KeyError: pass
            
            # 4. Refresh paksa. Karena logged_in sekarang False, user akan dilempar ke halaman Login
            st.rerun()
            
        admin_pages = {}
        first_page_obj = None
        
        # 1. Daftarkan Menu dari Database Terlebih Dahulu
        for index, row in df_menus.iterrows():
            category = str(row['menu_category']).strip().upper() 
            title = row['page_title']
            url = row['page_url']    
            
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
            
            if first_page_obj is None:
                first_page_obj = page
                st.session_state['dashboard_page'] = page
            
            if category not in admin_pages:
                admin_pages[category] = []
            admin_pages[category].append(page)
            
        # 2. FUNGSI JEBAKAN (ROUTE GUARD)
        def force_redirect_to_dashboard():
            if 'dashboard_page' in st.session_state:
                st.switch_page(st.session_state['dashboard_page'])

        # 3. Ganti file asli halaman publik dengan Fungsi Jebakan saat posisi Login
        admin_pages["HIDDEN_SYSTEM"] = [
            st.Page(force_redirect_to_dashboard, title="Redirecting...", url_path="/", default=True),
            # st.Page(force_redirect_to_dashboard, title="Redirecting...", url_path="komoditas"),
            st.Page(force_redirect_to_dashboard, title="Redirecting...", url_path="zonasi"),
            st.Page(force_redirect_to_dashboard, title="Redirecting...", url_path="prediksi"),
            st.Page(force_redirect_to_dashboard, title="Redirecting...", url_path="login")
        ]
            
        # 4. LOGIKA MENGURUTKAN KATEGORI MENU
        sorted_admin_pages = {}
        for cat, pages in admin_pages.items():
            if "DASHBOARD" in cat or "BERANDA" in cat:
                sorted_admin_pages[cat] = pages
        for cat, pages in admin_pages.items():
            is_dashboard = "DASHBOARD" in cat or "BERANDA" in cat
            is_akun = "AKUN" in cat
            if not is_dashboard and not is_akun and cat != "HIDDEN_SYSTEM":
                sorted_admin_pages[cat] = pages
        for cat, pages in admin_pages.items():
            if "AKUN" in cat:
                sorted_admin_pages[cat] = pages
                
        if "HIDDEN_SYSTEM" in admin_pages:
            sorted_admin_pages["HIDDEN_SYSTEM"] = admin_pages["HIDDEN_SYSTEM"]
            
        admin_pages = sorted_admin_pages

        # Daftarkan ke router Streamlit
        pg = st.navigation(admin_pages, position="hidden")
        
        # ==========================================
        # RENDER GLOBAL UI UNTUK AREA PRIVAT
        # ==========================================
        # 1. INJECT FONTAWESOME SECARA GLOBAL
        st.markdown("""
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
        """, unsafe_allow_html=True)

        # 2. MUAT SEMUA CSS GLOBAL (Pastikan load_user_global_css di-import di atas)
        from components.styles import load_user_global_css # Pastikan ini ter-import
        load_user_global_css()
        load_user_sidebar_css()
        load_user_navbar_css()
        
        # 3. RENDER SIDEBAR & NAVBAR KE LAYAR
        render_sidebar_header() 
        render_navbar(pg.url_path)
        
        for category, pages in admin_pages.items():
            if category == "HIDDEN_SYSTEM":
                continue 
                
            st.sidebar.markdown(f'<div class="sidebar-category">{category}</div>', unsafe_allow_html=True)
            for page in pages:
                st.sidebar.page_link(page, label=page.title, icon=page.icon)
        
        # Tombol Logout Sidebar
        render_logout_button(cookie_manager)

    except Exception as e:
        st.error(f"Gagal memuat menu dari database: {e}")
        st.stop()

# =========================
# 5. JALANKAN HALAMAN
# =========================
pg.run()