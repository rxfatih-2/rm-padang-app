import base64, io, os
from PIL import Image, ImageOps
import assets_data

file_map = {
    "teh_hangat": ["111528_2.png", "foto_sisa/111528_2.png"],
    "teh_talua": ["111528_2.png", "foto_sisa/111528_2.png"],
    "es_teh": ["111527_2.png", "foto_sisa/111527_2.png"],
    "nasi_tunjang": ["111526_2.png", "foto_sisa/111526_2.png"],
    "nasi_rendang": ["111524_2.png", "foto_sisa/111524_2.png"],
    "nasi_dadar": ["111523_2.png", "foto_sisa/111523_2.png"],
    "nasi_ayam": ["111522_2.png", "foto_sisa/111522_2.png"],
    "tunjang": ["111521_2.png", "foto_sisa/111521_2.png"],
}

foto_dict = dict(getattr(assets_data, "FOTO", {}))
diperbarui = []

for key, candidates in file_map.items():
    found = next((p for p in candidates if os.path.exists(p)), None)
    if found:
        img = ImageOps.fit(
            ImageOps.exif_transpose(Image.open(found)).convert("RGB"),
            (600, 400),
            Image.LANCZOS,
        )
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=82, optimize=True)
        foto_dict[key] = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
        diperbarui.append(key)

with open("assets_data.py", "w", encoding="utf-8") as f:
    f.write(f'HERO = {repr(getattr(assets_data, "HERO", ""))}\n')
    f.write(f'LOGO = {repr(getattr(assets_data, "LOGO", ""))}\n')
    f.write(f'FOTO = {repr(foto_dict)}\n')

print("Key foto diperbarui:", diperbarui)
