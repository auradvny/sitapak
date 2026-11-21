# pengguna.py
import streamlit as st
import pandas as pd
import os
import re
import io
import math
import time
import base64
import bcrypt
from sqlalchemy import text
from datetime import datetime
from components.styles import load_pengguna_css

try:
    from st_keyup import st_keyup
except ImportError:
    st.error("Silakan install library st_keyup terlebih dahulu: pip install streamlit-keyup")

try:
    from fpdf import FPDF
except ImportError:
    FPDF = None
    st.error("Silakan install library fpdf terlebih dahulu: pip install fpdf")

# ==========================================
# HELPER FUNCTIONS
# ==========================================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(CURRENT_DIR))
EMAIL_REGEX = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
BULAN_INDO = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]

def get_b64_image(file_path):
    try:
        ext = os.path.splitext(file_path)[1].lower()
        mime_type = "image/jpeg" if ext in ['.jpg', '.jpeg'] else "image/png"
        with open(file_path, "rb") as img_file:
            foto_b64 = base64.b64encode(img_file.read()).decode()
        return f"data:{mime_type};base64,{foto_b64}"
    except Exception:
        return None

def get_user_avatar_src(foto, nama):
    img_src = ""
    if foto and str(foto).strip() != "" and str(foto).lower() != "none":
        foto_filename = str(foto).strip()
        path_1 = os.path.join(os.getcwd(), "assets", "images", "profile", foto_filename)
        path_2 = os.path.join(PROJECT_ROOT, "assets", "images", "profile", foto_filename)
        if os.path.exists(path_1):
            img_src = get_b64_image(path_1)
        elif os.path.exists(path_2):
            img_src = get_b64_image(path_2)

    if not img_src:
        default_1 = os.path.join(os.getcwd(), "assets", "images", "profile", "default.png")
        default_2 = os.path.join(PROJECT_ROOT, "assets", "images", "profile", "default.png")
        if os.path.exists(default_1):
            img_src = get_b64_image(default_1)
        elif os.path.exists(default_2):
            img_src = get_b64_image(default_2)

    if not img_src:
        safe_name = str(nama or "User").replace(" ", "+")
        img_src = f"https://ui-avatars.com/api/?name={safe_name}&background=10b981&color=fff&bold=true&size=200&rounded=true"
    return img_src

def format_tanggal_indo(val, with_time=True):
    if pd.isna(val) or val is None or str(val).strip() == "":
        return "-"
    try:
        dt = pd.to_datetime(val)
        tgl = f"{dt.day} {BULAN_INDO[dt.month - 1]} {dt.year}"
        if with_time:
            return f"{tgl}, {dt.strftime('%H:%M')} WIB"
        return tgl
    except Exception:
        return str(val)

def format_angka(angka, fallback="0"):
    if pd.isna(angka) or angka is None:
        return fallback
    try:
        return f"{int(angka):,}".replace(",", ".")
    except Exception:
        return fallback

def validasi_password_kuat(password):
    is_length_valid = len(password) >= 8
    has_upper = re.search(r'[A-Z]', password) is not None
    has_lower = re.search(r'[a-z]', password) is not None
    has_number_or_symbol = re.search(r'[0-9\W_]', password) is not None
    return is_length_valid and has_upper and has_lower and has_number_or_symbol

def get_role_options():
    """Mengambil daftar role aktif (is_banned = 0) dari tb_user_role."""
    try:
        conn = st.connection("mysql", type="sql")
        df_role = conn.query(
            "SELECT id, role FROM tb_user_role WHERE is_banned = 0 ORDER BY id ASC",
            ttl=0
        )
        if not df_role.empty:
            return {int(r['id']): str(r['role']) for _, r in df_role.iterrows()}
    except Exception:
        pass
    return {}

