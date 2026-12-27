import json,re,sys,unicodedata,os
net=lambda s:re.sub(r'[\W_]+','',unicodedata.normalize('NFKD',s)).lower()
TP=["ville nouvelle","autre","parcelles viabilisées","financement","logements construits","location","amélioration de quartier","relogement"]; ST=["terminé","en cours","à l'arrêt","prévu","inconnu"]
TA=["qui habite","entretien","informalité","occupation","prix et loyers","autre","départs et relogement","remboursement","transformations du bâti","services","revenus et emploi","densité","population","satisfaction","liens sociaux","santé"]; SE=["mieux","moins bien","mitigé","neutre"]
TF=["habitat précaire","services","population","statut d'occupation","loyers","revenus et accès","terrain","risques","coût de construction","production de logements","autoconstruction","crédit","logements vides","autre"]
D={r['h']:r for r in json.load(open('unh/docs.json'))}; tot=[0,0,0,0]
for h in sys.argv[1:]:
    h=h.replace('UNH_',''); f=f'cahf/src_lus/UNH_{h}.jsonl'
    if not os.path.exists(f): print(h,'ABSENT'); continue
    s=open(f'unh/sel/UNH_{h}.txt').read()+'\n'+open(D[h]['texte']).read(); PG={}
    for a,b in re.findall(r'\[page (\d+)\]\n(.*?)(?=\n\[page \d+\]\n|\Z)',s,re.S): PG[int(a)]=PG.get(int(a),'')+' '+b
    NP={k:(net(re.sub(r'[-­]\n','',v)),net(v)) for k,v in PG.items()}
    def v(q,p): return isinstance(q,str) and len(q.split())>=4 and p in NP and any(net(q) in z for z in NP[p])
    for n,l in enumerate(open(f),1):
        if not l.strip(): continue
        try: r=json.loads(l)
        except Exception as e: print(h,n,'JSON',e); tot[3]+=1; continue
        E=[]
        if not re.fullmatch('[A-Z]{3}',str(r.get('iso3'))): E.append('iso3')
        if not v(r.get('preuve'),r.get('page')): E.append('preuve absente de la page '+str(r.get('page'))+' : '+str(r.get('preuve'))[:80])
        if r.get('sorte')=='programme':
            tot[0]+=1
            if r.get('type') not in TP: E.append('type')
            if r.get('statut') not in ST: E.append('statut')
            for c in('prevu','livre','annee_debut','annee_fin','date_livre'):
                if not isinstance(r.get(c),(int,float,type(None))): E.append(c+' doit être un nombre')
            for a in r.get('apres') or []:
                tot[2]+=1
                if a.get('theme') not in TA or a.get('sens') not in SE: E.append('apres : theme ou sens')
                if not v(a.get('preuve'),a.get('page')): E.append('apres : preuve absente '+str(a.get('page'))+' '+str(a.get('preuve'))[:80])
        elif r.get('sorte')=='fait':
            tot[1]+=1
            if r.get('theme') not in TF: E.append('theme '+str(r.get('theme')))
            if not isinstance(r.get('valeur'),(int,float,type(None))): E.append('valeur doit être un nombre')
            if not r.get('lieu'): E.append('lieu')
        else: E.append('sorte')
        if E: tot[3]+=1; print(h,n,'; '.join(E))
print('programmes',tot[0],'faits',tot[1],'constats',tot[2],'lignes à corriger',tot[3])
