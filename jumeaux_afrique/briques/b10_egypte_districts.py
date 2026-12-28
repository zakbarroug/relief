"""Brique 10, suite : districts (qism et markaz) du Caire, d'Alexandrie et de Gizeh en 2017. Usage : python3 b10_egypte_districts.py <dossier de travail> <sortie.xlsx>
Source : catalogue officiel du CAPMAS (metadata.capmas.gov.eg, catalogue 1723) : nombre de personnes de l'échantillon du recensement dans chaque district.
La population par district n'est PAS publiée là : elle est ESTIMÉE = total officiel du gouvernorat x part du district dans l'échantillon."""
import sys, json, re, statistics as st, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
S, OUT = sys.argv[1], sys.argv[2]; sys.path.insert(0, S)
D = dict(json.load(open(S + '/neuf/egy/capmas/districts.json')))
net = lambda x: re.sub(r'\s+', ' ', x.replace('ـ', '')).strip(' *')
cle = lambda x: re.sub(r'[\s\-_.]+', '', re.sub('[أإآ]', 'ا', re.sub('[ىي]', 'ي', net(x).replace('ة', 'ه'))))
Q = lambda t: ['قسم ' + x for x in t.split(',')]
L = {'01': ('Le Caire', 'القاهرة', 9539673, 9539673, 0, 843141, Q("15 مايو,الازبكية,الاميرية,البساتين,التبين,التجمع الأول ثان القاهرة الجديدة,التجمع الخامس أول القاهرة الجديدة,الجمالية,الخليفة,الدرب الاحمر,الزاوية الحمراء,الزمالك,الزيتون,الساحل,السيدة زينب,الشرابية,الشروق,الظاهر,القطامية ثالث القاهرة الجديدة,المرج,المطرية,المعادى,المعصرة,المقطم,الموسكى,النزهة,الوايلى,اول مدينة نصر,باب الشعرية,بدر,بولاق,ثان السلام النهضة,ثان مدينة نصر,حدائق القبة,حلوان,روض الفرج,شبرا,طــــــــــــــــره,عابدين,عين شمس,قصرالنيل,مصر الجديدة,مصر القديمة,منشأة ناصر,أول السلام,دار السلام")),
     '02': ('Alexandrie', 'الإسكندرية', 5163750, 5095457, 68293, 443149, Q("أول الرمل,ثان الرمل,أول المنتزة,ثان المنتزة,أول العامرية,ثان العامرية,الجمرك,الدخيله,العطارين,اللبان,المنشية,باب شرقى,برج العرب,سيدى جابر,كرموز,محرم بك,مينا البصل") + ['مدينة برج العرب الجديدة', 'الساحل الشمالى-جزء']),
     '21': ('Gizeh', 'الجيزة', 8632021, 5274876, 3357145, 719439, Q("أول 6 أكتوبر,ثان 6 أكتوبر,ثالث 6 أكتوبر,الأهرام,الجيزة,الحوامدية,الدقى,الشيخ زايد,الطــالبية,العجوزة,العمرانية,الواحات البحرية,الوراق,امبابه,بولاق الدكرور") + sorted(n for n in D if n.startswith('مركز') and re.search('أبو النمرس|أطفيح|أوسيم|البدرشين|الصف|العياط|كرداسة|منشأةالقناطر', n)))}
