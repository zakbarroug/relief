"""Carte de contrôle de la brique 1. Usage : python b1_carte.py <dossier_base> <image.png>"""
import sys, pandas as pd, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
c = pd.read_parquet(sys.argv[1] + "/cellules.parquet"); c = c[c.urbain]
rampe = LinearSegmentedColormap.from_list("b", ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": "#191919"})
f = plt.figure(figsize=(12, 8.4), facecolor="#ffffff")
a = f.add_axes([0.01, 0.03, 0.60, 0.83]); z = f.add_axes([0.64, 0.27, 0.34, 0.46])
def trace(ax, d, s, m="o"):
    n = d[d.rang_richesse.isna()]; o = d[d.rang_richesse.notna()].sample(frac=1, random_state=1)
    ax.scatter(n.lon, n.lat, s=s, c="#b4b4b4", lw=0, marker=m, rasterized=True)
    p = ax.scatter(o.lon, o.lat, s=s, c=1 - o.rang_richesse, cmap=rampe, vmin=0, vmax=1, lw=0, marker=m, rasterized=True)
    ax.set_xticks([]); ax.set_yticks([]); [v.set_visible(False) for v in ax.spines.values()]; return p
p = trace(a, c, 1.6); a.set_xlim(-19, 52); a.set_ylim(-35.5, 38); a.set_aspect(1.02)
d = c[c.lon.between(-17.55, -17.12) & c.lat.between(14.62, 14.90)]
trace(z, d, 62, "s"); z.set_xlim(-17.55, -17.12); z.set_ylim(14.62, 14.90); z.set_aspect(1.034)
for n, x, y in [("Dakar", -17.449, 14.679), ("Pikine", -17.392, 14.752), ("Rufisque", -17.273, 14.716), ("Diamniadio", -17.185, 14.722)]:
    z.annotate(n, (x, y), xytext=(0, -24), textcoords="offset points", ha="center", fontsize=9.5, weight="bold",
               bbox=dict(fc="#ffffff", ec="none", pad=1.2, alpha=.88))
f.text(.03, .945, "Brique 1 : " + f"{len(c):,}".replace(",", " ") + " carrés urbains d'Afrique, d'environ 1 km", fontsize=18, weight="bold")
f.text(.03, .905, "Indice de richesse de Meta (vers 2018). C'est un rang à l'intérieur de chaque pays : on ne compare pas un pays à un autre.", fontsize=10.5, color="#666666")
f.text(.64, .755, "Zoom sur Dakar", fontsize=12.5, weight="bold")
b = f.add_axes([.67, .185, .17, .016]); k = f.colorbar(p, cax=b, orientation="horizontal", ticks=[0, 1]); k.outline.set_visible(False)
k.ax.set_xticklabels(["plus riches", "plus pauvres"], fontsize=9.5, color="#666666"); k.ax.tick_params(length=0)
f.text(.88, .1865, "■", color="#b4b4b4", fontsize=11); f.text(.895, .189, "pas de donnée", fontsize=9.5, color="#666666")
f.text(.64, .06, "Sources : Meta / HDX, WorldPop, DLR (WSF Evolution), Overture Maps.\nIndice estimé par satellite et réseaux mobiles, pas mesuré sur place.", fontsize=8.5, color="#666666")
f.savefig(sys.argv[2], dpi=190, facecolor="#ffffff")
