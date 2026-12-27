"""Liste les publications d'ONU-Habitat qui portent sur l'Afrique, par pays, d'après leur titre.
Avant : télécharger https://unhabitat.org/sitemap.xml?page=1 à 7 dans plan/sm1.xml ... sm7.xml (1 page par seconde).
"""
import re, glob, collections, json
C={'DZA':'algeri','AGO':'angola|luanda','BEN':'benin|cotonou','BWA':'botswana|gaborone','BFA':'burkina|ouagadougou|bobo-dioulasso','BDI':'burundi|bujumbura','CMR':'cameroo?u?n|yaounde|douala|bamenda|kribi','CPV':'cape-verde|cabo-verde|cap-vert','CAF':'central-african|centrafri|bangui','TCD':'chad|tchad|djamena','COM':'comor','COG':'brazzaville|pointe-noire|congo-(?!d)','COD':'democratic-republic|democratique-du-congo|drc|rdc|kinshasa|goma|bukavu','CIV':'cote-d-?ivoire|ivory|ivoire|abidjan|bouake','DJI':'djibouti','EGY':'egypt|cairo|alexandria','GNQ':'equatorial-guinea','ERI':'eritrea|asmara','SWZ':'eswatini|swazi','ETH':'ethiopia|addis','GAB':'gabon|libreville','GMB':'gambia|banjul','GHA':'ghana|accra|kumasi|tamale','GIN':'guinee|conakry|^guinea(?!-bissau)','GNB':'guine[ae]-bissau|bissau','KEN':'kenya|nairobi|kisumu|mombasa|kibera|turkana|kakuma|kalobeyei','LSO':'lesotho|maseru','LBR':'liberia|monrovia','LBY':'libya|tripoli|benghazi','MDG':'madagascar|antananarivo','MWI':'malawi|lilongwe|blantyre|mzuzu|zomba','MLI':r'\bmali\b|bamako','MRT':'mauritani|nouakchott','MUS':'mauritius|port-louis','MAR':'morocco|maroc|casablanca|rabat','MOZ':'mozambi|maputo|beira|nacala','NAM':'namibia|windhoek','NER':r'\bniger(?!ia|-state)\b|niamey','NGA':'nigeria|niger-state|lagos|abuja|onitsha|karu|kano','RWA':'rwanda|kigali','STP':'sao-tome','SEN':'senegal|dakar|kaolack','SYC':'seychelles','SLE':'sierra-leone|freetown','SOM':'somali(?!-region)|jubaland|puntland|mogadishu|hargeisa|garowe|bossaso|kismayo','ZAF':'south-africa|johannesburg|durban|cape-town','SSD':r'south-sudan|\bjuba\b|\bwau\b','SDN':'(?<!south-)sudan|khartoum|darfur|nyala|port-sudan','TZA':'tanzania|dar-es-salaam|zanzibar|mwanza','TGO':r'\btogo|lome','TUN':r'tunisi|tunis\b|sfax','UGA':'uganda|kampala|mbarara|mbale|kitgum|nakivale','ZMB':'zambia|lusaka|kitwe|livingstone','ZWE':'zimbabwe|harare|bulawayo|epworth'}
def genre(s):
    if re.search('housing.*profile|profil.*(logement|habitat)|perfil.*habita',s): return 'profil logement'
    if re.search('partnership-profile|country-profile',s): return 'autre'
    if re.search('profil|perfil',s): return 'profil urbain'
    if re.search('hous|slum|settlement|land|upgrading|logement|foncier|informal|bidonville|neighbou?rhood|condominium|shelter|resettle|quartier|tenure|return',s): return 'logement, terrain, quartiers'
    if re.search('city|cities|urban|plan|ville|structure|spatial|municip',s): return 'plan ou données de ville'
    return 'autre'
net=lambda k:re.sub(r'-french-language-version$|-(french|portuguese)$|-0$','',k)
S={}
for f in glob.glob('plan/sm*.xml'):
    for u in re.findall(r'<loc>(.*?)</loc>',open(f,errors='replace').read()):
        m=re.search(r'/knowledge/publications/([^/?]+)$',u)
        if m: S.setdefault(net(m[1].lower()),u)
A=collections.defaultdict(dict)
for s,u in S.items():
    if 'papua' in s or s in ('tripoli-city-profile',): continue   # Papouasie ; Tripoli du Liban
    P=[p for p,rx in C.items() if re.search(rx,s)] or (['AFR'] if re.search('afri(ca|que)',s) else [])
    for p in P: A[p][s]=[genre(s),u]
D={s:v[0] for d in A.values() for s,v in d.items()}
json.dump(A,open('plan/unh_publications_afrique.json','w'),ensure_ascii=False)
print('catalogue',len(S),'Afrique',len(D),dict(collections.Counter(D.values())),'pays',len(A)-1,'aucun titre :',[p for p in C if p not in A])
