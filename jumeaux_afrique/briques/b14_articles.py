# textes entiers des recherches ouvertes, seulement sur des sites déjà autorisés ; un site à la fois par processus
import json,subprocess,collections,re,pandas as pd,concurrent.futures as cf
from urllib.parse import urlparse
A=set(l.strip() for l in open('c1/listes/sites.txt')); t=pd.read_parquet('rech/documents.parquet'); o=t[(t.ouvert==True)&((t.programme==True)|(t.suite==True))&(t.logement==True)]
R={}; 
for l in open('c1/tri/oa.jsonl'):
    r=json.loads(l); u=[x for x in r['pdf'] if x and urlparse(x).netloc in A]
    if u: R[u[0]]=dict(titre=r['titre'],annee=r['annee'],doi=r['doi'],s=0)
for r in o.itertuples():
    L=str(r.lien)
    if re.search(r'(hal\.science|ccsd\.cnrs\.fr|archives-ouvertes\.fr)/.+/document',L) and urlparse(L).netloc in A: R.setdefault(L,dict(titre=r.titre,annee=None if r.annee!=r.annee else int(r.annee),doi=r.doi if isinstance(r.doi,str) else None))
    m=re.match(r'https?://(?:shs\.hal\.science|hal\.science|theses\.hal\.science)/([a-z]+-\d+)',L)
    if m and '/document' not in L: R.setdefault('https://hal.science/'+m[1]+'/document',dict(titre=r.titre,annee=None if r.annee!=r.annee else int(r.annee),doi=None))
I={}
for r in o.itertuples():
    for k in (str(r.titre)[:60].lower(),): I[k]=(int(bool(r.programme))+int(bool(r.suite)),list(r.pays) if r.pays is not None else [])
H=collections.defaultdict(list)
for u,m in R.items():
    m['score'],m['pays']=I.get(str(m['titre'])[:60].lower(),(0,[])); m['url']=u; H[urlparse(u).netloc].append(m)
print({k:len(v) for k,v in sorted(H.items(),key=lambda x:-len(x[1]))},flush=True)
def site(h):
    F=open(f'c1/listes/lit_{h}.jsonl','w'); e=0
    for m in sorted(H[h],key=lambda m:-m['score'])[:260]:
        r=subprocess.run(['python3','c1/prendre.py','LIT',m['url']],capture_output=True,text=True,timeout=240); x=re.search(r'texte (\S+) (\d+) caractères (\d+)',r.stdout); m['texte'],m['n']=(x[1],int(x[2])) if x else (None,0); m['msg']=(r.stderr or r.stdout)[-160:] if not x else ''; F.write(json.dumps(m,ensure_ascii=False)+'\n'); F.flush(); e=0 if x else e+1
        if e>=6: print('arrêt',h,m['msg'],flush=True); break
    print('fin',h,flush=True)
with cf.ThreadPoolExecutor(5) as p: list(p.map(site,H))
