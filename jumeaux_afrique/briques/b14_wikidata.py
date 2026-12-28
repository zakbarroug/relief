# Wikidata : lieux et équipements d'Afrique avec position et date. L'agent se présente comme le site le demande aux IA (« AI-Scraper »). Une requête à la fois, 2 s de pause.
import json,time,sys,urllib.request,urllib.parse,os,re
UA='research-reader/1.0 (AI-Scraper; housing research, small sequential queries)'; O='c1/doc/WD/'
P={'P1619':'ouverture','P729':'mise_en_service','P571':'creation','P576':'fin','P5817':None}
def q(s):
    r=urllib.request.Request('https://query.wikidata.org/sparql',data=urllib.parse.urlencode({'query':s}).encode(),headers={'User-Agent':UA,'Accept':'application/sparql-results+json','Content-Type':'application/x-www-form-urlencoded'})
    return json.loads(urllib.request.urlopen(r,timeout=70).read())['results']['bindings']
if not os.path.exists(O+'pays.json'):
    b=q('SELECT ?c ?iso WHERE { ?c wdt:P298 ?iso ; wdt:P30 wd:Q15 ; wdt:P31 wd:Q3624078 . }'); json.dump({x['iso']['value']:x['c']['value'].split('/')[-1] for x in b},open(O+'pays.json','w'))
C=json.load(open(O+'pays.json')); print(len(C),'pays',flush=True); time.sleep(2)
if len(sys.argv)>1: C={k:v for k,v in C.items() if k in sys.argv[1].split(',')}
for iso,c in sorted(C.items()):
    for p,n in P.items():
        f=f'{O}{iso}_{p}.json'
        if n is None or os.path.exists(f): continue
        s=f'''SELECT ?i ?iLabel ?d ?pr ?g ?t ?tLabel WHERE {{ ?i wdt:P17 wd:{c} ; p:{p}/psv:{p} ?v ; wdt:P625 ?g . ?v wikibase:timeValue ?d ; wikibase:timePrecision ?pr . OPTIONAL {{ ?i wdt:P31 ?t }} SERVICE wikibase:label {{ bd:serviceParam wikibase:language "fr,en,ar,pt,es,mul" }} }}'''
        try: b=q(s)
        except urllib.error.HTTPError as e:
            print(iso,p,e.code,e.read()[:200],flush=True)
            if e.code in(403,429): sys.exit('refus : on s’arrête')
            time.sleep(8); continue
        except Exception as e: print(iso,p,str(e)[:120],flush=True); time.sleep(5); continue
        json.dump([{k:v['value'] for k,v in x.items()} for x in b],open(f,'w'),ensure_ascii=False); time.sleep(2)
    print(iso,{n:len(json.load(open(f'{O}{iso}_{p}.json'))) for p,n in P.items() if n and os.path.exists(f'{O}{iso}_{p}.json')},flush=True)
print('FINI',flush=True)
