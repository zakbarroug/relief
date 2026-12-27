# lit le tableau public de l'ANSD (population par quartier et village), une page à la fois, arrêt au premier blocage
import subprocess,re,html,csv,os,sys,time
D='ansd/pages'; os.makedirs(D,exist_ok=True)
UA='Mozilla/5.0 (compatible; research-reader/1.0)'
MAX={'2023':504,'1988':370,'2002':421,'2013':None}
def get(y,p):
    f=f'{D}/{y}_{p:04d}.csv'
    if os.path.exists(f): return True,None
    u=f'https://www.ansd.sn/donnees-recensements?combine=&field_liste_annee_value={y}&field_regions_value=All&field_departements_value=All&page={p}'
    for essai in (1,2):
        r=subprocess.run(['curl','-s','-m','60','-L','--cacert','tls/bundle.pem','-A',UA,u,'-w','\n%{http_code}'],capture_output=True)
        t=r.stdout.decode('utf8','replace'); code=t[-3:]
        if 'has been blocked' in t or code in('403','429'): print(y,p,'BLOQUE',code,flush=True); sys.exit()
        if code=='200' and '<tbody' in t: break
        time.sleep(15)
    else: print(y,p,'echec',code,flush=True); return False,None
    L=[[re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>','',c))).strip() for c in re.findall(r'<td.*?</td>',x,re.S)] for x in re.findall(r'<tr.*?</tr>',t,re.S)]
    L=[l for l in L if l]
    csv.writer(open(f,'w',newline='')).writerows(L)
    m=max([int(q) for q in re.findall(r'[?&;]page=(\d+)',t)] or [0]); return len(L),m
N={'2023':504,'1988':370,'2002':421,'2013':478}
ordre=[]
for bloc in ((0,30),(30,120),(120,600)):       # Dakar d'abord, pour les quatre recensements
    for y in ('2023','2013','1988'): ordre+=[(y,p) for p in range(bloc[0],min(bloc[1],N[y]+1))]
ordre+=[('2002',p) for p in range(30,N['2002']+1)]      # 2002 en dernier : publié sans nom de quartier
t0=time.time(); n=0
for y,p in ordre:
    k,_=get(y,p)
    if k is not True: n+=1; time.sleep(1)
    if k is not True and n%10==0: print(y,p,k,round((time.time()-t0)/n,1),'s par page',flush=True)
print('FIN')
