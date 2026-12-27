"""Brique 8 : projets d'aide en Afrique publiés dans l'IATI (paquet officiel complet, tous bailleurs).
Usage : python3 b8_iati.py <iati-data.zip> <dossier de sortie>
Une ligne par projet touchant l'Afrique (activites), une ligne par lieu avec point (lieux), une ligne par document (documents).
Aucune personne n'est retenue : les contacts ne sont pas lus. Les montants restent dans la monnaie déclarée."""
import sys, zipfile, json, re, collections
from multiprocessing import Pool
from lxml import etree
import pandas as pd
AF = dict(DZ='DZA',AO='AGO',BJ='BEN',BW='BWA',BF='BFA',BI='BDI',CM='CMR',CV='CPV',CF='CAF',TD='TCD',KM='COM',CG='COG',CD='COD',CI='CIV',DJ='DJI',EG='EGY',GQ='GNQ',ER='ERI',SZ='SWZ',ET='ETH',GA='GAB',GM='GMB',GH='GHA',GN='GIN',GW='GNB',KE='KEN',LS='LSO',LR='LBR',LY='LBY',MG='MDG',MW='MWI',ML='MLI',MR='MRT',MU='MUS',MA='MAR',MZ='MOZ',NA='NAM',NE='NER',NG='NGA',RW='RWA',ST='STP',SN='SEN',SC='SYC',SL='SLE',SO='SOM',ZA='ZAF',SS='SSD',SD='SDN',TZ='TZA',TG='TGO',TN='TUN',UG='UGA',ZM='ZMB',ZW='ZWE')
REG = {'298','289','189','1027','1028','1029','1030','1031'}
LG = '{http://www.w3.org/XML/1998/namespace}lang'
ZIP, OUT = sys.argv[1], sys.argv[2]
def tx(e, n=None):
    """texte d'un élément 2.x (narrative) ou 1.x ; français puis anglais d'abord"""
    if e is None: return ''
    N = [(x.get(LG) or '', ' '.join((x.text or '').split())) for x in e.findall('narrative')] or [(e.get(LG) or '', ' '.join((e.text or '').split()))]
    N = [x for x in N if x[1]]; N.sort(key=lambda x: {'fr': 0, 'en': 1, '': 2}.get(x[0].lower()[:2], 3))
    t = N[0][1] if N else ''
    return t[:n] if n else t
def f(v):
    try: return float(str(v).replace(',', '').strip())
    except Exception: return None
