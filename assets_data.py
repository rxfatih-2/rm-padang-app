# File otomatis: foto bawaan (data URI SVG). Taruh sejajar app.py.
#
# Catatan:
# - Semua placeholder di sini bisa diganti foto asli lewat
#   Admin → Kelola Menu → Edit → Upload foto.
# - Kunci (key) di dict FOTO WAJIB sama dengan yang dirujuk
#   ATURAN_FOTO di app.py.

import urllib.parse


def _svg(inner: str, w: int = 600, h: int = 400) -> str:
    s = (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {w} {h}" width="{w}" height="{h}">{inner}</svg>'
    )
    return "data:image/svg+xml;utf8," + urllib.parse.quote(s)


def _dish(nama: str, emoji: str, bg1: str, bg2: str) -> str:
    return _svg(
        f'''
        <defs>
          <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stop-color="{bg1}"/>
            <stop offset="1" stop-color="{bg2}"/>
          </linearGradient>
        </defs>
        <rect width="600" height="400" fill="url(#g)"/>
        <circle cx="300" cy="150" r="105" fill="#9e1914" opacity="0.16"/>
        <circle cx="300" cy="150" r="75" fill="#ffffff" opacity="0.6"/>
        <text x="300" y="182" text-anchor="middle" font-size="82">{emoji}</text>
        <text x="300" y="298" text-anchor="middle" fill="#1a0f0b"
              font-family="Georgia, serif" font-size="30" font-weight="bold">{nama}</text>
        <text x="300" y="328" text-anchor="middle" fill="#6b5345"
              font-family="Arial, sans-serif" font-size="12"
              letter-spacing="4">RUMAH MASAK PADANG</text>
        '''
    )


# ==========================================
# 17 FOTO MENU (kunci sesuai ATURAN_FOTO)
# ==========================================
FOTO = {
    "nasi_rendang":  _dish("Nasi Rendang",  "🍛", "#fde6c4", "#e5b53a"),
    "nasi_ayam":     _dish("Nasi Ayam",     "🍗", "#fdf0db", "#d9a566"),
    "nasi_tunjang":  _dish("Nasi Tunjang",  "🥘", "#fce8c0", "#d99a3d"),
    "nasi_dadar":    _dish("Nasi Dadar",    "🍳", "#fff4d6", "#e8c46b"),
    "rendang":       _dish("Rendang Daging", "🍖", "#f5d0b0", "#8b2418"),
    "dendeng":       _dish("Dendeng Balado", "🌶️", "#f5d0c0", "#a83a2a"),
    "tunjang":       _dish("Tunjang",        "🍲", "#f0dcc0", "#8b5a2b"),
    "teh_talua":     _dish("Teh Talua",      "🥚", "#f5e6d0", "#c98c4a"),
    "es_teh":        _dish("Es Teh",         "🧊", "#f8ebd0", "#d4a76a"),
    "teh_hangat":    _dish("Teh Hangat",     "🍵", "#f5e0c0", "#b8804a"),
    "telur_balado":  _dish("Telur Balado",   "🥚", "#fbd4b0", "#c94a2a"),
    "telur_dadar":   _dish("Telur Dadar",    "🍳", "#fff0c4", "#e5b53a"),
    "ayam_gulai":    _dish("Ayam Gulai",     "🍛", "#fdeac0", "#cf8a3a"),
    "ayam_bakar":    _dish("Ayam Bakar",     "🔥", "#f0d0a8", "#8b4a2b"),
    "paru":          _dish("Paru Balado",    "🌶️", "#f5d0b0", "#8b3a2a"),
    "nangka":        _dish("Sayur Nangka",   "🥬", "#e8f0d0", "#a8b855"),
    "ikan":          _dish("Ikan Gulai",     "🐟", "#f0e8c0", "#b8a055"),
}


# ==========================================
# HERO (foto latar Beranda)
# ==========================================
HERO = _svg(
    '''
    <defs>
      <linearGradient id="h" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0"   stop-color="#140503"/>
        <stop offset="0.55" stop-color="#2a0f08"/>
        <stop offset="1"   stop-color="#3a1508"/>
      </linearGradient>
      <radialGradient id="r" cx="0.78" cy="0.5" r="0.45">
        <stop offset="0" stop-color="#e5b53a" stop-opacity="0.45"/>
        <stop offset="1" stop-color="#e5b53a" stop-opacity="0"/>
      </radialGradient>
    </defs>
    <rect width="1600" height="900" fill="url(#h)"/>
    <rect width="1600" height="900" fill="url(#r)"/>
    <text x="1200" y="530" text-anchor="middle" font-size="360" opacity="0.16">🍛</text>
    <text x="1200" y="760" text-anchor="middle" font-size="200" opacity="0.10">🌶️</text>
    ''',
    w=1600, h=900,
)


# ==========================================
# LOGO (segel bulat merah)
# ==========================================
LOGO = _svg(
    '''
    <circle cx="100" cy="100" r="96" fill="#9e1914"/>
    <circle cx="100" cy="100" r="82" fill="none" stroke="#e5b53a" stroke-width="2.5"/>
    <text x="100" y="122" text-anchor="middle" fill="#ffffff"
          font-family="Georgia, serif" font-size="58" font-weight="bold">RM</text>
    <text x="100" y="152" text-anchor="middle" fill="#e5b53a"
          font-family="Arial, sans-serif" font-size="11"
          letter-spacing="4">PADANG</text>
    ''',
    w=200, h=200,
)