# Villages 2017 mesurés, rattachés à leur district (nom latin du fichier de l'université du Caire -> nom arabe officiel)
VIL = {'Kism Borg El_Arab': 'قسم برج العرب', 'Kism El_Hawamdeya': 'قسم الحوامدية', 'Kism El_Wahat El_Bahriya': 'قسم الواحات البحرية', 'Kism El_Warraq': 'قسم الوراق', 'Markaz Abou El_Nomros': 'أبو النمرس', 'Markaz Atfih': 'أطفيح', 'Markaz El_Ayyat': 'العياط', 'Markaz El_Badresheen': 'البدرشين', 'Markaz El_Saf': 'الصف', 'Markaz Kerdasa': 'كرداسة', 'Markaz Monshaat El_Qanateer': 'منشأةالقناطر', 'Markaz Oseem': 'أوسيم'}
V = pd.read_parquet(S + '/base/egypte_villages_2017.parquet'); V = V[V.gouvernorat.isin(['Alexandria', 'Giza'])]; assert set(V.district) == set(VIL)
H = pd.read_parquet(S + '/base/egypte_lieux_1996.parquet'); H = H[H.gov.isin(L)]; H['c'] = H.district.map(cle).replace({cle('قسم علبدين'): cle('قسم عابدين'), cle('قسم طره'): cle('قسم طــره')})
from egy_lire import dbf
N, r = dbf(S + '/neuf/egy/zenodo1996/egy_sec.dbf'); code = {(x[7][:2], cle(x[5])): x[6][:4] for x in r}
T = []
for g, (fr, ar, tot, urb, rur, ech, noms) in L.items():
    assert len(set(noms)) == len(noms) and sum(D[n] for n in noms) == ech, fr
    for n in noms:
        ty = 'qism (district de ville)' if n.startswith('قسم') else 'markaz (district rural avec sa ville)' if n.startswith('مركز') else 'ville nouvelle' if n.startswith('مدينة') else 'partie de zone côtière'
        v = V[V.district.isin([k for k, a in VIL.items() if a in n])]; h = H[(H.gov == g) & (H.c == cle(n))]; est = D[n] / ech * tot; vp = int(v['pop'].sum())
        T.append(dict(code_gouvernorat=g, gouvernorat=fr, gouvernorat_ar=ar, district_ar=net(n), nom_officiel_brut=n, type=ty, milieu='urbain' if not len(v) and ty[0] in 'qv' else 'mixte : ville et villages' if len(v) else 'inconnu', personnes_echantillon=D[n], population_2017_estimee=round(est, -2), villages_2017=len(v), population_villages_2017=vp, part_rurale_estimee=round(min(1, vp / est), 3), depasse=vp > est, code_1996=code.get((g, cle(n)), ''), population_1996=int(h['pop'].sum()) if len(h) else None, quartiers_1996=int((h.niveau == 'quartier').sum()) if len(h) else None))
