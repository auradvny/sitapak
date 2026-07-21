# components/navbar_login.py
import streamlit as st
import base64
import os

def render_navbar():
    nama_lengkap = st.session_state.get('user_nama', 'User')
    foto_path = st.session_state.get('user_foto', None)
    
    role_id = st.session_state.get('role_id', 0)
    role_name = "Role Tidak Diketahui" 
    
    # Variabel default untuk sub-menu profile
    profile_title = "My Profile"
    profile_icon = "fa-regular fa-user"
    has_profile_access = False

    if role_id != 0:
        try:
            conn = st.connection('mysql', type='sql')
            
            # 1. Query untuk mengambil nama Role
            query_role = "SELECT role FROM tb_user_role WHERE id = :role_id"
            df_role = conn.query(query_role, params={"role_id": role_id})
            if not df_role.empty:
                role_name = str(df_role.iloc[0]['role'])
            
            # 2. Query untuk memvalidasi akses menu "profile" dan mengambil title & icon sub-menu
            query_menu = """
                SELECT sm.title, sm.icon 
                FROM tb_user_access_menu am
                JOIN tb_user_menu m ON am.menu_id = m.id
                JOIN tb_user_sub_menu sm ON m.id = sm.menu_id
                WHERE am.role_id = :role_id AND m.menu = 'profile'
                LIMIT 1
            """
            df_menu = conn.query(query_menu, params={"role_id": role_id})
            
            if not df_menu.empty:
                has_profile_access = True
                profile_title = str(df_menu.iloc[0]['title'])
                profile_icon = str(df_menu.iloc[0]['icon'])
                
        except Exception as e:
            role_name = st.session_state.get('role', 'Error Koneksi')

    name_parts = nama_lengkap.split()
    display_name = " ".join(name_parts[:2]) if name_parts else "User"

    if foto_path and os.path.exists(foto_path):
        with open(foto_path, "rb") as img_file:
            foto_b64 = base64.b64encode(img_file.read()).decode()
        img_src = f"data:image/png;base64,{foto_b64}"
    else:
        safe_name = display_name.replace(' ', '+')
        img_src = f"https://ui-avatars.com/api/?name={safe_name}&background=10b981&color=fff&bold=true"

    # Susun menu profil HTML jika ada akses
    profile_menu_html = ""
    if has_profile_access:
        # Link 'href' disesuaikan dengan nama file/path halaman profil Anda
        profile_menu_html = f"""
        <a href="profile" target="_self" class="dropdown-item">
            <i class="{profile_icon}"></i> {profile_title}
        </a>
        <div class="dropdown-divider"></div>
        """

    # HTML navbar dengan struktur Dropdown
    # HTML navbar dengan struktur Dropdown
    html = f"""
            <div class="top-navbar-container">
                <div class="navbar-left"></div>
                <div class="navbar-right">
                    <div class="nav-icon-btn" style="margin-left: 15px;">
                        <i class="fa-regular fa-bell"></i>
                        <span class="nav-badge">3</span>
                    </div>  
                    <div class="nav-divider"></div>
                    <div class="profile-dropdown" tabindex="0">
                        <div class="nav-profile">
                            <img src="{img_src}" alt="Profile" class="profile-img">
                            <div class="profile-info">
                                <div class="profile-name">{display_name}</div>
                                <div class="profile-role">{role_name}</div>
                            </div>
                            <i class="fa-solid fa-chevron-down chevron-icon" style="color: #64748b; font-size: 12px; margin-left: 5px;"></i>
                        </div>
                        <div class="profile-dropdown-content">
                            {profile_menu_html}
                            <a href="/?action=logout" target="_self" class="dropdown-item text-red">
                                <i class="fa-solid fa-arrow-right-from-bracket"></i> Keluar
                            </a>
                        </div>
                    </div>
                </div>
            </div>
        """
    st.markdown(html, unsafe_allow_html=True)