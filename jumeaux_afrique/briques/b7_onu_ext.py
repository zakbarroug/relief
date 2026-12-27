# PDF -> texte avec repères de page ; pages sans texte notées pour lecture optique
import json,subprocess,os,re
from concurrent.futures import ThreadPoolExecutor
T=[json.loads(l) for j in ('unh/journal.jsonl','unh/journal2.jsonl','unh/journal3.jsonl') if os.path.exists(j) for l in open(j)]; W=[]
for r in T:
    for p in r['pdf']:
        if p['code']=='200' and p['fichier'].endswith('.pdf'):
            n=os.path.basename(p['fichier'])[:-4]
            if not os.path.exists(f'unh/txt/{n}.txt'): W.append((n,p['fichier']))
def f(w):
    n,p=w
    if open(p,'rb').read(5)!=b'%PDF-': return n,'pas un pdf',0,0
    try: t=subprocess.run(['pdftotext',p,'-'],capture_output=True,timeout=50).stdout.decode('utf8','replace').split('\f')
    except subprocess.TimeoutExpired: return n,'trop long',0,0
    t=t[:-1] if t and not t[-1].strip() else t
    open(f'unh/txt/{n}.txt','w').write(''.join(f'\n[page {i+1}]\n{x}' for i,x in enumerate(t) if x.strip())); return n,'ok',len(t),sum(len(x.split()) for x in t)
with ThreadPoolExecutor(4) as e: R=list(e.map(f,W))
with open('unh/ext.jsonl','a') as g:
    for r in R: g.write(json.dumps(r)+'\n')
print(len(R),'nouveaux textes'); print('à lire en optique :',[(r[0],r[2],r[3]) for r in R if r[1]!='ok' or r[3]<60*max(1,r[2])])
