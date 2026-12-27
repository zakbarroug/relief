# télécharge les fichiers officiels repérés, une connexion par site, pause, arrêt sur refus
import subprocess,sys,os,json,re,time,threading,urllib.parse,collections
UA='Mozilla/5.0 (compatible; research-reader/1.0)'
L=[l.rstrip('\n').split('\t') for l in open(sys.argv[1]) if l.strip()]
J=open('nat/journal.jsonl','a'); K=threading.Lock()
fait={json.loads(l)['url'] for l in open('nat/journal.jsonl')} if os.path.exists('nat/journal.jsonl') else set()
G=collections.defaultdict(list)
for iso,nom,u in L:
    if u not in fait: G[urllib.parse.urlparse(u).netloc].append((iso,nom,u))
def site(h,X):
    pause={'africaopendata.org':10,'www.statsbots.org.bw':10,'www.instat.mg':3}.get(h,1.5); refus=0
    for iso,nom,u in X:
        os.makedirs(f'nat/f/{iso}',exist_ok=True); f=f'nat/f/{iso}/{nom}'
        v=urllib.parse.quote(u,safe="%/:=&?~#+!$,;'@()*[]")
        ca=['--cacert','tls/bundle.pem'] if 'ansd' in h else []
        r=subprocess.run(['curl','-s','-L','-m','170',*ca,'-A',UA,v,'-o',f,'-w','%{http_code}|%{size_download}|%{content_type}|%{url_effective}|%{errormsg}'],capture_output=True,text=True).stdout.split('|')
        with K: J.write(json.dumps(dict(iso=iso,nom=nom,url=u,code=r[0],taille=r[1],type=r[2],final=r[3],err=r[4] if len(r)>4 else ''),ensure_ascii=False)+'\n'); J.flush(); print(iso,nom,r[0],r[1],r[2][:30],(r[4] if len(r)>4 else '')[:60],flush=True)
        if r[0] in('403','429','000'): refus+=1
        if refus>=2: print(h,'ARRET'); return
        time.sleep(pause)
T=[threading.Thread(target=site,args=(h,X)) for h,X in G.items()]
[t.start() for t in T]; [t.join() for t in T]; print('FIN')
