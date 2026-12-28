import re,json,os,sys
from multiprocessing import Pool
H=re.compile(r'hous(?:ing|es)\b|dwelling|\bplots?\b|sites?[- ]and[- ]services|slum|squatter|low[- ]income|logement|parcelle|habitat|quartier|bidonville|lotissement|loteamento|bairro|habita[çc]',re.I)
Q=re.compile(r'\d[\d,.]*\s+(?:[a-z-]+\s)?(?:housing units|dwelling units|dwellings|houses|plots|serviced plots|lots|logements|parcelles|units)\b',re.I)
A=re.compile(r'occupan|occupied|vacan|tenants?\b|rents?\b|resale|sold their|moved (?:in|out)|gentrif|downward raiding|consolidat|beneficiary (?:survey|assessment)|household survey|enqu[êe]te|locataires?|loyers?|unoccupied|absentee|cost recovery|arrears|default',re.I)
T=re.compile(r'origin[- ]destination|modal split|commut|travel time|trips? per|minibus|taxis?\b|journey to work|passengers? per|d[ée]placements',re.I)
I=re.compile(r'income|revenus?\b|expenditure|percentile|quintile|decile|affordab',re.I)
D4=re.compile(r'\d[\d,.]*')
def f(p):
    s=open('recolte/f/rapports_bm/'+p,errors='ignore').read(); return dict(id=p[:-4],n=len(s),h=len(H.findall(s)),q=len(Q.findall(s)),a=len(A.findall(s)),t=len(T.findall(s)),i=len(I.findall(s)),tab=sum(1 for l in s.split('\n') if len(l)<400 and len(D4.findall(l))>=4))
if __name__=='__main__':
    import pandas as pd
    with Pool(4) as pool: r=pool.map(f,sorted(os.listdir('recolte/f/rapports_bm')),chunksize=60)
    d=json.load(open('bm/documents_bm.json')); g=lambda i:d.get(i) if isinstance(d.get(i),dict) else {}
    x=pd.DataFrame(r); 
    for k,c in dict(titre='display_title',type='docty',date='docdt',pays='count',projet='projectid',url='pdfurl').items(): x[k]=[re.sub(r'\s+',' ',str(g(i).get(c) or '')) for i in x.id]
    x['date']=x.date.str[:4]; lu=set(re.findall(r'D?\d{5,}',' '.join(os.listdir('rech/fiches')))); x['lu']=x.id.isin(lu)
    x.to_csv('c1/tri/bm.csv',index=False); print(len(x),x.lu.sum()); print(x.type.value_counts().head(25)); y=x[(x.h>150)&(x.q>5)]; print('logement fort',len(y),y.type.value_counts().head(12).to_dict()); print(y.sort_values('q',ascending=False)[['id','n','h','q','a','t','i','tab','titre','type','date','pays']].head(50).to_string())