T = pd.DataFrame(T); T.to_parquet(S + '/base/egypte_districts_2017.parquet')
# Marge : le taux d'échantillon varie d'un gouvernorat à l'autre. On mesure cette variation sur les gouvernorats dont le total officiel est connu.
O = dict(zip('القاهرة,الاسكند,بورسعيد,السويس,دمياط,الدقهلي,الشرقية,القليوب,كفر الش,الغربية,المنوفي,البحيرة,الاسماع,الجيزه,بنى سوي,الفيوم,المنيا,أسيوط,سوهاج,قنا,اسوان,الأقصــ,البحر ا,الوادى,مطـــــ,شمال سي,'.split(','), [9539673, 5163750, 749371, 728180, 1496765, 6492381, 7163824, 5627420, 3362185, 4999633, 4301601, 6171613, 1303993, 8632021, 3154100, 3596954, 5497095, 4383289, 4967409, 3164281, 1473975, 1250209, 359888, 241247, 425624, 450328, 102018])); assert sum(O.values()) == 94798827
F = dict(json.load(open(S + '/neuf/egy/capmas/ddi_freq.json'))['V2']); t = {k: F[k] / O[k] for k in O}; gros = [x for k, x in t.items() if O[k] > 1e6]
print('taux', round(sum(F.values()) / 94798827, 4), 'min', round(min(gros), 4), 'max', round(max(gros), 4), '| écart-type relatif', round(st.pstdev(gros) / st.mean(gros), 3), 'gouvernorats', len(gros)); print({k: round(x, 4) for k, x in t.items()})
print(T.groupby(['gouvernorat', 'type']).agg(n=('type', 'size'), est=('population_2017_estimee', 'sum')).to_string()); print('villages > estimation', T[T.depasse][['district_ar', 'population_2017_estimee', 'population_villages_2017']].to_string())
print('Gizeh villages', V[V.gouvernorat == 'Giza']['pop'].sum(), 'officiel rural 3357145 | Alexandrie', V[V.gouvernorat == 'Alexandria']['pop'].sum(), 'officiel 68293'); q = H[H.niveau == 'quartier']; print('taille médiane district 2017', T.groupby('gouvernorat').population_2017_estimee.median().to_dict(), '| quartier 1996', q.groupby('gov')['pop'].median().to_dict(), len(q)); print('codes', (T.code_1996 != '').sum(), 'pop 1996', T.population_1996.notna().sum(), 'sur', len(T)); print(T[T.district_ar == 'قسم أول السلام'][['population_2017_estimee']])
C = [('Code gouvernorat', 'code_gouvernorat', 12), ('Gouvernorat', 'gouvernorat', 13), ('Gouvernorat (arabe)', 'gouvernorat_ar', 14), ('District (arabe, CAPMAS)', 'district_ar', 38), ('Type', 'type', 34), ('Milieu', 'milieu', 24), ("Personnes dans l'échantillon 2017 (mesuré)", 'personnes_echantillon', 20), ('Population 2017 (ESTIMÉE)', 'population_2017_estimee', 18), ('Nombre de villages 2017', 'villages_2017', 13), ('Habitants des villages 2017 (mesuré)', 'population_villages_2017', 20), ('Part rurale (estimée)', 'part_rurale_estimee', 13), ('Code du district en 1996', 'code_1996', 14), ('Population 1996, même nom', 'population_1996', 17), ('Quartiers connus en 1996', 'quartiers_1996', 14)]
W = Workbook(); w = W.active; w.title = 'Districts 2017'; w.append([c[0] for c in C])
for x in T.to_dict('records'): w.append([None if x[c[1]] != x[c[1]] or x[c[1]] == '' else x[c[1]] for c in C])
z = W.create_sheet('Contrôles'); z.append(['Gouvernorat', 'Districts dans la liste du CAPMAS', "Personnes dans l'échantillon", 'Total officiel de l\'échantillon', 'Population officielle 2017', 'dont urbaine', 'dont rurale', 'Somme des estimations'])
for g, (fr, ar, tot, urb, rur, ech, noms) in L.items(): i = [k + 2 for k in range(len(T)) if T.code_gouvernorat[k] == g]; a, b = min(i), max(i); z.append([fr, len(noms), f"=SUM('Districts 2017'!G{a}:G{b})", ech, tot, urb, rur, f"=SUM('Districts 2017'!H{a}:H{b})"])
n = W.create_sheet('À lire')
for x in ["La population 2017 par district est une ESTIMATION, pas le chiffre du recensement.", "Calcul : population officielle du gouvernorat x part du district dans l'échantillon du CAPMAS (7,9 millions de personnes).", "Marge : le taux de l'échantillon va de 8,0 % à 8,8 % selon les grands gouvernorats. À l'intérieur d'un gouvernorat, l'écart n'est pas connu : compter environ plus ou moins 10 % par district.", "Les noms arabes, les types et les effectifs de l'échantillon viennent du catalogue officiel du CAPMAS.", "Les codes de district sont ceux de 1996 : le CAPMAS ne publie pas les codes 2017 à côté des noms. Case vide = district créé ou renommé depuis.", "Population 1996 : même nom, mais les limites ont pu changer. Ne pas calculer une évolution avec.", "Sources : metadata.capmas.gov.eg (catalogue 1723), résultats finaux 2017 (tableau 1-1), zenodo.org/records/23269874 (villages 2017), zenodo.org/records/13789329 (1996)."]: n.append([x])
n.column_dimensions['A'].width = 130
for s_, wd in ((w, [c[2] for c in C]), (z, [14, 20, 20, 20, 20, 14, 14, 20])):
    for k, x in enumerate(wd): s_.column_dimensions[get_column_letter(k + 1)].width = x
    for c in s_[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='0E3D7E'); c.alignment = Alignment(wrap_text=True, vertical='center')
    s_.freeze_panes = 'A2'
    for row in s_.iter_rows(min_row=2):
        for c in row:
            if isinstance(c.value, (int, float)) or str(c.value).startswith('='): c.number_format = '0%' if s_ is w and c.column == 11 else '#,##0'
w.auto_filter.ref = w.dimensions; W.save(OUT)
