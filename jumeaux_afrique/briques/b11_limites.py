"""Brique 11 : toutes les limites administratives (OCHA, COD-AB), de la région au plus petit niveau : nom, parents, surface, centre.
Usage : python3 -I b11_limites.py <dossier de travail>   ->  base/limites_admin.parquet"""
import sys, glob, json, re, os, math, zipfile, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
S = sys.argv[1]
def centre(g):
    A = X = Y = 0.
    for p in (g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]):
        for i, r in enumerate(p):
            c = np.asarray([q[:2] for q in r], float); o = c[0]; x, y = (c - o).T; w = x[:-1] * y[1:] - x[1:] * y[:-1]; a = w.sum() / 2
            if a == 0: continue
            cx = o[0] + ((x[:-1] + x[1:]) * w).sum() / (6 * a); cy = o[1] + ((y[:-1] + y[1:]) * w).sum() / (6 * a); a = abs(a) * (1 if i == 0 else -1); A += a; X += a * cx; Y += a * cy
    return (X / A, Y / A) if A > 0 else (None, None)
def lit(z):
    R = []; p = os.path.basename(z)[:3].upper(); Z = zipfile.ZipFile(z)
    for n in Z.namelist():
        m = re.search(r'admin(\d)\.geojson$', n)
        if not m or m[1] == '0': continue
        k = int(m[1])
        for f in json.loads(Z.read(n)).get('features') or []:
            if not f.get('geometry'): continue
            q = f['properties']; x, y = centre(f['geometry'])
            R.append((p, k, q.get(f'adm{k}_name'), q.get(f'adm{k}_name1'), q.get(f'adm{k}_pcode'), *[q.get(f'adm{i}_name') if i < k else None for i in (1, 2, 3)], x, y, q.get('area_sqkm')))
    return R
if __name__ == '__main__':
    F = sorted(glob.glob(S + '/recolte/f/limites/cod-ab-*/*geojson.zip'), key=os.path.getsize, reverse=True)
    with ProcessPoolExecutor(4) as e: R = [x for r in e.map(lit, F) for x in r]
    d = pd.DataFrame(R, columns='iso3 niveau nom nom_local code adm1 adm2 adm3 lon lat surface_km2'.split()); d.to_parquet(S + '/base/limites_admin.parquet'); print(len(d), d.iso3.nunique(), 'pays'); print(d.groupby('niveau').size().to_dict(), 'sans centre', int(d.lon.isna().sum()))
