from datetime import datetime
import urllib.parse
import firebase_admin
from firebase_admin import credentials, firestore
import streamlit as st

st.set_page_config(
    page_title="Rumah Masak Padang",
    page_icon="🍛",
    layout="wide",
)


def escape_html(text: str) -> str:
  return (
      str(text)
      .replace("&", "&amp;")
      .replace("<", "&lt;")
      .replace(">", "&gt;")
      .replace('"', "&quot;")
  )


def svg_to_uri(svg_markup: str) -> str:
  return f"data:image/svg+xml;utf8,{urllib.parse.quote(svg_markup)}"


def make_banner_svg() -> str:
  svg = """<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="440" viewBox="0 0 1400 440">
    <defs>
      <linearGradient id="bg" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" stop-color="#190c07"/>
        <stop offset="52%" stop-color="#3a170c"/>
        <stop offset="100%" stop-color="#1e1009"/>
      </linearGradient>
    </defs>
    <rect width="1400" height="440" fill="url(#bg)"/>
    <!-- Siluet atap Gonjong di kanan -->
    <path d="M900 180 Q980 65 1060 175 Q1135 55 1210 175 Q1285 75 1355 180 L1355 210 L900 210 Z" fill="#c98a2e" opacity="0.28"/>
    <rect x="920" y="210" width="415" height="95" rx="8" fill="#5e2412" opacity="0.35"/>
    <!-- Hidangan meja makan Minang -->
    <ellipse cx="1010" cy="295" rx="115" ry="52" fill="#f7efe3"/>
    <ellipse cx="1010" cy="292" rx="92" ry="38" fill="#7c2411"/>
    <circle cx="985" cy="288" r="18" fill="#541407"/>
    <circle cx="1028" cy="294" r="16" fill="#541407"/>
    <ellipse cx="1220" cy="285" rx="110" ry="50" fill="#f7efe3"/>
    <ellipse cx="1220" cy="282" rx="88" ry="36" fill="#d9961e"/>
    <ellipse cx="1115" cy="340" rx="125" ry="54" fill="#f7efe3"/>
    <ellipse cx="1115" cy="337" rx="102" ry="40" fill="#3a6b28"/>
    <!-- Aksen border bawah -->
    <rect x="0" y="422" width="1400" height="18" fill="#8f1d18"/>
  </svg>"""
  return svg_to_uri(svg)


