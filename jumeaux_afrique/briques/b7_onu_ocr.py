# Lecture optique des pages illisibles (police codée) ou sans texte. Usage : ocr.py [secondes max]. Réécrit unh/txt/<n>.txt
import json,re,os,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
fin=time.time()+int(sys.argv[1]) if len(sys.argv)>1 else 9e18
COM=re.compile(r'\b(?:the|and|of|to|in|is|for|les|des|la|le|de|et|un|une|dos|das|em|que|para|os|as|do|da|e|a)\b',re.I); os.makedirs('unh/ocr',exist_ok=True)
V=[json.loads(l) for l in open('unh/ext.jsonl')]; J=[]
for n,st,np,w in V:
    if st!='ok' or np>260: continue
    s=open(f'unh/txt/{n}.txt').read(); PG={int(a):b for a,b in re.findall(r'\[page (\d+)\]\n(.*?)(?=\n\[page \d+\]\n|\Z)',s,re.S)}
    bad=[i for i in range(1,np+1) if (len(PG.get(i,'').split())>=60 and len(COM.findall(PG[i]))/len(PG[i].split())<.06)]
    vides=[i for i in range(1,np+1) if len(PG.get(i,'').split())<15]
    if len(vides)>.5*np: bad+=vides
    if len(bad)>=.2*np: J+=[(n,i) for i in bad if not os.path.exists(f'unh/ocr/{n}_{i}.txt')]
print(len(J),'pages à lire dans',len({n for n,_ in J}),'documents',{n:sum(a==n for a,_ in J) for n in {a for a,_ in J}})
def f(x):
    n,i=x
    if time.time()>fin: return 0
    b=f'unh/ocr/{n}_{i}'
    try:
        subprocess.run(['pdftoppm','-r','160','-gray','-f',str(i),'-l',str(i),'-singlefile','-png',f'unh/pdf/{n}.pdf',b],timeout=60,capture_output=True)
        subprocess.run(['tesseract',b+'.png',b,'-l',LG,'--psm','1'],timeout=90,capture_output=True,env={**os.environ,'OMP_THREAD_LIMIT':'1'})
    except subprocess.TimeoutExpired: open(b+'.txt','w').write('')
    if os.path.exists(b+'.png'): os.remove(b+'.png')
    return 1
LG='+'.join(l for l in('eng','fra','por') if l in subprocess.run(['tesseract','--list-langs'],capture_output=True,text=True).stdout.split())
if '-n' not in sys.argv:
    with ThreadPoolExecutor(3) as e: print(sum(e.map(f,J)),'pages lues')
    import glob,collections; O=collections.defaultdict(dict)
    for g in glob.glob('unh/ocr/*.txt'):
        m=re.match(r'unh/ocr/(.+)_(\d+)\.txt',g); O[m[1]][int(m[2])]=open(g).read()
    for n,D in O.items():
        s=open(f'unh/txt/{n}.txt').read(); PG={int(a):b for a,b in re.findall(r'\[page (\d+)\]\n(.*?)(?=\n\[page \d+\]\n|\Z)',s,re.S)}; PG.update({i:t for i,t in D.items() if t.strip()})
        open(f'unh/txt/{n}.txt','w').write(''.join(f'\n[page {i}]\n{PG[i]}' for i in sorted(PG)))
