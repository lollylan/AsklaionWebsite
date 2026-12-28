# Schneidet die Bilder aus klepi-maskottchen.py zu und legt sie als WebP in public/images/maskottchen ab.
#   python scripts/klepi-zuschneiden.py zielordner
# Gibt Breite x Höhe aus; diese Werte gehören in Callout.astro und die beiden Akademie-Seiten.
import sys, os, json
from PIL import Image
quelle = sys.argv[1]; ziel = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "images", "maskottchen")
for name, unten in json.load(open(os.path.join(quelle, "schnitt.json"))).items():
    im = Image.open(os.path.join(quelle, name + ".png")).convert("RGBA")
    if unten: im = im.crop((0, 0, im.width, unten))
    im = im.crop(im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox())
    h = 300 if unten else 520
    im = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
    im.save(os.path.join(ziel, name + ".webp"), quality=88, method=6, exact=False); print(name, im.size)
