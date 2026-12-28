# Matrice pays × secteur × échelle × décennie, comptée en lignes de tables (pas en « données ») : elle montre où l'année est connue.
import pandas as pd,polars as pl,re,glob,sys
D='relief-afrique/'; t=pd.read_excel(D+'index.xlsx',sheet_name='Tables'); out=[]
for r in t.itertuples():
    ch=getattr(r,'Chemin') ; f=str(ch).split(' ')[0]
    ps=sorted(glob.glob(D+re.sub(r'_partie1\.parquet$','_partie*.parquet',f)))
    if not ps: print('absent',f); continue
    try: s=pl.read_parquet_schema(ps[0]); 
    except Exception as e: print(f,e); continue
    iso=next((c for c in ('iso3','iso3_relief','ISO3','countryiso3','pays') if c in s and s[c]==pl.String),None); an=next((c for c in ('annee','year','Year','YEAR','annee_debut','date','DATE','report_date','periode','SurveyYear') if c in s),None)
    q=pl.scan_parquet(ps,missing_columns='insert',extra_columns='ignore') if len(ps)>1 else pl.scan_parquet(ps[0])
    y=pl.col(an).cast(pl.String,strict=False).str.extract(r'(1[89]\d\d|20[0-4]\d)').cast(pl.Int32,strict=False) if an else pl.lit(None,dtype=pl.Int32)
    m=re.findall(r'(?<!\d)(19[5-9]\d|20[0-2]\d)(?!\d)',f.split('/')[-1]) if not an else []
    if len(set(m))==1: y=pl.lit(int(m[0]))
    try: g=q.select((pl.col(iso) if iso else pl.lit('?')).alias('iso3'),((y//10)*10).alias('dec')).group_by('iso3','dec').len().collect()
    except Exception as e: print(f,str(e)[:120]); continue
    for i,d,n in g.iter_rows(): out.append((i if i and re.fullmatch('[A-Z]{3}',i) else (str(r[9]) if re.fullmatch('[A-Z]{3}',str(r[9])) else '?'),f.split('/')[1],r.Échelle,d,n))
x=pd.DataFrame(out,columns=['iso3','secteur','echelle','decennie','lignes']).groupby(['iso3','secteur','echelle','decennie'],dropna=False).lignes.sum().reset_index(); x.to_csv('c1/matrice_generale_avant.csv',index=False)
print(len(x),x.lignes.sum()); print(x.assign(dec=x.decennie.fillna(0).astype(int)).pivot_table(index='secteur',columns='dec',values='lignes',aggfunc='sum',fill_value=0).to_string())
z=x[x.echelle.eq('lieu')&x.decennie.notna()&x.secteur.str.contains('05|06|03')]; print('pays avec données datées au lieu, habitants/vie/logement',z.iso3.nunique(),z.groupby('decennie').iso3.nunique().to_dict())
