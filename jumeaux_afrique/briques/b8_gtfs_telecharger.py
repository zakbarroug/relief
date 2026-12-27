import csv, subprocess, time, os, sys
AF=set('DZ AO BJ BW BF BI CM CV CF TD KM CG CD CI DJ EG GQ ER SZ ET GA GM GH GN GW KE LS LR LY MG MW ML MR MU MA MZ NA NE NG RW ST SN SC SL SO ZA SS SD TZ TG TN UG ZM ZW'.split())
R=[r for r in csv.DictReader(open('feeds_v2.csv')) if (r.get('location.country_code') or '').upper() in AF and r.get('data_type')=='gtfs']
print(len(R)); J=open('gtfs/journal.tsv','a')
for r in R:
    u=r.get('urls.latest') or ''; i=r['id']; f=f'gtfs/z/{i}.zip'
    if not u.startswith('https://files.mobilitydatabase.org') or os.path.exists(f): print(i,'sans copie',u[:60]) if not u else None; continue
    c=subprocess.run(['curl','-sS','-m','60','-A','Mozilla/5.0 (compatible; research-reader/1.0)','-o',f,'-w','%{http_code} %{size_download}',u],capture_output=True,text=True).stdout
    J.write('\t'.join([i,r['location.country_code'],r.get('location.municipality') or r.get('location.subdivision_name') or '',r.get('provider') or '',r.get('status') or '',r.get('urls.license') or '',u,c])+'\n'); J.flush(); time.sleep(1)
print('FIN')
