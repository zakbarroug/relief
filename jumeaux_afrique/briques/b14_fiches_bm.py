import re,os,json,pandas as pd,sys
from multiprocessing import Pool
F1=re.compile(r"serviced (?:plots|sites)|housing units|dwelling|squatter|slum|informal settlement|\bplots\b|parcelles|logements|quartier|neighbou?rhood|settlement|estate|upgrad",re.I)
F2=re.compile(r"\brent(?:s|al|ers?|ed)?\b|tenant|owner|tenure|household size|persons per|per room|income|percentile|quintile|affordab|occupation|employ|informal sector|unemploy|travel|commut|transport|minibus|water|toilet|latrine|electricity|vacan|loyer|locataire|propri[ée]taire|revenu|m[ée]nage|taille|emploi|d[ée]placement|eau|coût|cost per|land price|price of land|construction cost|residual|length of (?:stay|residence)|migr",re.I)
P=re.compile(r"\b(?:phone|tel\.?|mobile|ID (?:no|number)|name of (?:PAP|owner|affected)|signature|PAP (?:no|code|name))\b|\b07\d{8}|\b2547\d{8}",re.I); NB=re.compile(r'\d[\d,.]*')
def f(a):
    i,h=a; s=open(f'recolte/f/rapports_bm/{i}.txt',errors='ignore').read(); B=[re.sub(r'[ \t]+',' ',x).strip() for x in re.split(r'\n\s*\n',s)]; C=[];b=''
    for x in B:
        b=(b+'\n'+x).strip()
        if len(b)>500: C.append(b[:1900]); b=''
    par=[]
    for k,x in enumerate(C):
        if P.search(x): continue
        n=len(NB.findall(x)); sc=2*len({m.lower() for m in F1.findall(x)})+3*len({m.lower() for m in F2.findall(x)})+min(8,n)
        if n>=3: par.append((sc,k,x))
    par.sort(reverse=True); g=sorted(par[:26],key=lambda x:x[1]); o=''; vu=set()
    for sc,k,x in g:
        c=re.sub(r'\W','',x)[:120]
        if c in vu: continue
        vu.add(c)
        if len(o)>19000: break
        o+=f'\n[§{k}] {x}\n'
    open(f'c1/fiches/{i}.txt','w').write(h+o); return len(o)
if __name__=='__main__':
    x=pd.read_csv('c1/tri/bm.csv').fillna(''); lu=set(re.findall(r'P\d{6}',' '.join(os.listdir('rech/fiches')))); x['plu']=x.projet.map(lambda p:any(q in lu for q in re.findall(r'P\d{6}',p)))
    U=r'urban|hous|slum|settlement|cit(?:y|ies)|municipal|metropol|transport|drainage|BRT|water|sanitation|infrastructure|urbain|ville|assainissement|flood|port\b|electri|resilien'
    rap=x[x.type.eq('Resettlement Plan')&x.titre.str.contains(U,case=False)&~x.titre.str.contains('irrigation|agricult|rural road|forest|hydro',case=False)&(x.i>=25)&(x.h>=25)].copy(); rap['s']=rap.i+rap.h+.5*rap.a+.3*rap.tab.clip(upper=300); 
    rap=rap.sort_values('s',ascending=False).drop_duplicates(subset=['titre']); rap=rap.groupby('projet').head(5)
    sar=x[~x.type.eq('Resettlement Plan')&(x.type.str.contains('Appraisal|Memorandum|Sector Report|Working Paper|Publication|Report$|Poverty|Social',regex=True)|x.type.str.contains('Completion|Performance')&~x.plu)&((x.h>=60)|(x.t>=25))].copy(); sar['s']=sar.h+3*sar.q+.4*sar.a+1.5*sar.t+.3*sar.i
    sar=sar.sort_values('s',ascending=False)
    print('RAP',len(rap),rap.pays.nunique(),'| autres',len(sar),sar.type.value_counts().head(8).to_dict(),sar.date.astype(str).str[:3].value_counts().to_dict())
    A=[]
    for d,k in ((rap.head(160),'rap'),(sar.head(160),'sar')):
        open(f'c1/listes/{k}.txt','w').write('\n'.join(d.id)); A+=[(r.id,f"DOCUMENT {r.id} | {r.titre} | {r.type} | {str(r.date)[:4]} | {r.pays} | projet {r.projet} | {r.url}\nTexte entier : recolte/f/rapports_bm/{r.id}.txt ({r.n} caractères)\n") for r in d.itertuples()]
    with Pool(3) as p: L=p.map(f,A,chunksize=8)
    print(len(L),sum(L)//1000,'k car'); print(rap.head(25)[['id','titre','pays','date','s']].to_string(max_colwidth=95)); print(sar.head(40)[['id','titre','type','date','h','t','s']].to_string(max_colwidth=80))
