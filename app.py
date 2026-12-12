from datetime import datetime
import io
import base64
import urllib.parse
import csv

import firebase_admin
from firebase_admin import credentials, firestore
import streamlit as st

try:
    from assets_data import FOTO, HERO, LOGO
except Exception:
    FOTO, HERO, LOGO = {}, "", ""


# ==========================================
# DEFAULT TAMPILAN
# ==========================================
DEFAULT_TAMPILAN = {
    "nama_usaha": "Rumah Masak Padang",
    "tagline": "Lezatnya Masakan Minang di Rumah Anda",
    "telepon": "0812 3456 7890",
    "wa_number": "6281234567890",
    "alamat": "Jl. Melati No. 123, Padang",
    "jam_buka": "Buka Setiap Hari 08.00 – 21.00 WIB",
    "instagram_url": "",
    "facebook_url": "",
    "youtube_url": "",
    "hero_foto": "",
    "qris_image_url": "",
}

DEFAULT_MENU = [
    ("Rendang Daging", 20000, "Lauk Satuan"),
    ("Dendeng Balado", 18000, "Lauk Satuan"),
    ("Ayam Bakar", 18000, "Lauk Satuan"),
    ("Gulai Tunjang", 20000, "Lauk Satuan"),
    ("Telur Balado", 8000, "Lauk Satuan"),
    ("Telur Dadar", 8000, "Lauk Satuan"),
    ("Nasi + Rendang Daging", 25000, "Paket Nasi"),
    ("Nasi + Ayam Bakar", 23000, "Paket Nasi"),
    ("Nasi + Gulai Tunjang", 27000, "Paket Nasi"),
    ("Nasi + Telur Dadar", 15000, "Paket Nasi"),
    ("Teh Talua", 12000, "Minuman"),
    ("Es Teh", 5000, "Minuman"),
    ("Teh Hangat", 4000, "Minuman"),
]

STATUS_PESANAN = {
    "menunggu": ("Menunggu", "amber"),
    "diproses": ("Diproses", "blue"),
    "selesai": ("Selesai", "green"),
    "dibatalkan": ("Dibatalkan", "gray"),
}
STATUS_BAYAR = {
    "belum_bayar": ("Belum Bayar", "red"),
    "lunas": ("Lunas", "green"),
}

QUICK_REPLIES = [
    ("Pesanan diterima", "Pesanan diterima dan sedang disiapkan dapur (±10 menit)."),
    ("Kuah & sambal dipisah", "Kuah gulai dan sambal hijau sudah kami pisahkan sesuai catatan."),
    ("Pembayaran lunas", "Pembayaran terkonfirmasi lunas, terima kasih!"),
    ("Lauk habis", "Mohon maaf, salah satu lauk habis. Mau diganti lauk lain?"),
]

QUICK_REPLIES_BUYER = [
    ("⏳ Berapa lama lagi?", "Kira-kira berapa lama lagi ya pesanan saya?"),
    ("✅ Sudah bayar QRIS", "Saya sudah bayar via QRIS, mohon dicek."),
    ("🌶️ Tambah sambal", "Bisa tambah sambal hijau lagi?"),
    ("🍽️ Pesanan siap?", "Apakah pesanan saya sudah siap?"),
]

