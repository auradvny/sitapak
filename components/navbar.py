# navbar.py
import base64
import os
import streamlit as st


@st.cache_data
def get_image_base64(img_path):
    with open(img_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode()


def _find_navbar_css_path():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.getcwd()

    candidates = [
        os.path.join(base_dir, "navbar.css"),
        os.path.join(root_dir, "navbar.css"),
        os.path.join(root_dir, "assets", "css", "navbar.css"),
        os.path.join(root_dir, "assets", "styles", "navbar.css"),
        os.path.join(root_dir, "assets", "style", "navbar.css"),
        os.path.join(root_dir, "css", "navbar.css"),
        os.path.join(root_dir, "styles", "navbar.css"),
        os.path.join(root_dir, "style", "navbar.css"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path

    ignored_dirs = {".git", ".venv", "venv", "__pycache__", "node_modules"}
    for search_root in (root_dir, base_dir):
        for dirpath, dirnames, filenames in os.walk(search_root):
            dirnames[:] = [d for d in dirnames if d not in ignored_dirs]
            if "navbar.css" in filenames:
                return os.path.join(dirpath, "navbar.css")

    return None


def _load_navbar_css():
    css_path = _find_navbar_css_path()
    if css_path:
        with open(css_path, "r", encoding="utf-8") as css_file:
            st.markdown(f"<style>{css_file.read()}</style>", unsafe_allow_html=True)
    else:
        st.warning("File navbar.css tidak ditemukan di dalam folder proyek.")


def _toggle_landing_drawer():
    st.session_state["landing_drawer_open"] = not st.session_state.get(
        "landing_drawer_open", False
    )


def _go_to_page(page_path):
    st.session_state["landing_drawer_open"] = False
    if "zonasi" in page_path:
        st.session_state["active_page"] = "zonasi"
    elif "prediksi" in page_path:
        st.session_state["active_page"] = "prediksi"
    else:
        st.session_state["active_page"] = "beranda"
    st.switch_page(page_path)


def show_navbar(current_path=None):
    if not current_path:
        try:
            current_path = st.context.url.path.lower()
        except Exception:
            current_path = ""
    else:
        current_path = str(current_path).lower()

    query_str = str(st.query_params).lower()

    # Deteksi halaman aktif 
    if "zonasi" in current_path or "zonasi" in query_str:
        active_page = "zonasi"
        st.session_state["active_page"] = "zonasi"
    elif "prediksi" in current_path or "prediksi" in query_str:
        active_page = "prediksi"
        st.session_state["active_page"] = "prediksi"
    elif current_path in ["/", ""] and not ("zonasi" in query_str or "prediksi" in query_str):
        if "active_page" not in st.session_state:
            active_page = "beranda"
            st.session_state["active_page"] = "beranda"
        else:
            active_page = st.session_state.get("active_page", "beranda")
    else:
        active_page = st.session_state.get("active_page", "beranda")

    if "landing_drawer_open" not in st.session_state:
        st.session_state["landing_drawer_open"] = False

    _load_navbar_css()

    logo_path = "assets/images/logo.png"
    if os.path.exists(logo_path):
        logo_base64 = get_image_base64(logo_path)
        logo_html = f'<img width="42" height="42" class="logo-img" src="data:image/png;base64,{logo_base64}" alt="Logo SITAPAK">'
    else:
        logo_html = '<svg width="42" height="42" class="logo-img" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#0f291e" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>'

    logo_with_circle = f'<div class="navbar-logo-circle">{logo_html}</div>'

    # Mobile bar & brand
    st.markdown(
        f"""
        <div class="landing-mobile-bar"></div>
        <div class="landing-mobile-brand">
            {logo_with_circle}
            <div class="navbar-brand-text">
                <span class="mobile-brand-title">SITAPAK</span>
                <span class="mobile-brand-subtitle">Kabupaten Banyumas</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    drawer_open = st.session_state["landing_drawer_open"]
    menu_icon = ":material/close:" if drawer_open else ":material/menu:"

    st.button(
        "",
        key="landing_menu_toggle",
        icon=menu_icon,
        on_click=_toggle_landing_drawer,
        type="secondary",
    )

    with st.container(key="landing_drawer"):
        drawer_state_class = (
            "landing-drawer-state-open"
            if drawer_open
            else "landing-drawer-state-closed"
        )
        st.markdown(f'<div class="{drawer_state_class}"></div>', unsafe_allow_html=True)

        st.markdown(
            f"""
            <div class="drawer-header-container">
                {logo_with_circle}
                <div class="navbar-brand-text">
                    <span class="drawer-brand-title">SITAPAK</span>
                    <span class="drawer-brand-subtitle">Kabupaten Banyumas</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button("Beranda", key="landing_drawer_beranda", use_container_width=True):
            _go_to_page("views/landing/beranda.py")
        if st.button("Zonasi", key="landing_drawer_zonasi", use_container_width=True):
            _go_to_page("views/landing/zonasi.py")
        if st.button("Prediksi", key="landing_drawer_prediksi", use_container_width=True):
            _go_to_page("views/landing/prediksi.py")

        st.markdown('<div class="drawer-divider"></div>', unsafe_allow_html=True)

        if st.button(
            "Login Admin",
            key="landing_drawer_login",
            icon=":material/account_circle:",
            type="primary",
            use_container_width=True,
        ):
            _go_to_page("auth/login.py")

    # Navbar Desktop
    col_logo, spacer1, col_m1, col_m2, col_m3, spacer2, col_login = st.columns(
        [1, 1, 1, 1, 1, 1, 1],
        vertical_alignment="center",
    )

    with col_logo:
        st.markdown(
            f"""
            <div class="navbar-logo-container" data-active-page="{active_page}">
                {logo_with_circle}
                <div class="navbar-brand-text">
                    <span class="logo-title">SITAPAK</span>
                    <span class="logo-subtitle">Kabupaten Banyumas</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with spacer1:
        st.empty()

    with col_m1:
        if st.button("Beranda", key="beranda", use_container_width=True):
            _go_to_page("views/landing/beranda.py")

    with col_m2:
        if st.button("Zonasi", key="zonasi", use_container_width=True):
            _go_to_page("views/landing/zonasi.py")

    with col_m3:
        if st.button("Prediksi", key="prediksi", use_container_width=True):
            _go_to_page("views/landing/prediksi.py")

    with spacer2:
        st.empty()

    with col_login:
        if st.button(
            "Login Admin",
            key="login",
            icon=":material/account_circle:",
            type="primary",
            use_container_width=True,
        ):
            _go_to_page("auth/login.py")


def render_navbar(current_path=None):
    return show_navbar(current_path)