def make_dish_svg(nama: str, kategori: str, custom_url: str = "") -> str:
  if custom_url and custom_url.strip() and "unsplash.com" not in custom_url:
    return custom_url.strip()

  low = nama.lower()
  if "rendang" in low:
    accent, side, sub = "#6e1d0d", "#4a1106", "Gulai & Rempah Asli"
  elif "ayam gulai" in low or "ayam" in low:
    accent, side, sub = "#e09f1f", "#9e5e08", "Kuah Gulai Gurih"
  elif "paru" in low or "balado" in low or "dendeng" in low:
    accent, side, sub = "#b82518", "#5c0d07", "Balado Cabai Pilihan"
  elif "sayur nangka" in low or "nangka" in low:
    accent, side, sub = "#4f7d28", "#2d4d14", "Gulai Nangka Muda"
  elif "ikan" in low:
    accent, side, sub = "#e68a1e", "#8c4307", "Gulai Ikan Segar"
  elif kategori == "Minuman":
    accent, side, sub = "#c97a16", "#593005", "Minuman Khas Minang"
  else:
    accent, side, sub = "#8c2312", "#4a1006", "Masakan Padang"

  t_safe = escape_html(nama[:22])
  s_safe = escape_html(sub)
  svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="600" height="380" viewBox="0 0 600 380">
    <rect width="600" height="380" fill="#f5efe6"/>
    <rect x="18" y="18" width="564" height="344" rx="16" fill="#fffdf9" stroke="#e4d6c3" stroke-width="2"/>
    <ellipse cx="300" cy="175" rx="175" ry="96" fill="#eadbc6"/>
    <ellipse cx="300" cy="170" rx="152" ry="80" fill="#ffffff" stroke="#d8c5ab" stroke-width="3"/>
    <ellipse cx="300" cy="170" rx="122" ry="62" fill="{accent}"/>
    <circle cx="272" cy="164" r="22" fill="{side}"/>
    <circle cx="322" cy="174" r="20" fill="{side}"/>
    <circle cx="298" cy="154" r="16" fill="{side}"/>
    <rect x="95" y="278" width="410" height="58" rx="10" fill="#3b140b"/>
    <text x="300" y="303" text-anchor="middle" fill="#ffd875" font-family="Georgia, serif" font-size="20" font-weight="bold">{t_safe}</text>
    <text x="300" y="325" text-anchor="middle" fill="#f7ead7" font-family="Arial, sans-serif" font-size="13">{s_safe}</text>
  </svg>"""
  return svg_to_uri(svg)


# --- GAYA VISUAL MIRIP REFERENSI (KREM HANGAT + MERAH MAROON + EMAS) ---
st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    .stApp {
        background-color: #f8f2e8;
        color: #261611;
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    /* Paksa teks umum di area utama agar terbaca jelas di latar krem */
    .stApp p, .stApp label, .stApp span, .stApp div {
        color: inherit;
    }

    .top-utility-bar {
        background: #6e1512;
        color: #fff6ea;
        padding: 8px 18px;
        border-radius: 10px;
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 10px;
        font-size: 0.84rem;
        margin-bottom: 10px;
    }

    .brand-header-box {
        background: #fffdf9;
        border: 1px solid #e7dccb;
        border-radius: 14px;
        padding: 14px 20px;
        margin-bottom: 14px;
        box-shadow: 0 4px 14px rgba(58, 22, 12, 0.05);
    }
    .brand-title {
        font-family: 'Playfair Display', Georgia, serif;
        font-size: 1.85rem;
        font-weight: 800;
        color: #7a1512;
        margin: 0;
        line-height: 1.15;
    }
    .brand-tag {
        font-size: 0.86rem;
        color: #5c4338;
        margin: 2px 0 0 0;
    }

    .hero-wrapper {
        position: relative;
        border-radius: 14px;
        overflow: hidden;
        margin-bottom: 14px;
        border: 2px solid #8f1d18;
    }
    .hero-overlay-copy {
        background: linear-gradient(90deg, rgba(22, 10, 6, 0.94) 0%, rgba(44, 16, 8, 0.82) 58%, rgba(44, 16, 8, 0.25) 100%);
        padding: 30px 28px;
        color: #fffaf2;
        border-radius: 14px;
        margin-bottom: 14px;
    }
    .hero-script {
        font-family: 'Playfair Display', Georgia, serif;
        font-style: italic;
        font-size: 1.5rem;
        color: #f5c242;
        margin-bottom: 4px;
    }
    .hero-main-title {
        font-family: 'Playfair Display', Georgia, serif;
        font-size: 2.35rem;
        font-weight: 800;
        color: #ffffff;
        line-height: 1.12;
        margin: 0 0 10px 0;
    }
    .hero-desc {
        font-size: 0.98rem;
        color: #f3e6d5;
        max-width: 540px;
        margin: 0;
    }

    .feature-strip {
        background: #fffdf9;
        border: 1px solid #e7dccb;
        border-radius: 12px;
        padding: 14px 12px;
        text-align: center;
        margin-bottom: 18px;
    }
    .feature-title {
        font-weight: 700;
        font-size: 0.92rem;
        color: #2b1711;
        margin-top: 4px;
    }

    .section-heading {
        font-family: 'Playfair Display', Georgia, serif;
        font-size: 1.85rem;
        font-weight: 800;
        color: #2b1610;
        text-align: center;
        margin: 6px 0 2px 0;
    }
    .section-sub {
        text-align: center;
        color: #6b5347;
        font-size: 0.92rem;
        margin-bottom: 16px;
    }

    .menu-name-card {
        font-family: 'Playfair Display', Georgia, serif;
        font-size: 1.05rem;
        font-weight: 700;
        color: #23140f;
        text-align: center;
        margin-top: 6px;
    }
    .menu-price-card {
        font-size: 0.98rem;
        font-weight: 800;
        color: #9e1b16;
        text-align: center;
        margin-bottom: 8px;
    }

    .why-box {
        background: #fffdf9;
        border: 1px solid #e4d5c1;
        border-radius: 14px;
        padding: 18px 16px;
        box-shadow: 0 6px 18px rgba(68, 25, 14, 0.06);
    }
    .why-title {
        font-family: 'Playfair Display', Georgia, serif;
        font-style: italic;
        font-size: 1.35rem;
        font-weight: 700;
        color: #8f1d18;
        text-align: center;
        margin-bottom: 12px;
    }
    .why-item {
        font-size: 0.88rem;
        color: #2d1b15;
        padding: 6px 0;
        border-bottom: 1px dashed #eadbc8;
    }
    .why-ribbon {
        background: #8f1d18;
        color: #fff6e5;
        font-family: 'Playfair Display', Georgia, serif;
        font-style: italic;
        font-weight: 700;
        text-align: center;
        padding: 8px 12px;
        border-radius: 8px;
        margin-top: 12px;
    }

    /* Chat Bubbles */
    .chat-box-wrap {
        background: #fffdf9;
        border: 1px solid #e4d5c1;
        border-radius: 12px;
        padding: 12px;
        margin-bottom: 10px;
    }
    .row-r { display: flex; justify-content: flex-end; margin-bottom: 8px; }
    .row-l { display: flex; justify-content: flex-start; margin-bottom: 8px; }
    .bub-r {
        max-width: 80%;
        background: #8f1d18;
        color: #fffaf2;
        border-radius: 14px 14px 4px 14px;
        padding: 8px 12px;
    }
    .bub-l {
        max-width: 80%;
        background: #f2e8da;
        color: #261611;
        border: 1px solid #dfd0bc;
        border-radius: 14px 14px 14px 4px;
        padding: 8px 12px;
    }
    .bub-meta { font-size: 0.72rem; font-weight: 700; margin-bottom: 2px; opacity: 0.88; }
    .bub-time { font-size: 0.68rem; text-align: right; opacity: 0.72; margin-top: 3px; }

    .stButton > button {
        border-radius: 999px;
        font-weight: 700;
    }
</style>
""",
    unsafe_allow_html=True,
)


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

