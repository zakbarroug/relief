import sys,os,re,json,time,fcntl,hashlib,subprocess,urllib.request,urllib.parse,urllib.robotparser,html
S='/tmp/claude-0/s/294747568125/scratchpad/c1/'; UA='Mozilla/5.0 (compatible; research-reader/1.0)'
a=sys.argv[1:]; ocr=pages=None
if '--ocr' in a: i=a.index('--ocr'); ocr=a[i+1]; del a[i:i+2]
if '--pages' in a: i=a.index('--pages'); pages=a[i+1]; del a[i:i+2]
code,url=re.sub(r'\W','',a[0]),a[1]; host=urllib.parse.urlparse(url).netloc
if re.search(r'housingfinanceafrica\.org|open\.africa|africaopendata\.org',host): sys.exit('REFUS : ce site refuse les robots, on le laisse')
D,T=S+'doc/'+code+'/',S+'textes/'+code+'/'; os.makedirs(D,exist_ok=True); os.makedirs(T,exist_ok=True); h=hashlib.md5(url.encode()).hexdigest()[:10]
def note(st,**k):
    with open(S+'journal.jsonl','a') as f: f.write(json.dumps(dict(code=code,url=url,statut=st,heure=time.strftime('%F %T'),**k),ensure_ascii=False)+'\n')
def va(u,n=80_000_000):
    r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA,'Accept':'*/*'}),timeout=60); b=r.read(n+1)
    if len(b)>n: raise Exception('plus de 80 Mo')
    return b,r.headers.get('content-type',''),r.geturl()
deja=[x for x in os.listdir(D) if x.startswith(h)]
if deja: p=D+deja[0]
else:
    with open(S+'verrous/'+re.sub(r'\W','_',host),'w') as v:
        fcntl.flock(v,fcntl.LOCK_EX); R=S+'robots/'+re.sub(r'\W','_',host)
        if not os.path.exists(R):
            try: t=va(f'https://{host}/robots.txt')[0].decode('utf8','ignore')
            except urllib.error.HTTPError as e: t='' if e.code in (404,410) else 'User-agent: *\nDisallow: /' if e.code in(401,403,429) else ''
            except Exception as e: note('echec',detail=str(e)[:150]); sys.exit(f'ÉCHEC {host} : {str(e)[:150]}')
            open(R,'w').write(t if '<html' not in t[:300].lower() else ''); time.sleep(1)
        rp=urllib.robotparser.RobotFileParser(); L=open(R).read(); rp.parse(L.splitlines())
        if not rp.can_fetch('research-reader',url) or not rp.can_fetch('ClaudeBot',url): note('robots'); sys.exit('REFUS robots.txt : on s’arrête pour cette adresse')
        try: b,ct,fin=va(url)
        except Exception as e: note('echec',detail=str(e)[:150]); time.sleep(1); sys.exit(f'ÉCHEC : {str(e)[:200]}')
        time.sleep(1.2)
    ext='.pdf' if b[:5]==b'%PDF-' else '.html' if b'<html' in b[:3000].lower() or 'html' in ct else os.path.splitext(urllib.parse.urlparse(fin).path)[1][:6] or '.bin'
    if ext=='.html' and re.search(rb'(captcha|cf-chl|just a moment|verify you are human|Anubis)',b[:20000],re.I): note('verification'); sys.exit('REFUS : page de vérification humaine, on s’arrête')
    p=D+h+ext; open(p,'wb').write(b); note('ok',fichier=p.replace(S,'c1/'),octets=len(b),type=ct,sha1=hashlib.sha1(b).hexdigest())
t=T+h+'.txt'
if p.endswith('.pdf'):
    if ocr:
        x,y=(pages or '1-15').split('-') if '-' in (pages or '1-15') else (pages,pages); O=''
        for n in range(int(x),min(int(y),int(x)+39)+1):
            q=f'{D}{h}_p{n}'; subprocess.run(['pdftoppm','-r','200','-gray','-f',str(n),'-l',str(n),'-singlefile','-png',p,q],check=False); r=subprocess.run(['tesseract',q+'.png','-','-l',ocr,'--psm','6'],capture_output=True,text=True,env=dict(os.environ,OMP_THREAD_LIMIT='1')); O+=f'\n[page {n}]\n'+r.stdout; os.path.exists(q+'.png') and os.remove(q+'.png')
        t=T+h+'_ocr.txt'; open(t,'a').write(O)
    elif not os.path.exists(t):
        subprocess.run(['pdftotext','-layout',p,t+'.tmp'],check=False,stderr=subprocess.DEVNULL); z=open(t+'.tmp',errors='ignore').read() if os.path.exists(t+'.tmp') else ''; os.path.exists(t+'.tmp') and os.remove(t+'.tmp')
        open(t,'w').write(''.join(f'\n[page {i}]\n{q}' for i,q in enumerate(z.split('\f'),1) if q.strip()))
elif p.endswith('.html') and not os.path.exists(t):
    z=open(p,'rb').read().decode('utf8','ignore'); z=re.sub(r'(?is)<(script|style|nav|footer)\b.*?</\1>',' ',z); z=re.sub(r'(?i)</(p|div|tr|li|h\d|table|br)>|<br[^>]*>','\n',z); z=re.sub(r'(?i)</t[dh]>',' | ',z); open(t,'w').write('\n[page 1]\n'+re.sub(r'[ \t]+',' ',re.sub(r'\n\s*\n+','\n',html.unescape(re.sub(r'<[^>]+>','',z)))))
s=open(t,errors='ignore').read() if os.path.exists(t) else ''
print('document',p.replace(S,'c1/'),os.path.getsize(p),'octets'); print('texte',t.replace(S,'c1/') if s else 'aucun',len(s),'caractères',s.count('[page '),'pages',('-> sans doute scanné : relance avec --ocr eng|fra --pages a-b' if p.endswith('.pdf') and len(s)<200*max(1,s.count('[page ')) else ''))
