# brique 2 elargie : tous les themes DHS, par region et par pays. Lecture en parallele.
import sys,glob,os,pandas as pd
from concurrent.futures import ProcessPoolExecutor
C=["ISO3","Location","Indicator","IndicatorId","Value","SurveyYear","SurveyId","SurveyType","ByVariableLabel","IsPreferred","RegionId","LevelRank","CharacteristicCategory","CharacteristicLabel"]
def lire(f):
    try:x=pd.read_csv(f,low_memory=False,dtype=str)
    except Exception as e:return f,None
    if 'ISO3' not in x or 'IndicatorId' not in x:return f,None
    x=x[x.ISO3.astype(str).str.fullmatch('[A-Z]{3}')].reindex(columns=C)
    x['portee']='region' if '_subnational_' in os.path.basename(f) or 'dhs-subnational' in f else 'pays'
    x['theme']=os.path.basename(f).rsplit('_',2)[0]
    return f,x
if __name__=='__main__':
    F=glob.glob(sys.argv[1]+'/**/dhs-*/*.csv',recursive=True);L=[];ko=[]
    with ProcessPoolExecutor(6) as e:
        for f,x in e.map(lire,F,chunksize=20): (L.append(x) if x is not None else ko.append(f))
    d=pd.concat(L,ignore_index=True)
    for c in('Value','SurveyYear'):d[c]=pd.to_numeric(d[c],errors='coerce')
    n=len(d);d=d.dropna(subset=['Value','SurveyYear']).drop_duplicates(['SurveyId','portee','RegionId','Location','IndicatorId','ByVariableLabel','CharacteristicLabel'])
    d.to_parquet(sys.argv[2])
    print('fichiers',len(F),'illisibles',len(ko),'lignes',n,'distinctes',len(d));print(d.groupby('portee').agg(v=('Value','size'),pays=('ISO3','nunique'),enq=('SurveyId','nunique'),ind=('IndicatorId','nunique'),lieux=('Location','nunique'),a=('SurveyYear','min'),b=('SurveyYear','max')))
