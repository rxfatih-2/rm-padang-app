import base64
import html
import json
import random
import re
import string
from datetime import datetime, timedelta, timezone
from pathlib import Path

import streamlit as st

# =====================================================================
#  KONFIGURASI  (edit bagian ini untuk ubah nama, harga, ongkir, dll)
# =====================================================================
RESTO = {
    "name": "Rumah Masak Padang",
    "tagline": "Masakan Minang asli, kaya rempah, dimasak dengan sepenuh hati",
    "address": "",          # contoh: "Jl. Merdeka No. 10, Bandung"
    "wa": "",               # nomor WhatsApp format 628xxxxxxxxxx (kosong = tombol WA disembunyikan)
    "hours": "",            # contoh: "Buka setiap hari 08.00 - 21.00"
}
DELIVERY_FEE = 8000         # ongkir tetap untuk pesanan "Diantar"
SERVICE_FEE = 1000          # biaya layanan per pesanan (isi 0 kalau tidak dipakai)
PAYMENTS = ["Tunai (bayar di tempat)", "QRIS", "Transfer Bank"]
PAYMENT_NOTE = {            # keterangan yang tampil setelah pesanan dibuat
    "Tunai (bayar di tempat)": "Bayar tunai saat pesanan diterima / di kasir.",
    "QRIS": "Pembayaran QRIS dikonfirmasi oleh kasir saat pesanan siap.",
    "Transfer Bank": "Detail rekening akan diinformasikan oleh kasir.",
}

# harga & deskripsi bisa kamu ubah bebas
MENU = [
    dict(id="nasi_rendang", cat="Paket Nasi", name="Nasi Rendang", price=32000, img="rendang_nasi",
         tag="Favorit", desc="Nasi putih, rendang daging sapi berbumbu pekat, sambal merah dan lalapan."),
    dict(id="nasi_ayam_bakar", cat="Paket Nasi", name="Nasi Ayam Bakar", price=28000, img="ayam_bakar_nasi",
         tag="", desc="Nasi putih, ayam bakar bumbu Padang, sambal merah dan lalapan."),
    dict(id="nasi_gulai_tunjang", cat="Paket Nasi", name="Nasi Gulai Tunjang", price=30000, img="gulai_tunjang_nasi",
         tag="", desc="Nasi putih, gulai tunjang berkuah santan kuning, sambal dan lalapan."),
    dict(id="nasi_telur_dadar", cat="Paket Nasi", name="Nasi Telur Dadar", price=20000, img="telur_dadar_nasi",
         tag="", desc="Nasi putih, telur dadar Padang tebal, sambal merah dan lalapan."),
    dict(id="rendang", cat="Lauk", name="Rendang Daging", price=25000, img="rendang",
         tag="Favorit", desc="Daging sapi dimasak pelan bersama santan dan rempah sampai bumbunya meresap."),
    dict(id="dendeng_balado", cat="Lauk", name="Dendeng Balado", price=28000, img="dendeng_balado",
         tag="Pedas", desc="Dendeng sapi tipis garing, disiram sambal balado cabai merah."),
    dict(id="ayam_bakar", cat="Lauk", name="Ayam Bakar Padang", price=22000, img="ayam_bakar",
         tag="", desc="Ayam bakar berbumbu rempah dengan aroma arang, disajikan dengan sambal."),
    dict(id="gulai_tunjang", cat="Lauk", name="Gulai Tunjang", price=24000, img="gulai_tunjang",
         tag="", desc="Kikil sapi empuk dalam kuah gulai santan yang kental."),
    dict(id="telur_balado", cat="Lauk", name="Telur Balado", price=8000, img="telur_balado",
         tag="Pedas", desc="Telur goreng dibalur sambal balado pedas gurih."),
    dict(id="telur_dadar", cat="Lauk", name="Telur Dadar Padang", price=10000, img="telur_dadar",
         tag="", desc="Telur dadar tebal, pinggirnya renyah, berisi cabai dan daun bawang."),
    dict(id="teh_talua", cat="Minuman", name="Teh Talua", price=15000, img="teh_talua",
         tag="Khas Minang", desc="Teh telur khas Minang: kocokan kuning telur, gula dan teh hangat."),
    dict(id="teh_panas", cat="Minuman", name="Teh Panas", price=5000, img="teh_panas",
         tag="", desc="Teh hitam hangat, bisa manis atau tawar."),
    dict(id="es_teh", cat="Minuman", name="Es Teh Manis", price=6000, img="es_teh",
         tag="", desc="Teh manis dingin dengan es batu, segar untuk teman pedas."),
]
CATS = ["Semua", "Paket Nasi", "Lauk", "Minuman"]
BY_ID = {m["id"]: m for m in MENU}

