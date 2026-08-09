# user_navbar.py
import streamlit as st
import base64
import os

def render_navbar(current_url_path=""):
    raw_nama = str(st.session_state.get('user_nama', 'User')).strip()
    foto_file = st.session_state.get('user_foto', None)
    role_id = st.session_state.get('role_id', 0)
    role_name = st.session_state.get('role', 'Role Tidak Diketahui') 
    
    words = raw_nama.split()
    if words:
        display_name = " ".join([w.capitalize() for w in words[:2]]) 
    else:
        display_name = "User"
    
    profile_title = "Profil Saya"
    profile_icon = "fa-regular fa-user"
    profile_url = "profile"
    has_profile_access = False

    if role_id != 0:
        try:
            conn = st.connection('mysql', type='sql')
            query_menu = """
                SELECT sm.title, sm.icon, sm.url 
                FROM tb_user_access_menu am
                JOIN tb_user_menu m ON am.menu_id = m.id
                JOIN tb_user_sub_menu sm ON m.id = sm.menu_id
                WHERE am.role_id = :role_id 
                  AND (sm.url LIKE '%profil%' OR sm.url = 'akun-profil')
                  AND sm.is_active = 1
                  AND m.is_banned = 0 
                  AND sm.is_banned = 0
                LIMIT 1
            """
            df_menu = conn.query(query_menu, params={"role_id": role_id})
            
            if not df_menu.empty:
                has_profile_access = True
                profile_title = str(df_menu.iloc[0]['title'])
                
                raw_url = str(df_menu.iloc[0]['url']).strip()
                profile_url = raw_url.replace("/", "-")
                
                db_icon = str(df_menu.iloc[0]['icon']).strip()
                if db_icon.startswith(":material/"):
                    profile_icon = "fa-regular fa-user"
                elif db_icon:
                    profile_icon = db_icon
        except Exception as e:
            print(f"Error Navbar Menu: {e}")

    img_src = ""
    if foto_file and str(foto_file).strip() != "" and str(foto_file).lower() != "none":
        foto_filename = str(foto_file).strip()
        path_1 = os.path.join(os.getcwd(), "assets", "images", "profile", foto_filename)
        current_dir = os.path.dirname(os.path.abspath(__file__)) 
        project_root = os.path.dirname(current_dir) 
        path_2 = os.path.join(project_root, "assets", "images", "profile", foto_filename)
        
        valid_path = None
        if os.path.exists(path_1):
            valid_path = path_1
        elif os.path.exists(path_2):
            valid_path = path_2
            
        if valid_path:
            try:
                ext = os.path.splitext(foto_filename)[1].lower()
                mime_type = "image/jpeg" if ext in ['.jpg', '.jpeg'] else "image/png"
                with open(valid_path, "rb") as img_file:
                    foto_b64 = base64.b64encode(img_file.read()).decode()
                img_src = f"data:{mime_type};base64,{foto_b64}"
            except Exception as e:
                print(f"Gagal convert foto: {e}")
            
    if not img_src:
        safe_name = display_name.replace(' ', '+')
        img_src = f"https://ui-avatars.com/api/?name={safe_name}&background=10b981&color=fff&bold=true"

    # ========================================================
    # NOTIF & PROFIL
    # ========================================================
    active_class = "active" if current_url_path == profile_url else ""

    profile_menu_html = ""
    if has_profile_access:
        profile_menu_html = f"""
            <a href="/{profile_url}" target="_self" class="dropdown-item {active_class}">
                <i class="{profile_icon}"></i> {profile_title}
            </a>
        """

    html = f"""
        <div class="top-navbar-container">
            <div class="navbar-left"></div>
            <div class="navbar-right">
                <div class="notif-dropdown" tabindex="0">
                    <div class="nav-icon-btn" style="margin-left: 5px;">
                        <i class="fa-regular fa-bell"></i>
                        <span class="nav-badge">3</span>
                    </div> 
                    <div class="notif-dropdown-content">
                        <div class="notif-header">
                            <span class="notif-title-header">Notifikasi</span>
                            <span class="notif-mark-read"><i class="fa-solid fa-check-double"></i> Tandai dibaca</span>
                        </div>
                    <div class="notif-list">
                        <a href="#" class="notif-item unread">
                            <div class="notif-icon-box success"><i class="fa-solid fa-check"></i></div>
                            <div class="notif-info">
                                <div class="notif-title">Sinkronisasi BPS Selesai</div>
                                <div class="notif-desc">Data produktivitas padi dan jagung Kab. Banyumas berhasil diperbarui.</div>
                                <div class="notif-time">5 mnt lalu</div>
                            </div>
                        </a>
                        <a href="#" class="notif-item unread">
                            <div class="notif-icon-box warning"><i class="fa-solid fa-triangle-exclamation"></i></div>
                            <div class="notif-info">
                                <div class="notif-title">Anomali Data Ditemukan</div>
                                <div class="notif-desc">Terdapat missing value pada entri panen kedelai Kecamatan Sumbang.</div>
                                <div class="notif-time">1 jam lalu</div>
                            </div>
                        </a>
                        <a href="#" class="notif-item">
                            <div class="notif-icon-box info"><i class="fa-solid fa-database"></i></div>
                            <div class="notif-info">
                                <div class="notif-title">Proses ETL Berhasil</div>
                                <div class="notif-desc">Transformasi dan load data ke data warehouse untuk bulan lalu telah selesai.</div>
                                <div class="notif-time">Kemarin</div>
                            </div>
                        </a>
                    </div>
                    <div class="notif-footer">
                        <a href="#">Lihat Semua Notifikasi</a>
                    </div>
                </div>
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
                        {profile_menu_html.strip()}
                        <a href="/?action=logout" target="_self" class="dropdown-item">
                            <i class="fa-solid fa-arrow-right-from-bracket"></i> Keluar
                        </a>
                    </div>
                </div>
            </div>
        </div>
    """
    st.markdown(html, unsafe_allow_html=True)