QUICK_REPLIES = [
    "Pesanan diterima dan sedang disiapkan dapur (±10 menit).",
    "Kuah gulai dan sambal hijau sudah kami pisahkan sesuai catatan.",
    "Pembayaran terkonfirmasi lunas, terima kasih!",
    "Mohon maaf, salah satu lauk habis. Mau diganti lauk lain?",
]

# Seed menu favorit sesuai nuansa referensi
if not list(menu_ref.limit(1).stream()):
  seed_menus = [
      {
          "nama": "Rendang Daging",
          "harga": 45000,
          "kategori": "Menu Favorit",
          "tersedia": True,
          "foto_url": "",
      },
      {
          "nama": "Ayam Gulai",
          "harga": 35000,
          "kategori": "Menu Favorit",
          "tersedia": True,
          "foto_url": "",
      },
      {
          "nama": "Paru Balado",
          "harga": 30000,
          "kategori": "Menu Favorit",
          "tersedia": True,
          "foto_url": "",
      },
      {
          "nama": "Sayur Nangka",
          "harga": 20000,
          "kategori": "Menu Favorit",
          "tersedia": True,
          "foto_url": "",
      },
      {
          "nama": "Ikan Gulai",
          "harga": 40000,
          "kategori": "Menu Favorit",
          "tersedia": True,
          "foto_url": "",
      },
  ]
  for item in seed_menus:
    menu_ref.add(item)