def lire(noms):
    z = zipfile.ZipFile(ZIP); A, L, D, E = [], [], [], []
    pat = re.compile(rb'code\s*=\s*["\'](?:' + '|'.join(list(AF) + [k.lower() for k in AF] + sorted(REG)).encode() + rb')["\']')
    for nom in noms:
        b = z.read(nom)
        if not pat.search(b): continue
        jeu = nom.split('/')[-1][:-4]
        try: root = etree.fromstring(b, etree.XMLParser(recover=True, huge_tree=True, resolve_entities=False, no_network=True))
        except Exception as e: E.append((nom, str(e)[:100])); continue
        if root is None: E.append((nom, 'vide')); continue
        for a in root.iter('iati-activity'):
            pays = [(x.get('code') or '').upper().strip() for x in a.findall('recipient-country')]
            pt = [(x.get('code') or '').upper() for x in a.findall('transaction/recipient-country')]
            reg = [(x.get('code') or '') for x in a.findall('recipient-region') if (x.get('vocabulary') or '1') == '1'] + [x.get('code') or '' for x in a.findall('transaction/recipient-region')]
            C = [AF[p] for p in dict.fromkeys(pays + pt) if p in AF]
            if not C and not (set(reg) & REG): continue
            iid = ' '.join((a.findtext('iati-identifier') or '').split())
            ro = a.find('reporting-org'); mon = a.get('default-currency') or ''
            dat = {}
            for x in a.findall('activity-date'):
                t = {'start-planned': '1', 'start-actual': '2', 'end-planned': '3', 'end-actual': '4'}.get(x.get('type'), x.get('type'))
                dat[t] = (x.get('iso-date') or x.text or '')[:10]
            sec = [f"{x.get('vocabulary') or '1'}:{x.get('code') or ''}:{x.get('percentage') or ''}" for x in a.findall('sector')]
            sec += [f"{x.get('vocabulary') or '1'}:{x.get('code') or ''}:" for x in a.findall('transaction/sector')]
            snom = ' | '.join(dict.fromkeys(t for t in (tx(x) for x in a.findall('sector')) if t))[:400]
            S = collections.defaultdict(float); n = 0
            for t in a.findall('transaction'):
                ty = t.find('transaction-type'); v = t.find('value')
                if ty is None or v is None: continue
                k = {'C': '2', 'D': '3', 'E': '4', 'IF': '1'}.get(ty.get('code'), ty.get('code')); m = f(v.text)
                if m is not None: S[(k, (v.get('currency') or mon))] += m; n += 1
            bud = collections.defaultdict(float)
            for x in a.findall('budget'):
                if (x.get('status') or '') == '2' : pass
                v = x.find('value'); m = f(v.text) if v is not None else None
                if m is not None: bud[(v.get('currency') or mon)] += m
            som = lambda k: ' + '.join(f'{v:.0f} {c}' for (q, c), v in S.items() if q == k and v)
            org = ' | '.join(dict.fromkeys(f"{x.get('role') or ''}:{tx(x)[:80] or x.get('ref') or ''}" for x in a.findall('participating-org')))[:600]
            rel = ' | '.join(f"{x.get('type')}:{x.get('ref')}" for x in a.findall('related-activity'))[:400]
            nd = 0
            for x in a.findall('document-link'):
                nd += 1; cat = x.find('category')
                D.append((iid, x.get('url') or '', tx(x.find('title'), 200), cat.get('code') if cat is not None else '', x.get('format') or ''))
            nl = 0
            for x in a.findall('location'):
                p = x.findtext('point/pos'); la = lo = None
                if p:
                    q = re.findall(r'-?\d+(?:\.\d+)?', p.replace(',', ' ')); la, lo = (f(q[0]), f(q[1])) if len(q) >= 2 else (None, None)
                elif x.find('coordinates') is not None: la, lo = f(x.find('coordinates').get('latitude')), f(x.find('coordinates').get('longitude'))
                ex = x.find('exactness'); cl = x.find('location-class'); fe = x.find('feature-designation')
                ln = tx(x.find('name'), 160); ld = tx(x.find('description'), 200) or tx(x.find('activity-description'), 200)
                ad = '|'.join(f"{y.get('vocabulary')}:{y.get('code')}" for y in x.findall('administrative') + x.findall('location-id'))[:160]
                if la is None and not ln: continue
                nl += 1; L.append((iid, jeu, ln, ld, la, lo, ex.get('code') if ex is not None else '', cl.get('code') if cl is not None else '', fe.get('code') if fe is not None else '', ad))
            st = a.find('activity-status')
            A.append((iid, jeu, nom.split('/')[-2], ro.get('ref') if ro is not None else '', tx(ro, 120), '|'.join(C), len(set(pays)), tx(a.find('title'), 300), ' '.join(dict.fromkeys(tx(x) for x in a.findall('description')))[:3000],
                      st.get('code') if st is not None else '', dat.get('1', ''), dat.get('2', ''), dat.get('3', ''), dat.get('4', ''), ' '.join(dict.fromkeys(sec))[:500], snom, mon, som('2') or som('11'), som('3'), som('4'),
                      ' + '.join(f'{v:.0f} {c}' for c, v in bud.items() if v), n, org, rel, a.get('hierarchy') or '', nl, nd, (a.get('last-updated-datetime') or '')[:10]))
        root.clear()
    return A, L, D, E
if __name__ == '__main__':
    z = zipfile.ZipFile(ZIP); I = sorted((i for i in z.infolist() if i.filename.endswith('.xml')), key=lambda i: -i.file_size)
    lots = [[] for _ in range(160)]
    for k, i in enumerate(I): lots[k % 160].append(i.filename)
    A, L, D, E = [], [], [], []
    with Pool(4, maxtasksperchild=8) as p:
        for k, (a, l, d, e) in enumerate(p.imap_unordered(lire, lots)):
            A += a; L += l; D += d; E += e
            if k % 20 == 0: print(k, len(A), len(L), flush=True)
    pd.DataFrame(A, columns='id jeu editeur org_ref bailleur pays n_pays titre description statut debut_prevu debut_reel fin_prevue fin_reelle secteurs secteurs_noms monnaie engage decaisse depense budget n_transactions organismes lies hierarchie n_lieux n_documents maj'.split()).to_parquet(OUT + '/activites.parquet')
    pd.DataFrame(L, columns='id jeu lieu precision_texte lat lon exactitude classe type_lieu codes'.split()).to_parquet(OUT + '/lieux.parquet')
    pd.DataFrame(D, columns='id url titre categorie format'.split()).to_parquet(OUT + '/documents.parquet')
    print('projets', len(A), 'lieux', len(L), 'documents', len(D), 'fichiers illisibles', len(E), E[:5])