ORDER_TYPES = {
    "Makan di tempat": "dine",
    "Ambil sendiri": "take",
    "Diantar": "deliv",
}
STEPS = ["Diterima", "Dimasak", "Siap", "Selesai"]
STEP_ICON = {"Diterima": "📝", "Dimasak": "🍳", "Siap": "🛎️", "Selesai": "✅"}
WIB = timezone(timedelta(hours=7))
ASSETS = Path(__file__).parent / "assets"

st.set_page_config(page_title=RESTO["name"], page_icon="🍛", layout="centered",
                   initial_sidebar_state="collapsed")

# =====================================================================
#  STYLE
# =====================================================================
CSS = """
<style>
:root{--red:#B3261E;--red2:#8E1B15;--gold:#F4B400;--bg:#FFF7EE;--ink:#2B1B16;--mut:#7A6A62;--line:#F0E3D6}
.stApp{background:var(--bg);color:var(--ink)}
#MainMenu,footer,[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"]{display:none!important}
header[data-testid="stHeader"]{background:transparent;height:0}
.block-container{max-width:680px;padding:1rem 1rem 8rem 1rem}
h1,h2,h3{color:var(--ink)}
.hero{border-radius:20px;background-size:cover;background-position:center;min-height:190px;display:flex;align-items:flex-end;overflow:hidden;box-shadow:0 8px 24px rgba(120,30,20,.18)}
.hero-in{padding:18px 18px 16px;color:#fff;width:100%}
.hero-name{font-size:1.65rem;font-weight:800;line-height:1.1;letter-spacing:.2px}
.hero-tag{font-size:.9rem;opacity:.92;margin-top:4px}
.hero-meta{font-size:.78rem;opacity:.9;margin-top:8px}
.usp{display:flex;gap:8px;margin:12px 0 4px}
.usp div{flex:1;background:#fff;border-radius:14px;padding:10px 6px;text-align:center;font-size:.74rem;font-weight:600;color:var(--ink);box-shadow:0 2px 8px rgba(0,0,0,.05)}
.usp b{display:block;font-size:1.15rem;margin-bottom:2px}
.sec{font-size:1.1rem;font-weight:800;margin:14px 0 6px}
.ptitle{font-size:1.35rem;font-weight:800;margin:6px 0 10px}
.card-row{display:flex;gap:12px;align-items:stretch}
.thumb{width:96px;height:96px;border-radius:14px;object-fit:cover;flex:0 0 96px;background:#eee}
.info{flex:1;min-width:0}
.nm{font-weight:800;font-size:1rem;line-height:1.2}
.ds{font-size:.78rem;color:var(--mut);margin-top:3px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.pr{font-weight:800;color:var(--red);margin-top:5px}
.tag{display:inline-block;font-size:.62rem;font-weight:800;color:#7a4a00;background:#FFE9A8;border-radius:6px;padding:1px 6px;margin-left:6px;vertical-align:middle}
[class*="st-key-menu_"],[class*="st-key-line_"],[class*="st-key-box_"]{background:#fff;border-radius:16px;padding:12px 12px 10px;box-shadow:0 2px 10px rgba(80,30,10,.07);gap:.35rem!important;margin-bottom:.35rem}
[class*="st-key-act_"] [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:.35rem!important;align-items:center}
[class*="st-key-act_"] [data-testid="stColumn"]{min-width:0!important;flex:0 0 auto!important;width:auto!important}
[class*="st-key-act_"] [data-testid="stColumn"]:first-child{flex:1 1 0!important}
[class*="st-key-act_"] [data-testid="stBaseButton-secondary"]{border:1.5px solid var(--red);color:var(--red);background:#fff;border-radius:999px;font-weight:800;min-height:2.1rem;padding:.05rem .9rem}
[class*="st-key-act_"] [data-testid="stBaseButton-secondary"]:hover{background:#FDECEA}
.qty{min-width:1.9rem;text-align:center;font-weight:800;font-size:1rem}
[data-testid="stBaseButton-primary"],button[kind="primary"]{background:var(--red);border:none;color:#fff;border-radius:14px;font-weight:800;min-height:3rem}
[data-testid="stBaseButton-primary"]:hover{background:var(--red2);color:#fff}
[data-testid="stBaseButton-secondary"]{border-radius:12px}
.st-key-cartbar{position:fixed;bottom:0;left:50%;transform:translateX(-50%);width:min(680px,100vw);z-index:1000;padding:14px 1rem 16px;background:linear-gradient(rgba(255,247,238,0),var(--bg) 38%)}
.st-key-cartbar button{width:100%;box-shadow:0 8px 20px rgba(179,38,30,.35);font-size:1rem}
.st-key-navrow [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:.5rem!important}
.st-key-navrow [data-testid="stColumn"]{min-width:0!important;flex:1 1 0!important}
.sum{display:flex;justify-content:space-between;font-size:.92rem;padding:3px 0}
.sum.tot{font-weight:800;font-size:1.05rem;border-top:1px dashed #E5D3C2;margin-top:6px;padding-top:8px}
.muted{color:var(--mut);font-size:.82rem}
.okbox{text-align:center;padding:10px 0 2px}
.okbox .big{font-size:3rem}
.oid{display:inline-block;background:#fff;border:1.5px dashed var(--red);color:var(--red);font-weight:800;letter-spacing:1px;border-radius:12px;padding:6px 14px;margin-top:6px}
.track{display:flex;justify-content:space-between;margin:12px 0 4px;position:relative}
.track:before{content:"";position:absolute;top:19px;left:12%;right:12%;height:3px;background:#EADBCB;z-index:0}
.stp{flex:1;text-align:center;position:relative;z-index:1;font-size:.72rem;color:var(--mut);font-weight:600}
.stp .c{width:38px;height:38px;border-radius:50%;background:#EFE3D5;margin:0 auto 4px;display:flex;align-items:center;justify-content:center;font-size:1.1rem}
.stp.done .c{background:var(--red)}
.stp.done{color:var(--ink)}
.stp.now .c{box-shadow:0 0 0 5px rgba(179,38,30,.18)}
.cancel{background:#FDECEA;color:var(--red2);border-radius:12px;padding:10px 12px;font-weight:700;text-align:center}
.pill{display:inline-block;background:#FFF0D2;color:#7a4a00;border-radius:999px;padding:2px 10px;font-size:.74rem;font-weight:700}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def H(s: str):
    """Render HTML tanpa baris kosong / indentasi (supaya tidak dianggap code block oleh markdown)."""
    st.markdown(re.sub(r"\s*\n\s*", " ", s.strip()), unsafe_allow_html=True)


def rp(n) -> str:
    return "Rp " + f"{int(n):,}".replace(",", ".")


def esc(s) -> str:
    return html.escape(str(s or ""))


@st.cache_data(show_spinner=False)
def img_uri(name: str, thumb: bool = False) -> str:
    p = ASSETS / f"{'thumb_' if thumb else ''}{name}.jpg"
    if p.exists():
        return "data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode()
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' width='200' height='200'><rect width='200' height='200' "
           "fill='#F3E3D3'/><text x='50%' y='56%' font-size='80' text-anchor='middle'>🍛</text></svg>")
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def now_wib() -> datetime:
    return datetime.now(WIB)


BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def fmt_time(epoch: float) -> str:
    d = datetime.fromtimestamp(epoch, WIB)
    return f"{d.day} {BULAN[d.month - 1]} {d.year}, {d:%H.%M} WIB"


# =====================================================================
#  PENYIMPANAN PESANAN  (Firestore kalau tersedia, kalau tidak: memori server)
# =====================================================================
@st.cache_resource
def _local_store() -> dict:
    return {}


def _creds_dict():
    for k in ("firebase", "FIREBASE", "firebase_credentials", "FIREBASE_CREDENTIALS",
              "FIREBASE_KEY", "firebase_key", "gcp_service_account"):
        if k in st.secrets:
            v = st.secrets[k]
            d = json.loads(v) if isinstance(v, str) else dict(v)
            if "private_key" in d:
                d["private_key"] = d["private_key"].replace("\\n", "\n")
            return d
    if "private_key" in st.secrets and "project_id" in st.secrets:
        d = {k: st.secrets[k] for k in st.secrets}
        d["private_key"] = d["private_key"].replace("\\n", "\n")
        return d
    return None


@st.cache_resource
def _firestore():
    try:
        import firebase_admin
        from firebase_admin import credentials, firestore

        d = _creds_dict()
        if not d:
            return None, "Kredensial Firebase tidak ditemukan di Secrets"
        if not firebase_admin._apps:
            firebase_admin.initialize_app(credentials.Certificate(d))
        return firestore.client(), ""
    except Exception as e:  # noqa
        return None, f"{type(e).__name__}: {e}"


def backend_name() -> str:
    return "Firebase Firestore" if _firestore()[0] else "Memori sementara (belum terhubung Firebase)"


def save_order(order: dict):
    db, _ = _firestore()
    if db:
        try:
            db.collection("orders").document(order["id"]).set(order)
            return
        except Exception:
            pass
    _local_store()[order["id"]] = order


def get_order(oid: str):
    oid = (oid or "").strip().upper()
    if not oid:
        return None
    db, _ = _firestore()
    if db:
        try:
            doc = db.collection("orders").document(oid).get()
            if doc.exists:
                return doc.to_dict()
        except Exception:
            pass
    return _local_store().get(oid)


def list_orders(limit=40):
    out = {}
    db, _ = _firestore()
    if db:
        try:
            for d in db.collection("orders").order_by("created", direction="DESCENDING").limit(limit).stream():
                out[d.id] = d.to_dict()
        except Exception:
            pass
    for k, v in _local_store().items():
        out.setdefault(k, v)
    return sorted(out.values(), key=lambda o: o.get("created", 0), reverse=True)[:limit]


def set_status(oid: str, status: str):
    patch = {"status": status, "updated": now_wib().timestamp()}
    db, _ = _firestore()
    if db:
        try:
            db.collection("orders").document(oid).update(patch)
        except Exception:
            pass
    if oid in _local_store():
        _local_store()[oid].update(patch)


def admin_password() -> str:
    try:
        return str(st.secrets.get("ADMIN_PASSWORD", "") or "")
    except Exception:
        return ""


# =====================================================================
#  STATE & KERANJANG
# =====================================================================
ss = st.session_state
ss.setdefault("page", "menu")
ss.setdefault("cart", {})
ss.setdefault("last_order", "")
ss.setdefault("admin_ok", False)


def goto(page: str):
    ss.page = page


def change_qty(item_id: str, delta: int):
    c = ss.cart
    q = c.get(item_id, {}).get("qty", 0) + delta
    if q <= 0:
        c.pop(item_id, None)
        ss.pop(f"note_{item_id}", None)
    else:
        c[item_id] = {"qty": q, "note": c.get(item_id, {}).get("note", "")}


def cart_count() -> int:
    return sum(v["qty"] for v in ss.cart.values())


def cart_sub() -> int:
    return sum(BY_ID[i]["price"] * v["qty"] for i, v in ss.cart.items())


def fees(otype: str):
    sub = cart_sub()
    deliv = DELIVERY_FEE if (otype == "deliv" and sub > 0) else 0
    svc = SERVICE_FEE if sub > 0 else 0
    return sub, deliv, svc, sub + deliv + svc


def stepper(item_id: str, ctx: str):
    """Tombol '+ Tambah' atau stepper  - 2 +  (satu baris, juga di HP)."""
    q = ss.cart.get(item_id, {}).get("qty", 0)
    with st.container(key=f"act_{ctx}_{item_id}"):
        if q == 0:
            c1, c2 = st.columns([1, 1])
            with c2:
                st.button("＋ Tambah", key=f"add_{ctx}_{item_id}", on_click=change_qty, args=(item_id, 1))
        else:
            c1, c2, c3, c4 = st.columns(4)
            with c2:
                st.button("−" if q > 1 else "🗑", key=f"min_{ctx}_{item_id}", on_click=change_qty, args=(item_id, -1))
            with c3:
                H(f"<div class='qty'>{q}</div>")
            with c4:
                st.button("＋", key=f"plus_{ctx}_{item_id}", on_click=change_qty, args=(item_id, 1))


def item_html(m: dict, qty: int = 0, show_desc=True) -> str:
    tag = f"<span class='tag'>{esc(m['tag'])}</span>" if m.get("tag") else ""
    desc = f"<div class='ds'>{esc(m['desc'])}</div>" if show_desc else ""
    price = rp(m["price"]) if not qty else f"{rp(m['price'])} × {qty} = <span style='color:var(--ink)'>{rp(m['price'] * qty)}</span>"
    return (f"<div class='card-row'><img class='thumb' src='{img_uri(m['img'], True)}' alt=''>"
            f"<div class='info'><div class='nm'>{esc(m['name'])}{tag}</div>{desc}<div class='pr'>{price}</div></div></div>")


# =====================================================================
#  HALAMAN
# =====================================================================
def top_nav():
    with st.container(key="navrow"):
        a, b = st.columns(2)
        with a:
            st.button("🍛 Menu", use_container_width=True, on_click=goto, args=("menu",), key="nav_menu")
        with b:
            st.button("🔎 Lacak Pesanan", use_container_width=True, on_click=goto, args=("track",), key="nav_track")


def back_button(to: str, label="← Kembali"):
    st.button(label, on_click=goto, args=(to,), key=f"back_{to}_{ss.page}")


def page_menu():
    meta = []
    if RESTO["address"]:
        meta.append("📍 " + esc(RESTO["address"]))
    if RESTO["hours"]:
        meta.append("🕒 " + esc(RESTO["hours"]))
    meta_html = f"<div class='hero-meta'>{' &nbsp;•&nbsp; '.join(meta)}</div>" if meta else ""
    H(f"""<div class="hero" style="background-image:linear-gradient(180deg,rgba(50,8,6,.15),rgba(50,8,6,.88)),url('{img_uri('rendang')}')">
        <div class="hero-in"><div class="hero-name">{esc(RESTO['name'])}</div>
        <div class="hero-tag">{esc(RESTO['tagline'])}</div>{meta_html}</div></div>""")
    H("""<div class="usp"><div><b>🌶️</b>Bumbu Minang asli</div><div><b>🍚</b>Dimasak segar</div>
        <div><b>🛵</b>Antar &amp; ambil</div></div>""")
    top_nav()

    q = st.text_input("Cari", placeholder="🔍  Cari menu, mis. rendang", label_visibility="collapsed", key="q")
    cat = st.pills("Kategori", CATS, default="Semua", label_visibility="collapsed", key="cat") or "Semua"

    items = [m for m in MENU if (cat == "Semua" or m["cat"] == cat)
             and (not q or q.lower() in (m["name"] + " " + m["desc"]).lower())]
    H(f"<div class='sec'>{'Semua Menu' if cat == 'Semua' else esc(cat)} <span class='muted'>({len(items)})</span></div>")
    if not items:
        st.info("Menu tidak ditemukan. Coba kata kunci lain.")
    for m in items:
        with st.container(key=f"menu_{m['id']}"):
            H(item_html(m, show_desc=True))
            stepper(m["id"], "m")

    c1, c2 = st.columns(2)
    with c2:
        st.button("🔐 Admin", on_click=goto, args=("admin",), key="to_admin")

    n = cart_count()
    if n:
        with st.container(key="cartbar"):
            st.button(f"🛒  Lihat Keranjang  •  {n} item  •  {rp(cart_sub())}", type="primary",
                      use_container_width=True, on_click=goto, args=("cart",), key="open_cart")


def page_cart():
    back_button("menu", "← Tambah menu lagi")
    H("<div class='ptitle'>🛒 Keranjang</div>")
    if not ss.cart:
        H("<div class='okbox'><div class='big'>🍽️</div><b>Keranjangmu masih kosong</b>"
          "<div class='muted'>Yuk pilih menu favoritmu dulu.</div></div>")
        st.button("Lihat Menu", type="primary", use_container_width=True, on_click=goto, args=("menu",), key="empty_to_menu")
        return
    for iid in list(ss.cart.keys()):
        m = BY_ID[iid]
        v = ss.cart[iid]
        with st.container(key=f"line_{iid}"):
            H(item_html(m, qty=v["qty"], show_desc=False))
            note = st.text_input("Catatan", value=v.get("note", ""), key=f"note_{iid}", label_visibility="collapsed",
                                 placeholder="📝 Catatan (mis. tidak pakai sambal)")
            if iid in ss.cart:
                ss.cart[iid]["note"] = note
            stepper(iid, "c")
    sub = cart_sub()
    with st.container(key="box_sum"):
        H(f"<div class='sum'><span>Subtotal ({cart_count()} item)</span><b>{rp(sub)}</b></div>"
          "<div class='muted'>Ongkir &amp; biaya layanan dihitung di langkah berikutnya.</div>")
    st.button(f"Lanjut ke Pembayaran  •  {rp(sub)}", type="primary", use_container_width=True,
              on_click=goto, args=("checkout",), key="to_checkout")


def build_whatsapp(o: dict) -> str:
    lines = [f"Halo {RESTO['name']}, pesanan saya {o['id']}:"]
    for it in o["items"]:
        lines.append(f"- {it['qty']}x {it['name']}" + (f" ({it['note']})" if it["note"] else ""))
    lines.append(f"Tipe: {o['type_label']}  |  Total: {rp(o['total'])}  |  Bayar: {o['payment']}")
    from urllib.parse import quote
    return f"https://wa.me/{RESTO['wa']}?text={quote(chr(10).join(lines))}"


def page_checkout():
    if not ss.cart:
        goto("menu")
        st.rerun()
    back_button("cart", "← Kembali ke keranjang")
    H("<div class='ptitle'>Checkout</div>")

    with st.container(key="box_type"):
        H("<b>1. Mau makan bagaimana?</b>")
        tlabel = st.radio("Tipe", list(ORDER_TYPES.keys()), horizontal=True, label_visibility="collapsed", key="otype")
    otype = ORDER_TYPES[tlabel]

    with st.container(key="box_data"):
        H("<b>2. Data pemesan</b>")
        name = st.text_input("Nama", key="f_name", placeholder="Nama lengkap")
        phone = st.text_input("No. HP / WhatsApp", key="f_phone", placeholder="08xxxxxxxxxx")
        table = addr = ""
        if otype == "dine":
            table = st.text_input("Nomor meja", key="f_table", placeholder="mis. 5")
        elif otype == "deliv":
            addr = st.text_area("Alamat pengantaran", key="f_addr", placeholder="Jalan, nomor rumah, RT/RW, patokan", height=90)
        gnote = st.text_input("Catatan untuk restoran (opsional)", key="f_gnote")

    with st.container(key="box_pay"):
        H("<b>3. Metode pembayaran</b>")
        pay = st.radio("Bayar", PAYMENTS, label_visibility="collapsed", key="f_pay")

    sub, deliv, svc, total = fees(otype)
    with st.container(key="box_rec"):
        H("<b>4. Ringkasan pesanan</b>")
        rows = "".join(
            f"<div class='sum'><span>{v['qty']}× {esc(BY_ID[i]['name'])}</span><span>{rp(BY_ID[i]['price'] * v['qty'])}</span></div>"
            + (f"<div class='muted' style='margin:-2px 0 4px 0'>📝 {esc(v['note'])}</div>" if v.get("note") else "")
            for i, v in ss.cart.items())
        extra = f"<div class='sum'><span>Ongkos kirim</span><span>{rp(deliv)}</span></div>" if otype == "deliv" else ""
        svc_row = f"<div class='sum'><span>Biaya layanan</span><span>{rp(svc)}</span></div>" if svc else ""
        H(f"{rows}<div class='sum' style='border-top:1px dashed #E5D3C2;margin-top:6px;padding-top:6px'><span>Subtotal</span><span>{rp(sub)}</span></div>"
          f"{extra}{svc_row}<div class='sum tot'><span>Total</span><span style='color:var(--red)'>{rp(total)}</span></div>")

    if st.button(f"Buat Pesanan  •  {rp(total)}", type="primary", use_container_width=True, key="place"):
        digits = re.sub(r"\D", "", phone)
        errs = []
        if len(name.strip()) < 2:
            errs.append("Nama wajib diisi.")
        if not (9 <= len(digits) <= 15):
            errs.append("Nomor HP tidak valid (9-15 digit).")
        if otype == "dine" and not table.strip():
            errs.append("Nomor meja wajib diisi.")
        if otype == "deliv" and len(addr.strip()) < 8:
            errs.append("Alamat pengantaran belum lengkap.")
        if errs:
            for e in errs:
                st.error(e)
            return
        ts = now_wib()
        oid = "RM" + ts.strftime("%d%m") + "-" + "".join(random.choices(string.digits, k=4))
        order = {
            "id": oid, "created": ts.timestamp(), "updated": ts.timestamp(), "status": "Diterima",
            "name": name.strip(), "phone": digits, "type": otype, "type_label": tlabel,
            "table": table.strip(), "address": addr.strip(), "payment": pay, "note": gnote.strip(),
            "items": [{"id": i, "name": BY_ID[i]["name"], "price": BY_ID[i]["price"], "qty": v["qty"],
                       "note": v.get("note", "")} for i, v in ss.cart.items()],
            "subtotal": sub, "delivery_fee": deliv, "service_fee": svc, "total": total,
        }
        save_order(order)
        ss.last_order = oid
        ss.cart = {}
        ss.page = "success"
        st.rerun()


def tracker_html(o: dict) -> str:
    if o.get("status") == "Dibatalkan":
        return "<div class='cancel'>❌ Pesanan dibatalkan</div>"
    cur = STEPS.index(o["status"]) if o.get("status") in STEPS else 0
    label3 = {"dine": "Disajikan", "take": "Siap diambil", "deliv": "Diantar"}.get(o.get("type"), "Siap")
    out = []
    for i, s in enumerate(STEPS):
        txt = label3 if s == "Siap" else s
        cls = "stp" + (" done" if i <= cur else "") + (" now" if i == cur else "")
        out.append(f"<div class='{cls}'><div class='c'>{STEP_ICON[s]}</div>{txt}</div>")
    return "<div class='track'>" + "".join(out) + "</div>"


def order_detail(o: dict):
    lines = "".join(
        f"<div class='sum'><span>{it['qty']}× {esc(it['name'])}</span><span>{rp(it['price'] * it['qty'])}</span></div>"
        + (f"<div class='muted' style='margin:-2px 0 4px 0'>📝 {esc(it['note'])}</div>" if it.get("note") else "")
        for it in o["items"])
    extra = f"<div class='sum'><span>Ongkos kirim</span><span>{rp(o['delivery_fee'])}</span></div>" if o.get("delivery_fee") else ""
    svc = f"<div class='sum'><span>Biaya layanan</span><span>{rp(o['service_fee'])}</span></div>" if o.get("service_fee") else ""
    where = ""
    if o.get("table"):
        where = f"<div class='muted'>🍽️ Meja {esc(o['table'])}</div>"
    if o.get("address"):
        where = f"<div class='muted'>📍 {esc(o['address'])}</div>"
    H(f"<div class='muted'>{fmt_time(o['created'])} • <span class='pill'>{esc(o['type_label'])}</span></div>"
      f"<div style='margin:6px 0'><b>{esc(o['name'])}</b> <span class='muted'>• {esc(o['phone'])}</span></div>{where}"
      f"<div style='margin-top:8px'>{lines}{extra}{svc}"
      f"<div class='sum tot'><span>Total</span><span style='color:var(--red)'>{rp(o['total'])}</span></div></div>"
      f"<div class='muted' style='margin-top:6px'>Pembayaran: {esc(o['payment'])}</div>")


@st.fragment(run_every=8)
def live_tracker(oid: str):
    o = get_order(oid)
    if not o:
        st.warning("Pesanan tidak ditemukan.")
        return
    H(tracker_html(o))
    if o["status"] == "Selesai":
        H("<div class='muted' style='text-align:center'>Pesanan selesai. Terima kasih sudah makan di sini! 🙏</div>")
    else:
        H("<div class='muted' style='text-align:center'>Status diperbarui otomatis</div>")


def page_success():
    o = get_order(ss.last_order)
    if not o:
        goto("menu")
        st.rerun()
    H(f"<div class='okbox'><div class='big'>🎉</div><div class='ptitle' style='margin:0'>Pesanan berhasil dibuat!</div>"
      f"<div class='muted'>Nomor pesanan kamu</div><div class='oid'>{esc(o['id'])}</div></div>")
    with st.container(key="box_track"):
        live_tracker(o["id"])
    with st.container(key="box_detail"):
        order_detail(o)
        H(f"<div class='muted' style='margin-top:6px'>💡 {esc(PAYMENT_NOTE.get(o['payment'], ''))}</div>")
    st.caption("Simpan nomor pesanan di atas untuk melacak status kapan saja lewat menu “Lacak Pesanan”.")
    if RESTO["wa"]:
        st.link_button("💬 Konfirmasi via WhatsApp", build_whatsapp(o), use_container_width=True)
    st.button("Pesan Lagi", type="primary", use_container_width=True, on_click=goto, args=("menu",), key="again")


def page_track():
    back_button("menu", "← Kembali ke menu")
    H("<div class='ptitle'>🔎 Lacak Pesanan</div>")
    oid = st.text_input("Nomor pesanan", value=ss.last_order, placeholder="mis. RM1212-4821", key="track_id")
    if not oid.strip():
        st.info("Masukkan nomor pesanan yang kamu dapat setelah checkout.")
        return
    o = get_order(oid)
    if not o:
        st.warning("Nomor pesanan tidak ditemukan. Periksa lagi penulisannya.")
        return
    with st.container(key="box_t1"):
        H(f"<div class='oid' style='margin:0 0 6px'>{esc(o['id'])}</div>")
        live_tracker(o["id"])
    with st.container(key="box_t2"):
        order_detail(o)


def page_admin():
    back_button("menu", "← Kembali ke menu")
    H("<div class='ptitle'>🔐 Dashboard Admin</div>")
    pw = admin_password()
    if not pw:
        st.warning("Admin belum aktif. Tambahkan `ADMIN_PASSWORD = \"password-kamu\"` di Streamlit → Settings → Secrets.")
        return
    if not ss.admin_ok:
        typed = st.text_input("Password admin", type="password", key="adm_pw")
        if st.button("Masuk", type="primary", key="adm_login"):
            if typed == pw:
                ss.admin_ok = True
                st.rerun()
            else:
                st.error("Password salah.")
        return
    st.caption(f"Penyimpanan: {backend_name()}")
    if not _firestore()[0]:
        st.caption(f"⚠️ {_firestore()[1]}")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🔄 Muat ulang", use_container_width=True, key="adm_ref"):
            st.rerun()
    with c2:
        if st.button("Keluar", use_container_width=True, key="adm_out"):
            ss.admin_ok = False
            st.rerun()
    orders = list_orders()
    if not orders:
        st.info("Belum ada pesanan.")
    active = [o for o in orders if o["status"] not in ("Selesai", "Dibatalkan")]
    H(f"<div class='sec'>Pesanan aktif <span class='muted'>({len(active)})</span></div>")
    for o in orders:
        with st.expander(f"{o['id']} • {o['name']} • {rp(o['total'])} • {o['status']}", expanded=o in active[:3]):
            order_detail(o)
            opts = STEPS + ["Dibatalkan"]
            new = st.selectbox("Ubah status", opts, index=opts.index(o["status"]) if o["status"] in opts else 0,
                               key=f"st_{o['id']}")
            if new != o["status"] and st.button("Simpan status", key=f"sv_{o['id']}", type="primary"):
                set_status(o["id"], new)
                st.rerun()


PAGES = {"menu": page_menu, "cart": page_cart, "checkout": page_checkout, "success": page_success,
         "track": page_track, "admin": page_admin}
PAGES.get(ss.page, page_menu)()
