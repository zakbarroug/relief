# extraits page par page des articles et thèses lus en entier : les pages qui parlent de l'après, avec des chiffres et des noms de lieux
import json,glob,re,os,sys
from multiprocessing import Pool
A=re.compile(r"occupan|occupied|vacan|resident(?:s|ial satisfaction)|satisf|dissatisf|tenant|owner|rent(?:s|al|ed)?\b|sold|resale|transform|extension|income|employ|commut|transport|distance|relocat|resettl|evict|beneficiar|maintenance|arrears|household size|crowd|density|services|school|clinic|crime|locataire|propri[ée]taire|loyer|relog|satisfa|habitants|m[ée]nages|inquilin|moradores|renda",re.I)
H=re.compile(r"housing|estate|project|settlement|upgrad|neighbou?rhood|scheme|logement|quartier|lotissement|habita[cç]|bairro|new town|ville nouvelle",re.I); N=re.compile(r"\d[\d,.]*\s?(?:%|per ?cent|percent|pour cent|households|m[ée]nages|units|logements|respondents)|\b\d{2,3}[ ,.]\d{3}\b",re.I); T=re.compile(r"\b(?:table|tableau|tabela|figure)\s*\d",re.I)
def f(m):
    s=open(m['texte'],errors='ignore').read(); P=re.split(r'\n\[page (\d+)\]\n',s); pg=[(int(P[i]),P[i+1]) for i in range(1,len(P)-1,2)]; R=[]
    for p,x in pg:
        if len(x)<300 or re.search(r'(?i)^\s*(references|bibliograph|table of contents|list of (tables|figures))',x[:200]): continue
        R.append((3*len({a.lower() for a in A.findall(x)})+2*min(4,len(H.findall(x)))+2*min(12,len(N.findall(x)))+3*min(3,len(T.findall(x))),p,x))
    R.sort(reverse=True); tete=''.join(f'\n[page {p}]\n{x[:3500]}' for p,x in pg[:4])[:5000]; k=[]; n=0
    for sc,p,x in R:
        x=re.sub(r'[ \t]{2,}','  ',re.sub(r'\n\s*\n+','\n',x))
        if n+len(x)>26000: continue
        k.append((p,x)); n+=len(x)
        if len(k)>=16: break
    i=os.path.basename(m['texte'])[:-4]; tot=sum(r[0] for r in R[:12]); open(f'c1/fiches/L_{i}.txt','w').write(f"ARTICLE {i} | {m['titre']} | {m['annee']} | {m['url']}\nTexte entier avec pages : {m['texte']} ({m['n']} caractères, {len(pg)} pages)\n--- début\n"+re.sub(r'[ \t]{2,}','  ',re.sub(r'\n\s*\n+','\n',tete))+'\n--- pages choisies\n'+''.join(f'\n[page {p}]\n{x}' for p,x in sorted(k))); return tot,i,m['titre'],m['annee'],m['n'],m['score'],m['url']
if __name__=='__main__':
    L={}
    for g in glob.glob('c1/listes/lit_*.jsonl'):
        for l in open(g):
            m=json.loads(l)
            if m['texte'] and m['n']>3000: L[m['texte']]=m
    with Pool(3) as z: R=z.map(f,L.values(),chunksize=4)
    R.sort(key=lambda r:-(r[0]+40*r[5])); json.dump(R,open('c1/listes/lit_ordre.json','w'),ensure_ascii=False); print(len(R))
    for r in R[:40]+R[150:160]+R[-15:]: print(r[0],r[5],r[3],r[4],r[2][:110])
