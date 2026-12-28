import json,re,sys,unicodedata,os,collections,functools
os.chdir('/tmp/claude-0/s/294747568125/scratchpad'); net=lambda s:re.sub(r'[\W_]+','',unicodedata.normalize('NFKD',str(s))).lower()
L=dict(type=["ville nouvelle","logements construits","parcelles viabilisées","amélioration de quartier","relogement","location","financement","autre"],statut=["terminé","en cours","à l'arrêt","prévu","inconnu"],theme=["qui habite","occupation","population","prix et loyers","revenus et emploi","services","entretien","transformations du bâti","départs et relogement","informalité","remboursement","densité","satisfaction","liens sociaux","santé","transport","autre"],sens=["mieux","moins bien","mitigé","neutre"],
 domaine=["peuplement","ménage","vacance","occupation du logement","statut d'occupation","loyer","prix du logement","prix du terrain","coût de construction","coût de raccordement","revenu","dépense","crédit","déplacement","transport","emploi","service","mobilité résidentielle","autre"],echelle=["quartier","commune","ville","région","pays","programme"],nature=["recensement","enquête","observation","estimation","projection","annonce"],confiance=["forte","moyenne","faible"],acces=["libre","compte gratuit","sur demande","payant","bloqué","à vérifier"],interet=["fort","moyen","faible"])
@functools.lru_cache(40)
def texte(f): s=open(f,errors='ignore').read(); return net(re.sub(r'[-­]\n\s*','',s))+'|'+net(s)
def num(v):   # façons d'écrire un nombre
    v=float(v); o={net(f'{v:.10g}'),net(f'{v:.0f}'),net(f'{v:.1f}'),net(f'{v:.2f}')}
    for d in (1e3,1e6,1e9): o|={net(f'{v/d:.10g}')} if v>=d else set()
    return {x for x in o if x}
def main(f,detail=True):
    n=collections.Counter(); bad=[]; vus=set()
    for i,l in enumerate(open(f),1):
        if not l.strip(): continue
        try: r=json.loads(l)
        except Exception as e: bad.append((i,'JSON '+str(e)[:60])); continue
        E=[]; s=r.get('sorte'); n[s]+=1; k=net(json.dumps({a:b for a,b in r.items() if a not in('preuve',)},sort_keys=True))
        if k in vus: E.append('ligne en double')
        vus.add(k)
        if s not in('programme','mesure','equipement','source','acces'): bad.append((i,'sorte')); continue
        if not re.fullmatch('[A-Z]{3}',str(r.get('iso3'))) and s not in('source','acces'): E.append('iso3')
        T=None
        if r.get('fichier'):
            if not os.path.exists(r['fichier']): E.append('fichier absent')
            else: T=texte(r['fichier'])
        def pr(q,quoi):
            if not isinstance(q,str) or len(net(q))<12: E.append(quoi+' trop courte'); return
            if T is not None and net(q) not in T: E.append(quoi+' introuvable : '+q[:70])
        if s in('programme','mesure','equipement'):
            if not r.get('source_url') and not r.get('fichier'): E.append('source_url')
            if not r.get('source'): E.append('source (organisme et titre) manquante')
            if r.get('confiance') not in L['confiance']: E.append('confiance')
            pr(r.get('preuve'),'preuve')
            if not r.get('fichier') and r.get('confiance')=='forte': E.append('sans copie locale : confiance moyenne au plus')
        P=net(' '.join([str(r.get('preuve'))]+[str(x) for x in r.get('preuves_plus') or []]+[str(a.get('preuve')) for a in r.get('apres') or []]))
        def chiffre(c):
            v=r.get(c)
            if v is None: return
            if isinstance(v,bool) or not isinstance(v,(int,float)): E.append(c+' doit être un nombre'); return
            if not any(x in P for x in num(v)): E.append(f'{c}={v} ne se lit pas dans la preuve')
        if s=='programme':
            for c in('type','statut'): r.get(c) in L[c] or E.append(c+' '+str(r.get(c)))
            for c in('prevu','commence','livre','occupe'): chiffre(c)
            for c in('annee_debut','annee_fin','date_livre','hectares','lat','lon'): isinstance(r.get(c),(int,float,type(None))) or E.append(c+' doit être un nombre')
            for q in r.get('preuves_plus') or []: pr(q,'preuves_plus')
            for a in r.get('apres') or []: n['constats']+=1; a.get('theme') in L['theme'] and a.get('sens') in L['sens'] or E.append('apres : theme ou sens '+str(a.get('theme'))); pr(a.get('preuve'),'preuve du constat')
        if s=='mesure':
            for c in('domaine','echelle','nature'): r.get(c) in L[c] or E.append(c+' '+str(r.get(c)))
            r.get('valeur') is not None or E.append('valeur'); chiffre('valeur'); r.get('indicateur') and r.get('unite') or E.append('indicateur ou unite'); isinstance(r.get('annee'),(int,type(None))) or E.append('annee')
            if r.get('echelle')=='quartier' and not r.get('quartier'): E.append('quartier manquant')
        if s=='equipement': any(r.get(c) for c in('annonce','finance','contractualise','construit','mis_en_service')) and r.get('nom') or E.append('nom ou date')
        if s in('source','acces'): r.get('nom') and r.get('url') and r.get('donnees') or E.append('nom, url ou donnees')
        if s=='source': r.get('acces') in L['acces'] and r.get('interet') in L['interet'] or E.append('acces ou interet')
        la,lo=r.get('lat'),r.get('lon')
        if la is not None and lo is not None and not (isinstance(la,(int,float)) and isinstance(lo,(int,float)) and -37<=la<=38 and -26<=lo<=64): E.append('position hors Afrique')
        if E: bad.append((i,' ; '.join(E)))
    if detail:
        for b in bad[:60]: print('ligne',*b)
    print(f,dict(n),'| lignes à corriger',len(bad)); return bad
if __name__=='__main__':
    for f in sys.argv[1:]: main(f)
