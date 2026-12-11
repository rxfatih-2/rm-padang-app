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


def make_fallback_svg(nama: str, kategori: str) -> str:
  safe_n = escape_html(nama[:22])
  safe_k = escape_html(kategori[:18])
  svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="600" height="360" viewBox="0 0 600 360">
    <rect width="600" height="360" fill="#efe4d4"/>
    <rect x="20" y="20" width="560" height="320" rx="16" fill="#fffdf9" stroke="#d8c3a5" stroke-width="2"/>
    <circle cx="300" cy="145" r="78" fill="#8f1d18" opacity="0.12"/>
    <text x="300" y="138" text-anchor="middle" fill="#8f1d18" font-family="Arial, sans-serif" font-size="38" font-weight="bold">RM</text>
    <text x="300" y="172" text-anchor="middle" fill="#5c3a28" font-family="Arial, sans-serif" font-size="14">{safe_k}</text>
    <text x="300" y="255" text-anchor="middle" fill="#26140e" font-family="Georgia, serif" font-size="22" font-weight="bold">{safe_n}</text>
    <text x="300" y="285" text-anchor="middle" fill="#7a5a48" font-family="Arial, sans-serif" font-size="13">Atur foto asli di menu Admin</text>
  </svg>"""
  return f"data:image/svg+xml;utf8,{urllib.parse.quote(svg)}"


# --- CSS KONTRAST TINGGI & TAMPILAN BERSIH ---
st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    .stApp {
        background-color: #f8f2e8 !important;
        color: #23130e !important;
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    .top-contact-strip {
        background-color: #6b1411 !important;
        color: #ffffff !important;
        padding: 10px 16px;
        border-radius: 10px;
        font-size: 0.85rem;
        font-weight: 500;
        margin-bottom: 12px;
        line-height: 1.5;
    }
    .top-contact-strip * {
        color: #ffffff !important;
    }

    .brand-card {
        background-color: #ffffff !important;
        border: 1px solid #e3d3bc;
        border-radius: 14px;
        padding: 14px 18px;
        margin-bottom: 12px;
    }
    .brand-card h1 {
        font-family: 'Playfair Display', Georgia, serif;
        font-size: 1.7rem;
        font-weight: 800;
        color: #7d1512 !important;
        margin: 0;
        line-height: 1.15;
    }
    .brand-card p {
        font-size: 0.86rem;
        color: #5a4033 !important;
        margin: 4px 0 0 0;
    }

    .hero-banner-card {
        background: linear-gradient(125deg, #241009 0%, #5c1910 55%, #8a2515 100%) !important;
        border: 2px solid #8f1d18;
        border-radius: 16px;
        padding: 28px 24px;
        margin-bottom: 14px;
    }
    .hero-banner-card * {
        color: #ffffff !important;
    }
    .hero-kicker {
        font-family: 'Playfair Display', Georgia, serif;
        font-style: italic;
        font-size: 1.35rem;
        color: #ffd35c !important;
        margin-bottom: 4px;
    }
    .hero-heading {
        font-family: 'Playfair Display', Georgia, serif;
        font-size: 2.15rem;
        font-weight: 800;
        color: #ffffff !important;
        line-height: 1.15;
        margin: 0 0 10px 0;
    }
    .hero-subcopy {
        font-size: 0.96rem;
        color: #f7ead8 !important;
        margin: 0;
        max-width: 620px;
    }

    .usp-box {
        background-color: #ffffff !important;
        border: 1px solid #e3d3bc;
        border-radius: 12px;
        padding: 14px 10px;
        text-align: center;
        margin-bottom: 16px;
    }
    .usp-box div {
        color: #24130d !important;
        font-weight: 700;
        font-size: 0.88rem;
        margin-top: 4px;
    }

    .sec-title {
        font-family: 'Playfair Display', Georgia, serif;
        font-size: 1.75rem;
        font-weight: 800;
        color: #24130d !important;
        text-align: center;
        margin: 8px 0 2px 0;
    }
    .sec-desc {
        text-align: center;
        color: #63493c !important;
        font-size: 0.9rem;
        margin-bottom: 14px;
    }

    .dish-title {
        font-family: 'Playfair Display', Georgia, serif;
        font-size: 1.05rem;
        font-weight: 700;
        color: #21110c !important;
        text-align: center;
        margin-top: 6px;
    }
    .dish-price {
        font-size: 0.98rem;
        font-weight: 800;
        color: #9e1914 !important;
        text-align: center;
        margin-bottom: 8px;
    }

    .why-card {
        background-color: #ffffff !important;
        border: 1px solid #e3d3bc;
        border-radius: 14px;
        padding: 16px 14px;
    }
    .why-card * {
        color: #24130d !important;
    }
    .why-heading {
        font-family: 'Playfair Display', Georgia, serif;
        font-style: italic;
        font-size: 1.3rem;
        font-weight: 700;
        color: #8f1d18 !important;
        text-align: center;
        margin-bottom: 10px;
    }
    .why-row {
        font-size: 0.88rem;
        padding: 6px 0;
        border-bottom: 1px dashed #eadbc6;
    }
    .why-footer-tag {
        background-color: #8f1d18 !important;
        color: #ffffff !important;
        font-family: 'Playfair Display', Georgia, serif;
        font-style: italic;
        font-weight: 700;
        text-align: center;
        padding: 8px 12px;
        border-radius: 8px;
        margin-top: 12px;
    }

    /* Perbaikan warna semua tombol agar jelas & tidak gelap */
    .stButton > button[kind="primary"] {
        background-color: #9e1914 !important;
        color: #ffffff !important;
        border: 1px solid #7d120e !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
    }
    .stButton > button[kind="primary"] * {
        color: #ffffff !important;
    }

    .stButton > button[kind="secondary"] {
        background-color: #ffffff !important;
        color: #24130d !important;
        border: 1px solid #cbb69a !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
    }
    .stButton > button[kind="secondary"] * {
        color: #24130d !important;
    }

    /* Chat Bubbles */
    .chat-wrap {
        background-color: #ffffff !important;
        border: 1px solid #e3d3bc;
        border-radius: 12px;
        padding: 12px;
        margin-bottom: 10px;
    }
    .c-row-r { display: flex; justify-content: flex-end; margin-bottom: 8px; }
    .c-row-l { display: flex; justify-content: flex-start; margin-bottom: 8px; }
    .c-bub-r {
        max-width: 82%;
        background-color: #9e1914 !important;
        color: #ffffff !important;
        border-radius: 14px 14px 4px 14px;
        padding: 8px 12px;
    }
    .c-bub-r * { color: #ffffff !important; }
    .c-bub-l {
        max-width: 82%;
        background-color: #f3eadc !important;
        color: #24130d !important;
        border: 1px solid #decbb2;
        border-radius: 14px 14px 14px 4px;
        padding: 8px 12px;
    }
    .c-bub-l * { color: #24130d !important; }
    .c-meta { font-size: 0.72rem; font-weight: 700; margin-bottom: 2px; }
    .c-time { font-size: 0.68rem; text-align: right; opacity: 0.75; margin-top: 3px; }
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


def resolve_photo(data: dict) -> str:
  url = (data.get("foto_url") or "").strip()
  if url.startswith(("http://", "https://", "data:image/")) and "unsplash.com" not in url:
    return url
  return make_fallback_svg(
      data.get("nama", "Menu Padang"), data.get("kategori", "Menu Favorit")
  )


def load_menus(only_available=False):
  out = []
  for d in menu_ref.stream():
    data = d.to_dict()
    data["id"] = d.id
    data["foto_url"] = resolve_photo(data)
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

# 1. TOP CONTACT BAR
st.markdown(
    """
