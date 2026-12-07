"""KaraokeIO uygulama simgesi (mikrofon). Telifli görsel yok: şekiller burada çizilir, renkler kio.css'ten.

    python app/simge/simge_uret.py      # app/simge/simge.ico (16–256 px) ve simge.png (512 px)

Gereken: Pillow (yalnız derleyen makinede; uygulamanın içine girmez).
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

KLASOR = Path(__file__).resolve().parent
ZEMIN, MUREKKEP, GUNES, KAGIT = "#2A63D4", "#1B1E3C", "#FFC83D", "#FFFFFF"   # --ground, --ink, --sun, --paper
OLCU = 2048                       # büyük çizilir, küçültülür (kenarlar yumuşar)
BOYUTLAR = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def ciz() -> Image.Image:
    g = Image.new("RGBA", (OLCU, OLCU), (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    o = OLCU / 1024                                   # 1024'lük tasarım ölçüsü
    k = lambda *xs: [x * o for x in xs]
    kalin = round(44 * o)
    # zemin: yuvarlak köşeli kare, mürekkep kenarlı (uygulamanın kart üslubu)
    d.rounded_rectangle(k(40, 40, 984, 984), radius=200 * o, fill=ZEMIN, outline=MUREKKEP, width=kalin)
    # tutucu: U biçimli kavis, sap ve ayak
    d.arc(k(292, 250, 732, 690), start=0, end=180, fill=MUREKKEP, width=round(52 * o))
    d.line(k(512, 690, 512, 800), fill=MUREKKEP, width=round(52 * o))
    d.rounded_rectangle(k(372, 786, 652, 838), radius=26 * o, fill=MUREKKEP)
    # mikrofon başı: sarı kapsül, mürekkep kenar, ızgara çizgileri
    d.rounded_rectangle(k(382, 160, 642, 600), radius=130 * o, fill=GUNES, outline=MUREKKEP, width=kalin)
    for y in (300, 370, 440):
        d.line(k(430, y, 594, y), fill=MUREKKEP, width=round(30 * o))
    # parıltı: sol üstte küçük beyaz leke
    d.rounded_rectangle(k(420, 205, 452, 262), radius=16 * o, fill=KAGIT)
    return g


def main() -> None:
    buyuk = ciz()
    buyuk.resize((512, 512), Image.LANCZOS).save(KLASOR / "simge.png")
    katmanlar = [buyuk.resize((n, n), Image.LANCZOS) for n in BOYUTLAR]
    katmanlar[-1].save(KLASOR / "simge.ico", sizes=[(n, n) for n in BOYUTLAR], append_images=katmanlar[:-1])
    print("simge.ico ve simge.png yazıldı:", KLASOR)


if __name__ == "__main__":
    main()
