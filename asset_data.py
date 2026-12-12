# File otomatis: foto bawaan (SVG base64). Taruh sejajar app.py.
# Semua placeholder di sini bisa diganti foto asli lewat
# Admin -> Kelola Menu -> Edit -> Upload foto.

import base64


def _b64(svg: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(
        svg.encode("utf-8")
    ).decode("ascii")


def _dish(nama: str, inisial: str, c1: str, c2: str, plate: str) -> str:
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 400" width="600" height="400">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{c1}"/>
    <stop offset="1" stop-color="{c2}"/>
  </linearGradient>
</defs>
<rect width="600" height="400" fill="url(#bg)"/>
<ellipse cx="300" cy="180" rx="170" ry="125" fill="#ffffff" opacity="0.15"/>
<ellipse cx="300" cy="180" rx="145" ry="105" fill="#ffffff" opacity="0.92"/>
<ellipse cx="300" cy="180" rx="108" ry="75" fill="{plate}"/>
<ellipse cx="300" cy="180" rx="62" ry="42" fill="#ffffff" opacity="0.22"/>
<text x="300" y="204" text-anchor="middle" fill="#ffffff"
      font-family="Georgia, 'Times New Roman', serif" font-size="54" font-weight="bold">{inisial}</text>
<text x="300" y="330" text-anchor="middle" fill="#1a0f0b"
      font-family="Georgia, 'Times New Roman', serif" font-size="28" font-weight="bold">{nama}</text>
<text x="300" y="358" text-anchor="middle" fill="#6b5345"
      font-family="Arial, Helvetica, sans-serif" font-size="11"
      letter-spacing="4">RUMAH MASAK PADANG</text>
</svg>'''
    return _b64(svg)


# ==========================================
# 17 FOTO MENU (kunci sesuai ATURAN_FOTO di app.py)
# ==========================================
FOTO = {
    "nasi_rendang": _dish("Nasi Rendang",   "NR", "#fde6c4", "#e5b53a", "#8b2418"),
    "nasi_ayam":    _dish("Nasi Ayam",      "NA", "#fdf0db", "#d9a566", "#c07a2a"),
    "nasi_tunjang": _dish("Nasi Tunjang",   "NT", "#fce8c0", "#d99a3d", "#a05a1a"),
    "nasi_dadar":   _dish("Nasi Dadar",     "ND", "#fff4d6", "#e8c46b", "#c98c2a"),
    "rendang":      _dish("Rendang Daging", "RD", "#f5d0b0", "#8b2418", "#6b1a10"),
    "dendeng":      _dish("Dendeng Balado", "DB", "#f5d0c0", "#a83a2a", "#8b2a1a"),
    "tunjang":      _dish("Tunjang",        "TJ", "#f0dcc0", "#8b5a2b", "#6b3a1b"),
    "teh_talua":    _dish("Teh Talua",      "TT", "#f5e6d0", "#c98c4a", "#a06a2a"),
    "es_teh":       _dish("Es Teh",         "ET", "#f8ebd0", "#d4a76a", "#a87a3a"),
    "teh_hangat":   _dish("Teh Hangat",     "TH", "#f5e0c0", "#b8804a", "#8b5a2a"),
    "telur_balado": _dish("Telur Balado",   "TB", "#fbd4b0", "#c94a2a", "#a83a1a"),
    "telur_dadar":  _dish("Telur Dadar",    "TD", "#fff0c4", "#e5b53a", "#c98c2a"),
    "ayam_gulai":   _dish("Ayam Gulai",     "AG", "#fdeac0", "#cf8a3a", "#a86a2a"),
    "ayam_bakar":   _dish("Ayam Bakar",     "AB", "#f0d0a8", "#8b4a2b", "#6b2a1b"),
    "paru":         _dish("Paru Balado",    "PB", "#f5d0b0", "#8b3a2a", "#6b1a10"),
    "nangka":       _dish("Sayur Nangka",   "SN", "#e8f0d0", "#a8b855", "#7a8a3a"),
    "ikan":         _dish("Ikan Gulai",     "IG", "#f0e8c0", "#b8a055", "#8b7a3a"),
}


# ==========================================
# HERO (foto latar Beranda)
# ==========================================
HERO = _b64('''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" width="1600" height="900">
<defs>
  <linearGradient id="h" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#140503"/>
    <stop offset="0.65" stop-color="#2a0f08"/>
    <stop offset="1" stop-color="#3a1508"/>
  </linearGradient>
  <radialGradient id="glow" cx="0.78" cy="0.5" r="0.55">
    <stop offset="0" stop-color="#e5b53a" stop-opacity="0.42"/>
    <stop offset="1" stop-color="#e5b53a" stop-opacity="0"/>
  </radialGradient>
</defs>
<rect width="1600" height="900" fill="url(#h)"/>
<rect width="1600" height="900" fill="url(#glow)"/>
<circle cx="1200" cy="450" r="300" fill="#9e1914" opacity="0.22"/>
<circle cx="1200" cy="450" r="210" fill="#9e1914" opacity="0.38"/>
<circle cx="1200" cy="450" r="145" fill="#e5b53a" opacity="0.20"/>
<circle cx="1200" cy="450" r="95"  fill="#e5b53a" opacity="0.30"/>
<text x="1200" y="540" text-anchor="middle" fill="#ffffff"
      font-family="Georgia, 'Times New Roman', serif" font-size="300" font-weight="bold" opacity="0.14">RM</text>
<circle cx="180" cy="180" r="3" fill="#e5b53a" opacity="0.35"/>
<circle cx="320" cy="720" r="3" fill="#e5b53a" opacity="0.25"/>
<circle cx="480" cy="280" r="3" fill="#e5b53a" opacity="0.30"/>
<circle cx="600" cy="800" r="3" fill="#e5b53a" opacity="0.20"/>
</svg>''')


# ==========================================
# LOGO (segel bulat merah)
# ==========================================
LOGO = _b64('''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" width="200" height="200">
<circle cx="100" cy="100" r="96" fill="#9e1914"/>
<circle cx="100" cy="100" r="84" fill="none" stroke="#e5b53a" stroke-width="2"/>
<circle cx="100" cy="100" r="78" fill="none" stroke="#e5b53a" stroke-width="0.8" opacity="0.6"/>
<text x="100" y="118" text-anchor="middle" fill="#ffffff"
      font-family="Georgia, 'Times New Roman', serif" font-size="52" font-weight="bold">RM</text>
<text x="100" y="148" text-anchor="middle" fill="#e5b53a"
      font-family="Arial, Helvetica, sans-serif" font-size="10" font-weight="600"
      letter-spacing="4">PADANG</text>
</svg>''')
