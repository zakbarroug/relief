# Wikidata : ne garde que ce qui sert un quartier (santé, école, transport, énergie, eau, marché, sport, culture, quartiers et cités) et sépare les dates.
import pandas as pd,re
D=pd.read_parquet('c1/doc/WD/wikidata_brut.parquet'); g=D.genres.str.lower()
R=[('quartier ou cité',r'quartier|cité |township|ensemble de logement|lotissement|ville nouvelle|suburb|banlieue|housing|bidonville|résidence universitaire|immeuble résidentiel'),
('transport',r'\bgare\b|station de (?:métro|tram)|ligne de (?:tram|métro|chemin)|aéroport|aérodrome|port\b|pont\b|autoroute|route |tramway|métro|bus|transport en commun|chemin de fer|railway'),
('santé',r'hôpital|médical|dispensaire|clinique|santé|maternité|hospitalier'),('école',r'école primaire|école secondaire|école\b|lycée|collège|pensionnat'),
('enseignement supérieur',r'universit|haute école|faculté|école supérieure|polytechnique|institut'),
('énergie et eau',r'barrage|centrale|réservoir|station d\'épuration|dessalement|parc (?:solaire|éolien)|usine de traitement'),
('commerce',r'marché|centre commercial|souk'),('sport et culture',r'stade|musée|bibliothèque|théâtre|cinéma|centre culturel|parc urbain|jardin')]
bad=re.compile(r"mosquée|église|cathédrale|diocèse|club de football|parti politique|ministère|réserve|parc national|aire protégée|site archéologique|langue|entreprise|station de radio|phare|port militaire")
def cat(s):
    if bad.search(s) and not re.search('hôpital|école|universit|gare',s): return None
    for k,p in R:
        if re.search(p,s): return k
D['genre']=g.map(cat); E=D[D.genre.notna()].copy()
for c in ('ouverture','mise_en_service','creation','fin'):
    if c not in E: E[c]=None
E['date']=E.ouverture.fillna(E.mise_en_service).fillna(E.creation); E['date_dit']=['ouverture' if a==a and a else 'mise en service' if b==b and b else 'création' for a,b in zip(E.ouverture,E.mise_en_service)]
E=E[E.date.notna()|E.fin.notna()]
# déjà connus : universités de ROR à moins de 5 km et même nom
Q=pd.read_parquet('c1/doc/EQ/equipements_dates.parquet'); n=lambda s: re.sub(r'\W+','',str(s).lower()); k={(a,n(b)) for a,b in zip(Q.iso3,Q.nom)}
E['deja_dans_equipements']=[(a,n(b)) in k for a,b in zip(E.iso3,E.nom)]
E=E[['iso3','id','nom','genre','genres','lat','lon','ouverture','mise_en_service','creation','fin','date','date_dit','deja_dans_equipements','url','licence','source']]
E.to_parquet('c1/doc/WD/wikidata_equipements.parquet'); print(len(E),E.genre.value_counts().to_dict(),E.date_dit.value_counts().to_dict(),'déjà',E.deja_dans_equipements.sum(),E.iso3.nunique()); print(E.iso3.value_counts().head(8).to_dict()); print(E[E.genre.isin(['quartier ou cité','transport'])].sample(8,random_state=4)[['iso3','nom','genres','date','date_dit']].to_string())