def load_menus(only_available=False):
  out = []
  for d in menu_ref.stream():
    data = d.to_dict()
    data["id"] = d.id
    data["foto_url"] = make_dish_svg(
        data.get("nama", "Menu Padang"),
        data.get("kategori", "Menu Favorit"),
        data.get("foto_url", ""),
    )
    if only_available and not data.get("tersedia", True):
      continue
    out.append(data)
  return out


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
      f"**Percakapan Pesanan #{kode}** — {escape_html(order_doc.get('nama_pembeli', '-'))} "
      f"| Status: `{st_psn}` | Bayar: `{st_byr}`"
  )

  html_msgs = []
  if not logs:
    html_msgs.append(
        "<div style='text-align:center;color:#7a6256;padding:10px;'>Belum ada pesan. Mulai obrolan di bawah.</div>"
    )
  else:
    for m in logs:
      m_role = m.get("role", "Kasir")
      sender = escape_html(m.get("sender", m_role))
      txt = escape_html(m.get("text", ""))
      jam = escape_html(m.get("jam", ""))
      is_mine = m_role == viewer_role
      row_c = "row-r" if is_mine else "row-l"
      bub_c = "bub-r" if is_mine else "bub-l"
      lbl = f"{sender} (Anda)" if is_mine else sender
      html_msgs.append(
          f"<div class='{row_c}'><div class='{bub_c}'>"
          f"<div class='bub-meta'>{lbl}</div>"
          f"<div>{txt}</div>"
          f"<div class='bub-time'>{jam}</div>"
          f"</div></div>"
      )

  st.markdown(
      f"<div class='chat-box-wrap'>{''.join(html_msgs)}</div>",
      unsafe_allow_html=True,
  )

  if viewer_role in ["Kasir", "Admin"]:
    qc1, qc2 = st.columns(2)
    for idx_q, q_txt in enumerate(QUICK_REPLIES):
      with qc1 if idx_q % 2 == 0 else qc2:
        if st.button(
            f"⚡ {q_txt[:34]}...",
            key=f"q_{tag_prefix}_{order_id}_{idx_q}",
            use_container_width=True,
        ):
          append_chat(order_id, viewer_role, viewer_label, q_txt)
          st.rerun(scope="fragment")

  with st.form(key=f"fchat_{tag_prefix}_{order_id}", clear_on_submit=True):
    c_t, c_b = st.columns([4, 1.2])
    with c_t:
      msg_in = st.text_input(
          "Pesan",
          placeholder="Ketik pesan ke pembeli / kasir / admin...",
          label_visibility="collapsed",
      )
    with c_b:
      send_btn = st.form_submit_button(
          "Kirim", type="primary", use_container_width=True
      )
    if send_btn and msg_in.strip():
      append_chat(order_id, viewer_role, viewer_label, msg_in)
      st.rerun(scope="fragment")


# State awal
if "page_mode" not in st.session_state:
  st.session_state["page_mode"] = "Beranda"
if "cart" not in st.session_state:
  st.session_state["cart"] = {}
if "kasir_logged" not in st.session_state:
  st.session_state["kasir_logged"] = False
if "admin_logged" not in st.session_state:
  st.session_state["admin_logged"] = False
if "last_order_id" not in st.session_state:
  st.session_state["last_order_id"] = ""

# --- 1. TOP UTILITY BAR (KONTAK, ALAMAT, JAM BUKA) ---
st.markdown(
    """
<div class="top-utility-bar">
    <div>📞 0812 3456 7890 &nbsp;|&nbsp; 📍 Jl. Melati No. 123, Padang &nbsp;|&nbsp; 🕒 Buka Setiap Hari 08.00 – 21.00 WIB</div>
    <div>💬 WhatsApp • Instagram • Facebook • YouTube</div>
</div>
""",
    unsafe_allow_html=True,
)

# --- 2. BRAND HEADER + NAVIGASI + KERANJANG + LOGIN KASIR & ADMIN DI ATAS ---
total_cart_qty = sum(st.session_state["cart"].values())

b_left, b_nav, b_auth = st.columns([2.3, 3.7, 2.2])
with b_left:
  st.markdown(
      """
      <div class="brand-header-box">
          <div class="brand-title">🏛️ Rumah Masak Padang</div>
          <div class="brand-tag">Lezatnya Masakan Minang di Rumah Anda</div>
      </div>
      """,
      unsafe_allow_html=True,
  )

with b_nav:
  n1, n2, n3, n4 = st.columns(4)
  with n1:
    if st.button(
        "Beranda",
        use_container_width=True,
        type=(
            "primary"
            if st.session_state["page_mode"] == "Beranda"
            else "secondary"
        ),
    ):
      st.session_state["page_mode"] = "Beranda"
      st.rerun()
  with n2:
    if st.button(
        "Menu",
        use_container_width=True,
        type=(
            "primary"
            if st.session_state["page_mode"] == "Menu"
            else "secondary"
        ),
    ):
      st.session_state["page_mode"] = "Menu"
      st.rerun()
  with n3:
    if st.button(
        "Chat Pesanan",
        use_container_width=True,
        type=(
            "primary"
            if st.session_state["page_mode"] == "Chat"
            else "secondary"
        ),
    ):
      st.session_state["page_mode"] = "Chat"
      st.rerun()
  with n4:
    if st.button(
        f"🛒 ({total_cart_qty})",
        use_container_width=True,
        type=(
            "primary"
            if st.session_state["page_mode"] == "Checkout"
            else "secondary"
        ),
    ):
      st.session_state["page_mode"] = "Checkout"
      st.rerun()

