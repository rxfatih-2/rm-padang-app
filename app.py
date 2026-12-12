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
# DEFAULT TAMPILAN (Bisa diedit dari Admin)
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
    
    # === TEMA & DESAIN BARU ===
    "warna_utama": "#a01812",         # Warna tombol, aksen, header
    "warna_latar": "#fdf7ef",         # Warna background aplikasi
    "hero_judul": "Pesan Sekarang!",
    "hero_sub": "Masakan khas Minang, dengan cita rasa autentik, lezat, dan selalu menggugah selera.",
    "tampilkan_usp": True,            # Sembunyikan/tampilkan bagian bawah hero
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
    ("⏳ Berapa lama?", "Kira-kira berapa lama lagi ya pesanan saya?"),
    ("✅ Sudah bayar", "Saya sudah bayar/transfer, mohon dicek buktinya."),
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
    <text x="300" y="262" text-anchor="middle" fill="#24130d" font-family="Georgia, serif" font-size="28" font-weight="bold">{safe_n}</text>
    <text x="300" y="298" text-anchor="middle" fill="#7a5a48" font-family="Arial, sans-serif" font-size="18">{safe_k}</text>
  </svg>"""
    return f"data:image/svg+xml;utf8,{urllib.parse.quote(svg)}"


ATURAN_FOTO = [
    (("nasi", "rendang"), "nasi_rendang"), (("nasi", "tunjang"), "nasi_tunjang"),
    (("nasi", "ayam"), "nasi_ayam"), (("nasi", "telur"), "nasi_dadar"),
    (("nasi", "telor"), "nasi_dadar"), (("nasi", "dadar"), "nasi_dadar"),
    (("rendang",), "rendang"), (("dendeng",), "dendeng"), (("tunjang",), "tunjang"),
    (("talua",), "teh_talua"), (("es", "teh"), "es_teh"), (("teh",), "teh_hangat"),
    (("balado", "telur"), "telur_balado"), (("balado", "telor"), "telur_balado"),
    (("dadar",), "telur_dadar"), (("telur",), "telur_dadar"), (("telor",), "telur_dadar"),
    (("ayam", "gulai"), "ayam_gulai"), (("ayam",), "ayam_bakar"),
    (("paru",), "paru"), (("nangka",), "nangka"), (("ikan",), "ikan"),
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


def resolve_photo(data: dict) -> str:
    url = (data.get("foto_url") or "").strip()
    if url.startswith(("http://", "https://", "data:image/")) and "unsplash.com" not in url:
        return url
    bawaan = FOTO.get(foto_key(data.get("nama", "")), "")
    if bawaan: return bawaan
    return make_fallback_svg(data.get("nama", "Menu"), data.get("kategori", "Favorit"))


def foto_ke_data_uri(file, ukuran=(600, 400), mutu=82) -> str:
    try:
        from PIL import Image, ImageOps
        img = ImageOps.exif_transpose(Image.open(file)).convert("RGB")
        img = ImageOps.fit(img, ukuran, Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=mutu, optimize=True)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        st.error("Foto tidak bisa dibaca.")
        return ""


def chip(teks: str, nada: str) -> str:
    return f'<span class="chip chip-{nada}">{escape_html(teks)}</span>'


def kode_pesanan(oid: str) -> str:
    return oid[:6].upper()


# ==========================================
# CSS DINAMIS (Mengikuti Tema Admin)
# ==========================================
def B(kind: str, scope: str = "", child: str = "") -> str:
    s = f"{scope} " if scope else ""
    return (
        f'.stApp {s}button[kind^="{kind}"]{child},'
        f'.stApp {s}button[data-testid^="stBaseButton-{kind}"]{child}'
    )

# Template CSS dengan variabel
CSS_TEMPLATE = """
@import url('https://fonts.googleapis.com/css2?family=Kaushan+Script&family=Playfair+Display:wght@700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

#MainMenu, footer, header[data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stDecoration"], [data-testid="stStatusWidget"] { display: none !important; }

.stApp {
  background: var(--bg-color) !important;
  color: #24130d !important;
  font-family: 'Plus Jakarta Sans', sans-serif;
}
.block-container { max-width: 1240px !important; padding: 0 1.2rem 2.5rem !important; }
.stApp h1, .stApp h2, .stApp h3 { color: #24130d !important; }
.stApp [data-testid="stHorizontalBlock"] { gap: .7rem; }

/* Input */
.stApp label p, .stApp [data-testid="stWidgetLabel"] p { color: #3a2418 !important; font-weight: 700 !important; }
.stApp input, .stApp textarea { color: #24130d !important; background: #ffffff !important; }
.stApp [data-baseweb="input"], .stApp [data-baseweb="textarea"], .stApp [data-baseweb="select"] > div {
  background: #ffffff !important; border: 1px solid #dcc9ae !important; border-radius: 10px !important;
}
.stApp [data-baseweb="input"] > div { background: #ffffff !important; border: none !important; }
.stApp [data-baseweb="input"]:focus-within, .stApp [data-baseweb="textarea"]:focus-within {
  border-color: var(--primary) !important; box-shadow: 0 0 0 3px rgba(var(--primary-rgb), .12) !important;
}

/* Top bar */
.topbar {
  background: var(--primary); border-radius: 0 0 12px 12px; padding: 10px 22px;
  display: flex; justify-content: space-between; align-items: center;
  flex-wrap: wrap; gap: 8px 24px; font-size: .85rem; font-weight: 500;
  box-shadow: 0 4px 12px rgba(0,0,0,0.1);
}
.topbar, .topbar * { color: #ffffff !important; }
.topbar-info { display: flex; flex-wrap: wrap; gap: 6px 26px; }
.topbar-social a { display: flex; text-decoration: none; }

/* Navbar */
.st-key-navbar { padding: 10px 4px 6px; }
.st-key-navbar [data-testid="stHorizontalBlock"] { align-items: center; flex-wrap: wrap; }
.brand { display: flex; align-items: center; gap: 12px; }
.brand-logo { height: 64px; width: auto; mix-blend-mode: multiply; }
.brand-emoji { font-size: 2.4rem; }
.brand-name { font-family: 'Playfair Display', Georgia, serif; font-weight: 800; font-size: 1.55rem; line-height: 1.02; color: var(--primary) !important; }
.brand-tag { font-size: .74rem; font-weight: 700; color: #3a2418 !important; margin-top: 5px; }

/* Hero (Gaya Glassmorphism) */
.st-key-hero {
  background:
    linear-gradient(to top, rgba(0,0,0,0.7) 0%, rgba(0,0,0,0.2) 100%),
    url("__HERO__") center / cover no-repeat, #2a0f08;
  border-radius: 24px; padding: 40px; min-height: 380px;
  box-shadow: 0 10px 30px rgba(0,0,0,0.15);
  display: flex; flex-direction: column; justify-content: flex-end;
}
.hero-glass {
  background: rgba(255, 255, 255, 0.15);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.3);
  border-radius: 16px; padding: 24px; max-width: 500px;
}
.hero-kicker { font-family: 'Kaushan Script', cursive; font-size: 1.8rem; color: #f5b82e !important; margin-bottom: 4px;}
.hero-heading { font-family: 'Playfair Display', serif; font-weight: 800; font-size: clamp(2rem, 4vw, 3rem); line-height: 1.1; color: #ffffff !important; margin: 0 0 10px; }
.hero-sub { font-size: 1rem; line-height: 1.5; color: #f0f0f0 !important; margin: 0 0 16px; }

/* USP Floating Cards */
.usp-strip { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin: 24px 0 10px; }
.usp-item {
  background: #ffffff; border-radius: 16px; padding: 16px;
  display: flex; flex-direction: column; align-items: center; text-align: center; gap: 10px;
  box-shadow: 0 4px 15px rgba(0,0,0,0.05); transition: transform 0.3s ease, box-shadow 0.3s ease;
  border: 1px solid #efe3d1;
}
.usp-item:hover { transform: translateY(-5px); box-shadow: 0 8px 25px rgba(0,0,0,0.1); border-color: var(--primary); }
.usp-ico { width: 50px; height: 50px; border-radius: 50%; background: var(--primary); display: flex; align-items: center; justify-content: center; }
.usp-ico i { font-style: normal; font-size: 1.4rem; filter: brightness(0) invert(1); }
.usp-txt { font-weight: 700; font-size: .9rem; line-height: 1.3; color: #24130d !important; }

/* Judul seksi */
.sec-head { display: flex; align-items: center; justify-content: center; gap: 18px; margin: 30px 0 10px; }
.sec-head span { font-family: 'Playfair Display', serif; font-weight: 800; font-size: 2rem; color: var(--primary) !important; }
.sec-head::before, .sec-head::after { content: ""; height: 2px; width: min(18vw, 170px); background: var(--primary); opacity: .5; }

/* Kartu menu */
[class*="st-key-card_"] {
  background: #ffffff; border: 1px solid #efe3d1; border-radius: 16px; overflow: hidden;
  box-shadow: 0 4px 14px rgba(94,50,20,.08); padding: 0 0 14px 0; gap: .3rem;
  transition: transform 0.2s;
}
[class*="st-key-card_"]:hover { transform: translateY(-4px); box-shadow: 0 8px 20px rgba(94,50,20,.15); }
[class*="st-key-card_"] [data-testid="stImage"] img { width: 100%; aspect-ratio: 3 / 2; object-fit: cover; border-radius: 0; display: block; }
.dish-title { font-weight: 800; font-size: .98rem; text-align: center; color: #21110c !important; padding: 8px 10px 0; }
.dish-price { font-weight: 700; font-size: .95rem; text-align: center; color: var(--primary) !important; margin-bottom: 4px; }

/* Panel & Empty State */
[class*="st-key-panel_"] { background: #ffffff; border: 1px solid #ecdcc6; border-radius: 16px; padding: 20px; box-shadow: 0 4px 16px rgba(94,50,20,.08); }
.empty { text-align: center; background: #ffffff; border: 1px dashed #d8c3a5; border-radius: 16px; padding: 34px 18px; margin: 8px auto; max-width: 520px; }
.empty .e-ico { font-size: 3rem; margin-bottom: 10px;}
.empty .e-ttl { font-family: 'Playfair Display', serif; font-weight: 800; font-size: 1.3rem; color: #24130d !important; }
.empty .e-txt { color: #6a5043 !important; font-size: .92rem; }

/* Kasir */
.kasir-empty { text-align: center; background: linear-gradient(135deg, #fffaf4 0%, #fdf2e6 100%); border: 2px dashed #dcc9ae; border-radius: 20px; padding: 40px 24px; margin: 20px auto; max-width: 560px; }
.kasir-avatar { font-size: 4rem; margin-bottom: 8px; }
.kasir-status { display: inline-block; background: #e8f5e9; color: #2e7d32 !important; font-size: .78rem; font-weight: 800; padding: 4px 12px; border-radius: 999px; margin-bottom: 12px; }
.kasir-online-pill { display: inline-block; background: #e8f5e9; color: #2e7d32 !important; font-size: .75rem; font-weight: 800; padding: 4px 12px; border-radius: 999px; }

/* Keranjang */
[class*="st-key-cart_"] { background: #ffffff; border: 1px solid #ecdcc6; border-radius: 14px; padding: 10px 12px; box-shadow: 0 2px 10px rgba(94,50,20,.06); gap: 0; }
[class*="st-key-cart_"] [data-testid="stImage"] img { border-radius: 10px; aspect-ratio: 1 / 1; object-fit: cover; width: 100%; }
[class*="st-key-rowcart_"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: .7rem; align-items: center; }
[class*="st-key-rowcart_"] :is([data-testid="stColumn"], [data-testid="column"]) { min-width: 0 !important; width: auto !important; }
[class*="st-key-rowcart_"] :is([data-testid="stColumn"], [data-testid="column"]):nth-child(1) { flex: 0 0 72px !important; }
[class*="st-key-rowcart_"] :is([data-testid="stColumn"], [data-testid="column"]):nth-child(2) { flex: 1 1 0 !important; }
[class*="st-key-rowcart_"] :is([data-testid="stColumn"], [data-testid="column"]):nth-child(3) { flex: 0 0 108px !important; }
.cart-name { font-weight: 800; font-size: .98rem; color: #21110c !important; line-height: 1.25; }
.cart-sub { font-weight: 800; font-size: .95rem; color: var(--primary) !important; margin-top: 2px; }
.qty { font-weight: 800; min-width: 1.5rem; text-align: center; color: #21110c !important; }
.sum-total { display: flex; justify-content: space-between; align-items: baseline; border-top: 1.5px dashed #dcc9ae; margin: 8px 0 12px; padding-top: 12px; font-weight: 800; color: #24130d !important; }
.sum-total span:last-child { font-size: 1.5rem; color: var(--primary) !important; }

/* Chat */
.chat-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; flex-wrap: wrap; margin-bottom: 10px; }
.chat-code { font-family: 'Playfair Display', serif; font-weight: 800; font-size: 1.3rem; color: var(--primary) !important; }
.chat-online { font-size: .74rem; color: #2e7d32 !important; font-weight: 700; margin-top: 4px; }
.chip { display: inline-block; font-size: .74rem; font-weight: 800; padding: 4px 11px; border-radius: 999px; }
.chip-amber { background: #fdecc8; color: #7a4d00 !important; } .chip-blue { background: #dcebff; color: #14478a !important; }
.chip-green { background: #d9f2df; color: #17602b !important; } .chip-red { background: #fddcda; color: #8f1d18 !important; }
.chip-gray { background: #e8e2da; color: #4a3f37 !important; }
.chat-wrap { background: #faf4ec; border: 1px solid #ecdcc6; border-radius: 14px; padding: 10px; margin-bottom: 10px; }
.chat-scroll { display: flex; flex-direction: column-reverse; max-height: 380px; overflow-y: auto; padding: 2px; }
.c-row-r { display: flex; justify-content: flex-end; margin-bottom: 8px; } .c-row-l { display: flex; justify-content: flex-start; margin-bottom: 8px; }
.c-bub-r { max-width: 82%; background: var(--primary) !important; border-radius: 16px 16px 4px 16px; padding: 8px 12px; } .c-bub-r, .c-bub-r * { color: #ffffff !important; }
.c-bub-l { max-width: 82%; background: #ffffff !important; border: 1px solid #e3d3bc; border-radius: 16px 16px 16px 4px; padding: 8px 12px; } .c-bub-l, .c-bub-l * { color: #24130d !important; }
.c-meta { font-size: .72rem; font-weight: 800; margin-bottom: 2px; } .c-txt { font-size: .92rem; line-height: 1.4; } .c-time { font-size: .68rem; text-align: right; opacity: .75; margin-top: 3px; }
.bukti-img { max-width: 220px; border-radius: 10px; border: 1px solid #e3d3bc; margin-top: 6px; display: block; }

/* Dashboard kasir */
.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 6px 0 14px; }
.stat { background: #ffffff; border: 1px solid #ecdcc6; border-radius: 14px; padding: 12px 14px; }
.stat-l { font-size: .78rem; color: #6a5043 !important; font-weight: 600; }
.stat-v { font-family: 'Playfair Display', serif; font-weight: 800; font-size: 1.35rem; color: #21110c !important; margin-top: 2px; }

/* HP */
@media (max-width: 820px) {
  .usp-strip { grid-template-columns: repeat(2, 1fr); gap: 10px; }
  .st-key-hero { padding: 20px; min-height: 300px; }
  .hero-glass { max-width: 100%; padding: 16px; }
}
@media (max-width: 640px) {
  .topbar { padding: 8px 14px; font-size: .76rem; } .topbar-info { flex-direction: column; gap: 2px; }
  .brand-logo { height: 50px; } .brand-name { font-size: 1.3rem; }
  .stats { grid-template-columns: repeat(2, 1fr); }
  [class*="st-key-panel_"] { padding: 14px; }
  .st-key-navbar :is([data-testid="stColumn"], [data-testid="column"]):first-child { flex: 1 1 100% !important; min-width: 100% !important; }
  .st-key-navbar :is([data-testid="stColumn"], [data-testid="column"]) { flex: 1 1 22% !important; min-width: 0 !important; }
  [class*="st-key-grid_"] [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: .6rem; }
  [class*="st-key-grid_"] :is([data-testid="stColumn"], [data-testid="column"]) { flex: 1 1 calc(50% - .6rem) !important; min-width: calc(50% - .6rem) !important; }
  .st-key-grid_fav :is([data-testid="stColumn"], [data-testid="column"]):last-child { flex: 1 1 100% !important; min-width: 100% !important; }
}
"""

def build_css(warna_utama, warna_latar):
    # Konversi hex ke RGB untuk shadow (opsional, pake default jika gagal)
    try:
        h = warna_utama.lstrip('#')
        rgb = tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
        rgb_str = f"{rgb[0]},{rgb[1]},{rgb[2]}"
    except:
        rgb_str = "160,24,18"

    css_vars = f":root {{ --primary: {warna_utama}; --primary-rgb: {rgb_str}; --bg-color: {warna_latar}; }}"
    
    # Inject CSS variables
    base = css_vars + CSS_TEMPLATE
    return base

CSS_BTN = (
    B("primary") + "{background:var(--primary) !important;color:#fff !important;"
    "border:1px solid rgba(0,0,0,0.1) !important;border-radius:999px !important;"
    "font-weight:700 !important;min-height:2.4rem;white-space:nowrap;}"
    + B("primary", child=":hover") + "{filter: brightness(1.1) !important;}"
    + B("primary", child=" *") + "{color:#fff !important;}"
    + B("secondary") + "{background:#fff !important;color:#24130d !important;"
    "border:1px solid #cbb69a !important;border-radius:999px !important;"
    "font-weight:700 !important;min-height:2.4rem;}"
    + B("secondary", child=" *") + "{color:#24130d !important;}"
    + B("primary", ".st-key-navbar") + "{border-radius:10px !important;}"
    + B("secondary", ".st-key-navbar") + "{background:transparent !important;"
    "border:none !important;box-shadow:none !important;border-radius:10px !important;}"
    + B("secondary", ".st-key-navbar", ":hover") + "{background:rgba(0,0,0,0.05) !important;}"
    + B("primary", ".st-key-nav_cart") + "{border-radius:999px !important;}"
    + B("secondary", ".st-key-hero") + "{background:transparent !important;"
    "border:2px solid #fff !important;}"
    + B("secondary", ".st-key-hero", " *") + "{color:#fff !important;}"
    + B("primary", '[class*="st-key-card_"]') + "{font-size:.82rem !important;"
    "padding:.2rem .4rem !important;}"
    + B("secondary", '[class*="st-key-step_"]') + "{border-radius:50% !important;"
    "min-height:2rem !important;width:2rem !important;padding:0 !important;"
    "font-size:1.1rem !important;}"
    + B("primary", ".st-key-cta") + "{min-height:3rem !important;font-size:1rem !important;}"
    + B("secondary", '[class*="st-key-row_qr_"]') + "{font-size:.76rem !important;"
    "min-height:2rem !important;padding:.1rem .4rem !important;}"
    + B("secondary", '[class*="st-key-row_qb_"]') + "{font-size:.76rem !important;"
    "min-height:2rem !important;padding:.1rem .4rem !important;}"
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


# ==========================================
# TAMPILAN SETTINGS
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
# MENU & PESANAN LOGIC
# ==========================================
def tambah_menu_bawaan(nama: str, harga: int, kategori: str):
    menu_ref.add({"nama": nama, "harga": harga, "kategori": kategori, "tersedia": True, "foto_url": ""})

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
        if only_available and not data.get("tersedia", True): continue
        data["foto_raw"] = (data.get("foto_url") or "").strip()
        data["foto_url"] = resolve_photo(data)
        out.append(data)
    out.sort(key=urutan)
    return out

def lengkapi_menu_bawaan() -> int:
    sudah_ada = {foto_key(m.get("nama", "")) for m in _load_menus_raw()}
    tambah = 0
    for nama, harga, kategori in DEFAULT_MENU:
        if foto_key(nama) in sudah_ada: continue
        tambah_menu_bawaan(nama, harga, kategori)
        tambah += 1
    refresh_menus()
    return tambah

def load_orders():
    out = []
    for doc in orders_ref.stream():
        d = doc.to_dict()
        d["id"] = doc.id
        out.append(d)
    out.sort(key=lambda x: x.get("waktu", ""), reverse=True)
    return out

def get_order_by_id(oid: str):
    if not oid: return None
    snap = orders_ref.document(oid).get()
    if not snap.exists: return None
    data = snap.to_dict()
    data["id"] = snap.id
    return data

def append_chat(oid: str, role_type: str, sender_name: str, text: str, image_data: str = ""):
    clean = text.strip()
    if not clean and not image_data: return
    entry = {"role": role_type, "sender": sender_name, "text": clean, "jam": datetime.now().strftime("%H:%M")}
    if image_data: entry["image"] = image_data
    orders_ref.document(oid).update({
        "chat_logs": firestore.ArrayUnion([entry]),
        "last_message_at": datetime.now().isoformat(),
    })

def update_status(oid: str, status_pesanan: str, status_bayar: str):
    orders_ref.document(oid).update({"status_pesanan": status_pesanan, "status_bayar": status_bayar})

def get_pin(key_name: str, default_val: str) -> str:
    if "auth" in st.secrets and key_name in st.secrets["auth"]: return str(st.secrets["auth"][key_name])
    return default_val

def label_pesanan(o: dict) -> str:
    st_p = STATUS_PESANAN.get(o.get("status_pesanan", "menunggu"), ("-", "gray"))[0]
    mp = o.get("metode_bayar", "Cash")
    return f"#{kode_pesanan(o['id'])} · {o.get('nama_pembeli', '-')} · {rupiah(o.get('total', 0))} · {st_p} · {mp}"

# Persistensi URL
def set_active_order(oid: str):
    st.session_state["last_order_id"] = oid
    st.query_params["order"] = oid

def restore_active_order():
    if "last_order_id" not in st.session_state or not st.session_state["last_order_id"]:
        oid = st.query_params.get("order", "")
        if oid: st.session_state["last_order_id"] = oid


# ==========================================
# PANEL CHAT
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

    baris_item = "".join(f"<div><span>{escape_html(it.get('nama', ''))} × {it.get('qty', 1)}</span><span>{rupiah(it.get('subtotal', 0))}</span></div>" for it in order_doc.get("items", []))
    hint = f'<div class="chat-hint">Simpan kode <b>#{kode}</b> untuk membuka chat ini lagi.</div>' if viewer_role == "Pembeli" else ""
    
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

        img_html = f'<div><img src="{img}" class="bukti-img"/></div>' if img else ""
        html_msgs.append(
            f"<div class='{row_c}'><div class='{bub_c}'>"
            f"<div class='c-meta'>{lbl}</div>"
            + (f"<div class='c-txt'>{txt}</div>" if txt else "") + img_html
            + f"<div class='c-time'>{jam}</div></div></div>"
        )

    isi = "".join(reversed(html_msgs)) if html_msgs else "<div class='c-empty'>Belum ada pesan.</div>"
    st.markdown(f"<div class='chat-wrap'><div class='chat-scroll'>{isi}</div></div>", unsafe_allow_html=True)

    if viewer_role in ["Kasir", "Admin"]:
        with st.container(key=f"row_qr_{tag_prefix}_{order_id}"):
            qc1, qc2 = st.columns(2)
            for idx_q, (q_lbl, q_txt) in enumerate(QUICK_REPLIES):
                with qc1 if idx_q % 2 == 0 else qc2:
                    if st.button(f"⚡ {q_lbl}", key=f"q_{tag_prefix}_{order_id}_{idx_q}", use_container_width=True):
                        append_chat(order_id, viewer_role, viewer_label, q_txt)
                        st.rerun(scope="fragment")

        with st.container(key=f"row_status_{tag_prefix}_{order_id}"):
            s1, s2, s3 = st.columns(3)
            with s1:
                if st.button("✅ Lunas", key=f"st_lunas_{order_id}", use_container_width=True, type="primary"):
                    update_status(order_id, "selesai", "lunas")
                    append_chat(order_id, viewer_role, viewer_label, "✅ Pembayaran lunas, pesanan selesai.")
                    st.rerun(scope="fragment")
            with s2:
                if st.button("🍽️ Selesai", key=f"st_selesai_{order_id}", use_container_width=True):
                    update_status(order_id, "selesai", order_doc.get("status_bayar", "belum_bayar"))
                    append_chat(order_id, viewer_role, viewer_label, "🍽️ Pesanan sudah selesai.")
                    st.rerun(scope="fragment")
            with s3:
                if st.button("❌ Batal", key=f"st_batal_{order_id}", use_container_width=True):
                    update_status(order_id, "dibatalkan", order_doc.get("status_bayar", "belum_bayar"))
                    append_chat(order_id, viewer_role, viewer_label, "❌ Pesanan dibatalkan.")
                    st.rerun(scope="fragment")

    if viewer_role == "Pembeli":
        with st.container(key=f"row_qb_{tag_prefix}_{order_id}"):
            qc1, qc2 = st.columns(2)
            for idx_q, (q_lbl, q_txt) in enumerate(QUICK_REPLIES_BUYER):
                with qc1 if idx_q % 2 == 0 else qc2:
                    if st.button(q_lbl, key=f"qb_{tag_prefix}_{order_id}_{idx_q}", use_container_width=True):
                        append_chat(order_id, "Pembeli", viewer_label, q_txt)
                        st.rerun(scope="fragment")

    with st.container(key=f"rowc_{tag_prefix}_{order_id}"):
        with st.form(key=f"fchat_{tag_prefix}_{order_id}", clear_on_submit=True):
            c_t, c_b = st.columns([4, 1])
            with c_t: msg_in = st.text_input("Pesan", placeholder="Ketik pesan...", label_visibility="collapsed")
            with c_b: send_btn = st.form_submit_button("Kirim", type="primary", use_container_width=True)
            if send_btn and msg_in.strip():
                append_chat(order_id, viewer_role, viewer_label, msg_in)
                st.rerun(scope="fragment")


# ==========================================
# KOMPONEN UI
# ==========================================
ICONS = {
    "wa": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#fff" stroke-width="2"><path d="M3 21l1.6-4.8A8.5 8.5 0 1 1 8 19.5z"/><path d="M9 9c0 3 3 6 6 6l1-1.5-2-1-1 .7c-1-.4-1.8-1.2-2.2-2.2l.7-1-1-2z"/></svg>',
    "ig": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#fff" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="#fff"/></svg>',
    "fb": '<svg viewBox="0 0 24 24" width="19" height="19" fill="#fff"><path d="M14 8V6.5c0-.8.2-1.2 1.3-1.2H17V2h-2.6C11.6 2 10.5 3.6 10.5 6v2H8v3.3h2.5V22H14V11.3h2.7L17 8z"/></svg>',
    "yt": '<svg viewBox="0 0 24 24" width="21" height="21" fill="#fff"><path d="M21.6 7.2a2.6 2.6 0 0 0-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4A2.6 2.6 0 0 0 2.4 7.2 27 27 0 0 0 2 12a27 27 0 0 0 .4 4.8 2.6 2.6 0 0 0 1.8 1.8C5.8 19 12 19 12 19s6.2 0 7.8-.4a2.6 2.6 0 0 0 1.8-1.8A27 27 0 0 0 22 12a27 27 0 0 0-.4-4.8zM10 15V9l5.2 3z"/></svg>',
}

def top_bar_html() -> str:
    sosmed = f'<a href="https://wa.me/{WA_NUMBER}" target="_blank">{ICONS["wa"]}</a>'
    for url, key, label in [(INSTAGRAM_URL, "ig", "IG"), (FACEBOOK_URL, "fb", "FB"), (YOUTUBE_URL, "yt", "YT")]:
        if url: sosmed += f'<a href="{escape_html(url)}" target="_blank">{ICONS[key]}</a>'
    return (
        '<div class="topbar"><div class="topbar-info">'
        f'<span><i class="ico">📞</i>{escape_html(TELEPON)}</span>'
        f'<span><i class="ico">📍</i>{escape_html(ALAMAT)}</span>'
        f'<span><i class="ico">🕒</i>{escape_html(JAM_BUKA)}</span>'
        f'</div><div class="topbar-social">{sosmed}</div></div>'
    )

def brand_html() -> str:
    logo = f'<img class="brand-logo" src="{LOGO}" alt="">' if LOGO else '<span class="brand-emoji">🍛</span>'
    return f'<div class="brand">{logo}<div><div class="brand-name">{_split_brand(NAMA_USAHA)}</div><div class="brand-tag">{escape_html(TAGLINE)}</div></div></div>'

def sec_head(title: str, desc: str = ""):
    st.markdown(f'<div class="sec-head"><span>{escape_html(title)}</span></div>' + (f'<div class="sec-desc">{escape_html(desc)}</div>' if desc else ""), unsafe_allow_html=True)

def empty_state(ikon: str, judul: str, teks: str):
    st.markdown(f'<div class="empty"><div class="e-ico">{ikon}</div><div class="e-ttl">{escape_html(judul)}</div><div class="e-txt">{escape_html(teks)}</div></div>', unsafe_allow_html=True)

def panel_title(judul: str, sub: str = ""):
    st.markdown(f'<div class="panel-title">{escape_html(judul)}</div>' + (f'<div class="panel-sub">{escape_html(sub)}</div>' if sub else ""), unsafe_allow_html=True)

def go(page: str):
    st.session_state["page_mode"] = page
    st.rerun()

def flash(msg: str): st.session_state["flash"] = msg

def add_to_cart(m: dict):
    st.session_state["cart"][m["id"]] = st.session_state["cart"].get(m["id"], 0) + 1
    flash(f"{m['nama']} masuk keranjang!")
    st.rerun()

def ubah_qty(mid: str, delta: int):
    q = st.session_state["cart"].get(mid, 0) + delta
    if q <= 0: st.session_state["cart"].pop(mid, None)
    else: st.session_state["cart"][mid] = min(q, 30)
    st.rerun()

def dish_card(m: dict, prefix: str):
    with st.container(key=f"card_{prefix}_{m['id']}"):
        st.image(m["foto_url"], use_container_width=True)
        st.markdown(f"<div class='dish-title'>{escape_html(m['nama'])}</div><div class='dish-price'>{rupiah(m['harga'])}</div>", unsafe_allow_html=True)
        if st.button("🛒 Pesan", key=f"{prefix}_add_{m['id']}", type="primary", use_container_width=True):
            add_to_cart(m)

def login_panel(judul: str, pin_benar: str, state_key: str, tombol: str):
    if st.session_state[state_key]: return True
    with st.container(key="panel_login"):
        panel_title(judul, "Masukkan PIN untuk melanjutkan.")
        with st.form(f"form_{state_key}"):
            pin = st.text_input("PIN", type="password", placeholder="••••")
            if st.form_submit_button(tombol, type="primary", use_container_width=True):
                if pin == pin_benar:
                    st.session_state[state_key] = True
                    st.rerun()
                else: st.error("PIN salah.")
    return False

def render_uploader_bukti(oid: str, role: str, sender_name: str):
    with st.expander("📎 Kirim Bukti Bayar / Gambar QR", expanded=False):
        up = st.file_uploader("Pilih gambar (JPG/PNG)", type=["jpg", "jpeg", "png"], key=f"bukti_up_{role}_{oid}")
        if up is not None:
            uri = foto_ke_data_uri(up, (500, 500), 80)
            if uri and st.button("📤 Kirim Gambar", key=f"bukti_send_{role}_{oid}", type="primary"):
                append_chat(oid, role, sender_name, "📎 Bukti pembayaran", image_data=uri)
                st.rerun()


# ==========================================
# STATE AWAL
# ==========================================
for k, v in {"page_mode": "Beranda", "cart": {}, "kasir_logged": False, "admin_logged": False, "last_order_id": "", "kat_filter": "Semua"}.items():
    if k not in st.session_state: st.session_state[k] = v

restore_active_order()
mode = st.session_state["page_mode"]

# Inject Tema Dinamis
css_generated = build_css(tampilan["warna_utama"], tampilan["warna_latar"]) + CSS_BTN
st.markdown(f"<style>{css_generated.replace('__HERO__', get_hero())}</style>", unsafe_allow_html=True)

if "flash" in st.session_state: st.toast(st.session_state.pop("flash"))

# ==========================================
# TOP BAR + NAVBAR
# ==========================================
st.markdown(top_bar_html(), unsafe_allow_html=True)
total_cart_qty = sum(st.session_state["cart"].values())

with st.container(key="navbar"):
    c_brand, n1, n2, n3, n_cart = st.columns([3.4, 1, 1, 1, 2], gap="small", vertical_alignment="center")
    with c_brand: st.markdown(brand_html(), unsafe_allow_html=True)
    for col, page, label in [(n1, "Beranda", "Beranda"), (n2, "Menu", "Menu"), (n3, "Chat", "Chat")]:
        with col:
            if st.button(label, key=f"nav_{page}", use_container_width=True, type="primary" if mode == page else "secondary"): go(page)
    with n_cart:
        if st.button(f"🛒 Keranjang ({total_cart_qty})", key="nav_cart", type="primary", use_container_width=True): go("Checkout")

st.write("")
menus_avail = load_menus(only_available=True) if mode in ("Beranda", "Menu", "Checkout") else []

# ==========================================
# BERANDA
# ==========================================
if mode == "Beranda":
    with st.container(key="hero"):
        st.markdown(
            f'<div class="hero-glass">'
            f'<div class="hero-kicker">{escape_html(tampilan["hero_judul"])}</div>'
            f'<div class="hero-heading">{escape_html(NAMA_USAHA)}</div>'
            f'<p class="hero-sub">{escape_html(tampilan["hero_sub"])}</p>'
            f'</div>',
            unsafe_allow_html=True,
        )
        # Tombol Hero ditaruh di bawah glass
        st.write("")
        hb1, hb2, _ = st.columns([1, 1, 2])
        with hb1:
            if st.button("🍽️ Lihat Menu", key="hero_menu", type="primary", use_container_width=True): go("Menu")
        with hb2:
            # --- PERBAIKAN ALUR: Diarahkan ke Menu, bukan Checkout kosong ---
            if st.button("🛵 Pesan Sekarang", key="hero_pesan", type="secondary", use_container_width=True): go("Menu")

    if tampilan.get("tampilkan_usp", True):
        st.markdown(
            '<div class="usp-strip">'
            + "".join(
                f'<div class="usp-item"><span class="usp-ico"><i>{ico}</i></span><span class="usp-txt">{txt}</span></div>'
                for ico, txt in [("👨‍🍳", "Rasa Autentik"), ("🛡️", "Bahan Segar"), ("🛵", "Cepat & Aman"), ("👍", "Harga Bersahabat")]
            ) + "</div>", unsafe_allow_html=True
        )

    sec_head("Menu Favorit", "Nikmati hidangan terbaik pilihan kami")
    favs = menus_avail[:4]
    if not favs:
        st.info("Belum ada menu tersedia.")
    with st.container(key="grid_fav"):
        cols = st.columns(4, gap="small")
        for idx in range(4):
            with cols[idx]:
                if idx < len(favs): dish_card(favs[idx], "fav")

# ==========================================
# MENU LENGKAP
# ==========================================
elif mode == "Menu":
    sec_head("Daftar Menu", "Pilih menu favorit Anda lalu lanjut ke keranjang")
    filter_opsi = [("Semua", None), ("Lauk", "Lauk Satuan"), ("Paket Nasi", "Paket Nasi"), ("Minuman", "Minuman")]
    
    with st.container(key="row_filter"):
        f_cols = st.columns(len(filter_opsi))
        for f_col, (f_lbl, _) in zip(f_cols, filter_opsi):
            with f_col:
                if st.button(f_lbl, key=f"flt_{f_lbl}", use_container_width=True, type="primary" if st.session_state["kat_filter"] == f_lbl else "secondary"):
                    st.session_state["kat_filter"] = f_lbl
                    st.rerun()

    kat_pilih = dict(filter_opsi).get(st.session_state["kat_filter"])
    tampil = [m for m in menus_avail if kat_pilih is None or m.get("kategori") == kat_pilih]
    st.write("")
    if not tampil:
        empty_state("🍽️", "Belum ada menu", "Menu di kategori ini belum tersedia.")
    else:
        with st.container(key="grid_menu"):
            for i in range(0, len(tampil), 4):
                cols = st.columns(4, gap="small")
                for j, m in enumerate(tampil[i : i + 4]):
                    with cols[j]: dish_card(m, "menu")

# ==========================================
# CHECKOUT
# ==========================================
elif mode == "Checkout":
    sec_head("Keranjang Belanja", "Periksa pesanan Anda, lalu isi data pemesan")
    menu_map = {m["id"]: m for m in menus_avail}
    st.session_state["cart"] = {k: v for k, v in st.session_state["cart"].items() if k in menu_map}

    if not st.session_state["cart"]:
        empty_state("🛒", "Keranjang masih kosong", "Pilih menu favorit Anda, lalu kembali ke sini untuk memesan.")
        with st.container(key="cta_empty"):
            if st.button("🍽️ Lihat Menu", key="empty_menu", type="primary", use_container_width=True): go("Menu")
    else:
        col_l, col_r = st.columns([1.7, 1], gap="large")
        total_bayar = 0
        total_item = 0
        rincian = []

        with col_l:
            # Tombol Tambah Menu ditaruh paling atas agar terlihat jelas
            if st.button("⬅️ Tambah Menu Lain", key="co_tambah", use_container_width=True): go("Menu")
            st.write("")
            
            for mid, qty in list(st.session_state["cart"].items()):
                m = menu_map[mid]
                sub = m["harga"] * qty
                total_bayar += sub
                total_item += qty
                rincian.append({"menu_id": mid, "nama": m["nama"], "harga": m["harga"], "qty": qty, "subtotal": sub})
                
                with st.container(key=f"cart_{mid}"):
                    with st.container(key=f"rowcart_{mid}"):
                        c_img, c_info, c_step = st.columns(3, gap="small", vertical_alignment="center")
                        with c_img: st.image(m["foto_url"], use_container_width=True)
                        with c_info:
                            st.markdown(
                                f"<div class='cart-name'>{escape_html(m['nama'])}</div>"
                                f"<div class='cart-meta'>{rupiah(m['harga'])} × {qty}</div>"
                                f"<div class='cart-sub'>{rupiah(sub)}</div>", unsafe_allow_html=True,
                            )
                        with c_step:
                            with st.container(key=f"step_{mid}"):
                                if st.button("−", key=f"dec_{mid}"): ubah_qty(mid, -1)
                                st.markdown(f"<div class='qty'>{qty}</div>", unsafe_allow_html=True)
                                if st.button("+", key=f"inc_{mid}"): ubah_qty(mid, 1)

        with col_r:
            with st.container(key="panel_order"):
                panel_title("Data Pemesan", "Isi data agar pesanan bisa diproses.")
                nama_p = st.text_input("Nama pembeli", placeholder="Contoh: Raka", key="co_nama")
                alamat_meja = st.text_input("Alamat antar / No. meja", placeholder="Contoh: Meja 04", key="co_alamat")
                penyajian = st.radio("Penyajian", ["Bungkus", "Piring"], horizontal=True, key="co_saji")
                
                metode = st.radio("Metode Pembayaran", ["Cash (di Kasir)", "QRIS"], horizontal=True, key="co_metode")
                if metode == "QRIS":
                    qris_img = tampilan.get("qris_image_url") or ""
                    if qris_img: st.markdown(f'<div class="pay-qris"><img src="{qris_img}"/><div style="font-size:.82rem;">Scan QRIS, lalu kirim bukti bayar di chat.</div></div>', unsafe_allow_html=True)
                    else: st.markdown('<div class="pay-info">📱 <b>QRIS</b>: Silakan scan QRIS di kasir, lalu konfirmasi via chat.</div>', unsafe_allow_html=True)
                else:
                    st.markdown('<div class="pay-info">💵 <b>Cash</b>: Bayar di kasir saat pesanan siap.</div>', unsafe_allow_html=True)

                st.markdown(
                    f'<div class="sum-total"><span>Total Pembayaran</span><span>{rupiah(total_bayar)}</span></div>', unsafe_allow_html=True,
                )
                with st.container(key="cta"):
                    kirim = st.button("Kirim Pesanan", key="co_kirim", type="primary", use_container_width=True)

                if kirim:
                    if not nama_p.strip() or not alamat_meja.strip():
                        st.error("Nama dan alamat wajib diisi.")
                    else:
                        ringkas = ", ".join([f"{x['nama']} x{x['qty']}" for x in rincian])
                        metode_ringkas = "Cash" if metode.startswith("Cash") else "QRIS"
                        jam_sekarang = datetime.now().strftime("%H:%M")

                        chat_awal = [{"role": "Pembeli", "sender": nama_p.strip(), "text": f"Halo, saya pesan: {ringkas}. Total {rupiah(total_bayar)}. Bayar: {metode_ringkas}.", "jam": jam_sekarang}]
                        sapaan = f"Halo {nama_p.strip()}! 👋 Pesanan diterima. Dapur menyiapkan ±10 menit ya. "
                        if metode_ringkas == "QRIS": sapaan += "Jangan lupa kirim bukti bayar di chat ini. 🙏"
                        else: sapaan += "Pembayaran Cash di kasir. 🙏"
                        
                        chat_awal.append({"role": "Kasir", "sender": f"Kasir {NAMA_USAHA}", "text": sapaan, "jam": jam_sekarang})

                        _, dref = orders_ref.add({
                            "nama_pembeli": nama_p.strip(), "info_meja": alamat_meja.strip(), "penyajian": penyajian,
                            "metode_bayar": metode_ringkas, "items": rincian, "total": total_bayar,
                            "status_bayar": "belum_bayar", "status_pesanan": "menunggu",
                            "chat_logs": chat_awal, "last_message_at": datetime.now().isoformat(),
                            "tanggal": datetime.now().strftime("%Y-%m-%d"), "waktu": datetime.now().isoformat(),
                        })
                        st.session_state["cart"] = {}
                        set_active_order(dref.id)
                        flash("Pesanan terkirim! Silakan chat kasir.")
                        go("Chat")

# ==========================================
# CHAT PESANAN (PEMBELI)
# ==========================================
elif mode == "Chat":
    sec_head("Chat Pesanan", "Pantau status dan chat kasir")
    oid_aktif = st.session_state.get("last_order_id", "")

    with st.expander("🔎 Buka pesanan dengan kode", expanded=not oid_aktif):
        kode_in = st.text_input("Kode pesanan (6 karakter)", placeholder="Contoh: RF9HNL", key="chat_kode")
        if st.button("Buka Chat", key="chat_buka", type="primary"):
            kunci = kode_in.strip().lstrip("#").upper()
            cocok = [o for o in load_orders() if kode_pesanan(o["id"]) == kunci] if len(kunci) == 6 else []
            if cocok: set_active_order(cocok[0]["id"]); st.rerun()
            else: st.error("Kode tidak ditemukan.")

    doc_aktif = get_order_by_id(oid_aktif) if oid_aktif else None
    if doc_aktif:
        with st.container(key="panel_chat"):
            render_chat_panel(order_id=oid_aktif, viewer_role="Pembeli", viewer_label=doc_aktif.get("nama_pembeli", "Pembeli"), tag_prefix="pembeli_chat")
        render_uploader_bukti(oid_aktif, "Pembeli", doc_aktif.get("nama_pembeli", "Pembeli"))
    else:
        empty_state("💬", "Belum ada pesanan dibuka", "Buat pesanan dari keranjang, atau masukkan kode pesanan di atas.")

# ==========================================
# KASIR
# ==========================================
elif mode == "Kasir":
    sec_head("Panel Kasir", "Kelola pesanan dan chat pembeli")
    if login_panel("Masuk Kasir", get_pin("kasir_pin", "1234"), "kasir_logged", "Masuk"):
        ords = load_orders()
        hari_ini = datetime.now().strftime("%Y-%m-%d")
        aktif = [o for o in ords if o.get("status_pesanan") != "dibatalkan"]
        omzet = sum(o.get("total", 0) for o in aktif if o.get("status_bayar") == "lunas")
        
        st.markdown(
            f'<div class="stats">'
            f'<div class="stat"><div class="stat-l">Omzet lunas</div><div class="stat-v">{rupiah(omzet)}</div></div>'
            f'<div class="stat"><div class="stat-l">Pesanan hari ini</div><div class="stat-v">{sum(1 for o in ords if o.get("tanggal") == hari_ini)}</div></div>'
            f'<div class="stat"><div class="stat-l">Menunggu</div><div class="stat-v">{sum(1 for o in ords if o.get("status_pesanan") == "menunggu")}</div></div>'
            f'<div class="stat"><div class="stat-l">Belum Bayar</div><div class="stat-v">{sum(1 for o in aktif if o.get("status_bayar") != "lunas")}</div></div>'
            "</div>", unsafe_allow_html=True
        )

        tab_pesan, tab_rekap = st.tabs(["📋 Daftar Pesanan", "📊 Rekap & Bukti Bayar"])

        with tab_pesan:
            if not ords:
                st.markdown('<div class="kasir-empty"><div class="kasir-avatar">🧑‍🍳</div><div class="kasir-status">🟢 Online — Siap Melayani</div><h3>Belum ada pesanan masuk.</h3></div>', unsafe_allow_html=True)
                if st.button("🔄 Refresh", key="kasir_refresh", type="primary"): st.rerun()
            else:
                recent = ords[:30]
                label_map = {o["id"]: label_pesanan(o) for o in recent}
                pilih = st.selectbox("Pilih pesanan", list(label_map.keys()), format_func=lambda i: label_map[i], key="kasir_pick")
                o = next(x for x in recent if x["id"] == pilih)
                
                with st.container(key="panel_kasir"):
                    k1, k2 = st.columns(2)
                    with k1:
                        nb = st.selectbox("Pembayaran", list(STATUS_BAYAR.keys()), index=list(STATUS_BAYAR.keys()).index(o.get("status_bayar", "belum_bayar")), format_func=lambda x: STATUS_BAYAR[x][0], key=f"kb_{pilih}")
                    with k2:
                        ns = st.selectbox("Status pesanan", list(STATUS_PESANAN.keys()), index=list(STATUS_PESANAN.keys()).index(o.get("status_pesanan", "menunggu")), format_func=lambda x: STATUS_PESANAN[x][0], key=f"ks_{pilih}")
                    if st.button("Simpan Perubahan", key=f"ku_{pilih}", type="primary", use_container_width=True):
                        orders_ref.document(pilih).update({"status_bayar": nb, "status_pesanan": ns})
                        st.rerun()
                    st.write("")
                    render_chat_panel(order_id=pilih, viewer_role="Kasir", viewer_label=f"Kasir {NAMA_USAHA}", tag_prefix="kasir_panel")
                
                render_uploader_bukti(pilih, "Kasir", f"Kasir {NAMA_USAHA}")

        with tab_rekap:
            st.markdown("##### 📊 Rekap CSV")
            if ords:
                rows = [{"Kode": kode_pesanan(o["id"]), "Tanggal": o.get("tanggal", ""), "Nama": o.get("nama_pembeli", ""), "Total": o.get("total", 0)} for o in ords]
                csv_buf = io.StringIO()
                writer = csv.DictWriter(csv_buf, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
                st.download_button("⬇️ Download Rekap CSV", data=csv_buf.getvalue().encode("utf-8"), file_name="rekap.csv", mime="text/csv", type="primary")
            else: st.info("Belum ada data.")

            st.divider()
            st.markdown("##### 🧾 Bukti Pembayaran")
            pilihan_bukti = [o for o in ords if any(m.get("image") for m in o.get("chat_logs", []))]
            if not pilihan_bukti: st.info("Belum ada bukti bayar.")
            else:
                label_bukti = {o["id"]: label_pesanan(o) for o in pilihan_bukti}
                pilih_bukti = st.selectbox("Pilih pesanan", list(label_bukti.keys()), format_func=lambda i: label_bukti[i], key="bukti_pick")
                o_bukti = next(x for x in pilihan_bukti if x["id"] == pilih_bukti)
                for idx, m in enumerate(o_bukti.get("chat_logs", [])):
                    if m.get("image"):
                        st.image(m["image"], caption=f"Dari {m.get('sender')}", width=250)
                        st.download_button(f"⬇️ Download Bukti {idx+1}", data=base64.b64decode(m["image"].split(",")[1]), file_name=f"bukti_{idx}.png", mime="image/png", key=f"dl_{idx}")

        if st.button("🔒 Keluar Kasir", key="kasir_out"): st.session_state["kasir_logged"] = False; st.rerun()

# ==========================================
# ADMIN
# ==========================================
elif mode == "Admin":
    sec_head("Panel Admin", "Kelola menu dan tampilan aplikasi")
    if login_panel("Masuk Admin", get_pin("admin_pin", "9999"), "admin_logged", "Masuk"):
        t_menu, t_tampil = st.tabs(["🍛 Kelola Menu", "🎨 Tema & Desain"])
        
        with t_menu:
            semua_menu = load_menus(only_available=False)
            with st.expander("➕ Tambah menu baru"):
                with st.form("adm_add_menu", clear_on_submit=True):
                    nm = st.text_input("Nama menu")
                    hrg = st.number_input("Harga (Rp)", min_value=1000, step=1000)
                    kat = st.selectbox("Kategori", ["Lauk Satuan", "Paket Nasi", "Minuman", "Menu Favorit"])
                    f_up = st.file_uploader("Upload foto", type=["jpg", "jpeg", "png"])
                    if st.form_submit_button("Tambah", type="primary") and nm.strip():
                        menu_ref.add({"nama": nm.strip(), "harga": int(hrg), "kategori": kat, "foto_url": foto_ke_data_uri(f_up) if f_up else "", "tersedia": True})
                        refresh_menus(); st.rerun()

            for m in semua_menu:
                with st.container(border=True):
                    m1, m2, m3 = st.columns([1.2, 2.6, 1.3])
                    with m1: st.image(m["foto_url"], use_container_width=True)
                    with m2: st.markdown(f"**{m['nama']}** — {rupiah(m['harga'])}")
                    with m3:
                        if st.button("Hapus", key=f"dl_{m['id']}", use_container_width=True):
                            menu_ref.document(m["id"]).delete(); refresh_menus(); st.rerun()

        with t_tampil:
            st.caption("Ubah Tema dan Teks Tampilan. Perubahan langsung terlihat.")
            with st.form("form_tampilan"):
                st.markdown("##### 🎨 Tema Warna")
                c1, c2 = st.columns(2)
                with c1: new_warna_utama = st.color_picker("Warna Utama (Tombol/Header)", tampilan["warna_utama"])
                with c2: new_warna_latar = st.color_picker("Warna Latar (Background)", tampilan["warna_latar"])

                st.markdown("##### 📝 Teks Hero")
                new_hero_judul = st.text_input("Teks Kecil (Kicker)", value=tampilan["hero_judul"])
                new_hero_sub = st.text_input("Deskripsi Singkat", value=tampilan["hero_sub"])
                new_usp = st.checkbox("Tampilkan 4 Icon Keunggulan di bawah Hero", value=tampilan["tampilkan_usp"])

                st.markdown("##### 🖼️ Foto Hero")
                hero_up = st.file_uploader("Upload Foto Hero Baru (Landscape)", type=["jpg", "jpeg", "png"])
                hapus_hero = st.checkbox("Kembalikan ke bawaan")

                if st.form_submit_button("💾 Simpan Perubahan", type="primary"):
                    upd = {
                        "warna_utama": new_warna_utama, "warna_latar": new_warna_latar,
                        "hero_judul": new_hero_judul, "hero_sub": new_hero_sub,
                        "tampilkan_usp": new_usp,
                    }
                    if hero_up:
                        uri = foto_ke_data_uri(hero_up, (1400, 560), 80)
                        if uri: upd["hero_foto"] = uri
                    elif hapus_hero: upd["hero_foto"] = ""
                    
                    simpan_tampilan(upd)
                    flash("Tampilan diperbarui!")
                    st.rerun()

        if st.button("🔒 Keluar Admin", key="admin_out"): st.session_state["admin_logged"] = False; st.rerun()

# ==========================================
# FOOTER
# ==========================================
with st.container(key="row_staf"):
    s1, s2 = st.columns(2)
    with s1:
        if st.button("🧾 Kasir", key="staf_kasir", use_container_width=True): go("Kasir")
    with s2:
        if st.button("⚙️ Admin", key="staf_admin", use_container_width=True): go("Admin")

st.markdown(f'<div class="foot">© {datetime.now().year} {escape_html(NAMA_USAHA)}</div>', unsafe_allow_html=True)
