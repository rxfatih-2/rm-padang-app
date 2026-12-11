from datetime import datetime
import firebase_admin
from firebase_admin import credentials, firestore
import streamlit as st

st.set_page_config(page_title="Pesanan RM Padang", layout="wide")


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

# Seed menu awal jika masih kosong
if not list(menu_ref.limit(1).stream()):
  default_menus = [
      {
          "nama": "Nasi + Rendang Daging",
          "harga": 25000,
          "kategori": "Paket Nasi",
          "tersedia": True,
      },
      {
          "nama": "Nasi + Ayam Pop",
          "harga": 23000,
          "kategori": "Paket Nasi",
          "tersedia": True,
      },
      {
          "nama": "Nasi + Gulai Tunjang",
          "harga": 27000,
          "kategori": "Paket Nasi",
          "tersedia": True,
      },
      {
          "nama": "Dendeng Balado (Lauk)",
          "harga": 18000,
          "kategori": "Lauk Satuan",
          "tersedia": True,
      },
      {
          "nama": "Es Teh Talua",
          "harga": 12000,
          "kategori": "Minuman",
          "tersedia": True,
      },
  ]
  for m in default_menus:
    menu_ref.add(m)


def load_menus(only_available=False):
  items = []
  for d in menu_ref.stream():
    data = d.to_dict()
    data["id"] = d.id
    if only_available and not data.get("tersedia", True):
      continue
    items.append(data)
  return items


def get_pin(role_key: str, default_pin: str) -> str:
  if "auth" in st.secrets and role_key in st.secrets["auth"]:
    return str(st.secrets["auth"][role_key])
  return default_pin


if "kasir_auth" not in st.session_state:
  st.session_state["kasir_auth"] = False
if "admin_auth" not in st.session_state:
  st.session_state["admin_auth"] = False

st.title("🍛 Aplikasi Pesanan RM Padang")
role = st.sidebar.radio("Pilih Peran:", ["Pembeli", "Kasir", "Admin"])

