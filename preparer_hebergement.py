"""Assemble le dossier `hebergement/` : tout ce qu'il faut pour mettre le site Relief et son essai gratuit en ligne.

    python preparer_hebergement.py

Le dossier contient le code du serveur public (site, photos, essai gratuit : rien d'autre), les données dont le
moteur a besoin, et un Dockerfile. Il ne contient ni la clé d'API (.env), ni l'outil complet, ni les fiches déjà faites.
Il convient à un hébergeur qui lance un conteneur Docker, par exemple Hugging Face Spaces (port 7860).
"""
from pathlib import Path
import shutil

ICI = Path(__file__).resolve().parent; H = ICI / 'hebergement'
CODE = ['atlas_fr.py', 'budget.py', 'cartes.py', 'interface.py', 'interface_page.html', 'export_tableur.py', 'fiche.css']
DONNEES = ['socle.parquet', 'ilots_poches.parquet', 'emplois_communes.parquet', 'arrets.parquet', 'arrets_osm.parquet', 'budget_2026.json', 'budget_communes.parquet', 'budget_iris.parquet', 'ventes_sur_plan.parquet', 'coproprietes.parquet', 'temoins.parquet', 'poches.parquet',
           'operations_acces.parquet', 'agglomerations.csv', 'recul_long.csv', 'plafonds_2026.json', 'loyers_2026.json', 'lieux_operations.json']
BPE = ICI.parents[2] / '2026-12-01/housing-atlas-empreinte/donnees/BPE25.parquet'

if H.exists():
    shutil.rmtree(H)
(H / 'donnees').mkdir(parents=True); (H / 'site_relief' / 'photos').mkdir(parents=True)
for f in CODE:
    shutil.copy2(ICI / f, H / f)
for f in DONNEES:
    shutil.copy2(ICI / 'donnees' / f, H / 'donnees' / f)
shutil.copy2(BPE, H / 'donnees' / 'BPE25.parquet')
shutil.copy2(ICI / 'site_relief' / 'relief.html', H / 'site_relief' / 'relief.html')
import traduire_site; traduire_site.construire()          # la page anglaise, reconstruite à partir de la page française
shutil.copy2(ICI / 'site_relief' / 'relief_en.html', H / 'site_relief' / 'relief_en.html')
for f in [*(ICI / 'site_relief' / 'photos').glob('*.jpg'), *(ICI / 'site_relief' / 'photos').glob('*.mp4')]:
    shutil.copy2(f, H / 'site_relief' / 'photos' / f.name)

(H / 'requirements.txt').write_text('numpy\npandas\npyarrow\npyproj\nscipy\nrequests\npillow\nopenpyxl\n', encoding='utf8')
(H / 'Dockerfile').write_text('''FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# le serveur écrit le cache des fonds de carte et la liste des essais utilisés dans donnees/
RUN chmod -R a+rwX /app/donnees
ENV RELIEF_PUBLIC=1 RELIEF_BPE=/app/donnees PORT=7860 PYTHONIOENCODING=utf8
EXPOSE 7860
CMD ["python", "interface.py"]
''', encoding='utf8')
(H / 'README.md').write_text('''---
title: Relief
emoji: 🏘
colorFrom: gray
colorTo: red
sdk: docker
app_port: 7860
---

Site Relief et essai gratuit (un scan par visiteur). Le conteneur ne sert que le site, ses photos et l'essai.
''', encoding='utf8')
(H / '.gitattributes').write_text('*.parquet filter=lfs diff=lfs merge=lfs -text\n*.jpg filter=lfs diff=lfs merge=lfs -text\n', encoding='utf8')
taille = sum(f.stat().st_size for f in H.rglob('*') if f.is_file())
print(f'Dossier prêt : {H} — {sum(1 for f in H.rglob("*") if f.is_file())} fichiers, {taille / 1e6:.0f} Mo')
assert not (H / '.env').exists() and not list(H.rglob('lecture_ia.py')), 'la clé ou la lecture par abonnement ne doivent pas partir'