st.set_page_config(
    page_title="Rumah Masak Padang",
    page_icon="🍛",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# ==========================================
# HELPER
# ==========================================
def escape_html(text) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def rupiah(n) -> str:
    try:
        return "Rp " + f"{int(n):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "Rp 0"


def _split_brand(name: str) -> str:
    parts = (name or "").split(maxsplit=1)
    if len(parts) == 2:
        return f"{escape_html(parts[0])}<br>{escape_html(parts[1])}"
    return escape_html(name)


def make_fallback_svg(nama: str, kategori: str) -> str:
    safe_n = escape_html(nama[:24])
    safe_k = escape_html(kategori[:20])
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="600" height="400" viewBox="0 0 600 400">
    <rect width="600" height="400" fill="#f3e4d0"/>
    <circle cx="300" cy="150" r="82" fill="#a01812" opacity="0.14"/>
    <text x="300" y="164" text-anchor="middle" fill="#a01812" font-family="Georgia, serif" font-size="52" font-weight="bold">RM</text>
    <text x="300" y="262" text-anchor="middle" fill="#24130d" font-family="Georgia, serif" font-size="28" font-weight="bold">{safe_n}</text>
    <text x="300" y="298" text-anchor="middle" fill="#7a5a48" font-family="Arial, sans-serif" font-size="18">{safe_k}</text>
  </svg>"""
    return f"data:image/svg+xml;utf8,{urllib.parse.quote(svg)}"


ATURAN_FOTO = [
    (("nasi", "rendang"), "nasi_rendang"),
    (("nasi", "tunjang"), "nasi_tunjang"),
    (("nasi", "ayam"), "nasi_ayam"),
    (("nasi", "telur"), "nasi_dadar"),
    (("nasi", "telor"), "nasi_dadar"),
    (("nasi", "dadar"), "nasi_dadar"),
    (("rendang",), "rendang"),
    (("dendeng",), "dendeng"),
    (("tunjang",), "tunjang"),
    (("talua",), "teh_talua"),
    (("es", "teh"), "es_teh"),
    (("teh",), "teh_hangat"),
    (("balado", "telur"), "telur_balado"),
    (("balado", "telor"), "telur_balado"),
    (("dadar",), "telur_dadar"),
    (("telur",), "telur_dadar"),
    (("telor",), "telur_dadar"),
    (("ayam", "gulai"), "ayam_gulai"),
    (("ayam",), "ayam_bakar"),
    (("paru",), "paru"),
    (("nangka",), "nangka"),
    (("ikan",), "ikan"),
]


def foto_key(nama: str) -> str:
    n = (nama or "").lower()
    kata_nama = set(n.replace("+", " ").split())
    for kata_wajib, kunci in ATURAN_FOTO:
        if all(k in kata_nama or (len(k) > 3 and k in n) for k in kata_wajib):
            return kunci
    return ""


URUTAN_MENU = [foto_key(n) for n, _, _ in DEFAULT_MENU]


def urutan(m: dict):
    k = foto_key(m.get("nama", ""))
    idx = URUTAN_MENU.index(k) if k in URUTAN_MENU else 50
    return (idx, m.get("nama", ""))


def foto_bawaan(nama: str) -> str:
    return FOTO.get(foto_key(nama), "")


def resolve_photo(data: dict) -> str:
    url = (data.get("foto_url") or "").strip()
    if url.startswith(("http://", "https://", "data:image/")) and "unsplash.com" not in url:
        return url
    bawaan = foto_bawaan(data.get("nama", ""))
    if bawaan:
        return bawaan
    return make_fallback_svg(
        data.get("nama", "Menu Padang"), data.get("kategori", "Menu Favorit")
    )


def foto_ke_data_uri(file, ukuran=(600, 400), mutu=82) -> str:
    try:
        from PIL import Image, ImageOps
        img = ImageOps.exif_transpose(Image.open(file)).convert("RGB")
        img = ImageOps.fit(img, ukuran, Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=mutu, optimize=True)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        st.error("Foto tidak bisa dibaca. Coba file JPG/PNG lain.")
        return ""


def chip(teks: str, nada: str) -> str:
    return f'<span class="chip chip-{nada}">{escape_html(teks)}</span>'


def kode_pesanan(oid: str) -> str:
    return oid[:6].upper()


# ==========================================
# CSS (sama seperti sebelumnya + tambahan untuk bukti bayar)
# ==========================================
# ... (CSS_BASE dan CSS_BTN SAMA PERSIS seperti versi sebelumnya) ...
# Agar hemat tempat, saya tidak menyalin ulang seluruh CSS di sini.
# Salin CSS_BASE dan CSS_BTN dari versi app.py sebelumnya (yang sudah kamu punya).
# Tambahkan CSS kecil di bawah ini ke CSS_BASE:

CSS_TAMBAHAN = """
.bukti-img { max-width: 220px; border-radius: 10px; border: 1px solid #e3d3bc; margin-top: 4px; }
.chat-bukti { margin-top: 6px; }
.rekap-table { width: 100%; border-collapse: collapse; font-size: .85rem; }
.rekap-table th, .rekap-table td { border: 1px solid #e3d3bc; padding: 6px 8px; text-align: left; }
.rekap-table th { background: #faf4ec; font-weight: 700; color: #3a2418; }
"""


# ==========================================
# FIREBASE
# ==========================================
@st.cache_resource
def init_firestore():
    if not firebase_admin._apps:
        if "firebase" in st.secrets:
            cred_dict = dict(st.secrets["firebase"])
            cred = credentials.Certificate(cred_dict)
        else:
            cred = credentials.Certificate("serviceAccountKey.json")
        firebase_admin.initialize_app(cred)
    return firestore.client()


db = init_firestore()
menu_ref = db.collection("menu_padang")
orders_ref = db.collection("pesanan")
settings_ref = db.collection("pengaturan").document("tampilan")


# ==========================================
# TAMPILAN
# ==========================================
@st.cache_data(ttl=60, show_spinner=False)
def load_tampilan() -> dict:
    try:
        d = settings_ref.get().to_dict() or {}
    except Exception:
        d = {}
    out = DEFAULT_TAMPILAN.copy()
    out.update(d)
    return out


def simpan_tampilan(data: dict):
    settings_ref.set(data, merge=True)
    load_tampilan.clear()


tampilan = load_tampilan()
NAMA_USAHA = tampilan["nama_usaha"]
TAGLINE = tampilan["tagline"]
TELEPON = tampilan["telepon"]
WA_NUMBER = tampilan["wa_number"]
ALAMAT = tampilan["alamat"]
JAM_BUKA = tampilan["jam_buka"]
INSTAGRAM_URL = tampilan["instagram_url"]
FACEBOOK_URL = tampilan["facebook_url"]
YOUTUBE_URL = tampilan["youtube_url"]


def get_hero() -> str:
    return tampilan.get("hero_foto") or HERO


# ==========================================
# MENU
# ==========================================
def tambah_menu_bawaan(nama: str, harga: int, kategori: str):
    menu_ref.add({
        "nama": nama, "harga": harga, "kategori": kategori,
        "tersedia": True, "foto_url": "",
    })


@st.cache_resource
def seed_menu_sekali():
    if not list(menu_ref.limit(1).stream()):
        for nama, harga, kategori in DEFAULT_MENU:
            tambah_menu_bawaan(nama, harga, kategori)
    return True


seed_menu_sekali()


@st.cache_data(ttl=30, show_spinner=False)
def _load_menus_raw():
    out = []
    for d in menu_ref.stream():
        data = d.to_dict()
        data["id"] = d.id
        out.append(data)
    return out


def refresh_menus():
    _load_menus_raw.clear()


def load_menus(only_available=False):
    out = []
    for data in _load_menus_raw():
        if only_available and not data.get("tersedia", True):
            continue
        data["foto_raw"] = (data.get("foto_url") or "").strip()
        data["foto_url"] = resolve_photo(data)
        out.append(data)
    out.sort(key=urutan)
    return out


def lengkapi_menu_bawaan() -> int:
    sudah_ada = {foto_key(m.get("nama", "")) for m in _load_menus_raw()}
    tambah = 0
    for nama, harga, kategori in DEFAULT_MENU:
        if foto_key(nama) in sudah_ada:
            continue
        tambah_menu_bawaan(nama, harga, kategori)
        tambah += 1
    refresh_menus()
    return tambah


# ==========================================
# PESANAN & CHAT
# ==========================================
def load_orders():
    out = []
    for doc in orders_ref.stream():
        d = doc.to_dict()
        d["id"] = doc.id
        out.append(d)
    out.sort(key=lambda x: x.get("waktu", ""), reverse=True)
    return out


def get_order_by_id(oid: str):
    if not oid:
        return None
    snap = orders_ref.document(oid).get()
    if not snap.exists:
        return None
    data = snap.to_dict()
    data["id"] = snap.id
    return data


def append_chat(oid: str, role_type: str, sender_name: str, text: str, image_data: str = ""):
    clean = text.strip()
    if not clean and not image_data:
        return
    entry = {
        "role": role_type,
        "sender": sender_name,
        "text": clean,
        "jam": datetime.now().strftime("%H:%M"),
    }
    if image_data:
        entry["image"] = image_data
    orders_ref.document(oid).update({
        "chat_logs": firestore.ArrayUnion([entry]),
        "last_message_at": datetime.now().isoformat(),
    })


def update_status(oid: str, status_pesanan: str, status_bayar: str):
    orders_ref.document(oid).update({
        "status_pesanan": status_pesanan,
        "status_bayar": status_bayar,
    })


def get_pin(key_name: str, default_val: str) -> str:
    if "auth" in st.secrets and key_name in st.secrets["auth"]:
        return str(st.secrets["auth"][key_name])
    return default_val


def label_pesanan(o: dict) -> str:
    st_p = STATUS_PESANAN.get(o.get("status_pesanan", "menunggu"), ("-", "gray"))[0]
    mp = o.get("metode_bayar", "Cash")
    return (
        f"#{kode_pesanan(o['id'])} · {o.get('nama_pembeli', '-')} · "
        f"{rupiah(o.get('total', 0))} · {st_p} · {mp}"
    )


# ==========================================
# PERSISTENSI ORDER ID DI URL
# ==========================================
def set_active_order(oid: str):
    st.session_state["last_order_id"] = oid
    st.query_params["order"] = oid


def restore_active_order():
    if "last_order_id" not in st.session_state or not st.session_state["last_order_id"]:
        oid = st.query_params.get("order", "")
        if oid:
            st.session_state["last_order_id"] = oid


# ==========================================
# PANEL CHAT (dengan gambar & quick action status)
# ==========================================
@st.fragment(run_every=4)
def render_chat_panel(order_id: str, viewer_role: str, viewer_label: str, tag_prefix: str):
    order_doc = get_order_by_id(order_id)
    if not order_doc:
        st.warning("Pesanan tidak ditemukan.")
        return

    kode = kode_pesanan(order_doc["id"])
    lbl_p, nada_p = STATUS_PESANAN.get(order_doc.get("status_pesanan", "menunggu"), ("-", "gray"))
    lbl_b, nada_b = STATUS_BAYAR.get(order_doc.get("status_bayar", "belum_bayar"), ("-", "gray"))
    metode_bayar = order_doc.get("metode_bayar", "Cash")
    logs = order_doc.get("chat_logs", [])
    nama_pembeli = escape_html(order_doc.get("nama_pembeli", "-"))
    info_meja = escape_html(order_doc.get("info_meja", "-"))
    penyajian = escape_html(order_doc.get("penyajian", ""))

    baris_item = "".join(
        f"<div><span>{escape_html(it.get('nama', ''))} × {it.get('qty', 1)}</span>"
        f"<span>{rupiah(it.get('subtotal', 0))}</span></div>"
        for it in order_doc.get("items", [])
    )
    hint = (
        f'<div class="chat-hint">Simpan kode <b>#{kode}</b> untuk membuka chat ini lagi.</div>'
        if viewer_role == "Pembeli" else ""
    )
    st.markdown(
        '<div class="chat-head"><div>'
        f'<div class="chat-code">Pesanan #{kode}</div>'
        f'<div class="chat-name">{nama_pembeli} · {info_meja} · {penyajian}</div>'
        '<div class="chat-online">🟢 Kasir Online — siap menjawab</div>'
        '</div><div class="chat-chips">'
        f"{chip(lbl_p, nada_p)}{chip(lbl_b, nada_b)}"
        f"{chip(metode_bayar, 'blue' if metode_bayar == 'QRIS' else 'gray')}"
        "</div></div>"
        f'<div class="chat-items">{baris_item}'
        f'<div class="tot"><span>Total</span><span>{rupiah(order_doc.get("total", 0))}</span></div></div>'
        f"{hint}",
        unsafe_allow_html=True,
    )

    # Render pesan (teks + gambar jika ada)
    html_msgs = []
    for m in logs:
        m_role = m.get("role", "Kasir")
        sender = escape_html(m.get("sender", m_role))
        txt = escape_html(m.get("text", ""))
        jam = escape_html(m.get("jam", ""))
        img = m.get("image", "")
        is_mine = m_role == viewer_role
        row_c = "c-row-r" if is_mine else "c-row-l"
        bub_c = "c-bub-r" if is_mine else "c-bub-l"
        lbl = f"{sender} (Anda)" if is_mine else sender

        img_html = ""
        if img:
            img_html = f'<div class="chat-bukti"><img src="{img}" class="bukti-img"/></div>'

        html_msgs.append(
            f"<div class='{row_c}'><div class='{bub_c}'>"
            f"<div class='c-meta'>{lbl}</div>"
            + (f"<div class='c-txt'>{txt}</div>" if txt else "")
            + img_html
            + f"<div class='c-time'>{jam}</div>"
            f"</div></div>"
        )

    if not html_msgs:
        isi = "<div class='c-empty'>Belum ada pesan. Tulis pesan pertama di bawah.</div>"
    else:
        isi = "".join(reversed(html_msgs))
    st.markdown(
        f"<div class='chat-wrap'><div class='chat-scroll'>{isi}</div></div>",
        unsafe_allow_html=True,
    )

    # ============================
    # QUICK ACTION KASIR: status otomatis
    # ============================
    if viewer_role in ["Kasir", "Admin"]:
        with st.container(key=f"row_qr_{tag_prefix}_{order_id}"):
            qc1, qc2 = st.columns(2)
            for idx_q, (q_lbl, q_txt) in enumerate(QUICK_REPLIES):
                with qc1 if idx_q % 2 == 0 else qc2:
                    if st.button(f"⚡ {q_lbl}", key=f"q_{tag_prefix}_{order_id}_{idx_q}",
                                 use_container_width=True):
                        append_chat(order_id, viewer_role, viewer_label, q_txt)
                        st.rerun(scope="fragment")

        # Tombol status cepat
        with st.container(key=f"row_status_{tag_prefix}_{order_id}"):
            s1, s2, s3 = st.columns(3)
            with s1:
                if st.button("✅ Lunas", key=f"st_lunas_{order_id}", use_container_width=True,
                             type="primary"):
                    update_status(order_id, "selesai", "lunas")
                    append_chat(order_id, viewer_role, viewer_label,
                                "✅ Pembayaran lunas, pesanan selesai. Terima kasih!")
                    st.rerun(scope="fragment")
            with s2:
                if st.button("🍽️ Selesai", key=f"st_selesai_{order_id}", use_container_width=True):
                    update_status(order_id, "selesai",
                                  order_doc.get("status_bayar", "belum_bayar"))
                    append_chat(order_id, viewer_role, viewer_label,
                                "🍽️ Pesanan sudah selesai. Selamat menikmati!")
                    st.rerun(scope="fragment")
            with s3:
                if st.button("❌ Batal", key=f"st_batal_{order_id}", use_container_width=True):
                    update_status(order_id, "dibatalkan",
                                  order_doc.get("status_bayar", "belum_bayar"))
                    append_chat(order_id, viewer_role, viewer_label,
                                "❌ Pesanan dibatalkan. Silakan hubungi kasir jika ada pertanyaan.")
                    st.rerun(scope="fragment")

    # ============================
    # QUICK REPLY PEMBELI
    # ============================
    if viewer_role == "Pembeli":
        with st.container(key=f"row_qb_{tag_prefix}_{order_id}"):
            qc1, qc2 = st.columns(2)
            for idx_q, (q_lbl, q_txt) in enumerate(QUICK_REPLIES_BUYER):
                with qc1 if idx_q % 2 == 0 else qc2:
                    if st.button(q_lbl, key=f"qb_{tag_prefix}_{order_id}_{idx_q}",
                                 use_container_width=True):
                        append_chat(order_id, "Pembeli", viewer_label, q_txt)
                        st.rerun(scope="fragment")

    # ============================
    # INPUT PESAN TEKS
    # ============================
    with st.container(key=f"rowc_{tag_prefix}_{order_id}"):
        with st.form(key=f"fchat_{tag_prefix}_{order_id}", clear_on_submit=True):
            c_t, c_b = st.columns([4, 1])
            with c_t:
                msg_in = st.text_input("Pesan", placeholder="Ketik pesan...",
                                       label_visibility="collapsed")
            with c_b:
                send_btn = st.form_submit_button("Kirim", type="primary",
                                                 use_container_width=True)
            if send_btn and msg_in.strip():
                append_chat(order_id, viewer_role, viewer_label, msg_in)
                st.rerun(scope="fragment")


# ==========================================
# KOMPONEN TAMPILAN (sama seperti sebelumnya)
# ==========================================
# ... (ICONS, top_bar_html, brand_html, USP_HTML, why_html, sec_head,
#      empty_state, panel_title, go, flash, add_to_cart, ubah_qty,
#      dish_card, login_panel — salin dari versi sebelumnya) ...


# ==========================================
# STATE AWAL & RESTORE ORDER DARI URL
# ==========================================
for k, v in {
    "page_mode": "Beranda",
    "cart": {},
    "kasir_logged": False,
    "admin_logged": False,
    "last_order_id": "",
    "kat_filter": "Semua",
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

restore_active_order()   # 🔽 ambil order id dari URL jika ada

mode = st.session_state["page_mode"]

st.markdown(
    f"<style>{(CSS_BASE + CSS_BTN + CSS_TAMBAHAN).replace('__HERO__', get_hero())}</style>",
    unsafe_allow_html=True,
)

if "flash" in st.session_state:
    st.toast(st.session_state.pop("flash"))

# ... (TOP BAR + NAVBAR — sama seperti sebelumnya) ...

# ==========================================
# UPLOAD BUKTI BAYAR (di luar fragment)
# ==========================================
def render_uploader_bukti(oid: str, role: str, sender_name: str):
    """Upload gambar bukti bayar / QR dari pembeli atau kasir."""
    with st.expander("📎 Kirim Bukti Bayar / Gambar QR", expanded=False):
        up = st.file_uploader("Pilih gambar (JPG/PNG)", type=["jpg", "jpeg", "png"],
                               key=f"bukti_up_{role}_{oid}")
        if up is not None:
            uri = foto_ke_data_uri(up, (500, 500), 80)
            if uri:
                if st.button("📤 Kirim Gambar", key=f"bukti_send_{role}_{oid}",
                             type="primary"):
                    append_chat(oid, role, sender_name, "📎 Bukti pembayaran / QR",
                                image_data=uri)
                    st.rerun()


# ==========================================
# BERANDA / MENU / CHECKOUT (sama seperti sebelumnya, dengan metode bayar)
# ==========================================
# Salin bagian Beranda, Menu, Checkout dari versi sebelumnya.
# Pastikan saat membuat order, gunakan set_active_order(dref.id) bukan
# hanya st.session_state["last_order_id"] = dref.id, agar URL ikut tersimpan.

# ... (kode Beranda, Menu, Checkout) ...

# Di dalam Checkout, setelah orders_ref.add:
# set_active_order(dref.id)
# go("Chat")


# ==========================================
# CHAT PESANAN (pembeli)
# ==========================================
elif mode == "Chat":
    sec_head("Chat Pesanan", "Pantau status pesanan dan chat langsung dengan kasir")
    oid_aktif = st.session_state.get("last_order_id", "")

    with st.expander("🔎 Buka pesanan dengan kode", expanded=not oid_aktif):
        kode_in = st.text_input("Kode pesanan (6 karakter)", placeholder="Contoh: RF9HNL",
                                 key="chat_kode")
        if st.button("Buka Chat", key="chat_buka", type="primary"):
            kunci = kode_in.strip().lstrip("#").upper()
            cocok = ([o for o in load_orders() if kode_pesanan(o["id"]) == kunci]
                     if len(kunci) == 6 else [])
            if cocok:
                set_active_order(cocok[0]["id"])
                st.rerun()
            else:
                st.error("Kode pesanan tidak ditemukan. Periksa lagi kodenya.")

    doc_aktif = get_order_by_id(oid_aktif) if oid_aktif else None
    if doc_aktif:
        with st.container(key="panel_chat"):
            render_chat_panel(
                order_id=oid_aktif,
                viewer_role="Pembeli",
                viewer_label=doc_aktif.get("nama_pembeli", "Pembeli"),
                tag_prefix="pembeli_chat",
            )
        # Uploader di luar fragment
        render_uploader_bukti(
            oid_aktif, "Pembeli", doc_aktif.get("nama_pembeli", "Pembeli")
        )
    else:
        empty_state("💬", "Belum ada pesanan dibuka",
                    "Buat pesanan dari keranjang, atau masukkan kode pesanan di atas.")


# ==========================================
# KASIR (dengan rekap & download bukti)
# ==========================================
elif mode == "Kasir":
    sec_head("Panel Kasir", "Kelola pembayaran, status pesanan, dan chat pembeli")
    if login_panel("Masuk Kasir", get_pin("kasir_pin", "1234"), "kasir_logged", "Masuk"):
        ords = load_orders()
        hari_ini = datetime.now().strftime("%Y-%m-%d")
        aktif = [o for o in ords if o.get("status_pesanan") != "dibatalkan"]
        omzet = sum(o.get("total", 0) for o in aktif if o.get("status_bayar") == "lunas")
        n_hari_ini = sum(1 for o in ords if o.get("tanggal") == hari_ini)
        n_menunggu = sum(1 for o in ords if o.get("status_pesanan") == "menunggu")
        n_belum_bayar = sum(1 for o in aktif if o.get("status_bayar") != "lunas")

        st.markdown(
            '<div class="stats">'
            f'<div class="stat"><div class="stat-l">Omzet lunas</div><div class="stat-v">{rupiah(omzet)}</div></div>'
            f'<div class="stat"><div class="stat-l">Pesanan hari ini</div><div class="stat-v">{n_hari_ini}</div></div>'
            f'<div class="stat"><div class="stat-l">Menunggu diproses</div><div class="stat-v">{n_menunggu}</div></div>'
            f'<div class="stat"><div class="stat-l">Belum dibayar</div><div class="stat-v">{n_belum_bayar}</div></div>'
            "</div>"
            '<div style="text-align:right; margin:-6px 0 10px;">'
            '<span class="kasir-online-pill">🟢 Kasir online — siap menerima pesanan</span>'
            "</div>",
            unsafe_allow_html=True,
        )

        tab_pesan, tab_rekap = st.tabs(["📋 Daftar Pesanan", "📊 Rekap & Bukti Bayar"])

        with tab_pesan:
            if not ords:
                st.markdown("""
                <div class="kasir-empty">
                    <div class="kasir-avatar">🧑‍🍳</div>
                    <div class="kasir-status">🟢 Online — Siap Melayani</div>
                    <h3>Halo! Belum ada pesanan masuk saat ini.</h3>
                    <p>Kasir sedang bersiap. Begitu ada pesanan baru, akan langsung muncul di sini.</p>
                    <div class="kasir-tips">💡 <b>Tips:</b> Gunakan tombol <b>Refresh Pesanan</b> di bawah.</div>
                </div>
                """, unsafe_allow_html=True)
                if st.button("🔄 Refresh Pesanan", key="kasir_refresh",
                             type="primary", use_container_width=True):
                    st.rerun()
            else:
                recent = ords[:30]
                label_map = {o["id"]: label_pesanan(o) for o in recent}
                pilih = st.selectbox("Pilih pesanan", list(label_map.keys()),
                                     format_func=lambda i: label_map[i], key="kasir_pick")
                o = next(x for x in recent if x["id"] == pilih)
                byr_opts = list(STATUS_BAYAR.keys())
                psn_opts = list(STATUS_PESANAN.keys())
                with st.container(key="panel_kasir"):
                    k1, k2 = st.columns(2)
                    with k1:
                        nb = st.selectbox("Pembayaran", byr_opts,
                                          index=byr_opts.index(o.get("status_bayar", "belum_bayar")),
                                          format_func=lambda x: STATUS_BAYAR[x][0],
                                          key=f"kb_{pilih}")
                    with k2:
                        ns = st.selectbox("Status pesanan", psn_opts,
                                          index=psn_opts.index(o.get("status_pesanan", "menunggu")),
                                          format_func=lambda x: STATUS_PESANAN[x][0],
                                          key=f"ks_{pilih}")
                    if st.button("Simpan Perubahan", key=f"ku_{pilih}",
                                 type="primary", use_container_width=True):
                        orders_ref.document(pilih).update({"status_bayar": nb, "status_pesanan": ns})
                        flash("Status pesanan diperbarui.")
                        st.rerun()
                    st.write("")
                    render_chat_panel(order_id=pilih, viewer_role="Kasir",
                                      viewer_label=f"Kasir {NAMA_USAHA}",
                                      tag_prefix="kasir_panel")
                # Uploader bukti untuk kasir (misal kirim QR ke pembeli)
                render_uploader_bukti(pilih, "Kasir", f"Kasir {NAMA_USAHA}")

        # ==================================
        # TAB REKAP & DOWNLOAD BUKTI
        # ==================================
        with tab_rekap:
            st.markdown("##### 📊 Rekap Semua Pesanan")
            if not ords:
                st.info("Belum ada data pesanan.")
            else:
                # Buat CSV
                rows = []
                for o in ords:
                    rows.append({
                        "Kode": kode_pesanan(o["id"]),
                        "Tanggal": o.get("tanggal", ""),
                        "Nama": o.get("nama_pembeli", ""),
                        "Meja/Alamat": o.get("info_meja", ""),
                        "Metode": o.get("metode_bayar", "Cash"),
                        "Total": o.get("total", 0),
                        "Status Bayar": STATUS_BAYAR.get(o.get("status_bayar", "belum_bayar"), ("-",))[0],
                        "Status Pesanan": STATUS_PESANAN.get(o.get("status_pesanan", "menunggu"), ("-",))[0],
                    })
                csv_buf = io.StringIO()
                writer = csv.DictWriter(csv_buf, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
                csv_data = csv_buf.getvalue().encode("utf-8")
                st.download_button(
                    "⬇️ Download Rekap CSV",
                    data=csv_data,
                    file_name=f"rekap_pesanan_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv",
                    type="primary",
                )

            st.divider()
            st.markdown("##### 🧾 Bukti Pembayaran")
            st.caption("Pilih pesanan yang memiliki bukti bayar untuk diunduh.")
            pilihan_bukti = [o for o in ords if any(m.get("image") for m in o.get("chat_logs", []))]
            if not pilihan_bukti:
                st.info("Belum ada bukti pembayaran yang diunggah.")
            else:
                label_bukti = {o["id"]: label_pesanan(o) for o in pilihan_bukti}
                pilih_bukti = st.selectbox("Pilih pesanan", list(label_bukti.keys()),
                                           format_func=lambda i: label_bukti[i],
                                           key="bukti_pick")
                o_bukti = next(x for x in pilihan_bukti if x["id"] == pilih_bukti)
                for idx, m in enumerate(o_bukti.get("chat_logs", [])):
                    if m.get("image"):
                        st.image(m["image"], caption=f"Bukti dari {m.get('sender', '-')} "
                                                     f"({m.get('jam', '')})",
                                 width=250)
                        # Tombol download per gambar
                        img_bytes = base64.b64decode(m["image"].split(",")[1])
                        st.download_button(
                            label=f"⬇️ Download Bukti {idx+1}",
                            data=img_bytes,
                            file_name=f"bukti_{kode_pesanan(o_bukti['id'])}_{idx+1}.png",
                            mime="image/png",
                            key=f"dl_bukti_{pilih_bukti}_{idx}",
                        )

        if st.button("🔒 Keluar dari panel kasir", key="kasir_out"):
            st.session_state["kasir_logged"] = False
            st.rerun()

# ==========================================
# ADMIN (sama seperti sebelumnya, dengan tab Tampilan)
# ==========================================
# ... (salin bagian Admin dari versi sebelumnya, tidak ada perubahan signifikan) ...

# ==========================================
# FOOTER
# ==========================================
with st.container(key="row_staf"):
    s1, s2 = st.columns(2)
    with s1:
        if st.button("🧾 Kasir", key="staf_kasir", use_container_width=True):
            go("Kasir")
    with s2:
        if st.button("⚙️ Admin", key="staf_admin", use_container_width=True):
            go("Admin")

st.markdown(
    f'<div class="foot">© {datetime.now().year} {escape_html(NAMA_USAHA)} · {escape_html(ALAMAT)}</div>',
    unsafe_allow_html=True,
)
