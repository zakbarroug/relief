"""Carte du voisinage : carte de chaleur de la pauvreté sur un fond OpenStreetMap intégré à la fiche.

Les tuiles sont téléchargées en parallèle et gardées sur disque (donnees/tuiles) : la première carte
d'un secteur prend quelques secondes, les suivantes sont immédiates. Si les tuiles ne répondent pas,
la carte est dessinée sans fond.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import base64, io, math
import requests
from pyproj import Transformer

ICI = Path(__file__).resolve().parent
TUILES = ICI / 'donnees' / 'tuiles'
SESSION = requests.Session()
SESSION.headers['User-Agent'] = 'housing-atlas-prototype/0.1 (research)'
VERS_WGS = Transformer.from_crs(3035, 4326, always_xy=True)


def nombre(v, d=1, signe=False):
    """Nombre à la française : virgule décimale, espace fine des milliers, vrai signe moins."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return '—'
    if round(v, d) == 0:
        v = 0.0                                       # jamais « −0 » ni « +0 »
        signe = False
    s = f'{v:+.{d}f}' if signe else f'{v:.{d}f}'
    if d == 0 and abs(v) >= 1000:
        s = f'{v:,.0f}'.replace(',', ' ')
    return s.replace('.', ',').replace('-', '−')


def _tuile(zoom, tx, ty):
    f = TUILES / str(zoom) / str(tx) / f'{ty}.png'
    if f.exists() and f.stat().st_size > 0:
        return f.read_bytes()
    r = SESSION.get(f'https://tile.openstreetmap.org/{zoom}/{tx}/{ty}.png', timeout=8)
    r.raise_for_status()
    f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(r.content)
    return r.content


def fond_de_carte(lat, lon, demi_m=1300, zoom=15):
    """Renvoie (image en data URI, fonction lat/lon → pixel, taille en pixels, mètres par pixel), ou None."""
    from PIL import Image
    n = 2 ** zoom
    px = lambda la, lo: ((lo + 180) / 360 * n * 256, (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * n * 256)
    cx, cy = px(lat, lon); m_px = 40075016.7 * math.cos(math.radians(lat)) / (n * 256); demi = demi_m / m_px
    x0, y0, x1, y1 = cx - demi, cy - demi, cx + demi, cy + demi
    tx0, ty0 = int(x0 // 256), int(y0 // 256); cases = [(tx, ty) for tx in range(tx0, int(x1 // 256) + 1) for ty in range(ty0, int(y1 // 256) + 1)]
    try:
        with ThreadPoolExecutor(8) as ex:
            images = list(ex.map(lambda c: _tuile(zoom, *c), cases))
        img = Image.new('RGB', ((int(x1 // 256) - tx0 + 1) * 256, (int(y1 // 256) - ty0 + 1) * 256), 'white')
        for (tx, ty), b in zip(cases, images):
            img.paste(Image.open(io.BytesIO(b)).convert('RGB'), ((tx - tx0) * 256, (ty - ty0) * 256))
    except Exception:
        return None
    from PIL import ImageEnhance
    img = img.crop((int(x0 - tx0 * 256), int(y0 - ty0 * 256), int(x1 - tx0 * 256), int(y1 - ty0 * 256)))
    img = ImageEnhance.Color(img).enhance(0.45)
    buf = io.BytesIO(); img.save(buf, 'JPEG', quality=80)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode(), (lambda la, lo: (px(la, lo)[0] - x0, px(la, lo)[1] - y0)), img.size[0], m_px


RAMPE = [(8, (255, 214, 102)), (18, (250, 150, 50)), (28, (232, 78, 42)), (45, (150, 20, 45))]     # part de ménages à bas revenus (%) → couleur


def chaleur(r, coin, W, m_px):
    """Image transparente (data URI) : halos de pauvreté lissés à partir des îlots de 200 m, et contour des poches."""
    import numpy as np
    from PIL import Image
    from scipy.ndimage import gaussian_filter, binary_erosion
    k = 4; n = max(8, W // k); pas = m_px * k                         # grille grossière, agrandie ensuite
    num = np.zeros((n, n)); den = np.zeros((n, n)); poche = np.zeros((n, n))
    for c in r['carte']:
        if c['t'] is None:
            continue
        x, y = coin(r['x'] + c['dx'], r['y'] + c['dy']); i, j = int(y / k), int(x / k)
        if 0 <= i < n and 0 <= j < n:
            num[i, j] += c['t']; den[i, j] += 1; poche[i, j] += bool(c['poche'])
    sig = 115 / pas; num, den, poche = (gaussian_filter(a, sig) for a in (num, den, poche))
    plein = (200 / pas) ** -2                                          # valeur de « den » là où les îlots se touchent
    t = np.where(den > plein * 0.05, num / np.maximum(den, 1e-12), 0); couv = np.clip(den / plein, 0, 1)
    xs = [v for v, _ in RAMPE]; rvb = np.stack([np.interp(t, xs, [c[q] for _, c in RAMPE]) for q in range(3)], -1)
    alpha = couv * np.clip((t - 8) / 22, 0, 1) ** 0.8 * 0.68
    img = Image.fromarray(np.dstack([rvb, alpha * 255]).astype('uint8'), 'RGBA').resize((W, W), Image.BICUBIC)
    masque = np.asarray(Image.fromarray(((poche / plein) > 0.5).astype('uint8') * 255).resize((W, W), Image.BICUBIC)) > 127
    if masque.any():                                                   # contour net de la poche, 3 pixels
        bord = masque & ~binary_erosion(masque, iterations=3); a = np.asarray(img).copy(); a[bord] = (150, 20, 45, 255); img = Image.fromarray(a, 'RGBA')
    buf = io.BytesIO(); img.save(buf, 'PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()


def carte(r):
    """SVG du voisinage à partir du résultat d'un scan (clés lat, lon, x, y, carte)."""
    demi = r.get('demi', 1300); fond = fond_de_carte(r['lat'], r['lon'], demi, 15 if demi <= 1300 else 14 if demi <= 2600 else 13)
    if fond:
        uri, pix, W, m_px = fond

        def coin(x, y):
            lo, la = VERS_WGS.transform(x, y); return pix(la, lo)
    else:
        W, m_px, uri = 560, 2 * demi / 560, None
        coin = lambda x, y: ((x - r['x'] + demi) / m_px, (demi - (y - r['y'])) / m_px)
    o = [f'<svg viewBox="0 0 {W} {W}" role="img" aria-label="Carte de chaleur de la part de ménages à bas revenus en 2021 autour du site">']
    o.append(f'<image href="{uri}" x="0" y="0" width="{W}" height="{W}"/>' if uri else f'<rect width="{W}" height="{W}" fill="#f2f1ee"/>')
    o.append(f'<image href="{chaleur(r, coin, W, m_px)}" x="0" y="0" width="{W}" height="{W}"/>')
    sx, sy = coin(r['x'], r['y']); u = W / 100
    o.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r.get("rayon", 500) / m_px:.1f}" class="cercle-halo"/><circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r.get("rayon", 500) / m_px:.1f}" class="cercle"/>'
             f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{u * 1.5:.1f}" class="site"/></svg>')
    return ''.join(o)