# ==========================================
# MODAL
# ==========================================
@st.dialog("Detail Data Pengguna", width="large")
def modal_detail(user_row, role_map):
    img_src = get_user_avatar_src(user_row.get('foto'), user_row.get('nama'))
    role_id = int(user_row['role_id']) if pd.notna(user_row.get('role_id')) else 0
    role_label = role_map.get(role_id, f"Role #{role_id}")
    is_active = int(user_row['is_active']) if pd.notna(user_row.get('is_active')) else 0

    status_badge = (
        '<span class="badge-active"><span class="material-symbols-rounded" style="font-size:14px;">check_circle</span> Aktif</span>'
        if is_active == 1 else
        '<span class="badge-inactive"><span class="material-symbols-rounded" style="font-size:14px;">cancel</span> Tidak Aktif</span>'
    )

    def fmt_val(v):
        if pd.isna(v) or v is None or str(v).strip() == "":
            return '<span class="detail-val empty">Belum diisi</span>'
        return f'<span class="detail-val">{str(v)}</span>'

    st.markdown(f"""
    <div class="detail-header-card">
        <img src="{img_src}" class="detail-avatar" alt="Foto Profil">
        <div class="detail-header-info">
            <div class="detail-name">{user_row.get('nama') or '-'}</div>
            <div class="detail-username">@{user_row.get('username') or '-'}</div>
            <div class="detail-badges">
                <span class="badge-role"><span class="material-symbols-rounded" style="font-size:14px;">shield</span> {role_label}</span>
                {status_badge}
            </div>
        </div>
    </div>

    <div class="detail-grid">
        <div class="detail-item">
            <span class="detail-label">Email</span>
            {fmt_val(user_row.get('email'))}
        </div>
        <div class="detail-item">
            <span class="detail-label">Nomor Telepon</span>
            {fmt_val(user_row.get('telp'))}
        </div>
        <div class="detail-item">
            <span class="detail-label">NIK</span>
            {fmt_val(user_row.get('nik'))}
        </div>
        <div class="detail-item">
            <span class="detail-label">NIP</span>
            {fmt_val(user_row.get('nip'))}
        </div>
        <div class="detail-item full-width">
            <span class="detail-label">Jabatan</span>
            {fmt_val(user_row.get('jabatan'))}
        </div>
        <div class="detail-item">
            <span class="detail-label">Tanggal Dibuat</span>
            <span class="detail-val">{format_tanggal_indo(user_row.get('created_at'))}</span>
        </div>
        <div class="detail-item">
            <span class="detail-label">Terakhir Diperbarui</span>
            <span class="detail-val">{format_tanggal_indo(user_row.get('updated_at'))}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("Tutup", use_container_width=True, icon=":material/close:"):
        st.rerun()


@st.dialog("Tambah Data Pengguna", width="large")
def modal_tambah(role_map):

    if not role_map:
        st.warning("Belum ada role aktif di tb_user_role (is_banned = 0).", icon=":material/warning:")
        if st.button("Tutup", use_container_width=True):
            st.rerun()
        return

    role_ids = list(role_map.keys())

    c1, c2 = st.columns(2)
    with c1:
        nama_baru = st.text_input("Nama Lengkap *", placeholder="Masukkan nama lengkap")
        email_baru = st.text_input("Email *", placeholder="contoh@banyumaskab.go.id")
        telp_baru = st.text_input("Nomor Telepon", placeholder="Contoh: 081234567890")
        nik_baru = st.text_input("NIK", max_chars=16, placeholder="16 digit angka (opsional)")
    with c2:
        username_baru = st.text_input("Username *", placeholder="Tanpa spasi")
        role_baru = st.selectbox("Role *", options=role_ids, format_func=lambda x: role_map[x])
        jabatan_baru = st.text_input("Jabatan", placeholder="Contoh: Staf Bidang Tanaman Pangan")
        nip_baru = st.text_input("NIP", max_chars=18, placeholder="18 digit angka (opsional)")

    cp1, cp2 = st.columns(2)
    with cp1:
        password_baru = st.text_input("Password *", type="password", placeholder="Minimal 8 karakter")
    with cp2:
        konfirm_baru = st.text_input("Konfirmasi Password *", type="password", placeholder="Ulangi password")

    st.markdown("""
    <div class="password-hint-box">
        <strong>Ketentuan Password:</strong> Minimal 8 karakter, mengandung huruf besar, huruf kecil, serta angka atau simbol.
    </div>
    """, unsafe_allow_html=True)

    status_baru = st.selectbox("Status Akun", options=[1, 0], format_func=lambda x: "Aktif" if x == 1 else "Tidak Aktif")
    uploaded_foto = st.file_uploader("Foto Profil (Opsional)", type=["jpg", "jpeg", "png"])

    pesan_notif = st.empty()

    b1, b2 = st.columns(2)
    with b1:
        if st.button("Simpan Data", use_container_width=True, type="primary", icon=":material/save:"):
            v_nama = nama_baru.strip()
            v_username = username_baru.strip()
            v_email = email_baru.strip()
            v_telp = telp_baru.strip()
            v_nik = nik_baru.strip()
            v_nip = nip_baru.strip()
            v_jabatan = jabatan_baru.strip()

            if not v_nama or not v_username or not v_email or not password_baru or not konfirm_baru:
                pesan_notif.error("Kolom bertanda (*) wajib diisi!", icon=":material/error:")
            elif " " in v_username:
                pesan_notif.error("Username tidak boleh mengandung spasi!", icon=":material/error:")
            elif not re.match(EMAIL_REGEX, v_email):
                pesan_notif.error("Format email tidak valid!", icon=":material/error:")
            elif v_telp and not v_telp.isdigit():
                pesan_notif.error("Nomor telepon harus berupa angka!", icon=":material/error:")
            elif v_nik and (not v_nik.isdigit() or len(v_nik) != 16):
                pesan_notif.error("NIK harus terdiri dari tepat 16 digit angka!", icon=":material/error:")
            elif v_nip and (not v_nip.isdigit() or len(v_nip) != 18):
                pesan_notif.error("NIP harus terdiri dari tepat 18 digit angka!", icon=":material/error:")
            elif password_baru != konfirm_baru:
                pesan_notif.error("Konfirmasi password tidak cocok!", icon=":material/error:")
            elif not validasi_password_kuat(password_baru):
                pesan_notif.error("Password belum memenuhi ketentuan keamanan!", icon=":material/error:")
            else:
                try:
                    conn = st.connection("mysql", type="sql")
                    with conn.session as s:
                        cek_duplikat = s.execute(
                            text("""
                                SELECT id, username, email, is_banned
                                FROM tb_user
                                WHERE LOWER(username) = LOWER(:username) OR LOWER(email) = LOWER(:email)
                                LIMIT 1
                            """),
                            {"username": v_username, "email": v_email}
                        ).fetchone()

                        if cek_duplikat and cek_duplikat[3] == 0:
                            if str(cek_duplikat[1]).lower() == v_username.lower():
                                pesan_notif.warning(f"Username '{v_username}' sudah terdaftar!", icon=":material/warning:")
                            else:
                                pesan_notif.warning(f"Email '{v_email}' sudah terdaftar!", icon=":material/warning:")
                        else:
                            hashed_pw = bcrypt.hashpw(password_baru.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

                            foto_filename = None
                            if uploaded_foto is not None:
                                ext = uploaded_foto.name.split(".")[-1].lower()
                                foto_filename = f"user_{int(time.time())}.{ext}"
                                target_dir = os.path.join(PROJECT_ROOT, "assets", "images", "profile")
                                os.makedirs(target_dir, exist_ok=True)
                                with open(os.path.join(target_dir, foto_filename), "wb") as f:
                                    f.write(uploaded_foto.getbuffer())

                            if cek_duplikat and cek_duplikat[3] == 1:
                                s.execute(
                                    text("""
                                        UPDATE tb_user
                                        SET role_id=:role_id, nama=:nama, username=:username, email=:email,
                                            password=:password, nik=:nik, nip=:nip, jabatan=:jabatan,
                                            foto=:foto, telp=:telp, is_active=:is_active,
                                            updated_at=NOW(), is_banned=0
                                        WHERE id=:id
                                    """),
                                    {
                                        "role_id": int(role_baru),
                                        "nama": v_nama,
                                        "username": v_username,
                                        "email": v_email,
                                        "password": hashed_pw,
                                        "nik": v_nik or None,
                                        "nip": v_nip or None,
                                        "jabatan": v_jabatan or None,
                                        "foto": foto_filename,
                                        "telp": v_telp or None,
                                        "is_active": int(status_baru),
                                        "id": int(cek_duplikat[0])
                                    }
                                )
                            else:
                                s.execute(
                                    text("""
                                        INSERT INTO tb_user
                                            (role_id, nama, username, email, password, nik, nip, jabatan, foto, telp, is_active, created_at, updated_at, is_banned)
                                        VALUES
                                            (:role_id, :nama, :username, :email, :password, :nik, :nip, :jabatan, :foto, :telp, :is_active, NOW(), NOW(), 0)
                                    """),
                                    {
                                        "role_id": int(role_baru),
                                        "nama": v_nama,
                                        "username": v_username,
                                        "email": v_email,
                                        "password": hashed_pw,
                                        "nik": v_nik or None,
                                        "nip": v_nip or None,
                                        "jabatan": v_jabatan or None,
                                        "foto": foto_filename,
                                        "telp": v_telp or None,
                                        "is_active": int(status_baru)
                                    }
                                )
                            s.commit()
                            st.session_state.notif_toast = {
                                "pesan": "Data pengguna berhasil ditambahkan!",
                                "icon": ":material/check_circle:"
                            }
                            st.rerun()
                except Exception as e:
                    error_str = str(e).lower()
                    if "duplicate" in error_str or "1062" in error_str:
                        pesan_notif.warning("Username atau email sudah terdaftar di database!", icon=":material/warning:")
                    else:
                        pesan_notif.error(f"Gagal menyimpan data: {e}", icon=":material/error:")
    with b2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()


@st.dialog("Edit Data Pengguna", width="large")
def modal_edit(user_row, role_map):

    if not role_map:
        st.warning("Belum ada role aktif di tb_user_role (is_banned = 0).", icon=":material/warning:")
        if st.button("Tutup", use_container_width=True):
            st.rerun()
        return
    
    id_user = int(user_row['id'])
    logged_in_id = st.session_state.get("user_id")
    is_self_edit = (logged_in_id is not None and int(logged_in_id) == id_user)
    role_ids = list(role_map.keys())
    cur_role = int(user_row['role_id']) if pd.notna(user_row.get('role_id')) and int(user_row['role_id']) in role_ids else role_ids[0]
    cur_status = int(user_row['is_active']) if pd.notna(user_row.get('is_active')) else 1

    c1, c2 = st.columns(2)
    with c1:
        nama_edit = st.text_input("Nama Lengkap *", value=str(user_row.get('nama') or ""), key=f"edit_nama_{id_user}")
        email_edit = st.text_input("Email *", value=str(user_row.get('email') or ""), key=f"edit_email_{id_user}")
        telp_edit = st.text_input("Nomor Telepon", value="" if pd.isna(user_row.get('telp')) else str(user_row.get('telp')), key=f"edit_telp_{id_user}")
        nik_edit = st.text_input("NIK", value="" if pd.isna(user_row.get('nik')) else str(user_row.get('nik')), max_chars=16, key=f"edit_nik_{id_user}")
    with c2:
        username_edit = st.text_input("Username *", value=str(user_row.get('username') or ""), key=f"edit_username_{id_user}")
        role_edit = st.selectbox("Role *", options=role_ids, index=role_ids.index(cur_role), format_func=lambda x: role_map[x], key=f"edit_role_{id_user}")
        jabatan_edit = st.text_input("Jabatan", value="" if pd.isna(user_row.get('jabatan')) else str(user_row.get('jabatan')), key=f"edit_jabatan_{id_user}")
        nip_edit = st.text_input("NIP", value="" if pd.isna(user_row.get('nip')) else str(user_row.get('nip')), max_chars=18, key=f"edit_nip_{id_user}")

    status_options = [1, 0]
    status_edit = st.selectbox(
        "Status Akun",
        options=status_options,
        index=status_options.index(cur_status) if cur_status in status_options else 0,
        format_func=lambda x: "Aktif" if x == 1 else "Tidak Aktif",
        key=f"edit_status_{id_user}",
        disabled=is_self_edit,
        help="Status akun sendiri yang sedang login tidak dapat dinonaktifkan." if is_self_edit else None
    )

    cp1, cp2 = st.columns(2)
    with cp1:
        pass_baru = st.text_input("Password Baru (Opsional)", type="password", placeholder="Kosongkan jika tidak diubah", key=f"edit_pass_{id_user}")
    with cp2:
        pass_konfirm = st.text_input("Konfirmasi Password Baru", type="password", placeholder="Ulangi password baru", key=f"edit_konfirm_{id_user}")

    uploaded_foto = st.file_uploader("Ganti Foto Profil (Opsional)", type=["jpg", "jpeg", "png"], key=f"edit_foto_{id_user}")

    pesan_notif = st.empty()

    b1, b2 = st.columns(2)
    with b1:
        if st.button("Update Data", use_container_width=True, type="primary", icon=":material/update:"):
            v_nama = nama_edit.strip()
            v_username = username_edit.strip()
            v_email = email_edit.strip()
            v_telp = telp_edit.strip()
            v_nik = nik_edit.strip()
            v_nip = nip_edit.strip()
            v_jabatan = jabatan_edit.strip()

            if not v_nama or not v_username or not v_email:
                pesan_notif.error("Nama Lengkap, Username, dan Email wajib diisi!", icon=":material/error:")
            elif " " in v_username:
                pesan_notif.error("Username tidak boleh mengandung spasi!", icon=":material/error:")
            elif not re.match(EMAIL_REGEX, v_email):
                pesan_notif.error("Format email tidak valid!", icon=":material/error:")
            elif v_telp and not v_telp.isdigit():
                pesan_notif.error("Nomor telepon harus berupa angka!", icon=":material/error:")
            elif v_nik and (not v_nik.isdigit() or len(v_nik) != 16):
                pesan_notif.error("NIK harus terdiri dari tepat 16 digit angka!", icon=":material/error:")
            elif v_nip and (not v_nip.isdigit() or len(v_nip) != 18):
                pesan_notif.error("NIP harus terdiri dari tepat 18 digit angka!", icon=":material/error:")
            elif pass_baru and pass_baru != pass_konfirm:
                pesan_notif.error("Konfirmasi password baru tidak cocok!", icon=":material/error:")
            elif pass_baru and not validasi_password_kuat(pass_baru):
                pesan_notif.error("Password baru belum memenuhi ketentuan keamanan (min. 8 karakter, huruf besar, huruf kecil, angka/simbol)!", icon=":material/error:")
            else:
                try:
                    conn = st.connection("mysql", type="sql")
                    with conn.session as s:
                        cek_duplikat = s.execute(
                            text("""
                                SELECT id, username, email
                                FROM tb_user
                                WHERE (LOWER(username) = LOWER(:username) OR LOWER(email) = LOWER(:email))
                                  AND id != :id
                                LIMIT 1
                            """),
                            {"username": v_username, "email": v_email, "id": id_user}
                        ).fetchone()

                        if cek_duplikat:
                            if str(cek_duplikat[1]).lower() == v_username.lower():
                                pesan_notif.warning(f"Username '{v_username}' sudah dipakai pengguna lain!", icon=":material/warning:")
                            else:
                                pesan_notif.warning(f"Email '{v_email}' sudah dipakai pengguna lain!", icon=":material/warning:")
                        else:
                            foto_update = user_row.get('foto') if pd.notna(user_row.get('foto')) else None
                            if uploaded_foto is not None:
                                ext = uploaded_foto.name.split(".")[-1].lower()
                                foto_update = f"user_{id_user}_{int(time.time())}.{ext}"
                                target_dir = os.path.join(PROJECT_ROOT, "assets", "images", "profile")
                                os.makedirs(target_dir, exist_ok=True)
                                with open(os.path.join(target_dir, foto_update), "wb") as f:
                                    f.write(uploaded_foto.getbuffer())

                            params = {
                                "role_id": int(role_edit),
                                "nama": v_nama,
                                "username": v_username,
                                "email": v_email,
                                "nik": v_nik or None,
                                "nip": v_nip or None,
                                "jabatan": v_jabatan or None,
                                "foto": foto_update,
                                "telp": v_telp or None,
                                "is_active": cur_status if is_self_edit else int(status_edit),
                                "id": id_user
                            }

                            if pass_baru:
                                params["password"] = bcrypt.hashpw(pass_baru.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
                                query_update = text("""
                                    UPDATE tb_user
                                    SET role_id=:role_id, nama=:nama, username=:username, email=:email,
                                        password=:password, nik=:nik, nip=:nip, jabatan=:jabatan,
                                        foto=:foto, telp=:telp, is_active=:is_active, updated_at=NOW()
                                    WHERE id=:id
                                """)
                            else:
                                query_update = text("""
                                    UPDATE tb_user
                                    SET role_id=:role_id, nama=:nama, username=:username, email=:email,
                                        nik=:nik, nip=:nip, jabatan=:jabatan, foto=:foto,
                                        telp=:telp, is_active=:is_active, updated_at=NOW()
                                    WHERE id=:id
                                """)

                            s.execute(query_update, params)
                            s.commit()

                            logged_in_id = st.session_state.get("user_id")
                            if logged_in_id is not None and int(logged_in_id) == id_user:
                                st.session_state["user_foto"] = foto_update or ""
                                st.session_state["role"] = role_map.get(int(role_edit), st.session_state.get("role", ""))
                                if "role_id" in st.session_state:
                                    st.session_state["role_id"] = int(role_edit)
                                if "nama" in st.session_state:
                                    st.session_state["nama"] = v_nama
                                if "user_nama" in st.session_state:
                                    st.session_state["user_nama"] = v_nama
                                if "username" in st.session_state:
                                    st.session_state["username"] = v_username

                            st.session_state.notif_toast = {
                                "pesan": "Data pengguna berhasil diperbarui!",
                                "icon": ":material/check_circle:"
                            }
                            st.rerun()
                except Exception as e:
                    error_str = str(e).lower()
                    if "duplicate" in error_str or "1062" in error_str:
                        pesan_notif.warning("Username atau email sudah digunakan oleh data lain!", icon=":material/warning:")
                    else:
                        pesan_notif.error(f"Gagal mengupdate data: {e}", icon=":material/error:")
    with b2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()


@st.dialog("Hapus Data Pengguna")
def modal_hapus(id_user, nama_user):
    st.markdown('<span class="modal-hapus-marker" style="display:none;"></span>', unsafe_allow_html=True)
    st.warning(f"Apakah Anda yakin ingin menghapus pengguna **{nama_user}**?")

    pesan_notif = st.empty()

    c1, c2 = st.columns(2)
    with c1:
        if st.button("Ya, Hapus", use_container_width=True, type="primary", icon=":material/delete:"):
            try:
                conn = st.connection("mysql", type="sql")
                with conn.session as s:
                    s.execute(
                        text("UPDATE tb_user SET is_banned=1, is_active=0, updated_at=NOW() WHERE id=:id"),
                        {"id": int(id_user)}
                    )
                    s.commit()
                st.session_state.notif_toast = {
                    "pesan": f"Pengguna {nama_user} berhasil dihapus!",
                    "icon": ":material/delete_sweep:"
                }
                st.rerun()
            except Exception as e:
                pesan_notif.error(f"Gagal menghapus data: {e}", icon=":material/error:")
    with c2:
        if st.button("Batal", use_container_width=True, icon=":material/cancel:"):
            st.rerun()

# ==========================================
# EXPORT EXCEL & PDF
# ==========================================
def generate_excel_pengguna(df_export_data, page_title_val, filter_teks=""):
    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    excel_buffer = io.BytesIO()

    with pd.ExcelWriter(excel_buffer, engine='xlsxwriter') as writer:
        offset = 1 if filter_teks != "" else 0
        df_export_data.to_excel(writer, index_label="No", startrow=3 + offset, sheet_name='Data')
        workbook = writer.book
        worksheet = writer.sheets['Data']

        title_format = workbook.add_format({'bold': True, 'font_size': 14})
        filter_format = workbook.add_format({'font_size': 11, 'color': '#0369a1', 'italic': True})
        date_format = workbook.add_format({'italic': True, 'font_size': 11, 'color': '#64748b'})
        header_format = workbook.add_format({'bold': True, 'border': 1, 'bg_color': '#f8fafc', 'align': 'center'})
        cell_format = workbook.add_format({'border': 1})

        worksheet.write('A1', f'DATA {page_title_val.upper()}', title_format)

        row_idx = 1
        if filter_teks:
            worksheet.write(row_idx, 0, filter_teks, filter_format)
            row_idx += 1

        worksheet.write(row_idx, 0, f'Tanggal Tarikan: {waktu_sekarang}', date_format)

        for col_num, value in enumerate(df_export_data.columns.insert(0, 'No')):
            worksheet.write(3 + offset, col_num, value, header_format)

        for row_num in range(len(df_export_data)):
            worksheet.write(row_num + 4 + offset, 0, df_export_data.index[row_num], cell_format)
            for col_idx in range(len(df_export_data.columns)):
                worksheet.write(row_num + 4 + offset, col_idx + 1, str(df_export_data.iloc[row_num, col_idx]), cell_format)

        col_widths = [6, 28, 18, 28, 16, 24, 16, 14]
        for idx, width in enumerate(col_widths[:len(df_export_data.columns) + 1]):
            worksheet.set_column(idx, idx, width)

    return excel_buffer.getvalue()


def generate_pdf_pengguna(df_export_data, page_title_val, filter_teks=""):
    if FPDF is None:
        return None

    waktu_sekarang = datetime.now().strftime("%d %B %Y, %H:%M WIB")

    class PDF(FPDF):
        def header(self):
            self.set_font('Arial', 'B', 14)
            self.set_text_color(15, 23, 42)
            self.cell(0, 8, f'DATA {page_title_val.upper()}', ln=1, align='L')

            if filter_teks:
                self.set_font('Arial', 'I', 10)
                self.set_text_color(3, 105, 161)
                self.cell(0, 6, filter_teks, ln=1, align='L')
                self.ln(1)

            self.set_font('Arial', 'I', 10)
            self.set_text_color(100, 116, 139)
            self.cell(0, 7, f'Tanggal Tarikan: {waktu_sekarang}', ln=1, align='L')
            self.ln(3)

    pdf = PDF(orientation='L')
    pdf.add_page()

    pdf.set_fill_color(248, 250, 252)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", 'B', 9)

    widths = [12, 55, 35, 62, 32, 48, 33]
    headers = ['No', 'Nama Lengkap', 'Username', 'Email', 'Role', 'Jabatan', 'Status']
    for w, h in zip(widths, headers):
        pdf.cell(w, 8, h, border=1, fill=True, align='C')
    pdf.ln()

    pdf.set_font("Arial", size=9)
    for i in range(len(df_export_data)):
        pdf.cell(widths[0], 8, str(df_export_data.index[i]), border=1, align='C')
        pdf.cell(widths[1], 8, str(df_export_data.iloc[i]['Nama Lengkap'])[:30], border=1)
        pdf.cell(widths[2], 8, str(df_export_data.iloc[i]['Username'])[:20], border=1)
        pdf.cell(widths[3], 8, str(df_export_data.iloc[i]['Email'])[:35], border=1)
        pdf.cell(widths[4], 8, str(df_export_data.iloc[i]['Role'])[:18], border=1, align='C')
        pdf.cell(widths[5], 8, str(df_export_data.iloc[i]['Jabatan'])[:26], border=1)
        pdf.cell(widths[6], 8, str(df_export_data.iloc[i]['Status'])[:15], border=1, align='C')
        pdf.ln()

    pdf_out = pdf.output(dest='S')
    return pdf_out.encode('latin-1') if isinstance(pdf_out, str) else bytes(pdf_out)

# ==========================================
# CSS
# ==========================================
load_pengguna_css()

# ==========================================
# BREADCRUMB & WELCOME BANNER SECTION
# ==========================================
current_filepath = os.path.abspath(__file__)

if "views" in current_filepath:
    relative_path = current_filepath.split(f"views{os.sep}")[-1].replace('.py', '')
    url_db_slash = relative_path.replace("\\", "/")
    url_db_dash = relative_path.replace("\\", "-").replace("/", "-")
else:
    url_db_slash = os.path.basename(__file__).replace('.py', '')
    url_db_dash = url_db_slash

menu_category = "Manajemen User"
page_title = "Pengguna"
page_icon = ":material/manage_accounts:"

try:
    conn = st.connection("mysql", type="sql")
    query_bc = text("""
        SELECT m.menu, sm.title, sm.icon
        FROM tb_user_sub_menu sm
        JOIN tb_user_menu m ON sm.menu_id = m.id
        WHERE (sm.url = :url1 OR sm.url = :url2 OR sm.url = :url3 OR sm.url = :url4)
          AND sm.is_active = 1
          AND sm.is_banned = 0
          AND m.is_banned = 0
        LIMIT 1
    """)
    with conn.session as s:
        result = s.execute(query_bc, {
            "url1": url_db_slash,
            "url2": url_db_dash,
            "url3": os.path.basename(__file__).replace('.py', ''),
            "url4": f"views/{url_db_slash}.py"
        }).fetchone()
        if result:
            menu_category = result[0]
            page_title = result[1]
            page_icon = result[2]
except Exception:
    pass

if page_icon and str(page_icon).strip() != "":
    icon_clean = str(page_icon).replace(":material/", "").replace(":", "").strip()
    logo_html = f'<span class="material-symbols-rounded banner-icon">{icon_clean}</span>'
else:
    logo_html = '<span class="material-symbols-rounded banner-icon">manage_accounts</span>'

st.markdown(f"""
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0" rel="stylesheet" />

<div class="breadcrumb-container">
    <span class="bc-menu">{menu_category.title()}</span>
    <span class="bc-separator"><i class="fa-solid fa-chevron-right"></i></span>
    <span class="bc-submenu">{page_title}</span>
</div>

<div class="welcome-banner">
    <div class="welcome-logo-container">
        {logo_html}
    </div>
    <div class="welcome-text">
        <div class="welcome-title">{page_title}</div>
        <div class="welcome-subtitle">Kelola akun dan status keaktifan pengguna pada sistem.</div>
    </div>
</div>
""", unsafe_allow_html=True)

if "notif_toast" in st.session_state:
    st.toast(st.session_state.notif_toast["pesan"], icon=st.session_state.notif_toast["icon"])
    del st.session_state.notif_toast

# ==========================================
# DATABASE
# ==========================================
role_map = get_role_options()
current_user_id = st.session_state.get("user_id", None)

total_pengguna = 0
total_aktif = 0
total_nonaktif = 0
total_role = 0
df_pengguna = pd.DataFrame()

try:
    conn = st.connection("mysql", type="sql")

    query_stats = """
        SELECT
            COUNT(u.id) AS total_pengguna,
            SUM(CASE WHEN u.is_active = 1 THEN 1 ELSE 0 END) AS total_aktif,
            SUM(CASE WHEN u.is_active = 0 THEN 1 ELSE 0 END) AS total_nonaktif
        FROM tb_user u
        INNER JOIN tb_user_role r ON u.role_id = r.id
        WHERE u.is_banned = 0 AND r.is_banned = 0
    """
    df_stats = conn.query(query_stats, ttl=0)

    if not df_stats.empty:
        total_pengguna = int(df_stats.iloc[0]['total_pengguna']) if pd.notna(df_stats.iloc[0]['total_pengguna']) else 0
        total_aktif = int(df_stats.iloc[0]['total_aktif']) if pd.notna(df_stats.iloc[0]['total_aktif']) else 0
        total_nonaktif = int(df_stats.iloc[0]['total_nonaktif']) if pd.notna(df_stats.iloc[0]['total_nonaktif']) else 0

    query_role_stats = """
        SELECT COUNT(id) AS total_role
        FROM tb_user_role
        WHERE is_banned = 0
    """
    df_role_stats = conn.query(query_role_stats, ttl=0)

    if not df_role_stats.empty:
        total_role = int(df_role_stats.iloc[0]['total_role']) if pd.notna(df_role_stats.iloc[0]['total_role']) else 0

    query_table = """
        SELECT u.id, u.role_id, r.role AS role_nama, u.nama, u.username, u.email,
               u.nik, u.nip, u.jabatan, u.foto, u.telp,
               u.is_active, u.created_at, u.updated_at
        FROM tb_user u
        INNER JOIN tb_user_role r ON u.role_id = r.id
        WHERE u.is_banned = 0 AND r.is_banned = 0
    """
    df_pengguna = conn.query(query_table, ttl=0)

except Exception as e:
    st.error(f"Terjadi kesalahan koneksi/query: {e}")

# ==========================================
# TAMPILAN STATISTIK
# ==========================================
st.markdown(f"""
<div class="stats-container">
    <div class="stat-card card-green">
        <div class="stat-icon icon-total"><i class="fa-solid fa-users"></i></div>
        <div class="stat-info"><span class="stat-title">Total Pengguna</span>
            <div class="stat-value-group"><span class="stat-value">{format_angka(total_pengguna)}</span><span class="stat-unit">Akun</span></div>
        </div>
    </div>
    <div class="stat-card card-blue">
        <div class="stat-icon icon-aktif"><i class="fa-solid fa-user-check"></i></div>
        <div class="stat-info"><span class="stat-title">Pengguna Aktif</span>
            <div class="stat-value-group"><span class="stat-value">{format_angka(total_aktif)}</span><span class="stat-unit">Akun</span></div>
        </div>
    </div>
    <div class="stat-card card-orange">
        <div class="stat-icon icon-nonakt"><i class="fa-solid fa-user-xmark"></i></div>
        <div class="stat-info"><span class="stat-title">Tidak Aktif</span>
            <div class="stat-value-group"><span class="stat-value">{format_angka(total_nonaktif)}</span><span class="stat-unit">Akun</span></div>
        </div>
    </div>
    <div class="stat-card card-purple">
        <div class="stat-icon icon-role"><i class="fa-solid fa-user-shield"></i></div>
        <div class="stat-info"><span class="stat-title">Total Role</span>
            <div class="stat-value-group"><span class="stat-value">{format_angka(total_role)}</span><span class="stat-unit">Peran</span></div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# CARD TABEL & TOOLBAR
# ==========================================
with st.container():
    st.markdown('<div class="unified-card-marker"></div>', unsafe_allow_html=True)

    c_search, c_sort, c_spacer, c_add, c_exp = st.columns([2.5, 1.5, 0.8, 1.2, 1.2], vertical_alignment="bottom")

    with c_search:
        try:
            search_query = st_keyup("", placeholder="Cari nama atau email...", label_visibility="collapsed", key="search_pengguna")
        except NameError:
            search_query = st.text_input("", placeholder="Cari nama atau email... (Tekan Enter)", label_visibility="collapsed", key="search_pengguna")

    with c_sort:
        sort_mode = st.selectbox(
            "Urutkan",
            ["Nama (A-Z)", "Nama (Z-A)", "Email (A-Z)", "Terbaru", "Status Aktif"],
            label_visibility="collapsed"
        )

    df_filtered = df_pengguna.copy()
    if not df_filtered.empty:
        if sort_mode == "Nama (A-Z)":
            df_filtered = df_filtered.sort_values('nama', ascending=True, key=lambda col: col.fillna('').astype(str).str.lower())
        elif sort_mode == "Nama (Z-A)":
            df_filtered = df_filtered.sort_values('nama', ascending=False, key=lambda col: col.fillna('').astype(str).str.lower())
        elif sort_mode == "Email (A-Z)":
            df_filtered = df_filtered.sort_values('email', ascending=True, key=lambda col: col.fillna('').astype(str).str.lower())
        elif sort_mode == "Terbaru":
            df_filtered = df_filtered.sort_values('created_at', ascending=False, na_position='last')
        elif sort_mode == "Status Aktif":
            df_filtered = df_filtered.sort_values(
                by=['is_active', 'nama'],
                ascending=[False, True],
                key=lambda col: col.fillna('').astype(str).str.lower() if col.name == 'nama' else col
            )

    if search_query and not df_filtered.empty:
        mask = (
            df_filtered['nama'].fillna('').str.contains(search_query, case=False, na=False) |
            df_filtered['email'].fillna('').str.contains(search_query, case=False, na=False) |
            df_filtered['username'].fillna('').str.contains(search_query, case=False, na=False)
        )
        df_filtered = df_filtered[mask]

    with c_spacer:
        st.markdown('<span class="spacer-marker"></span>', unsafe_allow_html=True)

    with c_add:
        st.markdown('<span class="btn-tambah-marker"></span>', unsafe_allow_html=True)
        if st.button("Tambah", use_container_width=True, type="primary", icon=":material/add:"):
            modal_tambah(role_map)

    with c_exp:
        st.markdown('<span class="btn-export-marker"></span>', unsafe_allow_html=True)
        if not df_filtered.empty:
            with st.popover("Export", icon=":material/download:", use_container_width=True):
                st.markdown("<div style='font-size: 13px; font-weight: 600; color: #475569; margin-bottom: 8px;'>Pilih Format:</div>", unsafe_allow_html=True)

                df_export = pd.DataFrame({
                    'Nama Lengkap': df_filtered['nama'].fillna('-'),
                    'Username': df_filtered['username'].fillna('-'),
                    'Email': df_filtered['email'].fillna('-'),
                    'Role': df_filtered['role_id'].apply(lambda r: role_map.get(int(r), f"Role #{r}") if pd.notna(r) else '-'),
                    'Jabatan': df_filtered['jabatan'].fillna('-'),
                    'Telepon': df_filtered['telp'].fillna('-'),
                    'Status': df_filtered['is_active'].apply(lambda x: 'Aktif' if x == 1 else 'Tidak Aktif')
                })
                df_export.index = range(1, len(df_export) + 1)

                filter_teks = f"(Menampilkan hasil pencarian untuk '{search_query}')" if search_query else ""

                excel_data = generate_excel_pengguna(df_export, page_title, filter_teks)
                st.download_button(
                    label="Excel (.xlsx)",
                    icon=":material/table:",
                    data=excel_data,
                    file_name="Data_Pengguna.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )

                pdf_data = generate_pdf_pengguna(df_export, page_title, filter_teks)
                if pdf_data:
                    st.download_button(
                        label="PDF (.pdf)",
                        icon=":material/picture_as_pdf:",
                        data=pdf_data,
                        file_name="Data_Pengguna.pdf",
                        mime="application/pdf",
                        use_container_width=True
                    )
                else:
                    st.caption("PDF gagal dimuat (Library FPDF belum diinstal).")
        else:
            st.button("Export", disabled=True, use_container_width=True, icon=":material/download:")

    # --- PAGINATION ---
    pageSize = 10
    total_data_tampil = len(df_filtered)

    if total_data_tampil > 0:
        total_pages = math.ceil(total_data_tampil / pageSize)

        if "page_pengguna" not in st.session_state:
            st.session_state.page_pengguna = 1

        if st.session_state.page_pengguna > total_pages:
            st.session_state.page_pengguna = 1

        start_idx = (st.session_state.page_pengguna - 1) * pageSize
        end_idx = min(start_idx + pageSize, total_data_tampil)

        df_paged = df_filtered.reset_index(drop=True).iloc[start_idx:end_idx]
        nomor_urut = start_idx + 1
    else:
        df_paged = pd.DataFrame()
        total_pages = 1
        nomor_urut = 1

    # ==========================================
    # STRUKTUR TABEL
    # ==========================================
    if "expanded_row_pengguna" not in st.session_state:
        st.session_state.expanded_row_pengguna = None

    with st.container():
        st.markdown('<span class="table-wrapper-marker" style="display:none;"></span>', unsafe_allow_html=True)

        # --- HEADER TABEL ---
        hc1, hc2, hc3, hc4 = st.columns([0.35, 2.1, 2.0, 1.95])

        hc1.markdown("<div class='header-text center table-header-marker'>No.</div>", unsafe_allow_html=True)
        hc2.markdown("<div class='header-text'>Nama Lengkap</div>", unsafe_allow_html=True)
        hc3.markdown("<div class='header-text'>Email</div>", unsafe_allow_html=True)
        hc4.markdown("<div class='header-text center'>Aksi</div>", unsafe_allow_html=True)

        # --- ISI TABEL ---
        if not df_paged.empty:
            jumlah_baris = len(df_paged)
            iterasi = 0

            for _, row in df_paged.iterrows():
                row_id = int(row['id'])
                is_expanded = (st.session_state.expanded_row_pengguna == row_id)
                is_self = (current_user_id is not None and int(current_user_id) == row_id)

                c1, c2, c3, c4 = st.columns([0.35, 2.1, 2.0, 1.95])

                kelas_akhir = "baris-terakhir" if iterasi == (jumlah_baris - 1) else ""
                kelas_expanded = "row-expanded" if is_expanded else ""

                nama_tampil = "-" if pd.isna(row['nama']) or str(row['nama']).strip() == "" else str(row['nama'])
                email_tampil = "-" if pd.isna(row['email']) or str(row['email']).strip() == "" else str(row['email'])

                c1.markdown(f"<div class='row-text center table-row-marker {kelas_akhir} {kelas_expanded}'>{nomor_urut}</div>", unsafe_allow_html=True)
                c2.markdown(f"<div class='row-text bold' title='{nama_tampil}'>{nama_tampil}</div>", unsafe_allow_html=True)
                c3.markdown(f"<div class='row-text' title='{email_tampil}'>{email_tampil}</div>", unsafe_allow_html=True)

                with c4:
                    b1, b2, b3, b4 = st.columns([1, 1, 1, 1])
                    with b1:
                        st.markdown('<span class="btn-detail-marker-desktop" style="display:none;"></span>', unsafe_allow_html=True)
                        if st.button("Detail", icon=":material/visibility:", key=f"det_d_{row_id}", help="Lihat Detail Pengguna"):
                            modal_detail(row, role_map)
                    with b2:
                        st.markdown('<span class="btn-edit-marker-desktop" style="display:none;"></span>', unsafe_allow_html=True)
                        if st.button("Edit", icon=":material/edit:", key=f"edit_d_{row_id}", help="Edit Data Pengguna"):
                            modal_edit(row, role_map)
                    with b3:
                        st.markdown('<span class="btn-delete-marker-desktop" style="display:none;"></span>', unsafe_allow_html=True)
                        if st.button(
                            "Hapus",
                            icon=":material/delete:",
                            key=f"del_d_{row_id}",
                            help="Tidak dapat menghapus akun sendiri" if is_self else "Hapus Data Pengguna",
                            disabled=is_self
                        ):
                            modal_hapus(row_id, row['nama'])
                    with b4:
                        st.markdown('<span class="btn-expand-marker" style="display:none;"></span>', unsafe_allow_html=True)
                        icon_arah = ":material/keyboard_arrow_up:" if is_expanded else ":material/keyboard_arrow_down:"
                        if st.button("", icon=icon_arah, key=f"exp_u_{row_id}"):
                            st.session_state.expanded_row_pengguna = None if is_expanded else row_id
                            st.rerun()

                if is_expanded:
                    with st.container():
                        kelas_panel = " panel-terakhir" if iterasi == (jumlah_baris - 1) else ""
                        st.markdown(f'<span class="mobile-action-marker{kelas_panel}" style="display:none;"></span>', unsafe_allow_html=True)

                        m1, m2, m3 = st.columns(3)
                        with m1:
                            st.markdown('<span class="btn-detail-marker-mobile" style="display:none;"></span>', unsafe_allow_html=True)
                            if st.button("Detail", icon=":material/visibility:", key=f"det_m_{row_id}"):
                                modal_detail(row, role_map)
                        with m2:
                            st.markdown('<span class="btn-edit-marker-mobile" style="display:none;"></span>', unsafe_allow_html=True)
                            if st.button("Edit", icon=":material/edit:", key=f"edit_m_{row_id}"):
                                modal_edit(row, role_map)
                        with m3:
                            st.markdown('<span class="btn-delete-marker-mobile" style="display:none;"></span>', unsafe_allow_html=True)
                            if st.button("Hapus", icon=":material/delete:", key=f"del_m_{row_id}", disabled=is_self):
                                modal_hapus(row_id, row['nama'])

                iterasi += 1
                nomor_urut += 1
        else:
            st.markdown("<div style='padding: 20px; text-align: center; color: #64748b;'>", unsafe_allow_html=True)
            if search_query:
                st.info(f'Tidak ada data pengguna yang mengandung kata "{search_query}"')
            else:
                st.info('Belum ada data pengguna aktif.')
            st.markdown("</div>", unsafe_allow_html=True)

    # --- FOOTER & PAGINATION ---
    col_info, col_pag = st.columns([1, 1], vertical_alignment="center")

    with col_info:
        if total_data_tampil > 0:
            st.markdown(f'<div class="footer-info-text">Menampilkan {start_idx + 1} - {end_idx} dari {total_data_tampil} data</div>', unsafe_allow_html=True)

    with col_pag:
        if total_pages > 1:
            st.markdown('<span class="pagination-marker" style="display:none;"></span>', unsafe_allow_html=True)

            max_visible = 3
            if total_pages <= max_visible:
                start_page = 1
                end_page = total_pages
            else:
                if st.session_state.page_pengguna <= 2:
                    start_page = 1
                    end_page = 3
                elif st.session_state.page_pengguna >= total_pages - 1:
                    start_page = total_pages - 2
                    end_page = total_pages
                else:
                    start_page = st.session_state.page_pengguna - 1
                    end_page = st.session_state.page_pengguna + 1

            visible_pages = list(range(start_page, end_page + 1))
            p_cols = st.columns(len(visible_pages) + 2)

            with p_cols[0]:
                if st.button("", icon=":material/chevron_left:", key="prev_page_u", disabled=(st.session_state.page_pengguna == 1)):
                    st.session_state.page_pengguna -= 1
                    st.rerun()

            for idx, i in enumerate(visible_pages):
                with p_cols[idx + 1]:
                    btn_type = "primary" if (i == st.session_state.page_pengguna) else "secondary"
                    if st.button(str(i), key=f"page_u_{i}", type=btn_type):
                        st.session_state.page_pengguna = i
                        st.rerun()

            with p_cols[-1]:
                if st.button("", icon=":material/chevron_right:", key="next_page_u", disabled=(st.session_state.page_pengguna == total_pages)):
                    st.session_state.page_pengguna += 1
                    st.rerun()