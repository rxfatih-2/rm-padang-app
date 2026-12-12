from datetime import datetime
import io
import base64
import urllib.parse
import csv

import firebase_admin
from firebase_admin import credentials, firestore
import streamlit as st

# Foto bawaan (hero, logo, foto menu) ada di file assets_data.py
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
    "warna_tema": "#A31D1D", # Warna default (merah padang elegan)
    "warna_tema_hover": "#8B1515",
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
    <rect width="600" height="400" fill="#f9fafb"/>
    <circle cx="300" cy="150" r="82" fill="#e5e7eb" opacity="0.5"/>
    <text x="300" y="164" text-anchor="middle" fill="#9ca3af" font-family="sans-serif" font-size="52" font-weight="bold">RM</text>
    <text x="300" y="262" text-anchor="middle" fill="#374151" font-family="sans-serif" font-size="28" font-weight="bold">{safe_n}</text>
    <text x="300" y="298" text-anchor="middle" fill="#6b7280" font-family="sans-serif" font-size="18">{safe_k}</text>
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
    return make_fallback_svg(data.get("nama", "Menu Padang"), data.get("kategori", "Menu Favorit"))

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
# CSS DENGAN VARIABEL WARNA DINAMIS
# ==========================================
def B(kind: str, scope: str = "", child: str = "") -> str:
    s = f"{scope} " if scope else ""
    return (
        f'.stApp {s}button[kind^="{kind}"]{child},'
        f'.stApp {s}button[data-testid^="stBaseButton-{kind}"]{child}'
    )

CSS_BASE = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Playfair+Display:wght@700;800&display=swap');

#MainMenu, footer, header[data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stDecoration"], [data-testid="stStatusWidget"] { display: none !important; }

