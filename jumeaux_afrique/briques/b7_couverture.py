"""Couverture par pays : ce qu'on a, ce qui manque. À lancer depuis le dossier de travail (base/, inv/, plan/)."""
import pandas as pd,json,re
c=pd.read_parquet('rech/synth/citations.parquet')
p=pd.concat([pd.read_parquet('base/cahf_programmes_places.parquet').assign(o='c'),pd.read_parquet('base/programmes_banque_places.parquet').assign(o='b')]); p['k']=p.o+p.programme.astype(str)
C=pd.read_parquet('base/cahf_programmes.parquet'); DB={'c'+str(x) for x in C.index[C.proche_de.fillna('').astype(str)!='']}; p=p[~p.k.isin(DB)]
t=pd.read_csv('inv/comptes.csv',keep_default_na=False); t['n']=pd.to_numeric(t.n)
co=t[t.source=="constats sur l'après"].groupby('pays').n.sum(); dhs=set(t[t.source=='enquêtes ménages DHS'].pays)
A=json.load(open('plan/unh_publications_afrique.json')); n=lambda k:re.sub(r'-(french|portuguese)(-language-version)?$|-0$|-french-language-version','',k)
un=pd.Series({k:len({n(x) for x in v}) for k,v in A.items()}); H={s[0][:3] for s in json.load(open('cahf/h3_sel.json'))}
R=pd.DataFrame({'iso3':sorted({i for i in t.pays.unique() if len(i)==3 and i.isupper() and i!='AFR'})}); s=lambda d:R.iso3.map(d).fillna(0).astype(int)
R['quartiers_documentes']=s(c.groupby('iso3').id.nunique()); pp=p[p.niveau.isin(['quartier','ville'])]
R['programmes_places']=s(pp.groupby('iso3').k.nunique()); R['programmes_dans_un_quartier']=s(p[p.niveau=='quartier'].groupby('iso3').k.nunique())
R['constats_apres']=s(co); R['enquete_dhs']=R.iso3.isin(dhs).map({True:'oui',False:'non'}); R['rapport_habitat3_lu']=R.iso3.isin(H).map({True:'oui',False:'non'}); R['onu_habitat_a_lire']=s(un)
R=R.sort_values(['quartiers_documentes','programmes_places']); R.to_csv('plan/couverture_par_pays.csv',index=False); print(len(R)); print(R.to_string(index=False)); print(R.sum(numeric_only=True).to_dict())