with b_auth:
  a1, a2 = st.columns(2)
  with a1:
    if st.button(
        "🧾 Login Kasir",
        use_container_width=True,
        type=(
            "primary"
            if st.session_state["page_mode"] == "Kasir"
            else "secondary"
        ),
    ):
      st.session_state["page_mode"] = "Kasir"
      st.rerun()
  with a2:
    if st.button(
        "⚙️ Login Admin",
        use_container_width=True,
        type=(
            "primary"
            if st.session_state["page_mode"] == "Admin"
            else "secondary"
        ),
    ):
      st.session_state["page_mode"] = "Admin"
      st.rerun()

mode = st.session_state["page_mode"]
menus_avail = load_menus(only_available=True)

# ==========================================
# HALAMAN BERANDA (MIRIP REFERENSI VISUAL)
# ==========================================
if mode == "Beranda":
  st.image(make_banner_svg(), use_container_width=True)
  st.markdown(
      """
      <div class="hero-overlay-copy">
          <div class="hero-script">Pesan Sekarang!</div>
          <div class="hero-main-title">Rumah Masak Padang</div>
          <p class="hero-desc">Masakan khas Minang, dengan cita rasa autentik, lezat, dan selalu menggugah selera.</p>
      </div>
      """,
      unsafe_allow_html=True,
  )

  h_b1, h_b2, _ = st.columns([1.4, 1.5, 3])
  with h_b1:
    if st.button("🍽️ Lihat Menu", type="primary", use_container_width=True):
      st.session_state["page_mode"] = "Menu"
      st.rerun()
  with h_b2:
    if st.button("🛵 Pesan Sekarang", use_container_width=True):
      st.session_state["page_mode"] = "Checkout"
      st.rerun()

  st.write("")
  f1, f2, f3, f4 = st.columns(4)
  for col_f, ico, txt in [
      (f1, "👨‍🍳", "Rasa Autentik Khas Padang"),
      (f2, "🛡️", "Bahan Segar Berkualitas"),
      (f3, "🛵", "Pengantaran Cepat & Aman"),
      (f4, "👍", "Harga Bersahabat"),
  ]:
    with col_f:
      st.markdown(
          f"<div class='feature-strip'><div style='font-size:1.5rem;'>{ico}</div><div class='feature-title'>{txt}</div></div>",
          unsafe_allow_html=True,
      )

  st.markdown("<div class='section-heading'>Menu Favorit</div>", unsafe_allow_html=True)
  st.markdown(
      "<div class='section-sub'>Nikmati hidangan terbaik pilihan kami</div>",
      unsafe_allow_html=True,
  )

  grid_col, side_col = st.columns([3.8, 1.2])
  with grid_col:
    fav_items = menus_avail[:5]
    if not fav_items:
      st.info("Belum ada menu tersedia.")
    else:
      for i in range(0, len(fav_items), 3):
        row_c = st.columns(3)
        for j in range(3):
          if i + j >= len(fav_items):
            continue
          m = fav_items[i + j]
          with row_c[j]:
            with st.container(border=True):
              st.image(m["foto_url"], use_container_width=True)
              st.markdown(
                  f"<div class='menu-name-card'>{escape_html(m['nama'])}</div>",
                  unsafe_allow_html=True,
              )
              st.markdown(
                  f"<div class='menu-price-card'>Rp{m['harga']:,}</div>",
                  unsafe_allow_html=True,
              )
              if st.button(
                  "🛒 Pesan Sekarang",
                  key=f"home_add_{m['id']}",
                  type="primary",
                  use_container_width=True,
              ):
                st.session_state["cart"][m["id"]] = (
                    st.session_state["cart"].get(m["id"], 0) + 1
                )
                st.toast(f"{m['nama']} ditambahkan ke keranjang!")
                st.rerun()

  with side_col:
    st.markdown(
        """
        <div class="why-box">
            <div class="why-title">Kenapa Memilih<br>Rumah Masak Padang?</div>
            <div class="why-item">✅ Masakan autentik khas Minang</div>
            <div class="why-item">✅ Dimasak dengan bahan pilihan</div>
            <div class="why-item">✅ Pengantaran tepat waktu</div>
            <div class="why-item" style="border-bottom:none;">✅ Pemesanan mudah & bisa chat langsung</div>
            <div class="why-ribbon">Selamat Menikmati!</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ==========================================
# HALAMAN MENU LENGKAP
# ==========================================
elif mode == "Menu":
  st.markdown("<div class='section-heading'>Daftar Menu Masakan Padang</div>", unsafe_allow_html=True)
  st.markdown("<div class='section-sub'>Pilih menu favorit lalu lanjut ke keranjang atau chat kasir</div>", unsafe_allow_html=True)

  if not menus_avail:
    st.info("Menu sedang kosong.")
  else:
    for i in range(0, len(menus_avail), 3):
      row_c = st.columns(3)
      for j in range(3):
        if i + j >= len(menus_avail):
          continue
        m = menus_avail[i + j]
        with row_c[j]:
          with st.container(border=True):
            st.image(m["foto_url"], use_container_width=True)
            st.markdown(
                f"<div class='menu-name-card'>{escape_html(m['nama'])}</div>",
                unsafe_allow_html=True,
            )
            st.markdown(
                f"<div class='menu-price-card'>Rp{m['harga']:,}</div>",
                unsafe_allow_html=True,
            )
            if st.button(
                "🛒 Pesan Sekarang",
                key=f"menu_add_{m['id']}",
                type="primary",
                use_container_width=True,
            ):
              st.session_state["cart"][m["id"]] = (
                  st.session_state["cart"].get(m["id"], 0) + 1
              )
              st.toast(f"{m['nama']} masuk keranjang!")
              st.rerun()

# ==========================================
# HALAMAN CHECKOUT / PESAN SEKARANG
# ==========================================
elif mode == "Checkout":
  st.subheader("🛒 Keranjang & Kirim Pesanan")
  menu_map = {m["id"]: m for m in menus_avail}

  # Bersihkan item keranjang jika menu sudah tidak tersedia
  st.session_state["cart"] = {
      k: v for k, v in st.session_state["cart"].items() if k in menu_map
  }

  if not st.session_state["cart"]:
    st.info("Keranjang masih kosong. Klik **Pesan Sekarang** pada menu di Beranda atau Menu.")
  else:
    total_bayar = 0
    rincian_items = []
    for mid, qty in list(st.session_state["cart"].items()):
      m = menu_map[mid]
      sub = m["harga"] * qty
      total_bayar += sub
      rincian_items.append({
          "menu_id": mid,
          "nama": m["nama"],
          "harga": m["harga"],
          "qty": qty,
          "subtotal": sub,
      })
      c1, c2, c3 = st.columns([3, 1.5, 1])
      with c1:
        st.write(f"**{m['nama']}** — Rp{m['harga']:,} x {qty}")
      with c2:
        new_q = st.number_input(
            "Qty", min_value=0, max_value=30, value=qty, key=f"cqty_{mid}"
        )
        if new_q == 0:
          del st.session_state["cart"][mid]
          st.rerun()
        elif new_q != qty:
          st.session_state["cart"][mid] = new_q
          st.rerun()
      with c3:
        st.write(f"**Rp{sub:,}**")

    st.divider()
    nama_p = st.text_input("Nama Pembeli *", placeholder="Contoh: Raka")
    alamat_meja = st.text_input(
        "Alamat Antar / No. Meja *", placeholder="Contoh: Jl. Melati No. 5 / Meja 02"
    )
    penyajian = st.selectbox("Penyajian", ["Bungkus", "Piring"])
    kuah_sambal = st.multiselect(
        "Opsi Kuah & Sambal",
        ["Kuah Gulai", "Sambal Hijau", "Sambal Merah", "Pisah Kuah/Sambal"],
        default=["Kuah Gulai", "Sambal Hijau"],
    )
    catatan = st.text_input("Catatan Tambahan", placeholder="Opsional")

    st.markdown(f"### Total Pembayaran: **Rp{total_bayar:,}**")
    if st.button("Kirim Pesanan & Mulai Chat", type="primary"):
      if not nama_p.strip() or not alamat_meja.strip():
        st.error("Nama pembeli dan alamat/no. meja wajib diisi.")
      else:
        ringkas = ", ".join([f"{x['nama']} x{x['qty']}" for x in rincian_items])
        _, dref = orders_ref.add({
            "nama_pembeli": nama_p.strip(),
            "info_meja": alamat_meja.strip(),
            "penyajian": penyajian,
            "kuah_sambal": kuah_sambal,
            "catatan": catatan.strip(),
            "items": rincian_items,
            "total": total_bayar,
            "status_bayar": "belum_bayar",
            "status_pesanan": "menunggu",
            "chat_logs": [{
                "role": "Pembeli",
                "sender": nama_p.strip(),
                "text": (
                    f"Halo, saya pesan ({penyajian}): {ringkas}. Total"
                    f" Rp{total_bayar:,}."
                ),
                "jam": datetime.now().strftime("%H:%M"),
            }],
            "last_message_at": datetime.now().isoformat(),
            "tanggal": datetime.now().strftime("%Y-%m-%d"),
            "waktu": datetime.now().isoformat(),
        })
        st.session_state["cart"] = {}
        st.session_state["last_order_id"] = dref.id
        st.session_state["page_mode"] = "Chat"
        st.success(f"Pesanan #{dref.id[:6].upper()} terkirim!")
        st.rerun()

# ==========================================
# HALAMAN CHAT PESANAN (PEMBELI <-> KASIR/ADMIN)
# ==========================================
elif mode == "Chat":
  st.subheader("💬 Ruang Percakapan Pembeli & Kasir / Admin")
  all_ord = load_orders()
  if not all_ord:
    st.info("Belum ada pesanan yang tercatat.")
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
          st.caption(f"• {it['nama']} x{it['qty']} = Rp{it['subtotal']:,}")
        render_chat_panel(
            order_id=oid_aktif,
            viewer_role="Pembeli",
            viewer_label=doc_aktif.get("nama_pembeli", "Pembeli"),
            tag_prefix="pembeli_chat",
        )

# ==========================================
# HALAMAN LOGIN & PANEL KASIR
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
    st.metric("Omzet Lunas", f"Rp{omzet:,}")

    for o in ords[:15]:
      oid = o["id"]
      with st.container(border=True):
        st.markdown(
            f"**#{oid[:6].upper()}** — {o.get('nama_pembeli')} "
            f"({o.get('info_meja', '-')}) • **Rp{o.get('total', 0):,}**"
        )
        for it in o.get("items", []):
          st.caption(f"• {it['nama']} x{it['qty']} = Rp{it['subtotal']:,}")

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
            st.success("Status diperbarui.")
            st.rerun()

        render_chat_panel(
            order_id=oid,
            viewer_role="Kasir",
            viewer_label="Kasir Rumah Masak Padang",
            tag_prefix="kasir_panel",
        )

# ==========================================
# HALAMAN LOGIN & PANEL ADMIN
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

    t_menu, t_chat = st.tabs(
        ["🍛 Kelola & Edit Menu", "💬 Percakapan Pesanan (Admin)"]
    )
    with t_menu:
      with st.form("adm_add_menu", clear_on_submit=True):
        nm = st.text_input("Nama Menu", placeholder="Contoh: Gulai Kepala Ikan")
        ca, cb = st.columns(2)
        with ca:
          hrg = st.number_input("Harga (Rp)", min_value=1000, step=1000)
        with cb:
          kat = st.selectbox(
              "Kategori", ["Menu Favorit", "Lauk Satuan", "Minuman"]
          )
        f_url = st.text_input(
            "URL Foto (Opsional)",
            placeholder="Kosongkan untuk ilustrasi hidangan otomatis",
        )
        if st.form_submit_button("Tambah Menu", type="primary"):
          if nm.strip():
            menu_ref.add({
                "nama": nm.strip(),
                "harga": int(hrg),
                "kategori": kat,
                "foto_url": f_url.strip(),
                "tersedia": True,
            })
            st.success("Menu ditambahkan.")
            st.rerun()

      for m in load_menus(only_available=False):
        mid = m["id"]
        with st.container(border=True):
          m1, m2, m3 = st.columns([1.2, 2.6, 1.3])
          with m1:
            st.image(m["foto_url"], use_container_width=True)
          with m2:
            st.markdown(f"**{escape_html(m['nama'])}** — Rp{m['harga']:,}")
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
              st.rerun()
            if st.button("Hapus", key=f"dl_{mid}", use_container_width=True):
              menu_ref.document(mid).delete()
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
            ef = st.text_input(
                "URL Foto",
                value=(
                    ""
                    if str(m.get("foto_url", "")).startswith("data:")
                    else str(m.get("foto_url", ""))
                ),
                key=f"ef_{mid}",
            )
            if st.button("Simpan Edit", key=f"se_{mid}", type="primary"):
              if en.strip():
                menu_ref.document(mid).update({
                    "nama": en.strip(),
                    "harga": int(eh),
                    "foto_url": ef.strip(),
                })
                st.success("Menu diperbarui.")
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
