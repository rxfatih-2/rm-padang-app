from datetime import datetime
import firebase_admin
from firebase_admin import credentials, firestore
import streamlit as st

st.set_page_config(
    page_title="Surya Minang — Pesanan RM Padang",
    page_icon="🍛",
    layout="wide",
)

# --- GAYA VISUAL & UI CHAT ALA APLIKASI PESANAN PROFESIONAL ---
st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    .hero-minang {
        background: linear-gradient(135deg, #27110b 0%, #591d11 58%, #8a3017 100%);
        border: 1px solid rgba(245, 184, 65, 0.30);
        border-radius: 18px;
        padding: 20px 22px;
        margin-bottom: 16px;
        color: #fff8ee;
    }
    .hero-badge {
        display: inline-block;
        background: rgba(245, 184, 65, 0.18);
        color: #f7c95c;
        border: 1px solid rgba(245, 184, 65, 0.4);
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        margin-bottom: 8px;
    }
    .hero-title {
        font-size: 1.6rem;
        font-weight: 800;
        line-height: 1.2;
        margin: 0 0 6px 0;
        color: #fffaf2;
    }
    .hero-sub {
        font-size: 0.9rem;
        color: #ebd7be;
        margin: 0;
    }

    .menu-card-meta {
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #f2b84b;
        font-weight: 700;
        margin-bottom: 2px;
    }
    .menu-price {
        font-size: 1.05rem;
        font-weight: 800;
        color: #ffdf91;
        margin-bottom: 8px;
    }

    /* --- CHAT ROOM CONTAINER & BUBBLES --- */
    .chat-header-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.10);
        border-radius: 12px 12px 0 0;
        padding: 10px 14px;
        font-size: 0.85rem;
    }
    .chat-stream {
        background: rgba(15, 12, 11, 0.55);
        border-left: 1px solid rgba(255, 255, 255, 0.10);
        border-right: 1px solid rgba(255, 255, 255, 0.10);
        border-bottom: 1px solid rgba(255, 255, 255, 0.10);
        border-radius: 0 0 12px 12px;
        padding: 14px;
        margin-bottom: 12px;
        display: flex;
        flex-direction: column;
        gap: 10px;
    }
    .bubble-row-right {
        display: flex;
        justify-content: flex-end;
    }
    .bubble-row-left {
        display: flex;
        justify-content: flex-start;
    }
    .bubble-me {
        max-width: 82%;
        background: linear-gradient(135deg, #8c2d19 0%, #b53b1d 100%);
        color: #fffaf2;
        border: 1px solid rgba(247, 201, 92, 0.35);
        border-radius: 14px 14px 4px 14px;
        padding: 9px 13px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.18);
    }
    .bubble-other {
        max-width: 82%;
        background: #231f1e;
        color: #f5ece1;
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 14px 14px 14px 4px;
        padding: 9px 13px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.18);
    }
    .bubble-meta {
        font-size: 0.7rem;
        font-weight: 700;
        letter-spacing: 0.02em;
        margin-bottom: 3px;
        opacity: 0.9;
    }
    .bubble-meta-me {
        color: #ffd875;
    }
    .bubble-meta-staff {
        color: #f5b841;
    }
    .bubble-meta-buyer {
        color: #8fd3ff;
    }
    .bubble-text {
        font-size: 0.9rem;
        line-height: 1.4;
        word-break: break-word;
    }
    .bubble-time {
        font-size: 0.68rem;
        opacity: 0.68;
        text-align: right;
        margin-top: 4px;
    }
    .chat-empty {
        text-align: center;
        color: #b8aba0;
        font-size: 0.84rem;
        padding: 14px 8px;
    }

    .stButton > button {
        border-radius: 10px;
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

DEFAULT_IMAGES = {
    "Paket Nasi": (
        "https://images.unsplash.com/photo-1604908176997-125f25cc6f3d?auto=format&fit=crop&w=800&q=80"
    ),
    "Lauk Satuan": (
        "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=800&q=80"
    ),
    "Minuman": (
        "https://images.unsplash.com/photo-1556679343-c7306c1976bc?auto=format&fit=crop&w=800&q=80"
    ),
    "Tambahan": (
        "https://images.unsplash.com/photo-1512058564366-18510be2db19?auto=format&fit=crop&w=800&q=80"
    ),
}

QUICK_REPLIES = [
    "Pesanan diterima dan sedang disiapkan dapur (±10 menit).",
    "Kuah gulai dan sambal hijau sudah kami pisahkan sesuai catatan.",
    "Pembayaran terkonfirmasi lunas, terima kasih!",
    "Mohon maaf, salah satu lauk habis. Mau diganti lauk lain?",
]

if not list(menu_ref.limit(1).stream()):
  default_menus = [
      {
          "nama": "Nasi + Rendang Daging",
          "harga": 25000,
          "kategori": "Paket Nasi",
          "tersedia": True,
          "foto_url": DEFAULT_IMAGES["Paket Nasi"],
      },
      {
          "nama": "Nasi + Ayam Pop",
          "harga": 23000,
          "kategori": "Paket Nasi",
          "tersedia": True,
          "foto_url": DEFAULT_IMAGES["Paket Nasi"],
      },
      {
          "nama": "Nasi + Gulai Tunjang",
          "harga": 27000,
          "kategori": "Paket Nasi",
          "tersedia": True,
          "foto_url": DEFAULT_IMAGES["Paket Nasi"],
      },
      {
          "nama": "Dendeng Balado (Lauk)",
          "harga": 18000,
          "kategori": "Lauk Satuan",
          "tersedia": True,
          "foto_url": DEFAULT_IMAGES["Lauk Satuan"],
      },
      {
          "nama": "Es Teh Talua",
          "harga": 12000,
          "kategori": "Minuman",
          "tersedia": True,
          "foto_url": DEFAULT_IMAGES["Minuman"],
      },
  ]
  for m in default_menus:
    menu_ref.add(m)


def load_menus(only_available=False):
  items = []
  for d in menu_ref.stream():
    data = d.to_dict()
    data["id"] = d.id
    if not data.get("foto_url"):
      data["foto_url"] = DEFAULT_IMAGES.get(
          data.get("kategori", "Paket Nasi"), DEFAULT_IMAGES["Paket Nasi"]
      )
    if only_available and not data.get("tersedia", True):
      continue
    items.append(data)
  return items


def load_orders():
  orders = []
  for doc in orders_ref.stream():
    d = doc.to_dict()
    d["id"] = doc.id
    orders.append(d)
  orders.sort(key=lambda x: x.get("waktu", ""), reverse=True)
  return orders


def get_order_by_id(order_id: str):
  snap = orders_ref.document(order_id).get()
  if not snap.exists:
    return None
  data = snap.to_dict()
  data["id"] = snap.id
  return data


def append_chat_message(order_id: str, sender_role: str, sender_label: str, text: str):
  pesan = text.strip()
  if not pesan:
    return False
  orders_ref.document(order_id).update({
      "chat_logs": firestore.ArrayUnion([{
          "role": sender_role,  # "Pembeli" | "Kasir" | "Admin"
          "sender": sender_label,
          "text": pesan,
          "jam": datetime.now().strftime("%H:%M"),
      }]),
      "last_message_at": datetime.now().isoformat(),
  })
  return True


def get_pin(role_key: str, default_pin: str) -> str:
  if "auth" in st.secrets and role_key in st.secrets["auth"]:
    return str(st.secrets["auth"][role_key])
  return default_pin


def escape_html(text: str) -> str:
  return (
      str(text)
      .replace("&", "&amp;")
      .replace("<", "&lt;")
      .replace(">", "&gt;")
      .replace('"', "&quot;")
  )


@st.fragment(run_every=4)
def render_pro_chat_room(order_id: str, viewer_role: str, viewer_label: str, key_prefix: str):
  """
  viewer_role: 'Pembeli' | 'Kasir' | 'Admin'
  Pesan dari viewer_role tampil di kanan (bubble utama); pesan dari pihak lain di kiri.
  """
  live_order = get_order_by_id(order_id)
  if not live_order:
    st.warning("Data pesanan tidak ditemukan.")
    return

  kode = live_order["id"][:6].upper()
  status_psn = live_order.get("status_pesanan", "menunggu").upper()
  status_byr = live_order.get("status_bayar", "belum_bayar").upper()
  logs = live_order.get("chat_logs", [])

  st.markdown(
      f"""
      <div class="chat-header-bar">
          <div><strong>#{kode}</strong> • {escape_html(live_order.get('nama_pembeli', '-'))} ({escape_html(live_order.get('info_meja', '-'))})</div>
          <div><code>{status_psn}</code> • <code>{status_byr}</code></div>
      </div>
      """,
      unsafe_allow_html=True,
  )

  if not logs:
    bubbles_html = '<div class="chat-empty">Belum ada obrolan. Kirim pesan pertama untuk konfirmasi pesanan.</div>'
  else:
    parts = []
    for msg in logs:
      msg_role = msg.get("role", "Kasir")
      pengirim = escape_html(msg.get("sender", msg_role))
      isi = escape_html(msg.get("text", ""))
      jam = escape_html(msg.get("jam", ""))
      is_me = msg_role == viewer_role

      if is_me:
        badge_cls = "bubble-meta-me"
        row_cls = "bubble-row-right"
        bub_cls = "bubble-me"
        label_txt = f"{pengirim} (Anda)"
      else:
        row_cls = "bubble-row-left"
        bub_cls = "bubble-other"
        badge_cls = (
            "bubble-meta-buyer"
            if msg_role == "Pembeli"
            else "bubble-meta-staff"
        )
        label_txt = pengirim

      parts.append(
          f"""
          <div class="{row_cls}">
              <div class="{bub_cls}">
                  <div class="bubble-meta {badge_cls}">{label_txt}</div>
                  <div class="bubble-text">{isi}</div>
                  <div class="bubble-time">{jam}</div>
              </div>
          </div>
          """
      )
    bubbles_html = "\n".join(parts)

  st.markdown(f'<div class="chat-stream">{bubbles_html}</div>', unsafe_allow_html=True)

  # Balasan cepat khusus Kasir / Admin
  if viewer_role in ["Kasir", "Admin"]:
    q_cols = st.columns(2)
    for idx_q, tpl in enumerate(QUICK_REPLIES):
      with q_cols[idx_q % 2]:
        short_lbl = tpl[:34] + ("..." if len(tpl) > 34 else "")
        if st.button(f"⚡ {short_lbl}", key=f"qr_{key_prefix}_{order_id}_{idx_q}", use_container_width=True):
          append_chat_message(order_id, viewer_role, viewer_label, tpl)
          st.rerun(scope="fragment")

  with st.form(key=f"form_chat_{key_prefix}_{order_id}", clear_on_submit=True):
    c_in, c_btn = st.columns([4, 1.2])
    with c_in:
      pesan_baru = st.text_input(
          "Ketik pesan",
          placeholder="Tulis pesan ke kasir/admin atau pembeli...",
          label_visibility="collapsed",
      )
    with c_btn:
      kirim = st.form_submit_button("Kirim", type="primary", use_container_width=True)
    if kirim and pesan_baru.strip():
      append_chat_message(order_id, viewer_role, viewer_label, pesan_baru)
      st.rerun(scope="fragment")


if "active_role" not in st.session_state:
  st.session_state["active_role"] = "Pembeli"
if "last_order_id" not in st.session_state:
  st.session_state["last_order_id"] = ""
if "kasir_auth" not in st.session_state:
  st.session_state["kasir_auth"] = False
if "admin_auth" not in st.session_state:
  st.session_state["admin_auth"] = False

# --- HEADER & NAVIGASI CEPAT ---
st.markdown(
    """
<div class="hero-minang">
    <div class="hero-badge">DAPUR MINANG • LIVE ORDER & CHAT</div>
    <div class="hero-title">🍛 Rumah Makan Padang — Pesan & Chat Langsung</div>
    <p class="hero-sub">Pesan lauk Padang, atur kuah & sambal, lalu chat langsung dengan kasir atau admin secara real-time.</p>
</div>
""",
    unsafe_allow_html=True,
)

nav1, nav2, nav3 = st.columns(3)
with nav1:
  if st.button(
      "🛍️ Pembeli",
      use_container_width=True,
      type="primary" if st.session_state["active_role"] == "Pembeli" else "secondary",
  ):
    st.session_state["active_role"] = "Pembeli"
    st.rerun()
with nav2:
  if st.button(
      "🧾 Kasir",
      use_container_width=True,
      type="primary" if st.session_state["active_role"] == "Kasir" else "secondary",
  ):
    st.session_state["active_role"] = "Kasir"
    st.rerun()
with nav3:
  if st.button(
      "⚙️ Admin",
      use_container_width=True,
      type="primary" if st.session_state["active_role"] == "Admin" else "secondary",
  ):
    st.session_state["active_role"] = "Admin"
    st.rerun()

role = st.session_state["active_role"]
st.divider()

# ==========================================
# 1. HALAMAN PEMBELI
# ==========================================
if role == "Pembeli":
  tab_pesan, tab_chat = st.tabs(
      ["🍽️ Buat Pesanan", "💬 Live Chat & Status Pesanan"]
  )

  with tab_pesan:
    menus = load_menus(only_available=True)

    col_a, col_b, col_c = st.columns(3)
    with col_a:
      nama_pembeli = st.text_input("Nama Pembeli *", placeholder="Contoh: Raka")
    with col_b:
      info_meja = st.text_input(
          "No. Meja / Catatan Antar", placeholder="Contoh: Meja 04"
      )
    with col_c:
      penyajian = st.selectbox("Penyajian", ["Piring", "Bungkus"])

    opsi_kuah_sambal = st.multiselect(
        "Opsi Kuah & Sambal",
        [
            "Kuah Gulai",
            "Kuah Santan/Gulai Campur",
            "Sambal Hijau",
            "Sambal Merah",
            "Pisah Kuah/Sambal",
        ],
        default=["Kuah Gulai", "Sambal Hijau"],
    )
    catatan_khusus = st.text_input(
        "Catatan Tambahan",
        placeholder="Contoh: Sambal hijau dipisah, tidak terlalu pedas",
    )

    st.subheader("Pilih Menu")
    selected_items = []
    total = 0

    if not menus:
      st.warning("Menu sedang kosong atau tidak tersedia.")
    else:
      for idx in range(0, len(menus), 2):
        row_cols = st.columns(2)
        for j in range(2):
          if idx + j >= len(menus):
            continue
          m = menus[idx + j]
          with row_cols[j]:
            with st.container(border=True):
              st.image(m["foto_url"], use_container_width=True)
              st.markdown(
                  f"<div class='menu-card-meta'>{m.get('kategori', 'Menu')}</div>",
                  unsafe_allow_html=True,
              )
              st.markdown(f"**{m['nama']}**")
              st.markdown(
                  f"<div class='menu-price'>Rp{m['harga']:,}</div>",
                  unsafe_allow_html=True,
              )
              qty = st.number_input(
                  "Jumlah",
                  min_value=0,
                  max_value=30,
                  value=0,
                  step=1,
                  key=f"qty_{m['id']}",
              )
              if qty > 0:
                subtotal = m["harga"] * qty
                total += subtotal
                selected_items.append({
                    "menu_id": m["id"],
                    "nama": m["nama"],
                    "harga": m["harga"],
                    "qty": qty,
                    "subtotal": subtotal,
                })

    st.divider()
    st.markdown(f"### Total Pesanan: **Rp{total:,}**")

    if st.button("Kirim Pesanan Sekarang", type="primary"):
      if not nama_pembeli.strip():
        st.error("Nama pembeli wajib diisi.")
      elif not selected_items:
        st.error("Pilih minimal 1 menu terlebih dahulu.")
      else:
        ringkasan_item = ", ".join(
            [f"{it['nama']} x{it['qty']}" for it in selected_items]
        )
        _, doc_ref = orders_ref.add({
            "nama_pembeli": nama_pembeli.strip(),
            "info_meja": info_meja.strip() or "-",
            "penyajian": penyajian,
            "kuah_sambal": opsi_kuah_sambal,
            "catatan": catatan_khusus.strip(),
            "items": selected_items,
            "total": total,
            "status_bayar": "belum_bayar",
            "status_pesanan": "menunggu",
            "chat_logs": [{
                "role": "Pembeli",
                "sender": nama_pembeli.strip(),
                "text": (
                    f"Halo, saya pesan ({penyajian}): {ringkasan_item}. Total"
                    f" Rp{total:,}."
                ),
                "jam": datetime.now().strftime("%H:%M"),
            }],
            "last_message_at": datetime.now().isoformat(),
            "tanggal": datetime.now().strftime("%Y-%m-%d"),
            "waktu": datetime.now().isoformat(),
        })
        st.session_state["last_order_id"] = doc_ref.id
        st.success(
            f"Pesanan terkirim! Kode: **#{doc_ref.id[:6].upper()}**. "
            "Buka tab **Live Chat & Status Pesanan** untuk mengobrol langsung dengan kasir/admin."
        )

  with tab_chat:
    st.subheader("Ruang Obrolan Pesanan (Real-Time)")
    all_orders = load_orders()
    if not all_orders:
      st.info("Belum ada pesanan di sistem.")
    else:
      cari_kode = st.text_input(
          "Filter berdasarkan Nama atau Kode Pesanan",
          placeholder="Kosongkan untuk melihat pesanan terbaru",
      )
      if cari_kode.strip():
        q = cari_kode.strip().lower().lstrip("#")
        matched = [
            o
            for o in all_orders
            if q in o.get("nama_pembeli", "").lower()
            or o["id"].lower().startswith(q)
        ]
      else:
        matched = all_orders[:5]

      if not matched:
        st.warning("Pesanan tidak ditemukan.")
      else:
        options_map = {
            f"#{o['id'][:6].upper()} — {o.get('nama_pembeli')} ({o.get('status_pesanan', 'menunggu')})": o["id"]
            for o in matched
        }
        default_idx = 0
        if st.session_state["last_order_id"]:
          for idx_opt, oid_val in enumerate(options_map.values()):
            if oid_val == st.session_state["last_order_id"]:
              default_idx = idx_opt
              break

        selected_label = st.selectbox(
            "Pilih Pesanan untuk Dibuka Chat-nya",
            list(options_map.keys()),
            index=default_idx,
        )
        active_oid = options_map[selected_label]
        active_order = get_order_by_id(active_oid)
        if active_order:
          with st.expander("Rincian Item & Kuah/Sambal", expanded=False):
            for it in active_order.get("items", []):
              st.write(
                  f"• {it['nama']} x{it['qty']} = Rp{it['subtotal']:,}"
              )
            st.caption(
                f"Penyajian: {active_order.get('penyajian', '-')} | "
                f"Kuah/Sambal: {', '.join(active_order.get('kuah_sambal', [])) or '-'} | "
                f"Catatan: {active_order.get('catatan') or '-'}"
            )

          render_pro_chat_room(
              order_id=active_oid,
              viewer_role="Pembeli",
              viewer_label=active_order.get("nama_pembeli", "Pembeli"),
              key_prefix="buyer",
          )

# ==========================================
# 2. HALAMAN KASIR
# ==========================================
elif role == "Kasir":
  st.header("Panel Kasir — Kelola Status & Live Chat")

  expected_kasir_pin = get_pin("kasir_pin", "1234")
  if not st.session_state["kasir_auth"]:
    pin_input = st.text_input("Masukkan PIN Kasir", type="password")
    if st.button("Masuk Kasir", type="primary"):
      if pin_input == expected_kasir_pin:
        st.session_state["kasir_auth"] = True
        st.rerun()
      else:
        st.error("PIN Kasir salah.")
    st.stop()

  top1, top2 = st.columns([3, 1])
  with top1:
    if st.button("🔄 Muat Ulang Daftar Pesanan"):
      st.rerun()
  with top2:
    if st.button("🔒 Kunci Kasir"):
      st.session_state["kasir_auth"] = False
      st.rerun()

  raw_orders = load_orders()

  omzet_lunas = sum(
      o.get("total", 0)
      for o in raw_orders
      if o.get("status_bayar") == "lunas"
      and o.get("status_pesanan") != "dibatalkan"
  )
  jumlah_aktif = sum(
      1
      for o in raw_orders
      if o.get("status_pesanan") in ["menunggu", "diproses"]
  )

  m1, m2, m3 = st.columns(3)
  m1.metric("Total Pesanan", len(raw_orders))
  m2.metric("Pesanan Aktif", jumlah_aktif)
  m3.metric("Omzet Lunas", f"Rp{omzet_lunas:,}")

  filter_status = st.selectbox(
      "Filter Status Pesanan",
      ["semua", "menunggu", "diproses", "selesai", "dibatalkan"],
  )

  filtered_orders = (
      raw_orders
      if filter_status == "semua"
      else [
          o for o in raw_orders if o.get("status_pesanan") == filter_status
      ]
  )

  if not filtered_orders:
    st.info("Tidak ada pesanan untuk ditampilkan.")
  else:
    for o in filtered_orders:
      oid = o["id"]
      with st.container(border=True):
        st.markdown(
            f"### #{oid[:6].upper()} — {o.get('nama_pembeli')} "
            f"({o.get('info_meja', '-')}) • **Rp{o.get('total', 0):,}**"
        )
        kuah_str = ", ".join(o.get("kuah_sambal", [])) or "-"
        st.write(
            f"Penyajian: **{o.get('penyajian', '-')}** | Kuah/Sambal: `{kuah_str}` | Catatan: `{o.get('catatan') or '-'}`"
        )
        for item in o.get("items", []):
          st.caption(f"• {item['nama']} x{item['qty']} = Rp{item['subtotal']:,}")

        c_bayar, c_status, c_simpan = st.columns([2, 2, 1.5])
        bayar_opts = ["belum_bayar", "lunas"]
        cur_bayar = o.get("status_bayar", "belum_bayar")
        idx_bayar = bayar_opts.index(cur_bayar) if cur_bayar in bayar_opts else 0

        status_opts = ["menunggu", "diproses", "selesai", "dibatalkan"]
        cur_status = o.get("status_pesanan", "menunggu")
        idx_status = (
            status_opts.index(cur_status) if cur_status in status_opts else 0
        )

        with c_bayar:
          new_bayar = st.selectbox(
              "Pembayaran", bayar_opts, index=idx_bayar, key=f"bayar_{oid}"
          )
        with c_status:
          new_status = st.selectbox(
              "Status Pesanan", status_opts, index=idx_status, key=f"st_{oid}"
          )
        with c_simpan:
          st.write("")
          st.write("")
          if st.button("Update Status", key=f"save_st_{oid}", use_container_width=True):
            orders_ref.document(oid).update({
                "status_bayar": new_bayar,
                "status_pesanan": new_status,
            })
            st.success("Status pesanan diperbarui.")
            st.rerun()

        render_pro_chat_room(
            order_id=oid,
            viewer_role="Kasir",
            viewer_label="Kasir RM Padang",
            key_prefix="kasir",
        )

# ==========================================
# 3. HALAMAN ADMIN
# ==========================================
elif role == "Admin":
  st.header("Panel Admin — Menu, Foto & Live Chat")

  expected_admin_pin = get_pin("admin_pin", "9999")
  if not st.session_state["admin_auth"]:
    pin_admin = st.text_input("Masukkan PIN Admin", type="password")
    if st.button("Masuk Admin", type="primary"):
      if pin_admin == expected_admin_pin:
        st.session_state["admin_auth"] = True
        st.rerun()
      else:
        st.error("PIN Admin salah.")
    st.stop()

  if st.button("🔒 Kunci Admin"):
    st.session_state["admin_auth"] = False
    st.rerun()

  admin_tab1, admin_tab2 = st.tabs(
      ["🍛 Kelola Menu & Foto", "💬 Pantau & Chat Pesanan"]
  )

  with admin_tab1:
    with st.form("form_tambah_menu", clear_on_submit=True):
      st.subheader("Tambah Menu Baru")
      nama_baru = st.text_input(
          "Nama Menu", placeholder="Contoh: Nasi + Dendeng Batokok"
      )
      col1, col2 = st.columns(2)
      with col1:
        harga_baru = st.number_input("Harga (Rp)", min_value=1000, step=1000)
      with col2:
        kategori_baru = st.selectbox(
            "Kategori", ["Paket Nasi", "Lauk Satuan", "Minuman", "Tambahan"]
        )
      foto_baru = st.text_input(
          "URL Foto Makanan (Opsional)",
          placeholder="https://... (kosongkan jika ingin pakai foto bawaan kategori)",
      )
      tersedia_baru = st.checkbox("Tersedia", value=True)

      if st.form_submit_button("Tambah ke Menu", type="primary"):
        if nama_baru.strip():
          final_foto = (
              foto_baru.strip()
              if foto_baru.strip()
              else DEFAULT_IMAGES.get(
                  kategori_baru, DEFAULT_IMAGES["Paket Nasi"]
              )
          )
          menu_ref.add({
              "nama": nama_baru.strip(),
              "harga": int(harga_baru),
              "kategori": kategori_baru,
              "foto_url": final_foto,
              "tersedia": tersedia_baru,
          })
          st.success("Menu berhasil ditambahkan.")
          st.rerun()
        else:
          st.error("Nama menu tidak boleh kosong.")

    st.subheader("Daftar Seluruh Menu")
    for m in load_menus(only_available=False):
      with st.container(border=True):
        c_img, c_info, c_act = st.columns([1.2, 2.5, 1.5])
        with c_img:
          st.image(m["foto_url"], use_container_width=True)
        with c_info:
          st.markdown(f"**{m['nama']}**")
          st.caption(
              f"{m.get('kategori', '-')} • **Rp{m['harga']:,}** • "
              f"{'Tersedia' if m.get('tersedia', True) else 'Habis'}"
          )
        with c_act:
          is_avail = m.get("tersedia", True)
          if st.button(
              "Set Habis" if is_avail else "Set Tersedia",
              key=f"avail_{m['id']}",
              use_container_width=True,
          ):
            menu_ref.document(m["id"]).update({"tersedia": not is_avail})
            st.rerun()
          if st.button("Hapus", key=f"del_{m['id']}", use_container_width=True):
            menu_ref.document(m["id"]).delete()
            st.rerun()

  with admin_tab2:
    st.subheader("Live Chat Admin dengan Pembeli / Kasir")
    orders_admin = load_orders()
    if not orders_admin:
      st.info("Belum ada pesanan.")
    else:
      for o in orders_admin[:10]:
        oid = o["id"]
        with st.container(border=True):
          render_pro_chat_room(
              order_id=oid,
              viewer_role="Admin",
              viewer_label="Admin RM Padang",
              key_prefix="admin",
          )