# ==========================================
# 1. HALAMAN PEMBELI
# ==========================================
if role == "Pembeli":
  st.header("Pesan Makanan Padang")
  menus = load_menus(only_available=True)

  col_a, col_b, col_c = st.columns(3)
  with col_a:
    nama_pembeli = st.text_input("Nama Pembeli *")
  with col_b:
    info_meja = st.text_input("No. Meja / No. HP / Catatan Antar")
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
      "Catatan Tambahan (misal: tidak pedas, kuah banyak)"
  )

  st.subheader("Pilih Menu")
  selected_items = []
  total = 0

  if not menus:
    st.warning("Menu sedang kosong atau tidak tersedia.")
  else:
    for m in menus:
      c1, c2, c3 = st.columns([3, 2, 1])
      with c1:
        st.write(f"**{m['nama']}**")
      with c2:
        st.write(f"{m.get('kategori', '-')} — **Rp{m['harga']:,}**")
      with c3:
        qty = st.number_input(
            "Qty",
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

  if st.button("Kirim Pesanan", type="primary"):
    if not nama_pembeli.strip():
      st.error("Nama pembeli wajib diisi.")
    elif not selected_items:
      st.error("Pilih minimal 1 menu terlebih dahulu.")
    else:
      orders_ref.add({
          "nama_pembeli": nama_pembeli.strip(),
          "info_meja": info_meja.strip() or "-",
          "penyajian": penyajian,
          "kuah_sambal": opsi_kuah_sambal,
          "catatan": catatan_khusus.strip(),
          "items": selected_items,
          "total": total,
          "status_bayar": "belum_bayar",
          "status_pesanan": "menunggu",
          "tanggal": datetime.now().strftime("%Y-%m-%d"),
          "waktu": datetime.now().isoformat(),
      })
      st.success("Pesanan berhasil dikirim! Silakan tunggu diproses kasir.")

# ==========================================
# 2. HALAMAN KASIR
# ==========================================
elif role == "Kasir":
  st.header("Panel Kasir — Pesanan Masuk")

  expected_kasir_pin = get_pin("kasir_pin", "1234")
  if not st.session_state["kasir_auth"]:
    pin_input = st.text_input("Masukkan PIN Kasir", type="password")
    if st.button("Masuk Kasir"):
      if pin_input == expected_kasir_pin:
        st.session_state["kasir_auth"] = True
        st.rerun()
      else:
        st.error("PIN Kasir salah.")
    st.stop()

  top1, top2 = st.columns([4, 1])
  with top1:
    if st.button("🔄 Muat Ulang Pesanan"):
      st.rerun()
  with top2:
    if st.button("🔒 Kunci Kasir"):
      st.session_state["kasir_auth"] = False
      st.rerun()

  raw_orders = []
  for doc in orders_ref.stream():
    d = doc.to_dict()
    d["id"] = doc.id
    raw_orders.append(d)

  # Urutkan terbaru di atas
  raw_orders.sort(key=lambda x: x.get("waktu", ""), reverse=True)

  # Hitung rekap omzet pesanan lunas / selesai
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
        st.write(
            f"**#{oid[:6]}** | **{o.get('nama_pembeli')}** | Info:"
            f" *{o.get('info_meja', '-')}* | Penyajian:"
            f" **{o.get('penyajian', '-')}**"
        )
        kuah_str = ", ".join(o.get("kuah_sambal", [])) or "-"
        st.write(f"Kuah/Sambal: `{kuah_str}` | Catatan: `{o.get('catatan') or '-'}`")

        for item in o.get("items", []):
          st.write(
              f"- {item['nama']} x{item['qty']} = Rp{item['subtotal']:,}"
          )

        st.write(f"**Total: Rp{o.get('total', 0):,}**")

        c_bayar, c_status, c_aksi = st.columns([2, 2, 1])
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
        with c_aksi:
          st.write("")
          st.write("")
          if st.button("Simpan", key=f"save_{oid}"):
            orders_ref.document(oid).update(
                {"status_bayar": new_bayar, "status_pesanan": new_status}
            )
            st.success("Pesanan diperbarui.")
            st.rerun()

# ==========================================
# 3. HALAMAN ADMIN
# ==========================================
elif role == "Admin":
  st.header("Panel Admin — Kelola Menu RM Padang")

  expected_admin_pin = get_pin("admin_pin", "9999")
  if not st.session_state["admin_auth"]:
    pin_admin = st.text_input("Masukkan PIN Admin", type="password")
    if st.button("Masuk Admin"):
      if pin_admin == expected_admin_pin:
        st.session_state["admin_auth"] = True
        st.rerun()
      else:
        st.error("PIN Admin salah.")
    st.stop()

  if st.button("🔒 Kunci Admin"):
    st.session_state["admin_auth"] = False
    st.rerun()

  with st.form("form_tambah_menu", clear_on_submit=True):
    st.subheader("Tambah Menu Baru")
    nama_baru = st.text_input("Nama Menu")
    col1, col2, col3 = st.columns(3)
    with col1:
      harga_baru = st.number_input("Harga (Rp)", min_value=1000, step=1000)
    with col2:
      kategori_baru = st.selectbox(
          "Kategori", ["Paket Nasi", "Lauk Satuan", "Minuman", "Tambahan"]
      )
    with col3:
      tersedia_baru = st.checkbox("Tersedia", value=True)

    if st.form_submit_button("Tambah ke Menu"):
      if nama_baru.strip():
        menu_ref.add({
            "nama": nama_baru.strip(),
            "harga": int(harga_baru),
            "kategori": kategori_baru,
            "tersedia": tersedia_baru,
        })
        st.success("Menu berhasil ditambahkan.")
        st.rerun()
      else:
        st.error("Nama menu tidak boleh kosong.")

  st.subheader("Daftar Seluruh Menu")
  for m in load_menus(only_available=False):
    c1, c2, c3, c4 = st.columns([3, 2, 2, 1])
    with c1:
      st.write(f"**{m['nama']}**")
    with c2:
      st.write(f"{m.get('kategori', '-')} — Rp{m['harga']:,}")
    with c3:
      is_avail = m.get("tersedia", True)
      label_btn = "Tersedia (Klik: Habis)" if is_avail else "Habis (Klik: Aktif)"
      if st.button(label_btn, key=f"avail_{m['id']}"):
        menu_ref.document(m["id"]).update({"tersedia": not is_avail})
        st.rerun()
    with c4:
      if st.button("Hapus", key=f"del_{m['id']}"):
        menu_ref.document(m["id"]).delete()
        st.rerun()