<div class="top-contact-strip">
    📞 0812 3456 7890 &nbsp;|&nbsp; 📍 Jl. Melati No. 123, Padang &nbsp;|&nbsp; 🕒 Buka Setiap Hari 08.00 – 21.00 WIB
</div>
""",
    unsafe_allow_html=True,
)

# 2. BRAND HEADER
st.markdown(
    """
<div class="brand-card">
    <h1>🍛 Rumah Masak Padang</h1>
    <p>Lezatnya Masakan Minang di Rumah Anda</p>
</div>
""",
    unsafe_allow_html=True,
)

# 3. NAVIGASI UTAMA & LOGIN KASIR / ADMIN (2 BARIS AGAR LEGA DI HP)
total_cart_qty = sum(st.session_state["cart"].values())

nav_a, nav_b, nav_c, nav_d = st.columns(4)
with nav_a:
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
with nav_b:
  if st.button(
      "Menu",
      use_container_width=True,
      type=(
          "primary" if st.session_state["page_mode"] == "Menu" else "secondary"
      ),
  ):
    st.session_state["page_mode"] = "Menu"
    st.rerun()
with nav_c:
  if st.button(
      "Chat",
      use_container_width=True,
      type=(
          "primary" if st.session_state["page_mode"] == "Chat" else "secondary"
      ),
  ):
    st.session_state["page_mode"] = "Chat"
    st.rerun()
with nav_d:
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

staff_a, staff_b = st.columns(2)
with staff_a:
  if st.button(
      "🧾 Login Kasir",
      use_container_width=True,
      type=(
          "primary" if st.session_state["page_mode"] == "Kasir" else "secondary"
      ),
  ):
    st.session_state["page_mode"] = "Kasir"
    st.rerun()
with staff_b:
  if st.button(
      "⚙️ Login Admin",
      use_container_width=True,
      type=(
          "primary" if st.session_state["page_mode"] == "Admin" else "secondary"
      ),
  ):
    st.session_state["page_mode"] = "Admin"
    st.rerun()

st.write("")
mode = st.session_state["page_mode"]
menus_avail = load_menus(only_available=True)

# ==========================================
# BERANDA
# ==========================================
if mode == "Beranda":
  st.markdown(
      """
      <div class="hero-banner-card">
          <div class="hero-kicker">Pesan Sekarang!</div>
          <div class="hero-heading">Rumah Masak Padang</div>
          <p class="hero-subcopy">Masakan khas Minang, dengan cita rasa autentik, lezat, dan selalu menggugah selera.</p>
      </div>
      """,
      unsafe_allow_html=True,
  )

  hb1, hb2 = st.columns(2)
  with hb1:
    if st.button("🍽️ Lihat Menu", type="primary", use_container_width=True):
      st.session_state["page_mode"] = "Menu"
      st.rerun()
  with hb2:
    if st.button("🛵 Pesan Sekarang", type="secondary", use_container_width=True):
      st.session_state["page_mode"] = "Checkout"
      st.rerun()

  st.write("")
  u1, u2, u3, u4 = st.columns(4)
  for col_u, ico, lbl in [
      (u1, "👨‍🍳", "Rasa Autentik Khas Padang"),
      (u2, "🛡️", "Bahan Segar Berkualitas"),
      (u3, "🛵", "Pengantaran Cepat & Aman"),
      (u4, "👍", "Harga Bersahabat"),
  ]:
    with col_u:
      st.markdown(
          f"<div class='usp-box'><span style='font-size:1.35rem;'>{ico}</span><div>{lbl}</div></div>",
          unsafe_allow_html=True,
      )

  st.markdown("<div class='sec-title'>Menu Favorit</div>", unsafe_allow_html=True)
  st.markdown(
      "<div class='sec-desc'>Nikmati hidangan terbaik pilihan kami</div>",
      unsafe_allow_html=True,
  )

  main_g, side_g = st.columns([3.5, 1.5])
  with main_g:
    fav_list = menus_avail[:6]
    if not fav_list:
      st.info("Belum ada menu tersedia.")
    else:
      for i in range(0, len(fav_list), 2):
        r_cols = st.columns(2)
        for j in range(2):
          if i + j >= len(fav_list):
            continue
          m = fav_list[i + j]
          with r_cols[j]:
            with st.container(border=True):
              st.image(m["foto_url"], use_container_width=True)
              st.markdown(
                  f"<div class='dish-title'>{escape_html(m['nama'])}</div>",
                  unsafe_allow_html=True,
              )
              st.markdown(
                  f"<div class='dish-price'>Rp{m['harga']:,}</div>",
                  unsafe_allow_html=True,
              )
              if st.button(
                  "🛒 Pesan Sekarang",
                  key=f"hadd_{m['id']}",
                  type="primary",
                  use_container_width=True,
              ):
                st.session_state["cart"][m["id"]] = (
                    st.session_state["cart"].get(m["id"], 0) + 1
                )
                st.toast(f"{m['nama']} masuk keranjang!")
                st.rerun()

  with side_g:
    st.markdown(
        """
        <div class="why-card">
            <div class="why-heading">Kenapa Memilih<br>Rumah Masak Padang?</div>
            <div class="why-row">✅ Masakan autentik khas Minang</div>
            <div class="why-row">✅ Dimasak dengan bahan pilihan</div>
            <div class="why-row">✅ Pengantaran tepat waktu</div>
            <div class="why-row" style="border-bottom:none;">✅ Pemesanan mudah & bisa chat langsung</div>
            <div class="why-footer-tag">Selamat Menikmati!</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ==========================================