.stApp {
  background: #f8f9fa !important;
  color: #1f2937 !important;
  font-family: 'Inter', sans-serif;
}
.block-container { max-width: 1200px !important; padding: 0 1.5rem 3rem !important; }
.stApp h1, .stApp h2, .stApp h3 { color: #111827 !important; }
.stApp [data-testid="stHorizontalBlock"] { gap: 1rem; }

/* Input */
.stApp label p, .stApp [data-testid="stWidgetLabel"] p {
  color: #374151 !important; font-weight: 600 !important; font-size: .85rem !important;
}
.stApp input, .stApp textarea { color: #111827 !important; background: #ffffff !important; }
.stApp [data-baseweb="input"], .stApp [data-baseweb="textarea"], .stApp [data-baseweb="select"] > div {
  background: #ffffff !important; border: 1px solid #d1d5db !important; border-radius: 8px !important;
}
.stApp [data-baseweb="input"] > div { background: #ffffff !important; border: none !important; }
.stApp [data-baseweb="input"]:focus-within, .stApp [data-baseweb="textarea"]:focus-within,
.stApp [data-baseweb="select"] > div:focus-within {
  border-color: __PRIMARY__ !important; box-shadow: 0 0 0 3px __PRIMARY_LIGHT__ !important;
}
[class*="st-key-rowc_"] [data-testid="stForm"] { border: none !important; padding: 0 !important; background: transparent !important; }

/* Top bar */
.topbar {
  background: #111827; padding: 12px 24px; border-radius: 0 0 12px 12px;
  display: flex; justify-content: space-between; align-items: center;
  flex-wrap: wrap; gap: 8px 24px; font-size: .85rem; font-weight: 500;
}
.topbar, .topbar * { color: #f3f4f6 !important; }
.topbar-info { display: flex; flex-wrap: wrap; gap: 6px 26px; }
.topbar .ico { font-style: normal; margin-right: 6px; filter: brightness(0) invert(1); }
.topbar-social { display: flex; gap: 14px; align-items: center; }
.topbar-social a { display: flex; text-decoration: none; }

/* Navbar */
.st-key-navbar { padding: 16px 0; border-bottom: 1px solid #e5e7eb; margin-bottom: 20px; background: #ffffff; }
.st-key-navbar [data-testid="stHorizontalBlock"] { align-items: center; }
.brand { display: flex; align-items: center; gap: 12px; }
.brand-logo { height: 56px; width: auto; }
.brand-emoji { font-size: 2rem; }
.brand-name {
  font-family: 'Playfair Display', Georgia, serif; font-weight: 800;
  font-size: 1.4rem; line-height: 1.1; color: __PRIMARY__ !important;
}
.brand-tag { font-size: .75rem; font-weight: 500; color: #6b7280 !important; margin-top: 4px; }

/* Hero - Lebih Clean dan Modern */
.st-key-hero {
  background: #ffffff; border: 1px solid #e5e7eb; border-radius: 16px;
  padding: 0; overflow: hidden; box-shadow: 0 4px 20px rgba(0,0,0,.05); margin-bottom: 24px;
}
.hero-inner { display: flex; flex-direction: column; }
@media (min-width: 768px) { .hero-inner { flex-direction: row; } }
.hero-content { padding: 40px; flex: 1; display: flex; flex-direction: column; justify-content: center; }
.hero-image { flex: 1; min-height: 250px; background: url("__HERO__") center/cover no-repeat; }
.hero-kicker { font-size: .9rem; font-weight: 700; color: __PRIMARY__ !important; letter-spacing: 1px; text-transform: uppercase; margin-bottom: 12px; }
.hero-heading {
  font-family: 'Playfair Display', Georgia, serif; font-weight: 800;
  font-size: clamp(2rem, 4vw, 3rem); line-height: 1.15; color: #111827 !important; margin: 0 0 16px;
}
.hero-sub { font-size: 1.05rem; line-height: 1.6; color: #4b5563 !important; margin: 0 0 24px; }

/* USP - Bentuk Card Elegan */
.usp-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin: 24px 0; }
.usp-card {
  background: #ffffff; border: 1px solid #e5e7eb; border-radius: 12px; padding: 16px;
  display: flex; flex-direction: column; align-items: center; text-align: center; gap: 12px;
  box-shadow: 0 1px 3px rgba(0,0,0,.05); transition: transform 0.2s;
}
.usp-card:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,.08); }
.usp-icon-wrap {
  width: 48px; height: 48px; border-radius: 12px; background: __PRIMARY_LIGHT__;
  display: flex; align-items: center; justify-content: center; color: __PRIMARY__;
}
.usp-icon-wrap i { font-style: normal; font-size: 1.5rem; }
.usp-text { font-weight: 600; font-size: .9rem; color: #374151; line-height: 1.3; }

/* Judul Seksi */
.sec-head { text-align: center; margin: 32px 0 24px; }
.sec-title { font-family: 'Playfair Display', serif; font-weight: 800; font-size: 1.8rem; color: #111827; margin: 0 0 8px; }
.sec-desc { color: #6b7280; font-size: .95rem; }

/* Kartu Menu */
[class*="st-key-card_"] {
  background: #ffffff; border: 1px solid #f3f4f6; border-radius: 12px; overflow: hidden;
  box-shadow: 0 2px 8px rgba(0,0,0,.06); padding: 0 0 16px 0; gap: .2rem;
  transition: transform 0.2s;
}
[class*="st-key-card_"]:hover { transform: translateY(-4px); }
[class*="st-key-card_"] [data-testid="stImage"] img {
  width: 100%; aspect-ratio: 4 / 3; object-fit: cover; border-radius: 0; display: block;
}
[class*="st-key-card_"] .stButton { padding: 0 16px; margin-top: 8px; }
.dish-title { font-weight: 700; font-size: 1rem; text-align: left; color: #111827; padding: 12px 16px 0; line-height: 1.3; }
.dish-price { font-weight: 800; font-size: 1rem; text-align: left; color: __PRIMARY__; padding: 4px 16px 0; }

/* Kartu "Kenapa Memilih" */
.why-card { background: #ffffff; border: 1px solid #e5e7eb; border-radius: 12px; padding: 24px; height: 100%; display: flex; flex-direction: column; justify-content: center; }
.why-heading { font-family: 'Playfair Display', serif; font-weight: 700; color: #111827; font-size: 1.2rem; text-align: center; margin-bottom: 16px; }
.why-row { display: flex; gap: 12px; align-items: flex-start; font-size: .9rem; line-height: 1.4; padding: 8px 0; color: #4b5563; }
.chk { flex: none; width: 20px; height: 20px; border-radius: 50%; background: __PRIMARY_LIGHT__; color: __PRIMARY__; font-size: .7rem; display: flex; align-items: center; justify-content: center; font-weight: bold; }

/* Panel Umum */
[class*="st-key-panel_"] {
  background: #ffffff; border: 1px solid #e5e7eb; border-radius: 16px;
  padding: 24px; box-shadow: 0 4px 20px rgba(0,0,0,.04);
}
.st-key-panel_login { max-width: 400px; margin: 40px auto; }
.panel-title { font-family: 'Playfair Display', serif; font-weight: 800; font-size: 1.4rem; color: #111827; margin: 0 0 4px; }
.panel-sub { font-size: .9rem; color: #6b7280; margin-bottom: 16px; }

/* Kasir Welcome */
.kasir-empty {
  text-align: center; background: #ffffff; border: 2px dashed #d1d5db;
  border-radius: 16px; padding: 48px 24px; margin: 20px auto; max-width: 500px;
}
.kasir-avatar { font-size: 4rem; margin-bottom: 12px; }
.kasir-status { display: inline-block; background: #dcfce7; color: #166534; font-size: .8rem; font-weight: 700; padding: 6px 14px; border-radius: 999px; margin-bottom: 16px; }
.kasir-empty h3 { margin: 8px 0 8px; color: #111827; font-size: 1.3rem; }
.kasir-empty p { color: #6b7280; font-size: .95rem; line-height: 1.6; }
.kasir-tips { background: #fef3c7; border-radius: 8px; padding: 12px 16px; font-size: .85rem; color: #92400e; margin-top: 24px; text-align: left; }
.kasir-online-pill { display: inline-block; background: #dcfce7; color: #166534; font-size: .75rem; font-weight: 700; padding: 6px 14px; border-radius: 999px; }

/* Keranjang */
[class*="st-key-cart_"] { background: #ffffff; border: 1px solid #e5e7eb; border-radius: 12px; padding: 12px 16px; box-shadow: 0 1px 4px rgba(0,0,0,.04); gap: 0; margin-bottom: 12px; }
[class*="st-key-cart_"] [data-testid="stImage"] img { border-radius: 8px; aspect-ratio: 1 / 1; object-fit: cover; width: 100%; }
[class*="st-key-rowcart_"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 1rem; align-items: center; }
[class*="st-key-rowcart_"] :is([data-testid="stColumn"], [data-testid="column"]) { min-width: 0 !important; width: auto !important; }
[class*="st-key-rowcart_"] :is([data-testid="stColumn"], [data-testid="column"]):nth-child(1) { flex: 0 0 80px !important; }
[class*="st-key-rowcart_"] :is([data-testid="stColumn"], [data-testid="column"]):nth-child(2) { flex: 1 1 0 !important; }
[class*="st-key-rowcart_"] :is([data-testid="stColumn"], [data-testid="column"]):nth-child(3) { flex: 0 0 120px !important; }
.cart-name { font-weight: 700; font-size: 1rem; color: #111827; line-height: 1.3; }
.cart-meta { font-size: .85rem; color: #6b7280; margin-top: 4px; }
.cart-sub { font-weight: 700; font-size: 1rem; color: __PRIMARY__; margin-top: 4px; }
[class*="st-key-step_"] { flex-direction: row !important; align-items: center; justify-content: flex-end; gap: 8px !important; }
[class*="st-key-step_"] > div { width: auto !important; flex: 0 0 auto !important; }
.qty { font-weight: 700; min-width: 1.5rem; text-align: center; color: #111827; }

/* Pembayaran & Summary */
.sum-row { display: flex; justify-content: space-between; font-size: .95rem; padding: 8px 0; color: #4b5563; }
.sum-total { display: flex; justify-content: space-between; align-items: baseline; border-top: 2px dashed #e5e7eb; margin: 12px 0 20px; padding-top: 16px; font-weight: 700; color: #111827; }
.sum-total span:last-child { font-size: 1.6rem; color: __PRIMARY__; }
.pay-info { background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 8px; padding: 12px 16px; font-size: .9rem; color: #166534; margin: 12px 0; line-height: 1.5; }
.pay-qris { text-align: center; background: #f9fafb; border: 1px dashed #d1d5db; border-radius: 12px; padding: 16px; margin: 12px 0; }
.pay-qris img { max-width: 180px; height: auto; border-radius: 8px; }

/* Chat */
.chat-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap; margin-bottom: 16px; }
.chat-code { font-weight: 800; font-size: 1.4rem; color: #111827; }
.chat-name { font-size: .9rem; color: #6b7280; margin-top: 4px; }
.chat-chips { display: flex; gap: 8px; flex-wrap: wrap; }
.chip { display: inline-block; font-size: .75rem; font-weight: 700; padding: 4px 12px; border-radius: 999px; }
.chip-amber { background: #fef3c7; color: #92400e; }
.chip-blue { background: #dbeafe; color: #1e40af; }
.chip-green { background: #dcfce7; color: #166534; }
.chip-red { background: #fee2e2; color: #991b1b; }
.chip-gray { background: #f3f4f6; color: #374151; }
.chat-items { background: #f9fafb; border-radius: 12px; padding: 12px 16px; font-size: .9rem; color: #374151; margin-bottom: 16px; border: 1px solid #e5e7eb; }
.chat-items div { display: flex; justify-content: space-between; gap: 12px; padding: 4px 0; }
.chat-items .tot { border-top: 1px dashed #d1d5db; margin-top: 8px; padding-top: 8px; font-weight: 800; color: #111827; }
.chat-wrap { background: #f3f4f6; border: 1px solid #e5e7eb; border-radius: 16px; padding: 16px; margin-bottom: 16px; }
.chat-scroll { display: flex; flex-direction: column-reverse; max-height: 400px; overflow-y: auto; padding: 4px; gap: 12px; }
.c-row-r { display: flex; justify-content: flex-end; }
.c-row-l { display: flex; justify-content: flex-start; }
.c-bub-r { max-width: 80%; background: __PRIMARY__; border-radius: 16px 16px 4px 16px; padding: 10px 14px; box-shadow: 0 1px 2px rgba(0,0,0,.1); }
.c-bub-r, .c-bub-r * { color: #ffffff !important; }
.c-bub-l { max-width: 80%; background: #ffffff; border: 1px solid #e5e7eb; border-radius: 16px 16px 16px 4px; padding: 10px 14px; box-shadow: 0 1px 2px rgba(0,0,0,.05); }
.c-bub-l, .c-bub-l * { color: #111827 !important; }
.c-meta { font-size: .75rem; font-weight: 700; margin-bottom: 4px; }
.c-txt { font-size: .95rem; line-height: 1.5; }
.c-time { font-size: .7rem; text-align: right; opacity: .7; margin-top: 4px; }
.bukti-img { max-width: 100%; border-radius: 8px; margin-top: 8px; display: block; }

/* Stats Kasir */
.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin: 16px 0 24px; }
.stat { background: #ffffff; border: 1px solid #e5e7eb; border-radius: 12px; padding: 16px; box-shadow: 0 1px 3px rgba(0,0,0,.05); }
.stat-l { font-size: .8rem; color: #6b7280; font-weight: 600; }
.stat-v { font-weight: 800; font-size: 1.4rem; color: #111827; margin-top: 4px; }

/* HP */
@media (max-width: 768px) {
  .usp-grid { grid-template-columns: repeat(2, 1fr); }
  .stats { grid-template-columns: repeat(2, 1fr); }
  .hero-inner { flex-direction: column-reverse; }
  .hero-image { min-height: 200px; }
}
"""

def render_css(primary_color):
    p = primary_color.lstrip('#')
    try:
        r, g, b = int(p[0:2], 16), int(p[2:4], 16), int(p[4:6], 16)
        hover = f"#{max(0,r-20):02x}{max(0,g-20):02x}{max(0,b-20):02x}"
        light = f"rgba({r}, {g}, {b}, 0.1)"
    except:
        hover = primary_color
        light = "rgba(0,0,0,0.1)"

    css = CSS_BASE.replace("__PRIMARY__", primary_color).replace("__PRIMARY_HOVER__", hover).replace("__PRIMARY_LIGHT__", light)
    
    btn_css = (
        B("primary") + f"{{background:{primary_color} !important;color:#fff !important;border:1px solid {primary_color} !important;border-radius:8px !important;font-weight:600 !important;min-height:2.5rem;white-space:nowrap;}}"
        + B("primary", child=":hover") + f"{{background:{hover} !important;}}"
        + B("secondary") + f"{{background:#ffffff !important;color:{primary_color} !important;border:1px solid {primary_color} !important;border-radius:8px !important;font-weight:600 !important;min-height:2.5rem;}}"
        + B("secondary", child=" *") + f"{{color:{primary_color} !important;}}"
        + B("secondary", child=":hover") + f"{{background:{light} !important;}}"
        + B("primary", ".st-key-navbar") + "{border-radius:8px !important;}"
        + B("secondary", ".st-key-navbar") + "{background:transparent !important;border:none !important;box-shadow:none !important;}"
        + B("secondary", ".st-key-navbar", ":hover") + f"{{background:{light} !important;}}"
        + B("secondary", '[class*="st-key-step_"]') + "{border-radius:50% !important;min-height:2rem !important;width:2rem !important;padding:0 !important;font-size:1.2rem !important;}"
        + B("secondary", '[class*="st-key-row_qr_"]') + "{font-size:.8rem !important;min-height:2rem !important;padding:.2rem .6rem !important;}"
        + B("secondary", '[class*="st-key-row_qb_"]') + "{font-size:.8rem !important;min-height:2rem !important;padding:.2rem .6rem !important;}"
    )
    st.markdown(f"<style>{css}\n{btn_css}</style>", unsafe_allow_html=True)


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
WARNA_TEMA = tampilan["warna_tema"]

def get_hero() -> str:
    return tampilan.get("hero_foto") or HERO


# ==========================================
# MENU
# ==========================================
def tambah_menu_bawaan(nama: str, harga: int, kategori: str):
    menu_ref.add({
        "nama": nama, "harga": harga, "kategori": kategori,
        "tersedia": True, "foto_url": "", "is_favorit": False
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
    if not oid: return None
    snap = orders_ref.document(oid).get()
    if not snap.exists: return None
    data = snap.to_dict()
    data["id"] = snap.id
    return data

def append_chat(oid: str, role_type: str, sender_name: str, text: str, image_data: str = ""):
    clean = text.strip()
    if not clean and not image_data: return
    entry = {
        "role": role_type,
        "sender": sender_name,
        "text": clean,
        "jam": datetime.now().strftime("%H:%M"),
    }
    if image_data: entry["image"] = image_data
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

    baris_item = "".join(
        f"<div><span>{escape_html(it.get('nama', ''))} × {it.get('qty', 1)}</span>"
        f"<span>{rupiah(it.get('subtotal', 0))}</span></div>"
        for it in order_doc.get("items", [])
    )
    hint = (
        f'<div style="font-size:.8rem; color:#6b7280; margin-bottom:12px;">Simpan kode <b>#{kode}</b> untuk membuka chat ini lagi.</div>'
        if viewer_role == "Pembeli" else ""
    )
    st.markdown(
        '<div class="chat-head"><div>'
        f'<div class="chat-code">Pesanan #{kode}</div>'
        f'<div class="chat-name">{nama_pembeli} · {info_meja} · {penyajian}</div>'
        '<div style="font-size:.8rem; color:#166534; font-weight:600; margin-top:4px;">🟢 Kasir Online</div>'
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
            + (f"<div class='c-txt'>{txt}</div>" if txt else "")
            + img_html
            + f"<div class='c-time'>{jam}</div>"
            f"</div></div>"
        )

    if not html_msgs:
        isi = "<div style='text-align:center; color:#6b7280; padding:20px;'>Belum ada pesan.</div>"
    else:
        isi = "".join(reversed(html_msgs))
    st.markdown(
        f"<div class='chat-wrap'><div class='chat-scroll'>{isi}</div></div>",
        unsafe_allow_html=True,
    )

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
                if st.button("✅ Lunas & Selesai", key=f"st_lunas_{order_id}", use_container_width=True, type="primary"):
                    update_status(order_id, "selesai", "lunas")
                    append_chat(order_id, viewer_role, viewer_label, "✅ Pembayaran lunas, pesanan selesai. Terima kasih!")
                    st.rerun(scope="fragment")
            with s2:
                if st.button("🍽️ Selesai", key=f"st_selesai_{order_id}", use_container_width=True):
                    update_status(order_id, "selesai", order_doc.get("status_bayar", "belum_bayar"))
                    append_chat(order_id, viewer_role, viewer_label, "🍽️ Pesanan sudah selesai. Selamat menikmati!")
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
            with c_t:
                msg_in = st.text_input("Pesan", placeholder="Ketik pesan...", label_visibility="collapsed")
            with c_b:
                send_btn = st.form_submit_button("Kirim", type="primary", use_container_width=True)
            if send_btn and msg_in.strip():
                append_chat(order_id, viewer_role, viewer_label, msg_in)
                st.rerun(scope="fragment")


# ==========================================
# UPLOADER BUKTI BAYAR
# ==========================================
def render_uploader_bukti(oid: str, role: str, sender_name: str):
    with st.expander("📎 Kirim Bukti Bayar / Gambar QR", expanded=False):
        up = st.file_uploader("Pilih gambar (JPG/PNG)", type=["jpg", "jpeg", "png"], key=f"bukti_up_{role}_{oid}")
        if up is not None:
            uri = foto_ke_data_uri(up, (500, 500), 80)
            if uri:
                if st.button("📤 Kirim Gambar", key=f"bukti_send_{role}_{oid}", type="primary"):
                    append_chat(oid, role, sender_name, "📎 Bukti pembayaran", image_data=uri)
                    st.rerun()


# ==========================================
# KOMPONEN UI
# ==========================================
ICONS = {
    "wa": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 21l1.6-4.8A8.5 8.5 0 1 1 8 19.5z"/><path d="M9 9c0 3 3 6 6 6l1-1.5-2-1-1 .7c-1-.4-1.8-1.2-2.2-2.2l.7-1-1-2z"/></svg>',
    "ig": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="#fff" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="#fff"/></svg>',
    "fb": '<svg viewBox="0 0 24 24" width="18" height="18" fill="#fff"><path d="M14 8V6.5c0-.8.2-1.2 1.3-1.2H17V2h-2.6C11.6 2 10.5 3.6 10.5 6v2H8v3.3h2.5V22H14V11.3h2.7L17 8z"/></svg>',
    "yt": '<svg viewBox="0 0 24 24" width="20" height="20" fill="#fff"><path d="M21.6 7.2a2.6 2.6 0 0 0-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4A2.6 2.6 0 0 0 2.4 7.2 27 27 0 0 0 2 12a27 27 0 0 0 .4 4.8 2.6 2.6 0 0 0 1.8 1.8C5.8 19 12 19 12 19s6.2 0 7.8-.4a2.6 2.6 0 0 0 1.8-1.8A27 27 0 0 0 22 12a27 27 0 0 0-.4-4.8zM10 15V9l5.2 3z"/></svg>',
}

def top_bar_html() -> str:
    sosmed = f'<a href="https://wa.me/{WA_NUMBER}" target="_blank" aria-label="WhatsApp">{ICONS["wa"]}</a>'
    for url, key, label in [(INSTAGRAM_URL, "ig", "IG"), (FACEBOOK_URL, "fb", "FB"), (YOUTUBE_URL, "yt", "YT")]:
        if url: sosmed += f'<a href="{escape_html(url)}" target="_blank" aria-label="{label}">{ICONS[key]}</a>'
    return (
        '<div class="topbar"><div class="topbar-info">'
        f'<span><i class="ico">📞</i>{escape_html(TELEPON)}</span>'
        f'<span><i class="ico">📍</i>{escape_html(ALAMAT)}</span>'
        f'<span><i class="ico">🕒</i>{escape_html(JAM_BUKA)}</span>'
        f'</div><div class="topbar-social">{sosmed}</div></div>'
    )

def brand_html() -> str:
    logo = f'<img class="brand-logo" src="{LOGO}" alt="">' if LOGO else '<span class="brand-emoji">🍛</span>'
    return (
        f'<div class="brand">{logo}<div>'
        f'<div class="brand-name">{_split_brand(NAMA_USAHA)}</div>'
        f'<div class="brand-tag">{escape_html(TAGLINE)}</div>'
        "</div></div>"
    )

USP_HTML = (
    '<div class="usp-grid">'
    + "".join(
        f'<div class="usp-card"><div class="usp-icon-wrap"><i>{ico}</i></div>'
        f'<div class="usp-text">{txt}</div></div>'
        for ico, txt in [
            ("👨‍🍳", "Rasa Autentik<br>Khas Padang"),
            ("🛡️", "Bahan Segar<br>Berkualitas"),
            ("🛵", "Pengantaran<br>Cepat & Aman"),
            ("👍", "Harga<br>Bersahabat"),
        ]
    )
    + "</div>"
)

def why_html() -> str:
    return (
        '<div class="why-card">'
        f'<div class="why-heading">Kenapa Memilih Kami?</div>'
        + "".join(
            f'<div class="why-row"><span class="chk">✓</span><span>{t}</span></div>'
            for t in [
                "Masakan autentik khas Minang",
                "Dimasak dengan bahan pilihan",
                "Pengantaran tepat waktu",
                "Pemesanan mudah via Chat",
            ]
        )
        + '</div>'
    )

def sec_head(title: str, desc: str = ""):
    st.markdown(
        f'<div class="sec-head"><div class="sec-title">{escape_html(title)}</div>'
        + (f'<div class="sec-desc">{escape_html(desc)}</div>' if desc else "") + "</div>",
        unsafe_allow_html=True,
    )

def empty_state(ikon: str, judul: str, teks: str):
    st.markdown(
        f'<div style="text-align:center; padding:40px 20px; background:#fff; border-radius:16px; border:1px dashed #d1d5db;">'
        f'<div style="font-size:3rem; margin-bottom:12px;">{ikon}</div>'
        f'<div style="font-weight:800; font-size:1.2rem; color:#111827;">{escape_html(judul)}</div>'
        f'<div style="color:#6b7280; font-size:.95rem; margin-top:8px;">{escape_html(teks)}</div></div>',
        unsafe_allow_html=True,
    )

def panel_title(judul: str, sub: str = ""):
    st.markdown(
        f'<div class="panel-title">{escape_html(judul)}</div>'
        + (f'<div class="panel-sub">{escape_html(sub)}</div>' if sub else ""),
        unsafe_allow_html=True,
    )

def go(page: str):
    st.session_state["page_mode"] = page
    st.rerun()

def flash(msg: str):
    st.session_state["flash"] = msg

# 🔽 FUNGSI INI DIPERBARUI (Ada parameter pindah_ke_keranjang)
def add_to_cart(m: dict, pindah_ke_keranjang: bool = False):
    st.session_state["cart"][m["id"]] = st.session_state["cart"].get(m["id"], 0) + 1
    flash(f"{m['nama']} ditambahkan ke keranjang!")
    if pindah_ke_keranjang:
        st.session_state["page_mode"] = "Checkout"
    st.rerun()

def ubah_qty(mid: str, delta: int):
    q = st.session_state["cart"].get(mid, 0) + delta
    if q <= 0: st.session_state["cart"].pop(mid, None)
    else: st.session_state["cart"][mid] = min(q, 30)
    st.rerun()

def dish_card(m: dict, prefix: str, is_upsell: bool = False):
    with st.container(key=f"card_{prefix}_{m['id']}"):
        st.image(m["foto_url"], use_container_width=True)
        st.markdown(
            f"<div class='dish-title'>{escape_html(m['nama'])}</div>"
            f"<div class='dish-price'>{rupiah(m['harga'])}</div>",
            unsafe_allow_html=True,
        )
        if is_upsell:
            if st.button("+ Tambah", key=f"{prefix}_add_{m['id']}", type="secondary", use_container_width=True):
                add_to_cart(m, pindah_ke_keranjang=False) # Di upsell, jangan pindah halaman
        else:
            if st.button("Pesan Sekarang", key=f"{prefix}_add_{m['id']}", type="primary", use_container_width=True):
                add_to_cart(m, pindah_ke_keranjang=True) # Di menu utama, langsung ke keranjang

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
                else:
                    st.error("PIN salah. Coba lagi.")
    return False


# ==========================================
# ROUTING UTAMA
# ==========================================
for k, v in {"page_mode": "Beranda", "cart": {}, "kasir_logged": False, "admin_logged": False, "last_order_id": "", "kat_filter": "Semua"}.items():
    if k not in st.session_state: st.session_state[k] = v

restore_active_order()
mode = st.session_state["page_mode"]

# RENDER CSS DINAMIS
render_css(WARNA_TEMA)

if "flash" in st.session_state:
    st.toast(st.session_state.pop("flash"))

st.markdown(top_bar_html(), unsafe_allow_html=True)
total_cart_qty = sum(st.session_state["cart"].values())

with st.container(key="navbar"):
    c_brand, n1, n2, n3, n_cart = st.columns([3, 1, 1, 1, 1.5], gap="small", vertical_alignment="center")
    with c_brand:
        st.markdown(brand_html(), unsafe_allow_html=True)
    for col, page, label in [(n1, "Beranda", "Beranda"), (n2, "Menu", "Menu"), (n3, "Chat", "Chat")]:
        with col:
            if st.button(label, key=f"nav_{page}", use_container_width=True, type="primary" if mode == page else "secondary"):
                go(page)
    with n_cart:
        if st.button(f"🛒 ({total_cart_qty}) Keranjang", key="nav_cart", type="primary", use_container_width=True):
            go("Checkout")

menus_avail = load_menus(only_available=True) if mode in ("Beranda", "Menu", "Checkout") else []

# ==========================================
# HALAMAN: BERANDA
# ==========================================
if mode == "Beranda":
    with st.container(key="hero"):
        st.markdown(
            '<div class="hero-inner">'
            '<div class="hero-content">'
            '<div class="hero-kicker">Selamat Datang</div>'
            f'<div class="hero-heading">{escape_html(NAMA_USAHA)}</div>'
            f'<p class="hero-sub">{escape_html(TAGLINE)}. Nikmati hidangan lezat dengan bumbu rempah asli yang menggugah selera.</p>'
            '</div>'
            '<div class="hero-image"></div>'
            '</div>',
            unsafe_allow_html=True,
        )
        hc1, hc2, _ = st.columns([1, 1, 2])
        with hc1: 
            if st.button("🍽️ Lihat Menu", key="hero_menu", type="primary", use_container_width=True): go("Menu")
        with hc2: 
            if st.button("🛵 Pesan Antar", key="hero_order", type="secondary", use_container_width=True): go("Menu")
    
    st.markdown(USP_HTML, unsafe_allow_html=True)
    sec_head("Menu Favorit", "Hidangan terbaik pilihan pelanggan kami")

    favs = [m for m in menus_avail if m.get("is_favorit")]
    if not favs: favs = menus_avail[:5]
    
    with st.container(key="grid_fav"):
        cols = st.columns([1, 1, 1, 1, 1, 1.4], gap="small")
        for idx in range(5):
            with cols[idx]:
                if idx < len(favs): dish_card(favs[idx], "fav")
        with cols[5]:
            st.markdown(why_html(), unsafe_allow_html=True)

# ==========================================
# HALAMAN: MENU
# ==========================================
elif mode == "Menu":
    sec_head("Daftar Menu", "Pilih hidangan favorit Anda")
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
                cols = st.columns(4, gap="medium")
                for j, m in enumerate(tampil[i : i + 4]):
                    with cols[j]: dish_card(m, "menu")

# ==========================================
# HALAMAN: CHECKOUT
# ==========================================
elif mode == "Checkout":
    sec_head("Keranjang Belanja", "Periksa kembali pesanan Anda")
    menu_map = {m["id"]: m for m in menus_avail}
    st.session_state["cart"] = {k: v for k, v in st.session_state["cart"].items() if k in menu_map}

    if not st.session_state["cart"]:
        empty_state("🛒", "Keranjang Kosong", "Anda belum memilih menu apapun.")
        with st.container(key="cta_empty"):
            st.write("")
            if st.button("Lihat Menu Sekarang", key="empty_menu", type="primary", use_container_width=True): go("Menu")
    else:
        col_l, col_r = st.columns([1.6, 1], gap="large")
        total_bayar = 0
        total_item = 0
        rincian = []

        with col_l:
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
                                f"<div class='cart-meta'>{rupiah(m['harga'])}</div>"
                                f"<div class='cart-sub'>{rupiah(sub)}</div>",
                                unsafe_allow_html=True,
                            )
                        with c_step:
                            with st.container(key=f"step_{mid}"):
                                if st.button("−", key=f"dec_{mid}"): ubah_qty(mid, -1)
                                st.markdown(f"<div class='qty'>{qty}</div>", unsafe_allow_html=True)
                                if st.button("+", key=f"inc_{mid}"): ubah_qty(mid, 1)

            st.markdown("<div style='margin-top:24px; font-weight:700; font-size:1.1rem;'>Tambah Menu Lain?</div>", unsafe_allow_html=True)
            upsell_items = [m for m in menus_avail if m["id"] not in st.session_state["cart"]][:3]
            if upsell_items:
                u_cols = st.columns(3, gap="small")
                for idx, m in enumerate(upsell_items):
                    with u_cols[idx]:
                        dish_card(m, "upsell", is_upsell=True)
            else:
                st.caption("Semua menu sudah ada di keranjang.")
            st.write("")
            if st.button("＋ Kembali ke Daftar Menu", key="co_tambah", use_container_width=True): go("Menu")

        with col_r:
            with st.container(key="panel_order"):
                panel_title("Data Pemesan")
                nama_p = st.text_input("Nama pembeli", placeholder="Contoh: Budi", key="co_nama")
                alamat_meja = st.text_input("Alamat / No. Meja", placeholder="Contoh: Meja 04", key="co_alamat")
                penyajian = st.radio("Penyajian", ["Bungkus", "Piring"], horizontal=True, key="co_saji")
                
                st.markdown("<div style='margin-top:12px; font-weight:700; font-size:.9rem;'>Metode Pembayaran</div>", unsafe_allow_html=True)
                metode = st.radio("Pilih", ["Cash (di Kasir)", "QRIS"], horizontal=True, label_visibility="collapsed", key="co_metode")
                if metode == "QRIS":
                    qris_img = tampilan.get("qris_image_url")
                    if qris_img:
                        st.markdown(f'<div class="pay-qris"><img src="{qris_img}"/><div style="font-size:.8rem; color:#6b7280; margin-top:8px;">Scan & kirim bukti di Chat</div></div>', unsafe_allow_html=True)
                    else:
                        st.markdown('<div class="pay-info">📱 Silakan transfer/scan QRIS, lalu kirim bukti di chat.</div>', unsafe_allow_html=True)
                else:
                    st.markdown('<div class="pay-info">💵 Bayar tunai di kasir saat pesanan siap.</div>', unsafe_allow_html=True)

                st.markdown(
                    f'<div class="sum-row"><span>Jumlah item</span><span>{total_item}</span></div>'
                    f'<div class="sum-row"><span>Subtotal</span><span>{rupiah(total_bayar)}</span></div>'
                    f'<div class="sum-total"><span>Total</span><span>{rupiah(total_bayar)}</span></div>',
                    unsafe_allow_html=True,
                )
                
                if st.button("Kirim Pesanan", key="co_kirim", type="primary", use_container_width=True):
                    if not nama_p.strip() or not alamat_meja.strip():
                        st.error("Nama dan No. Meja wajib diisi.")
                    else:
                        ringkas = ", ".join([f"{x['nama']} x{x['qty']}" for x in rincian])
                        metode_ringkas = "Cash" if metode.startswith("Cash") else "QRIS"
                        jam_sekarang = datetime.now().strftime("%H:%M")

                        chat_awal = [{
                            "role": "Pembeli", "sender": nama_p.strip(),
                            "text": f"Halo, saya pesan: {ringkas}. Total {rupiah(total_bayar)}. Bayar: {metode_ringkas}.",
                            "jam": jam_sekarang,
                        }, {
                            "role": "Kasir", "sender": f"Kasir {NAMA_USAHA}",
                            "text": f"Halo {nama_p.strip()}! 👋 Pesanan diterima. Dapur siapkan ±10 menit ya." + (" Jangan lupa kirim bukti QRIS di sini." if metode_ringkas=="QRIS" else ""),
                            "jam": jam_sekarang,
                        }]

                        _, dref = orders_ref.add({
                            "nama_pembeli": nama_p.strip(), "info_meja": alamat_meja.strip(),
                            "penyajian": penyajian, "kuah_sambal": [], "catatan": "",
                            "metode_bayar": metode_ringkas, "items": rincian, "total": total_bayar,
                            "status_bayar": "belum_bayar", "status_pesanan": "menunggu",
                            "chat_logs": chat_awal, "last_message_at": datetime.now().isoformat(),
                            "tanggal": datetime.now().strftime("%Y-%m-%d"), "waktu": datetime.now().isoformat(),
                        })
                        st.session_state["cart"] = {}
                        set_active_order(dref.id)
                        flash("Pesanan terkirim!")
                        go("Chat")

# ==========================================
# HALAMAN: CHAT PEMBELI
# ==========================================
elif mode == "Chat":
    sec_head("Chat Pesanan", "Pantau status dan hubungi kasir")
    oid_aktif = st.session_state.get("last_order_id", "")

    with st.expander("🔎 Cek Pesanan Lain", expanded=not oid_aktif):
        kode_in = st.text_input("Kode pesanan (6 digit)", placeholder="Contoh: RF9HNL", key="chat_kode")
        if st.button("Buka Chat", key="chat_buka", type="primary"):
            kunci = kode_in.strip().lstrip("#").upper()
            cocok = [o for o in load_orders() if kode_pesanan(o["id"]) == kunci] if len(kunci) == 6 else []
            if cocok:
                set_active_order(cocok[0]["id"])
                st.rerun()
            else:
                st.error("Kode tidak ditemukan.")

    doc_aktif = get_order_by_id(oid_aktif) if oid_aktif else None
    if doc_aktif:
        with st.container(key="panel_chat"):
            render_chat_panel(order_id=oid_aktif, viewer_role="Pembeli", viewer_label=doc_aktif.get("nama_pembeli", "Pembeli"), tag_prefix="pembeli_chat")
        render_uploader_bukti(oid_aktif, "Pembeli", doc_aktif.get("nama_pembeli", "Pembeli"))
    else:
        empty_state("💬", "Belum ada pesanan dibuka", "Buat pesanan baru atau masukkan kode di atas.")

# ==========================================
# HALAMAN: KASIR
# ==========================================
elif mode == "Kasir":
    sec_head("Panel Kasir", "Kelola pesanan dan chat")
    if login_panel("Masuk Kasir", get_pin("kasir_pin", "1234"), "kasir_logged", "Masuk"):
        ords = load_orders()
        aktif = [o for o in ords if o.get("status_pesanan") != "dibatalkan"]
        omzet = sum(o.get("total", 0) for o in aktif if o.get("status_bayar") == "lunas")
        
        st.markdown(
            f'<div class="stats">'
            f'<div class="stat"><div class="stat-l">Omzet (Lunas)</div><div class="stat-v">{rupiah(omzet)}</div></div>'
            f'<div class="stat"><div class="stat-l">Total Pesanan</div><div class="stat-v">{len(ords)}</div></div>'
            f'<div class="stat"><div class="stat-l">Menunggu</div><div class="stat-v">{sum(1 for o in ords if o.get("status_pesanan") == "menunggu")}</div></div>'
            f'<div class="stat"><div class="stat-l">Belum Dibayar</div><div class="stat-v">{sum(1 for o in aktif if o.get("status_bayar") != "lunas")}</div></div>'
            '</div>', unsafe_allow_html=True
        )
        st.markdown('<div style="text-align:right; margin-bottom:16px;"><span class="kasir-online-pill">🟢 Kasir Online</span></div>', unsafe_allow_html=True)

        tab_pesan, tab_rekap = st.tabs(["📋 Daftar Pesanan", "📊 Rekap & Bukti Bayar"])

        with tab_pesan:
            if not ords:
                st.markdown("""
                <div class="kasir-empty">
                    <div class="kasir-avatar">🧑‍🍳</div>
                    <div class="kasir-status">🟢 Siap Melayani</div>
                    <h3>Belum ada pesanan masuk.</h3>
                    <p>Kasir sedang bersiap. Begitu ada pesanan baru, akan langsung muncul di sini.</p>
                </div>
                """, unsafe_allow_html=True)
                if st.button("🔄 Refresh Halaman", type="primary", use_container_width=True): st.rerun()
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
                        ns = st.selectbox("Pesanan", list(STATUS_PESANAN.keys()), index=list(STATUS_PESANAN.keys()).index(o.get("status_pesanan", "menunggu")), format_func=lambda x: STATUS_PESANAN[x][0], key=f"ks_{pilih}")
                    if st.button("Simpan Status", key=f"ku_{pilih}", type="primary", use_container_width=True):
                        orders_ref.document(pilih).update({"status_bayar": nb, "status_pesanan": ns})
                        flash("Status diperbarui.")
                        st.rerun()
                    st.write("")
                    render_chat_panel(order_id=pilih, viewer_role="Kasir", viewer_label=f"Kasir {NAMA_USAHA}", tag_prefix="kasir_panel")
                
                render_uploader_bukti(pilih, "Kasir", f"Kasir {NAMA_USAHA}")

        with tab_rekap:
            if not ords: st.info("Belum ada data.")
            else:
                rows = [{"Kode": kode_pesanan(o["id"]), "Tanggal": o.get("tanggal", ""), "Nama": o.get("nama_pembeli", ""), "Total": o.get("total", 0), "Status": o.get("status_bayar")} for o in ords]
                csv_buf = io.StringIO()
                writer = csv.DictWriter(csv_buf, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
                st.download_button("⬇️ Download Rekap CSV", data=csv_buf.getvalue().encode("utf-8"), file_name=f"rekap_{datetime.now().strftime('%Y%m%d')}.csv", mime="text/csv", type="primary")

            st.divider()
            pilihan_bukti = [o for o in ords if any(m.get("image") for m in o.get("chat_logs", []))]
            if not pilihan_bukti: st.info("Belum ada bukti bayar.")
            else:
                pilih_bukti = st.selectbox("Pilih pesanan", [o["id"] for o in pilihan_bukti], format_func=lambda i: label_pesanan(next(x for x in pilihan_bukti if x["id"]==i)), key="bukti_pick")
                o_bukti = next(x for x in pilihan_bukti if x["id"] == pilih_bukti)
                for idx, m in enumerate(o_bukti.get("chat_logs", [])):
                    if m.get("image"):
                        st.image(m["image"], width=200, caption=f"Dari: {m.get('sender')}")
                        st.download_button(f"⬇️ Download Bukti {idx+1}", data=base64.b64decode(m["image"].split(",")[1]), file_name=f"bukti_{pilih_bukti}_{idx}.png", mime="image/png", key=f"dl_{idx}")

        if st.button("🔒 Keluar Kasir", key="kasir_out"):
            st.session_state["kasir_logged"] = False
            st.rerun()

# ==========================================
# HALAMAN: ADMIN
# ==========================================
elif mode == "Admin":
    sec_head("Panel Admin", "Pengaturan penuh aplikasi")
    if login_panel("Masuk Admin", get_pin("admin_pin", "9999"), "admin_logged", "Masuk"):
        t_menu, t_chat, t_tampil = st.tabs(["🍛 Kelola Menu", "💬 Chat Pesanan", "🎨 Tampilan & Tema"])
        FOTO_TYPES = ["jpg", "jpeg", "png", "webp"]

        with t_menu:
            semua_menu = load_menus(only_available=False)
            if st.button("Lengkapi menu bawaan", key="adm_sync"): lengkapi_menu_bawaan(); st.rerun()
            
            with st.expander("➕ Tambah menu baru"):
                with st.form("adm_add_menu", clear_on_submit=True):
                    nm = st.text_input("Nama menu")
                    hrg = st.number_input("Harga (Rp)", min_value=1000, step=1000)
                    kat = st.selectbox("Kategori", ["Lauk Satuan", "Paket Nasi", "Minuman"])
                    is_fav = st.checkbox("Jadikan Menu Favorit (Tampil di Beranda)")
                    f_up = st.file_uploader("Upload foto", type=FOTO_TYPES)
                    if st.form_submit_button("Tambah Menu", type="primary"):
                        if nm.strip():
                            menu_ref.add({"nama": nm.strip(), "harga": int(hrg), "kategori": kat, "is_favorit": is_fav, "foto_url": foto_ke_data_uri(f_up) if f_up else "", "tersedia": True})
                            refresh_menus(); flash("Menu ditambahkan."); st.rerun()

            for m in semua_menu:
                mid = m["id"]
                with st.container(border=True):
                    mc1, mc2, mc3 = st.columns([1, 3, 1.5])
                    with mc1: st.image(m["foto_url"], width=100)
                    with mc2:
                        st.markdown(f"**{m['nama']}** - {rupiah(m['harga'])}")
                        st.caption(f"{m.get('kategori')} | {'⭐ Favorit' if m.get('is_favorit') else 'Biasa'} | {'Tersedia' if m.get('tersedia') else 'Habis'}")
                    with mc3:
                        av = m.get("tersedia", True)
                        if st.button("Set Habis" if av else "Aktifkan", key=f"av_{mid}", use_container_width=True):
                            menu_ref.document(mid).update({"tersedia": not av})
                            refresh_menus(); st.rerun()
                        if st.button("Hapus", key=f"dl_{mid}", use_container_width=True):
                            menu_ref.document(mid).delete(); refresh_menus(); st.rerun()

                    with st.expander("✏️ Edit Menu"):
                        with st.form(key=f"edit_form_{mid}"):
                            en = st.text_input("Nama Menu", value=m.get("nama", ""))
                            eh = st.number_input("Harga (Rp)", min_value=1000, step=1000, value=int(m.get("harga", 20000)))
                            
                            kat_opts = ["Lauk Satuan", "Paket Nasi", "Minuman"]
                            current_kat = m.get("kategori", "Lauk Satuan")
                            kat_idx = kat_opts.index(current_kat) if current_kat in kat_opts else 0
                            ekat = st.selectbox("Kategori", kat_opts, index=kat_idx)
                            
                            efav = st.checkbox("Jadikan Favorit", value=m.get("is_favorit", False))
                            
                            raw = m.get("foto_raw", "")
                            eu = st.file_uploader("Ganti Foto (Upload)", type=FOTO_TYPES, key=f"eu_{mid}")
                            ef = st.text_input("Atau URL Foto (https://...)", value="" if raw.startswith("data:") else raw, key=f"ef_{mid}")
                            
                            if st.form_submit_button("Simpan Perubahan", type="primary"):
                                upd = {"nama": en.strip(), "harga": int(eh), "kategori": ekat, "is_favorit": efav}
                                if eu:
                                    upd["foto_url"] = foto_ke_data_uri(eu)
                                elif ef.strip():
                                    upd["foto_url"] = ef.strip()
                                elif not raw.startswith("data:") and not ef.strip():
                                    upd["foto_url"] = ""
                                
                                menu_ref.document(mid).update(upd)
                                refresh_menus(); flash("Menu berhasil diupdate!"); st.rerun()

        with t_chat:
            ords = load_orders()[:30]
            if ords:
                pilih = st.selectbox("Pilih pesanan", [o["id"] for o in ords], format_func=lambda i: label_pesanan(next(x for x in ords if x["id"]==i)), key="admin_pick")
                render_chat_panel(order_id=pilih, viewer_role="Admin", viewer_label=f"Admin", tag_prefix="admin_chat")
            else: st.info("Belum ada chat.")

        with t_tampil:
            st.markdown("##### 🎨 Warna Tema Web")
            with st.form("form_warna"):
                c1, c2 = st.columns([1, 3])
                with c1: new_warna = st.color_picker("Pilih Warna Utama", value=tampilan["warna_tema"])
                with c2:
                    st.write("Warna ini akan diterapkan pada tombol, teks judul, dan elemen aksen di seluruh web.")
                    if st.form_submit_button("Simpan Warna", type="primary"):
                        simpan_tampilan({"warna_tema": new_warna})
                        flash("Warna tema diperbarui!"); st.rerun()
            
            st.divider()
            st.markdown("##### 📝 Teks & Info")
            with st.form("form_tampilan"):
                new_nama = st.text_input("Nama Usaha", value=tampilan["nama_usaha"])
                new_tagline = st.text_input("Tagline", value=tampilan["tagline"])
                new_alamat = st.text_input("Alamat", value=tampilan["alamat"])
                new_telepon = st.text_input("Telepon", value=tampilan["telepon"])
                
                hero_up = st.file_uploader("Ganti Foto Hero (Landscape)", type=FOTO_TYPES, key="hero_up_edit")
                qris_up = st.file_uploader("Ganti Gambar QRIS", type=FOTO_TYPES, key="qris_up_edit")
                
                if st.form_submit_button("Simpan Teks", type="primary"):
                    upd = {"nama_usaha": new_nama, "tagline": new_tagline, "alamat": new_alamat, "telepon": new_telepon}
                    if hero_up: upd["hero_foto"] = foto_ke_data_uri(hero_up, (1400, 800), 80)
                    if qris_up: upd["qris_image_url"] = foto_ke_data_uri(qris_up, (500, 500), 85)
                    simpan_tampilan(upd); flash("Info diperbarui."); st.rerun()

        if st.button("🔒 Keluar Admin", key="admin_out"):
            st.session_state["admin_logged"] = False; st.rerun()

# FOOTER
st.markdown("---")
fc1, fc2, fc3 = st.columns([1,1,1])
with fc1: 
    if st.button("🧾 Area Kasir", key="staf_kasir", use_container_width=True): go("Kasir")
with fc2: 
    if st.button("⚙️ Area Admin", key="staf_admin", use_container_width=True): go("Admin")
st.markdown(f'<div style="text-align:center; color:#9ca3af; font-size:.8rem; padding:20px 0;">© {datetime.now().year} {NAMA_USAHA}</div>', unsafe_allow_html=True)
