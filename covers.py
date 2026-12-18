"""Folder covers: artwork from a show inside the folder, with the folder name on top. A new pick every week."""
import colorsys, datetime as dt, io, os, random, urllib.request
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1280, 720
HERE = os.path.dirname(os.path.abspath(__file__))
font = lambda name, size: ImageFont.truetype(f"{HERE}/fonts/{name}.ttf", size)

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (anime-lists covers)"})
    with urllib.request.urlopen(req, timeout=25) as r: return Image.open(io.BytesIO(r.read())).convert("RGB")

def artwork(item):
    """A wide scene if one exists, otherwise the middle of the show's banner."""
    urls = [f"https://images.metahub.space/background/medium/{item['id']}/img"] if item["id"].startswith("tt") else []
    for url in urls + [item.get("background")]:
        try:
            im = fetch(url)
            if im.width < 600 or im.height < 340: continue
            s = max(W / im.width, H / im.height)
            im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
            x, y = (im.width - W) // 2, (im.height - H) // 4
            return im.crop((x, y, x + W, y + H))
        except Exception: pass

def shade(im, rgb, strength):
    mask = Image.linear_gradient("L").resize((W, H)).point(lambda v: int(max(0, v - 85) / 170 * strength))
    im.paste(Image.new("RGB", (W, H), rgb), (0, 0), mask)

def fit(name, text, size, width):
    while font(name, size).getlength(text) > width: size -= 4
    return font(name, size)

def anime(im, title, key):
    tag, colour = ("DUBBED", (255, 94, 120)) if key == "dub" else ("SUBBED ONLY", (64, 196, 224))
    shade(im, (8, 8, 18), 245); d = ImageDraw.Draw(im)
    f = fit("Poppins-Bold", title, 124, W - 140); d.text((64, H - 52), title, font=f, fill="white", anchor="ls")
    t = font("Poppins-Bold", 34); w = t.getlength(tag); y = H - 52 - f.size - 62
    d.rounded_rectangle((64, y, 64 + w + 44, y + 56), 28, fill=colour); d.text((86, y + 29), tag, font=t, fill=(10, 10, 20), anchor="lm")

def kids(im, title, n):
    """Bright wavy band with big rounded letters."""
    r, g, b = (int(c * 255) for c in colorsys.hsv_to_rgb((.93 + n * .381) % 1, .72, .93))
    S = 2; layer = Image.new("RGBA", (W * S, H * S)); d = ImageDraw.Draw(layer)
    import math
    for lift, col in ((34, (255, 255, 255, 255)), (0, (r, g, b, 255))):
        wave = [(x, (505 - lift + 22 * math.sin(x / (W * S) * math.tau * 2 + n)) * S) for x in range(0, W * S + 8, 8)]
        d.polygon(wave + [(W * S, H * S), (0, H * S)], fill=col)
    layer = layer.resize((W, H), Image.LANCZOS); im.paste(layer, (0, 0), layer)
    ImageDraw.Draw(im).text((W // 2, 622), title, font=fit("LilitaOne", title, 138, W - 110), fill="white", anchor="mm",
                            stroke_width=9, stroke_fill=tuple(int(c * .45) for c in (r, g, b)))

def make(folders, out, today):
    """folders: [(file name, title, style, shows)]. A different show for every cover where possible."""
    os.makedirs(out, exist_ok=True); used, week = set(), "%d-%d" % today.isocalendar()[:2]
    for n, (name, title, style, shows) in enumerate(folders):
        pool = [s for s in shows if "Ecchi" not in s.get("genres", [])]
        random.Random(week + name).shuffle(pool)
        pool.sort(key=lambda s: s["id"] in used)
        im = None
        for s in pool[:12]:
            im = artwork(s)
            if im: used.add(s["id"]); print(f"cover {name}: {s['name']}", flush=True); break
        if im is None:
            print(f"cover {name}: no artwork, plain colour"); im = Image.new("RGB", (W, H), (44, 34, 84))
        kids(im, title, n) if style == "kids" else anime(im, title, style)
        im.save(f"{out}/{name}.jpg", quality=86, optimize=False)
