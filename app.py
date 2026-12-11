from datetime import datetime
import io
import base64
import urllib.parse

import firebase_admin
from firebase_admin import credentials, firestore
import streamlit as st

# Foto bawaan (hero, logo, 5 foto menu) ada di file assets_data.py
try:
  from assets_data import FOTO, HERO, LOGO
except Exception:
  FOTO, HERO, LOGO = {}, "", ""

# ==========================================
# DATA USAHA (ubah di sini)
# ==========================================
NAMA_USAHA = "Rumah Masak Padang"
TAGLINE = "Lezatnya Masakan Minang di Rumah Anda"
TELEPON = "0812 3456 7890"
WA_NUMBER = "6281234567890"  # format internasional tanpa + atau 0 di depan
ALAMAT = "Jl. Melati No. 123, Padang"
JAM_BUKA = "Buka Setiap Hari 08.00 – 21.00 WIB"
INSTAGRAM_URL = ""  # isi link untuk memunculkan ikonnya
FACEBOOK_URL = ""
YOUTUBE_URL = ""

st.set_page_config(
    page_title=NAMA_USAHA,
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


# Urutan penting: aturan yang lebih spesifik ditaruh di atas.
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


def foto_bawaan(nama: str) -> str:
  n = (nama or "").lower()
  kata_nama = set(n.replace("+", " ").split())
  for kata_wajib, kunci in ATURAN_FOTO:
    if kunci in FOTO and all(k in kata_nama or (len(k) > 3 and k in n) for k in kata_wajib):
      return FOTO[kunci]
  return ""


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
  """Kecilkan & crop foto upload, lalu ubah jadi data URI (disimpan di Firestore)."""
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


# ==========================================
# CSS
# ==========================================
def B(kind: str, scope: str = "", child: str = "") -> str:
  """Selector tombol Streamlit (kompatibel beberapa versi)."""
  s = f"{scope} " if scope else ""
  return (
      f'.stApp {s}button[kind^="{kind}"]{child},'
      f'.stApp {s}button[data-testid^="stBaseButton-{kind}"]{child}'
  )


CSS_BASE = """
@import url('https://fonts.googleapis.com/css2?family=Kaushan+Script&family=Playfair+Display:wght@700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

#MainMenu, footer, header[data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stDecoration"], [data-testid="stStatusWidget"] { display: none !important; }

.stApp {
  background: linear-gradient(180deg, #fdf7ef 0%, #f8ecdc 100%) !important;
  color: #24130d !important;
  font-family: 'Plus Jakarta Sans', sans-serif;
}
.block-container { max-width: 1240px !important; padding: 0 1.2rem 2.5rem !important; }
.stApp h1, .stApp h2, .stApp h3 { color: #24130d !important; }
.stApp label p, .stApp [data-testid="stWidgetLabel"] p { color: #3a2418 !important; }
.stApp input, .stApp textarea { color: #24130d !important; background: #ffffff !important; }
.stApp [data-baseweb="select"] > div, .stApp [data-baseweb="input"] > div {
  background: #ffffff !important; color: #24130d !important;
}
.stApp [data-testid="stHorizontalBlock"] { gap: .7rem; }

/* ---------- Top bar ---------- */
.topbar {
  background: #6b1411; border-radius: 0 0 12px 12px; padding: 10px 22px;
  display: flex; justify-content: space-between; align-items: center;
  flex-wrap: wrap; gap: 8px 24px; font-size: .85rem; font-weight: 500;
}
.topbar, .topbar * { color: #ffffff !important; }
.topbar-info { display: flex; flex-wrap: wrap; gap: 6px 26px; }
.topbar .ico { font-style: normal; margin-right: 6px; filter: brightness(0) invert(1); }
.topbar-social { display: flex; gap: 14px; align-items: center; }
.topbar-social a { display: flex; text-decoration: none; }

/* ---------- Navbar ---------- */
.st-key-navbar { padding: 10px 4px 6px; }
.st-key-navbar [data-testid="stHorizontalBlock"] { align-items: center; flex-wrap: wrap; }
.brand { display: flex; align-items: center; gap: 12px; }
.brand-logo { height: 64px; width: auto; mix-blend-mode: multiply; }
.brand-emoji { font-size: 2.4rem; }
.brand-name {
  font-family: 'Playfair Display', Georgia, serif; font-weight: 800;
  font-size: 1.55rem; line-height: 1.02; color: #a01812 !important;
}
.brand-tag { font-size: .74rem; font-weight: 700; color: #3a2418 !important; margin-top: 5px; }

/* ---------- Hero ---------- */
.st-key-hero {
  background:
    linear-gradient(90deg, #1c0a06 0%, rgba(28,10,6,.94) 30%, rgba(28,10,6,.5) 58%, rgba(28,10,6,0) 85%),
    url("__HERO__") right center / cover no-repeat, #2a0f08;
  border-radius: 16px; padding: 44px 40px 34px; min-height: 340px;
  box-shadow: inset 0 -7px 0 #a01812; gap: .35rem;
}
.hero-kicker {
  font-family: 'Kaushan Script', cursive; font-size: 2.1rem; line-height: 1.1;
  color: #f5b82e !important;
}
.hero-heading {
  font-family: 'Playfair Display', Georgia, serif; font-weight: 800;
  font-size: clamp(2.2rem, 5.2vw, 3.9rem); line-height: 1.08;
  color: #ffffff !important; margin: 2px 0 10px;
}
.hero-sub {
  font-size: 1.08rem; line-height: 1.5; color: #ffffff !important;
  max-width: 480px; margin: 0 0 14px;
}
.st-key-row_hero { max-width: 440px; }

/* ---------- USP ---------- */
.usp-strip { display: grid; grid-template-columns: repeat(4, 1fr); margin: 20px 0 6px; }
.usp-item {
  display: flex; align-items: center; justify-content: center; gap: 14px;
  padding: 6px 10px; border-right: 1.5px solid rgba(160,24,18,.4);
}
.usp-item:last-child { border-right: none; }
.usp-ico {
  width: 54px; height: 54px; border-radius: 50%; background: #a01812; flex: none;
  display: flex; align-items: center; justify-content: center;
}
.usp-ico i { font-style: normal; font-size: 1.5rem; filter: brightness(0) invert(1); }
.usp-txt { font-weight: 600; font-size: .95rem; line-height: 1.25; color: #24130d !important; }

/* ---------- Judul seksi ---------- */
.sec-head {
  display: flex; align-items: center; justify-content: center; gap: 18px; margin: 22px 0 2px;
}
.sec-head span {
  font-family: 'Playfair Display', Georgia, serif; font-weight: 800;
  font-size: 2rem; color: #a01812 !important;
}
.sec-head::before, .sec-head::after {
  content: ""; height: 2px; width: min(18vw, 170px); background: #a01812; opacity: .85;
}
.sec-desc { text-align: center; color: #4a3226 !important; font-size: .98rem; margin-bottom: 16px; }

/* ---------- Kartu menu ---------- */
[class*="st-key-card_"] {
  background: #ffffff; border: 1px solid #efe3d1; border-radius: 14px; overflow: hidden;
  box-shadow: 0 4px 14px rgba(94,50,20,.12); padding: 0 0 14px 0; gap: .3rem;
}
[class*="st-key-card_"] [data-testid="stImage"] img {
  width: 100%; aspect-ratio: 3 / 2; object-fit: cover; border-radius: 0; display: block;
}
[class*="st-key-card_"] .stButton, [class*="st-key-card_"] [data-testid="stButton"] { padding: 0 12px; }
.dish-title {
  font-weight: 800; font-size: .98rem; text-align: center; color: #21110c !important;
  padding: 8px 10px 0; line-height: 1.25;
}
.dish-price { font-weight: 700; font-size: .95rem; text-align: center; color: #a01812 !important; margin-bottom: 4px; }

/* ---------- Kartu "Kenapa Memilih" ---------- */
.why-card {
  background: #fffaf4; border: 1px solid #ecd9c0; border-radius: 14px;
  padding: 16px 14px; box-shadow: 0 4px 14px rgba(94,50,20,.1);
}
.why-heading {
  font-family: 'Kaushan Script', cursive; color: #a01812 !important;
  font-size: 1.12rem; line-height: 1.25; text-align: center; margin-bottom: 10px;
}
.why-row { display: flex; gap: 9px; align-items: flex-start; font-size: .84rem; line-height: 1.3; padding: 7px 0; color: #24130d !important; }
.chk {
  flex: none; width: 17px; height: 17px; border-radius: 50%; background: #a01812;
  color: #ffffff !important; font-size: .62rem; margin-top: 1px;
  display: flex; align-items: center; justify-content: center;
}
.why-tag {
  margin: 14px -4px 0; background: #a01812; color: #ffffff !important;
  font-family: 'Kaushan Script', cursive; font-size: 1.05rem; text-align: center;
  padding: 10px 12px; transform: rotate(-3deg);
  clip-path: polygon(2% 12%, 12% 0, 40% 8%, 70% 0, 98% 10%, 100% 55%, 96% 100%, 60% 92%, 30% 100%, 4% 90%, 0 50%);
}

/* ---------- Footer ---------- */
.st-key-row_staf { max-width: 340px; margin: 18px auto 0; }
.foot { text-align: center; font-size: .78rem; color: #6a5043 !important; margin-top: 10px; }

/* ---------- Chat ---------- */
.chat-wrap { background: #ffffff !important; border: 1px solid #e3d3bc; border-radius: 12px; padding: 12px; margin-bottom: 10px; }
.c-row-r { display: flex; justify-content: flex-end; margin-bottom: 8px; }
.c-row-l { display: flex; justify-content: flex-start; margin-bottom: 8px; }
.c-bub-r { max-width: 82%; background: #9e1914 !important; border-radius: 14px 14px 4px 14px; padding: 8px 12px; }
.c-bub-r, .c-bub-r * { color: #ffffff !important; }
.c-bub-l { max-width: 82%; background: #f3eadc !important; border: 1px solid #decbb2; border-radius: 14px 14px 14px 4px; padding: 8px 12px; }
.c-bub-l, .c-bub-l * { color: #24130d !important; }
.c-meta { font-size: .72rem; font-weight: 700; margin-bottom: 2px; }
.c-time { font-size: .68rem; text-align: right; opacity: .75; margin-top: 3px; }

/* ---------- HP ---------- */
[class*="st-key-row_"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; }
[class*="st-key-row_"] [data-testid="stColumn"], [class*="st-key-row_"] [data-testid="column"] {
  min-width: 0 !important; flex: 1 1 0 !important; width: auto !important;
}
@media (max-width: 820px) {
  .usp-strip { grid-template-columns: repeat(2, 1fr); gap: 10px 0; }
  .usp-item:nth-child(2) { border-right: none; }
  .usp-ico { width: 44px; height: 44px; }
  .usp-txt { font-size: .82rem; }
}
@media (max-width: 640px) {
  .topbar { padding: 8px 14px; font-size: .76rem; }
  .topbar-info { flex-direction: column; gap: 2px; }
  .brand-logo { height: 50px; }
  .brand-name { font-size: 1.3rem; }
  .st-key-hero {
    padding: 28px 20px 24px; min-height: 0;
    background: linear-gradient(rgba(28,10,6,.8), rgba(28,10,6,.8)), url("__HERO__") center / cover no-repeat, #2a0f08;
  }
  .hero-kicker { font-size: 1.7rem; }
  .sec-head span { font-size: 1.6rem; }
  .sec-head::before, .sec-head::after { width: 10vw; }
  .st-key-navbar [data-testid="stColumn"]:first-child, .st-key-navbar [data-testid="column"]:first-child {
    flex: 1 1 100% !important; min-width: 100% !important;
  }
  .st-key-navbar [data-testid="stColumn"], .st-key-navbar [data-testid="column"] {
    flex: 1 1 22% !important; min-width: 0 !important;
  }
  [class*="st-key-grid_"] [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: .6rem; }
  [class*="st-key-grid_"] [data-testid="stColumn"], [class*="st-key-grid_"] [data-testid="column"] {
    flex: 1 1 calc(50% - .6rem) !important; min-width: calc(50% - .6rem) !important;
  }
  .st-key-grid_fav [data-testid="stColumn"]:last-child, .st-key-grid_fav [data-testid="column"]:last-child {
    flex: 1 1 100% !important; min-width: 100% !important;
  }
}
"""

CSS_BTN = (
    # Tombol utama: merah
    B("primary") + "{background:#a01812 !important;color:#fff !important;"
    "border:1px solid #7d120e !important;border-radius:999px !important;"
    "font-weight:700 !important;min-height:2.4rem;white-space:nowrap;}"
    + B("primary", child=":hover") + "{background:#b8211a !important;}"
    + B("primary", child=" *") + "{color:#fff !important;}"
    # Tombol sekunder: putih
    + B("secondary") + "{background:#fff !important;color:#24130d !important;"
    "border:1px solid #cbb69a !important;border-radius:999px !important;"
    "font-weight:700 !important;min-height:2.4rem;}"
    + B("secondary", child=" *") + "{color:#24130d !important;}"
    # Navbar: menu aktif = kotak merah, lainnya teks biasa
    + B("primary", ".st-key-navbar") + "{border-radius:10px !important;}"
    + B("secondary", ".st-key-navbar") + "{background:transparent !important;"
    "border:none !important;box-shadow:none !important;border-radius:10px !important;}"
    + B("secondary", ".st-key-navbar", ":hover") + "{background:#f3e2cf !important;}"
    + B("primary", ".st-key-nav_cart") + "{border-radius:999px !important;}"
    # Tombol di hero
    + B("secondary", ".st-key-hero") + "{background:transparent !important;"
    "border:2px solid #fff !important;}"
    + B("secondary", ".st-key-hero", " *") + "{color:#fff !important;}"
    # Tombol di kartu menu
    + B("primary", '[class*="st-key-card_"]') + "{font-size:.82rem !important;"
    "padding:.2rem .4rem !important;}"
)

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

QUICK_REPLIES = [
    "Pesanan diterima dan sedang disiapkan dapur (±10 menit).",
    "Kuah gulai dan sambal hijau sudah kami pisahkan sesuai catatan.",
    "Pembayaran terkonfirmasi lunas, terima kasih!",
    "Mohon maaf, salah satu lauk habis. Mau diganti lauk lain?",
]


@st.cache_resource
def seed_menu_sekali():
  if not list(menu_ref.limit(1).stream()):
    for nama, harga in [
        ("Rendang Daging", 45000),
        ("Ayam Gulai", 35000),
        ("Paru Balado", 30000),
        ("Sayur Nangka", 20000),
        ("Ikan Gulai", 40000),
    ]:
      menu_ref.add({
          "nama": nama,
          "harga": harga,
          "kategori": "Menu Favorit",
          "tersedia": True,
          "foto_url": "",
      })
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
  return out


@st.cache_data(ttl=60, show_spinner=False)
def get_hero() -> str:
  try:
    d = settings_ref.get().to_dict() or {}
  except Exception:
    d = {}
  return d.get("hero_foto") or HERO


def load_orders():
  out = []
  for doc in orders_ref.stream():
    d = doc.to_dict()
    d["id"] = doc.id
    out.append(d)
  out.sort(key=lambda x: x.get("waktu", ""), reverse=True)
  return out


def get_order_by_id(oid: str):
  snap = orders_ref.document(oid).get()
  if not snap.exists:
    return None
  data = snap.to_dict()
  data["id"] = snap.id
  return data


def append_chat(oid: str, role_type: str, sender_name: str, text: str):
  clean = text.strip()
  if not clean:
    return
  orders_ref.document(oid).update({
      "chat_logs": firestore.ArrayUnion([{
          "role": role_type,
          "sender": sender_name,
          "text": clean,
          "jam": datetime.now().strftime("%H:%M"),
      }]),
      "last_message_at": datetime.now().isoformat(),
  })


def get_pin(key_name: str, default_val: str) -> str:
  if "auth" in st.secrets and key_name in st.secrets["auth"]:
    return str(st.secrets["auth"][key_name])
  return default_val


@st.fragment(run_every=4)
def render_chat_panel(
    order_id: str, viewer_role: str, viewer_label: str, tag_prefix: str
):
  order_doc = get_order_by_id(order_id)
  if not order_doc:
    st.warning("Pesanan tidak ditemukan.")
    return

  kode = order_doc["id"][:6].upper()
  st_psn = order_doc.get("status_pesanan", "menunggu").upper()
  st_byr = order_doc.get("status_bayar", "belum_bayar").upper()
  logs = order_doc.get("chat_logs", [])

  st.markdown(
      f"**Chat #{kode}** — {escape_html(order_doc.get('nama_pembeli', '-'))} "
      f"| Status: `{st_psn}` | Bayar: `{st_byr}`"
  )

  html_msgs = []
  if not logs:
    html_msgs.append(
        "<div style='text-align:center;color:#6e5447;padding:10px;'>Belum ada pesan. Mulai percakapan di bawah.</div>"
    )
  else:
    for m in logs:
      m_role = m.get("role", "Kasir")
      sender = escape_html(m.get("sender", m_role))
      txt = escape_html(m.get("text", ""))
      jam = escape_html(m.get("jam", ""))
      is_mine = m_role == viewer_role
      row_c = "c-row-r" if is_mine else "c-row-l"
      bub_c = "c-bub-r" if is_mine else "c-bub-l"
      lbl = f"{sender} (Anda)" if is_mine else sender
      html_msgs.append(
          f"<div class='{row_c}'><div class='{bub_c}'>"
          f"<div class='c-meta'>{lbl}</div>"
          f"<div>{txt}</div>"
          f"<div class='c-time'>{jam}</div>"
          f"</div></div>"
      )

  st.markdown(
      f"<div class='chat-wrap'>{''.join(html_msgs)}</div>",
      unsafe_allow_html=True,
  )

  if viewer_role in ["Kasir", "Admin"]:
    qc1, qc2 = st.columns(2)
    for idx_q, q_txt in enumerate(QUICK_REPLIES):
      with qc1 if idx_q % 2 == 0 else qc2:
        if st.button(
            f"⚡ {q_txt[:32]}...",
            key=f"q_{tag_prefix}_{order_id}_{idx_q}",
            use_container_width=True,
        ):
          append_chat(order_id, viewer_role, viewer_label, q_txt)
          st.rerun(scope="fragment")

  with st.form(key=f"fchat_{tag_prefix}_{order_id}", clear_on_submit=True):
    c_t, c_b = st.columns([4, 1.3])
    with c_t:
      msg_in = st.text_input(
          "Pesan",
          placeholder="Ketik pesan...",
          label_visibility="collapsed",
      )
    with c_b:
      send_btn = st.form_submit_button(
          "Kirim", type="primary", use_container_width=True
      )
    if send_btn and msg_in.strip():
      append_chat(order_id, viewer_role, viewer_label, msg_in)
      st.rerun(scope="fragment")


# ==========================================
# KOMPONEN TAMPILAN
# ==========================================
ICONS = {
    "wa": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 21l1.6-4.8A8.5 8.5 0 1 1 8 19.5z"/><path d="M9 9c0 3 3 6 6 6l1-1.5-2-1-1 .7c-1-.4-1.8-1.2-2.2-2.2l.7-1-1-2z"/></svg>',
    "ig": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#fff" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="#fff"/></svg>',
    "fb": '<svg viewBox="0 0 24 24" width="19" height="19" fill="#fff"><path d="M14 8V6.5c0-.8.2-1.2 1.3-1.2H17V2h-2.6C11.6 2 10.5 3.6 10.5 6v2H8v3.3h2.5V22H14V11.3h2.7L17 8z"/></svg>',
    "yt": '<svg viewBox="0 0 24 24" width="21" height="21" fill="#fff"><path d="M21.6 7.2a2.6 2.6 0 0 0-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4A2.6 2.6 0 0 0 2.4 7.2 27 27 0 0 0 2 12a27 27 0 0 0 .4 4.8 2.6 2.6 0 0 0 1.8 1.8C5.8 19 12 19 12 19s6.2 0 7.8-.4a2.6 2.6 0 0 0 1.8-1.8A27 27 0 0 0 22 12a27 27 0 0 0-.4-4.8zM10 15V9l5.2 3z"/></svg>',
}


def top_bar_html() -> str:
  sosmed = (
      f'<a href="https://wa.me/{WA_NUMBER}" target="_blank" rel="noopener" '
      f'aria-label="WhatsApp">{ICONS["wa"]}</a>'
  )
  for url, key, label in [
      (INSTAGRAM_URL, "ig", "Instagram"),
      (FACEBOOK_URL, "fb", "Facebook"),
      (YOUTUBE_URL, "yt", "YouTube"),
  ]:
    if url:
      sosmed += (
          f'<a href="{escape_html(url)}" target="_blank" rel="noopener" '
          f'aria-label="{label}">{ICONS[key]}</a>'
      )
  return (
      '<div class="topbar"><div class="topbar-info">'
      f'<span><i class="ico">📞</i>{escape_html(TELEPON)}</span>'
      f'<span><i class="ico">📍</i>{escape_html(ALAMAT)}</span>'
      f'<span><i class="ico">🕒</i>{escape_html(JAM_BUKA)}</span>'
      f'</div><div class="topbar-social">{sosmed}</div></div>'
  )


def brand_html() -> str:
  logo = (
      f'<img class="brand-logo" src="{LOGO}" alt="">'
      if LOGO
      else '<span class="brand-emoji">🍛</span>'
  )
  return (
      f'<div class="brand">{logo}<div>'
      '<div class="brand-name">Rumah Masak<br>Padang</div>'
      f'<div class="brand-tag">{escape_html(TAGLINE)}</div>'
      "</div></div>"
  )


USP_HTML = (
    '<div class="usp-strip">'
    + "".join(
        f'<div class="usp-item"><span class="usp-ico"><i>{ico}</i></span>'
        f'<span class="usp-txt">{txt}</span></div>'
        for ico, txt in [
            ("👨‍🍳", "Rasa Autentik<br>Khas Padang"),
            ("🛡️", "Bahan Segar<br>Berkualitas"),
            ("🛵", "Pengantaran<br>Cepat &amp; Aman"),
            ("👍", "Harga Bersahabat"),
        ]
    )
    + "</div>"
)

WHY_HTML = (
    '<div class="why-card">'
    '<div class="why-heading">Kenapa Memilih<br>Rumah Masak Padang?</div>'
    + "".join(
        f'<div class="why-row"><span class="chk">✓</span><span>{t}</span></div>'
        for t in [
            "Masakan autentik khas Minang",
            "Dimasak dengan bahan pilihan",
            "Pengantaran tepat waktu",
            "Pemesanan mudah &amp; bisa chat langsung",
        ]
    )
    + '<div class="why-tag">Selamat Menikmati!</div></div>'
)


def sec_head(title: str, desc: str = ""):
  st.markdown(
      f'<div class="sec-head"><span>{escape_html(title)}</span></div>'
      + (f'<div class="sec-desc">{escape_html(desc)}</div>' if desc else ""),
      unsafe_allow_html=True,
  )


def go(page: str):
  st.session_state["page_mode"] = page
  st.rerun()


def flash(msg: str):
  st.session_state["flash"] = msg


def add_to_cart(m: dict):
  st.session_state["cart"][m["id"]] = st.session_state["cart"].get(m["id"], 0) + 1
  flash(f"{m['nama']} masuk keranjang!")
  st.rerun()


def dish_card(m: dict, prefix: str):
  with st.container(key=f"card_{prefix}_{m['id']}"):
    st.image(m["foto_url"], use_container_width=True)
    st.markdown(
        f"<div class='dish-title'>{escape_html(m['nama'])}</div>"
        f"<div class='dish-price'>{rupiah(m['harga'])}</div>",
        unsafe_allow_html=True,
    )
    if st.button(
        "🛒 Pesan Sekarang",
        key=f"{prefix}_add_{m['id']}",
        type="primary",
        use_container_width=True,
    ):
      add_to_cart(m)


# ==========================================
# STATE AWAL
# ==========================================
for k, v in {
    "page_mode": "Beranda",
    "cart": {},
    "kasir_logged": False,
    "admin_logged": False,
    "last_order_id": "",
}.items():
  if k not in st.session_state:
    st.session_state[k] = v

mode = st.session_state["page_mode"]

st.markdown(
    f"<style>{(CSS_BASE + CSS_BTN).replace('__HERO__', get_hero())}</style>",
    unsafe_allow_html=True,
)

if "flash" in st.session_state:
  st.toast(st.session_state.pop("flash"))

# ==========================================
# TOP BAR + NAVBAR
# ==========================================
st.markdown(top_bar_html(), unsafe_allow_html=True)

total_cart_qty = sum(st.session_state["cart"].values())

with st.container(key="navbar"):
  c_brand, n1, n2, n3, n_cart = st.columns(
      [3.4, 1, 1, 1, 2], gap="small", vertical_alignment="center"
  )
  with c_brand:
    st.markdown(brand_html(), unsafe_allow_html=True)
  for col, page, label in [(n1, "Beranda", "Beranda"), (n2, "Menu", "Menu"), (n3, "Chat", "Chat")]:
    with col:
      if st.button(
          label,
          key=f"nav_{page}",
          use_container_width=True,
          type="primary" if mode == page else "secondary",
      ):
        go(page)
  with n_cart:
    if st.button(
        f"🛒 Keranjang ({total_cart_qty})",
        key="nav_cart",
        type="primary",
        use_container_width=True,
    ):
      go("Checkout")

st.write("")
menus_avail = load_menus(only_available=True) if mode in ("Beranda", "Menu", "Checkout") else []

# ==========================================
# BERANDA
# ==========================================
if mode == "Beranda":
  with st.container(key="hero"):
    st.markdown(
        '<div class="hero-kicker">Pesan Sekarang!</div>'
        f'<div class="hero-heading">{NAMA_USAHA}</div>'
        '<p class="hero-sub">Masakan khas Minang, dengan cita rasa autentik, lezat, dan selalu menggugah selera.</p>',
        unsafe_allow_html=True,
    )
    with st.container(key="row_hero"):
      hb1, hb2 = st.columns(2)
      with hb1:
        if st.button("🍽️ Lihat Menu", key="hero_menu", type="primary", use_container_width=True):
          go("Menu")
      with hb2:
        if st.button("🛵 Pesan Sekarang", key="hero_pesan", type="secondary", use_container_width=True):
          go("Checkout")

  st.markdown(USP_HTML, unsafe_allow_html=True)
  sec_head("Menu Favorit", "Nikmati hidangan terbaik pilihan kami")

  favs = menus_avail[:5]
  if not favs:
    st.info("Belum ada menu tersedia.")
  with st.container(key="grid_fav"):
    cols = st.columns([1, 1, 1, 1, 1, 1.3], gap="small")
    for idx in range(5):
      with cols[idx]:
        if idx < len(favs):
          dish_card(favs[idx], "fav")
    with cols[5]:
      st.markdown(WHY_HTML, unsafe_allow_html=True)

# ==========================================
# MENU LENGKAP
# ==========================================
elif mode == "Menu":
  sec_head("Daftar Menu", "Pilih lauk lalu lanjut ke keranjang")
  if not menus_avail:
    st.info("Menu sedang kosong.")
  else:
    with st.container(key="grid_menu"):
      for i in range(0, len(menus_avail), 4):
        cols = st.columns(4, gap="small")
        for j, m in enumerate(menus_avail[i : i + 4]):
          with cols[j]:
            dish_card(m, "menu")

# ==========================================
# CHECKOUT
# ==========================================
elif mode == "Checkout":
  st.subheader("🛒 Keranjang & Kirim Pesanan")
  menu_map = {m["id"]: m for m in menus_avail}
  st.session_state["cart"] = {
      k: v for k, v in st.session_state["cart"].items() if k in menu_map
  }

  if not st.session_state["cart"]:
    st.info("Keranjang kosong. Klik **Pesan Sekarang** pada menu.")
  else:
    total_bayar = 0
    rincian = []
    for mid, qty in list(st.session_state["cart"].items()):
      m = menu_map[mid]
      sub = m["harga"] * qty
      total_bayar += sub
      rincian.append({
          "menu_id": mid,
          "nama": m["nama"],
          "harga": m["harga"],
          "qty": qty,
          "subtotal": sub,
      })
      c1, c2, c3 = st.columns([3, 1.5, 1])
      with c1:
        st.write(f"**{m['nama']}** — {rupiah(m['harga'])} x {qty}")
      with c2:
        new_q = st.number_input(
            "Qty", min_value=0, max_value=30, value=qty, key=f"cq_{mid}"
        )
        if new_q == 0:
          del st.session_state["cart"][mid]
          st.rerun()
        elif new_q != qty:
          st.session_state["cart"][mid] = new_q
          st.rerun()
      with c3:
        st.write(f"**{rupiah(sub)}**")

    st.divider()
    nama_p = st.text_input("Nama Pembeli *", placeholder="Contoh: Raka")
    alamat_meja = st.text_input(
        "Alamat Antar / No. Meja *", placeholder="Contoh: Meja 04 / Jl. Melati"
    )
    penyajian = st.selectbox("Penyajian", ["Bungkus", "Piring"])
    kuah_sambal = st.multiselect(
        "Opsi Kuah & Sambal",
        ["Kuah Gulai", "Sambal Hijau", "Sambal Merah", "Pisah Kuah/Sambal"],
        default=["Kuah Gulai", "Sambal Hijau"],
    )
    catatan = st.text_input("Catatan Tambahan", placeholder="Opsional")

    st.markdown(f"### Total Pembayaran: **{rupiah(total_bayar)}**")
    if st.button("Kirim Pesanan & Mulai Chat", type="primary"):
      if not nama_p.strip() or not alamat_meja.strip():
        st.error("Nama pembeli dan alamat/no. meja wajib diisi.")
      else:
        ringkas = ", ".join([f"{x['nama']} x{x['qty']}" for x in rincian])
        _, dref = orders_ref.add({
            "nama_pembeli": nama_p.strip(),
            "info_meja": alamat_meja.strip(),
            "penyajian": penyajian,
            "kuah_sambal": kuah_sambal,
            "catatan": catatan.strip(),
            "items": rincian,
            "total": total_bayar,
            "status_bayar": "belum_bayar",
            "status_pesanan": "menunggu",
            "chat_logs": [{
                "role": "Pembeli",
                "sender": nama_p.strip(),
                "text": (
                    f"Halo, saya pesan ({penyajian}): {ringkas}. Total"
                    f" {rupiah(total_bayar)}."
                ),
                "jam": datetime.now().strftime("%H:%M"),
            }],
            "last_message_at": datetime.now().isoformat(),
            "tanggal": datetime.now().strftime("%Y-%m-%d"),
            "waktu": datetime.now().isoformat(),
        })
        st.session_state["cart"] = {}
        st.session_state["last_order_id"] = dref.id
        go("Chat")

# ==========================================
# CHAT PESANAN
# ==========================================
elif mode == "Chat":
  st.subheader("💬 Ruang Percakapan Pembeli & Kasir / Admin")
  all_ord = load_orders()
  if not all_ord:
    st.info("Belum ada pesanan.")
  else:
    q_cari = st.text_input(
        "Cari Nama Pembeli atau Kode Pesanan",
        placeholder="Kosongkan untuk melihat pesanan terbaru",
    )
    if q_cari.strip():
      ql = q_cari.strip().lower().lstrip("#")
      daftar = [
          o
          for o in all_ord
          if ql in o.get("nama_pembeli", "").lower()
          or o["id"].lower().startswith(ql)
      ]
    else:
      daftar = all_ord[:8]

    if not daftar:
      st.warning("Pesanan tidak ditemukan.")
    else:
      pilihan = {
          f"#{o['id'][:6].upper()} — {o.get('nama_pembeli')} ({o.get('status_pesanan', 'menunggu')})": (
              o["id"]
          )
          for o in daftar
      }
      idx_def = 0
      if st.session_state["last_order_id"]:
        for idx_p, val_oid in enumerate(pilihan.values()):
          if val_oid == st.session_state["last_order_id"]:
            idx_def = idx_p
            break

      lbl_pil = st.selectbox("Pilih Pesanan", list(pilihan.keys()), index=idx_def)
      oid_aktif = pilihan[lbl_pil]
      doc_aktif = get_order_by_id(oid_aktif)
      if doc_aktif:
        for it in doc_aktif.get("items", []):
          st.caption(f"• {it['nama']} x{it['qty']} = {rupiah(it['subtotal'])}")
        render_chat_panel(
            order_id=oid_aktif,
            viewer_role="Pembeli",
            viewer_label=doc_aktif.get("nama_pembeli", "Pembeli"),
            tag_prefix="pembeli_chat",
        )

# ==========================================
# KASIR
# ==========================================
elif mode == "Kasir":
  st.subheader("🧾 Login & Panel Kasir")
  expected_k_pin = get_pin("kasir_pin", "1234")

  if not st.session_state["kasir_logged"]:
    pin_k = st.text_input("Masukkan PIN Kasir", type="password")
    if st.button("Masuk sebagai Kasir", type="primary"):
      if pin_k == expected_k_pin:
        st.session_state["kasir_logged"] = True
        st.rerun()
      else:
        st.error("PIN Kasir salah.")
  else:
    if st.button("🔒 Keluar Kasir"):
      st.session_state["kasir_logged"] = False
      st.rerun()

    ords = load_orders()
    omzet = sum(
        o.get("total", 0)
        for o in ords
        if o.get("status_bayar") == "lunas"
        and o.get("status_pesanan") != "dibatalkan"
    )
    st.metric("Omzet Lunas", rupiah(omzet))

    for o in ords[:15]:
      oid = o["id"]
      with st.container(border=True):
        st.markdown(
            f"**#{oid[:6].upper()}** — {o.get('nama_pembeli')} "
            f"({o.get('info_meja', '-')}) • **{rupiah(o.get('total', 0))}**"
        )
        for it in o.get("items", []):
          st.caption(f"• {it['nama']} x{it['qty']} = {rupiah(it['subtotal'])}")

        c1, c2, c3 = st.columns([2, 2, 1.3])
        byr_opts = ["belum_bayar", "lunas"]
        psn_opts = ["menunggu", "diproses", "selesai", "dibatalkan"]
        with c1:
          nb = st.selectbox(
              "Pembayaran",
              byr_opts,
              index=byr_opts.index(o.get("status_bayar", "belum_bayar")),
              key=f"kb_{oid}",
          )
        with c2:
          ns = st.selectbox(
              "Status Pesanan",
              psn_opts,
              index=psn_opts.index(o.get("status_pesanan", "menunggu")),
              key=f"ks_{oid}",
          )
        with c3:
          st.write("")
          st.write("")
          if st.button("Simpan", key=f"ku_{oid}", use_container_width=True):
            orders_ref.document(oid).update(
                {"status_bayar": nb, "status_pesanan": ns}
            )
            flash("Status diperbarui.")
            st.rerun()

        render_chat_panel(
            order_id=oid,
            viewer_role="Kasir",
            viewer_label="Kasir Rumah Masak Padang",
            tag_prefix="kasir_panel",
        )

# ==========================================
# ADMIN
# ==========================================
elif mode == "Admin":
  st.subheader("⚙️ Login & Panel Admin")
  expected_a_pin = get_pin("admin_pin", "9999")

  if not st.session_state["admin_logged"]:
    pin_a = st.text_input("Masukkan PIN Admin", type="password")
    if st.button("Masuk sebagai Admin", type="primary"):
      if pin_a == expected_a_pin:
        st.session_state["admin_logged"] = True
        st.rerun()
      else:
        st.error("PIN Admin salah.")
  else:
    if st.button("🔒 Keluar Admin"):
      st.session_state["admin_logged"] = False
      st.rerun()

    t_menu, t_chat, t_tampil = st.tabs(
        ["🍛 Kelola & Edit Menu", "💬 Percakapan Pesanan (Admin)", "🖼️ Tampilan"]
    )
    FOTO_TYPES = ["jpg", "jpeg", "png", "webp"]

    with t_menu:
      with st.form("adm_add_menu", clear_on_submit=True):
        nm = st.text_input("Nama Menu", placeholder="Contoh: Rendang Daging")
        ca, cb = st.columns(2)
        with ca:
          hrg = st.number_input("Harga (Rp)", min_value=1000, step=1000)
        with cb:
          kat = st.selectbox(
              "Kategori", ["Menu Favorit", "Lauk Satuan", "Paket Nasi", "Minuman"]
          )
        f_up = st.file_uploader("Upload foto (dari galeri HP)", type=FOTO_TYPES)
        f_url = st.text_input(
            "Atau tempel URL foto (https://...)",
            placeholder="Kosongkan jika sudah upload foto",
        )
        if st.form_submit_button("Tambah Menu", type="primary"):
          if nm.strip():
            foto = foto_ke_data_uri(f_up) if f_up else f_url.strip()
            menu_ref.add({
                "nama": nm.strip(),
                "harga": int(hrg),
                "kategori": kat,
                "foto_url": foto,
                "tersedia": True,
            })
            refresh_menus()
            flash("Menu ditambahkan.")
            st.rerun()

      for m in load_menus(only_available=False):
        mid = m["id"]
        with st.container(border=True):
          m1, m2, m3 = st.columns([1.2, 2.6, 1.3])
          with m1:
            st.image(m["foto_url"], use_container_width=True)
          with m2:
            st.markdown(f"**{escape_html(m['nama'])}** — {rupiah(m['harga'])}")
            st.caption(
                f"{m.get('kategori', '-')} • "
                f"{'Tersedia' if m.get('tersedia', True) else 'Habis'}"
            )
          with m3:
            av = m.get("tersedia", True)
            if st.button(
                "Set Habis" if av else "Aktifkan",
                key=f"av_{mid}",
                use_container_width=True,
            ):
              menu_ref.document(mid).update({"tersedia": not av})
              refresh_menus()
              st.rerun()
            if st.button("Hapus", key=f"dl_{mid}", use_container_width=True):
              menu_ref.document(mid).delete()
              refresh_menus()
              st.rerun()

          with st.expander("✏️ Edit Nama, Harga & Foto"):
            en = st.text_input("Nama", value=m.get("nama", ""), key=f"en_{mid}")
            eh = st.number_input(
                "Harga (Rp)",
                min_value=1000,
                step=1000,
                value=int(m.get("harga", 20000)),
                key=f"eh_{mid}",
            )
            raw = m.get("foto_raw", "")
            eu = st.file_uploader(
                "Ganti foto (upload)", type=FOTO_TYPES, key=f"eu_{mid}"
            )
            ef = st.text_input(
                "Atau URL foto (https://...)",
                value="" if raw.startswith("data:") else raw,
                key=f"ef_{mid}",
            )
            if raw.startswith("data:"):
              st.caption("Foto saat ini hasil upload. Biarkan kosong agar tidak berubah.")
            if st.button("Simpan Edit", key=f"se_{mid}", type="primary"):
              if en.strip():
                upd = {"nama": en.strip(), "harga": int(eh)}
                if eu:
                  upd["foto_url"] = foto_ke_data_uri(eu)
                elif ef.strip():
                  upd["foto_url"] = ef.strip()
                elif not raw.startswith("data:"):
                  upd["foto_url"] = ""
                menu_ref.document(mid).update(upd)
                refresh_menus()
                flash("Menu diperbarui.")
                st.rerun()

    with t_chat:
      for o in load_orders()[:10]:
        with st.container(border=True):
          render_chat_panel(
              order_id=o["id"],
              viewer_role="Admin",
              viewer_label="Admin Rumah Masak Padang",
              tag_prefix="admin_chat",
          )

    with t_tampil:
      st.caption(
          "Foto latar bagian atas Beranda. Pakai foto lebar (landscape), makanan di sisi kanan."
      )
      hero_up = st.file_uploader("Upload foto hero", type=FOTO_TYPES, key="hero_up")
      h1, h2 = st.columns(2)
      with h1:
        if st.button("Simpan foto hero", type="primary", use_container_width=True):
          if hero_up is None:
            st.error("Pilih foto dulu.")
          else:
            uri = foto_ke_data_uri(hero_up, (1400, 560), 80)
            if uri:
              settings_ref.set({"hero_foto": uri}, merge=True)
              get_hero.clear()
              flash("Foto hero diperbarui.")
              st.rerun()
      with h2:
        if st.button("Pakai foto bawaan", use_container_width=True):
          settings_ref.set({"hero_foto": ""}, merge=True)
          get_hero.clear()
          flash("Kembali ke foto bawaan.")
          st.rerun()

# ==========================================
# FOOTER (login staf disimpan di bawah, bukan di header)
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
    f'<div class="foot">© {datetime.now().year} {NAMA_USAHA} · {escape_html(ALAMAT)}</div>',
    unsafe_allow_html=True,
)