# MENU LENGKAP
# ==========================================
elif mode == "Menu":
  st.markdown("<div class='sec-title'>Daftar Menu</div>", unsafe_allow_html=True)
  st.markdown("<div class='sec-desc'>Pilih lauk lalu lanjut ke keranjang</div>", unsafe_allow_html=True)

  if not menus_avail:
    st.info("Menu sedang kosong.")
  else:
    for i in range(0, len(menus_avail), 2):
      r_cols = st.columns(2)
      for j in range(2):
        if i + j >= len(menus_avail):
          continue
        m = menus_avail[i + j]
        with r_cols[j]:
          with st.container(border=True):
            st.image(m["foto_url"], use_container_width=True)
            st.markdown(
                f"<div class='dish-title'>{escape_html(m['nama'])}</div>",
                unsafe_allow_html=True,
            )
            st.markdown(
                f"<div class='dish-price'>Rp{m['harga']:,}</div>",
                unsafe_allow_html=True,
            )
            if st.button(
                "🛒 Pesan Sekarang",
                key=f"madd_{m['id']}",
                type="primary",
                use_container_width=True,
            ):
              st.session_state["cart"][m["id"]] = (
                  st.session_state["cart"].get(m["id"], 0) + 1
              )
              st.toast(f"{m['nama']} masuk keranjang!")
              st.rerun()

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
        st.write(f"**{m['nama']}** — Rp{m['harga']:,} x {qty}")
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
        st.write(f"**Rp{sub:,}**")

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

    st.markdown(f"### Total Pembayaran: **Rp{total_bayar:,}**")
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
        st.rerun()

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
          st.caption(f"• {it['nama']} x{it['qty']} = Rp{it['subtotal']:,}")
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

    t_menu, t_chat = st.tabs(
        ["🍛 Kelola & Edit Menu", "💬 Percakapan Pesanan (Admin)"]
    )
    with t_menu:
      with st.form("adm_add_menu", clear_on_submit=True):
        nm = st.text_input("Nama Menu", placeholder="Contoh: Rendang Daging")
        ca, cb = st.columns(2)
        with ca:
          hrg = st.number_input("Harga (Rp)", min_value=1000, step=1000)
        with cb:
          kat = st.selectbox(
              "Kategori", ["Menu Favorit", "Lauk Satuan", "Minuman"]
          )
        f_url = st.text_input(
            "URL Foto Makanan (https://...)",
            placeholder="Tempel link foto makanan asli agar muncul fotonya",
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
                "URL Foto (https://...)",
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
