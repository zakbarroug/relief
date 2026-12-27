# Choix des pages à lire : celles qui parlent de quartiers, de logement et de chiffres. Usage : sel.py  -> unh/sel/UNH_<h>.txt et unh/sel.json
import json,re,os,glob,hashlib
T=[json.loads(l) for j in ('unh/journal.jsonl','unh/journal2.jsonl','unh/journal3.jsonl') if os.path.exists(j) for l in open(j)]; TITRES={'26fac240':'Mauritius: Black River Urban Profile'}
for _r in T: _r['titre']=TITRES.get(_r['h'],_r.get('titre') or _r['cle'])
T=[r for r in T if r['h']!='0']; _A=json.load(open('plan/unh_publications_afrique.json')); _P={}
for _p,_v in _A.items():
    for _s in _v: _P.setdefault(_s,[]).append(_p)
for _r in T: _r['pays']=_P.get(_r['cle'],_r['pays'])
os.makedirs('unh/sel',exist_ok=True)
DEJA={'housing-profile-mozambique','eritrea-national-and-cities-urban-profile','tripoli-city-profile'}
MOT=re.compile(r'hous(?:e|ing)|logement|habitaç|slum|bidonville|settlement|quartier|bairro|neighbou?rhood|parcel|plots|squatter|taudis|précaire|upgrad|restructur|musseque|compound|shack|loyer|\brent',re.I)
NOM=re.compile(r"(?:quartiers?|bairros?|slums? (?:of|in|like|such as)|settlements? (?:of|in|like|such as|are|include)|communes? d[e']|neighbou?rhoods? of)\s+(?:de |d'|do |da |of |:)?[A-ZÉ]\w+|[A-Z]\w+ (?:slum|settlement|estate|quarter|township|neighbou?rhood|informal)",re.U)
NB=re.compile(r'\d[\d ,.]{2,}|\d+ ?(?:%|per cent|percent|pour cent)')
CAP={'profil logement':20000,'profil urbain':6500,'logement, terrain, quartiers':6500,'plan ou données de ville':6000,'autre':4000,'fiche pays':4500,'plateforme':4000}
PLUS=dict.fromkeys('8acbed1b 023ca146 89fe9a1d 725dfa94 a1bb5d3d 0b445989 44d7fa83 acd9aa07'.split(),15000)|dict.fromkeys('4bd44fca 1fd84a27 108be4e0 bf721614 93828322 b0398aae'.split(),10000)|dict.fromkeys('d573861b'.split(),16000)|dict.fromkeys('946c86bc 52e6c9a8 233e7940 211392f7 050ce576 8918278d 779dfb45'.split(),9000)   # documents riches en quartiers : plus de pages
L=[]; VUS={}; DBL=[]
for r in T:
    if r['cle'] in DEJA or 'AFR' in r['pays'] and r['genre'] not in('logement, terrain, quartiers',): continue
    C=[]
    for p in r['pdf']:
        f='unh/txt/'+os.path.basename(p['fichier'])[:-4]+'.txt'
        if os.path.exists(f):
            s=open(f).read(); k=sum(len(re.findall(m,s)) for m in (r'\b(?:the|and)\b',r'\b(?:les|des)\b',r'\b(?:dos|das|uma)\b')); C.append((k,f,s))
    if not C: continue
    k,f,s=max(C); e=hashlib.md5(re.sub(r'\W+','',s).lower().encode()).hexdigest()
    if e in VUS: DBL.append((r['cle'],VUS[e])); continue
    VUS[e]=r['cle']; PG=[(int(a),b) for a,b in re.findall(r'\[page (\d+)\]\n(.*?)(?=\n\[page \d+\]\n|\Z)',s,re.S)]
    S=[]
    for i,b in PG:
        a=len(MOT.findall(b)); n=len(NB.findall(b)); m=len(set(NOM.findall(b))); w=len(b.split())
        if w<40 or a+m<4 or re.search(r'\.{6,}.*\.{6,}.*\.{6,}',b,re.S): continue
        S.append((a+min(n,12)+3*m,i,w))
    S.sort(reverse=True); G=[]; tot=0
    for sc,i,w in S:
        if tot+w>PLUS.get(r['h'],CAP[r['genre']]) and G: continue
        if sc<8: break
        G.append(i); tot+=w
    if tot<150: L.append({**{k:r[k] for k in('cle','h','genre','pays','titre','url')},'pages':len(PG),'mots':0,'total':len(s.split())}); continue
    o=f"unh/sel/UNH_{r['h']}.txt"; D=dict(PG); open(o,'w').write(f"TITRE : {r['titre']}\nPAYS : {', '.join(r['pays'])}\n"+''.join(f'\n[page {i}]\n{D[i]}' for i in sorted(G)))
    L.append({**{k:r[k] for k in('cle','h','genre','pays','titre','url')},'texte':f,'pages':len(PG),'gardees':len(G),'mots':tot,'total':len(s.split())})
json.dump(L,open('unh/sel.json','w'),ensure_ascii=False)
import collections; c=collections.defaultdict(lambda:[0,0,0])
for x in L: c[x['genre']][0]+=1; c[x['genre']][1]+=x['mots']; c[x['genre']][2]+=x['total']
print(dict(c)); print('rien à lire',[x['cle'][:60] for x in L if not x['mots']])
# tous les documents avec du texte, pour le repérage des quartiers ; année lue dans le document
print('doubles',DBL); dbl={a for a,_ in DBL}
A=[]
for r in T:
    if r['cle'] in DEJA|dbl: continue
    C=[]
    for p in r['pdf']:
        f='unh/txt/'+os.path.basename(p['fichier'])[:-4]+'.txt'
        if os.path.exists(f):
            s=open(f).read(); C.append((sum(len(re.findall(m,s)) for m in (r'\b(?:the|and)\b',r'\b(?:les|des)\b',r'\b(?:dos|das|uma)\b')),f,s))
    if not C: continue
    k,f,s=max(C)
    if len(s.split())<150: continue
    w=s[:14000]+' '+s[-5000:]; Y=[int(y) for y in re.findall(r'(?:©|\(c\)|copyright|published|publié|publication|edition|HS)[^\n]{0,80}?\b((?:19[89]|20[0-2])\d)\b',w,re.I)] or [int(y) for y in re.findall(r'\b((?:19[89]|20[0-2])\d)\b',s[:5000])]
    y=max([a for a in Y if a<=2026],default=None); A.append({**{k:r[k] for k in('cle','h','genre','pays','titre','url')},'pdf':r['pdf'][0]['url'],'texte':f,'annee':y,'mots':len(s.split())})
json.dump(A,open('unh/docs.json','w'),ensure_ascii=False); print('documents avec texte',len(A),'sans année',sum(a['annee'] is None for a in A)); print(collections.Counter(a['annee'] for a in A).most_common(40))
