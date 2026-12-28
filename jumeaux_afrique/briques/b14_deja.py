import sys,re,unicodedata,pandas as pd; S='/tmp/claude-0/s/294747568125/scratchpad/base/'; n=lambda s:re.sub(r'[\W_]+',' ',unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode()).lower().strip()
q=n(sys.argv[1]); iso=sys.argv[2] if len(sys.argv)>2 else None
for t,c in (('cahf_programmes',['iso3','nom','ville','quartiers','type','annee_debut','annee_fin','prevu','livre','statut','source']),('programmes_logement',['iso3','nom','villes','quartiers','prevu','livre']),('ensembles_logement',['iso3','nom','logements_annonces','surface_km2','lat','lon']),('trajectoires',['iso3','programme','ville','theme','constat','source']),('cahf_faits',['iso3','lieu','theme','fait','annee','source'])):
    d=pd.read_parquet(S+t+'.parquet'); d=d[d.iso3.eq(iso)] if iso else d
    if not len(d): continue
    m=d[[any(q in n(v) for v in r) for r in d[[x for x in c if x in('nom','ville','villes','quartiers','programme','lieu')]].values]]; print('##',t,len(m)); 
    c=[x for x in c if x in d.columns]
    for r in m.head(12)[c].astype(str).values.tolist(): print('  ',' | '.join(str(x)[:90] for x in r))
