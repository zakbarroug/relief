"""Brique 8 : les deux registres. Usage : python3 b8_registres.py <dossier de travail> <dossier du dépôt jumeaux_afrique>
registre_sources.csv : une ligne par source repérée pays par pays (provenance, millésime, niveau, conditions, état).
registre_acces_restreints.csv : ce qui demande une autorisation, un compte, ou une main humaine (lien, responsable, procédure, données attendues)."""
import sys, os, csv, re, collections
S, D = sys.argv[1], sys.argv[2]; N = S + '/neuf/nat/'; ici = os.path.dirname(os.path.abspath(__file__))
CAT = dict(A='population par localité', B="recensement de l'habitat", C='opérations de logement', D='enquêtes et mobilité', E='quartiers et urbanisme')
def cle(u): return re.sub(r'%20| ', '_', re.sub(r'^https?://(www\.)?', '', u.strip())).rstrip('/').lower()
pris = {}
for f in ('l1', 'l2', 'l3', 'l4'):
    for l in open(N + f + '.tsv'):
        x = l.rstrip('\n').split('\t')
        if len(x) > 2: p = f'{N}f/{x[0]}/{x[1]}'; pris[cle(x[2])] = x[1] if os.path.exists(p) and os.path.getsize(p) > 2000 else None
def faux(p):  # une page web rangée sous un nom de PDF n'est pas le document
    q = [os.path.join(r, f) for r, _, F in os.walk(N + 'f') for f in F if f == p]
    return bool(q) and p.endswith('.pdf') and open(q[0], 'rb').read(5)[:4] != b'%PDF'
R = []; vus = set()
for f in ('OUEST1', 'OUEST2', 'EST', 'NORDSUD', 'LIENS'):
    for r in list(csv.reader(open(N + f + '.csv', encoding='utf-8-sig'), delimiter=';'))[1:]:
        r = [re.sub(r'\s*\S+@\S+', '', x).strip() for x in (r + [''] * 14)[:14]]; k = cle(r[8])
        if not r[0] or (r[0], k, r[2]) in vus: continue
        vus.add((r[0], k, r[2])); p = pris.get(k); acces = r[9].lower()
        etat = 'téléchargé' if p and not faux(p) else 'essayé, échec' if k in pris else 'à demander' if acces in ('demande', 'compte', 'payant') else 'repéré, pas encore pris'
        if re.search(r'ansd\.sn/donnees-recensements', r[8]): etat = 'en cours, page par page'
        R.append([r[0], CAT.get(r[1][:1].upper(), 'autre'), r[2], r[3], r[4], r[5], r[6], r[7], r[8], acces or 'inconnu', etat, r[12], r[13], r[10], r[11]])
# brique 11 : ce qui a été téléchargé fin 2026 (journaux de dl5.py) et les sources prises pour tous les pays
connus = {cle(x[8]): i for i, x in enumerate(R)}
for f in ('journal', 'journal_b', 'journal_c', 'journal_d'):
    p = S + f'/neuf/nat5/{f}.jsonl'
    for l in open(p) if os.path.exists(p) else ():
        import json; d = json.loads(l); k = cle(d['url'])
        if str(d.get('code')) != '200': continue
        if k in connus: R[connus[k]][10] = 'téléchargé'; continue
        connus[k] = len(R); R.append([d['iso'], 'population, logement ou plan de ville', d.get('titre') or d['nom'], re.sub(r'^https?://(www\.)?([^/]+).*', r'\2', d['url']), '', '', '', d['url'].split('?')[0].rsplit('.', 1)[-1][:4], d['url'], 'libre', 'téléchargé', '', '', '', ''])
for x in [r for f in ('b11_sources.csv', 'b12_sources.csv') for r in csv.reader(open(f'{ici}/{f}'), delimiter=';')]:
    if cle(x[8]) not in connus: R.append(x + [''] * (15 - len(x)))
with open(D + '/registre_sources.csv', 'w', newline='') as o:
    w = csv.writer(o, delimiter=';'); w.writerow('iso3 type titre organisme millesime niveau periode format lien acces etat conditions_de_reutilisation remarque'.split()); w.writerows(x[:13] for x in sorted(R))
A = list(csv.reader(open(ici + '/b8_acces_a_demander.csv'), delimiter=';')); T = A[1:]; deja = {cle(x[5]) for x in T}
for x in sorted(R):
    if x[10] in ('à demander', 'essayé, échec') and cle(x[8]) not in deja:
        T.append([x[0], x[3], x[2], x[1] + (', ' + x[6] if x[6] else ''), x[5], x[8], {'demande': 'Sur demande', 'compte': 'Compte nécessaire', 'payant': 'Payant'}.get(x[9], 'Le téléchargement a échoué'), x[13] or x[3], x[14] or 'Réessayer, puis écrire au responsable'])
with open(D + '/registre_acces_restreints.csv', 'w', newline='') as o: w = csv.writer(o, delimiter=';'); w.writerow(A[0]); w.writerows(T)
print('sources', len(R), 'pays', len({x[0] for x in R})); print(collections.Counter(x[10] for x in R)); print(collections.Counter(x[1] for x in R)); print('accès à demander', len(T), collections.Counter(x[6][:30] for x in T).most_common(8)); print('@' in open(D + '/registre_sources.csv').read(), '@' in open(D + '/registre_acces_restreints.csv').read())
