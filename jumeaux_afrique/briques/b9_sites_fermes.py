"""Brique 9 : remet à jour les accès fermés après un nouveau test, puis fait le tableau des sites qui bloquent.
Usage : python3 b9_sites_fermes.py registre   (avant b8_registres.py)  |  python3 b9_sites_fermes.py tableau sortie.xlsx"""
import csv, os, sys
ici = os.path.dirname(os.path.abspath(__file__)); P = ici + '/b8_acces_a_demander.csv'; J = '27/12/2026'
RG, AR, CO, CE, DI, ME = "Règles du site : robots de Claude interdits", "Vérification contre les robots", "Le site ne répond pas à notre machine : connexion coupée", "Certificat de sécurité du site invalide : nous ne forçons pas", "Lien mort : le document n'est plus à cette adresse", "Site en panne"
M = "Une personne ouvre le lien et télécharge à la main"; E = "Réessayer, ou une personne essaie dans son navigateur"; A = "Demander un accord écrit, ou une personne télécharge les documents choisis"; N = "Demander la nouvelle adresse à l'institut"
U = 'Thèses et mémoires'; V = 'Études de quartiers et de logements'
L = [
('ETH', 'Banque mondiale, copie du recensement 2007', 'Volume du Tigré', 'Population et logement par kebele', 'village', 'https://microdata.worldbank.org/catalog/2747/download/39218', "Fichier abîmé à la source : le tableau du Tigré est vide", 'Banque mondiale et CSA', N),
('NER', 'Université de Princeton (arks.princeton.edu)', 'RENALOC 2012, répertoire des localités avec leur population', 'Population par village et quartier', 'village', 'https://dataspace.princeton.edu/handle/88435/dsp012227ms07n', "Adresse de téléchargement pas encore autorisée dans notre réseau", 'Princeton et INS Niger', 'Accepter la carte réseau, puis je télécharge'),
('LBY', 'Kontur (stockage Amazon)', 'Population par petites zones, Libye', 'Population par hexagone', 'quartier', 'https://data.humdata.org/dataset/kontur-boundaries', "Adresse de téléchargement pas encore autorisée dans notre réseau", 'Kontur', 'Accepter la carte réseau, puis je télécharge'),
('MRT', 'ANSADE, archives', 'Répertoire des localités habitées et monographie de Nouakchott', 'Population par localité', 'quartier', 'https://archivage.ansade.mr/index.php/catalog/26', CE, 'ANSADE', M),
('AFRIQUE', '4TU.ResearchData et TU Delft', 'African New Towns 1960-2018 (148 villes nouvelles), licence CC0', 'Nom, lieu, année, promoteurs', 'ville nouvelle', 'https://ndownloader.figshare.com/files/24069173', ME + " : le fichier répond « 504 ». L'autre copie, sur data.4tu.nl, est interdite aux robots", 'Rachel Keeton et Michelle Provoost, TU Delft', E),
('AFRIQUE', 'TU Delft, portail de recherche', 'Publications sur les villes nouvelles africaines', 'Rapports et annexes', 'ville nouvelle', 'https://research.tudelft.nl/', AR, 'TU Delft', M),
('COG', 'IRD, bibliothèque Horizon', 'Atlas de Brazzaville : population des quartiers 1961-1984', 'Population par quartier', 'quartier', 'https://horizon.documentation.ird.fr/exl-doc/pleins_textes/divers11-05/08433.pdf', "Accès réservé : l'IRD renvoie vers son réseau privé (VPN)", 'IRD', "Demander les deux PDF à l'IRD"),
('COG', 'IRD, bibliothèque Horizon', 'Étude démographique de Brazzaville 1974-1977', 'Population par quartier', 'quartier', 'https://horizon.documentation.ird.fr/exl-doc/pleins_textes/divers11-08/38260.pdf', "Accès réservé : l'IRD renvoie vers son réseau privé (VPN)", 'IRD', "Demander les deux PDF à l'IRD"),
('AFRIQUE', 'BEEP, bibliothèque de thèses (IRD)', U, V, 'quartier', 'https://beep.ird.fr/', ME + ' : page de maintenance', 'IRD', E),
('CAF', 'OCHA, HDX', 'Population infranationale de la Centrafrique, avec répertoire de lieux', 'Population par sous-préfecture', 'commune', 'https://data.humdata.org/dataset/cod-ps-caf', 'Réponse vide (« 202 »), probable vérification contre les robots', 'OCHA', M),
('CIV', 'ANStat', 'Répertoire des localités 2014 et 2021', 'Population par localité', 'quartier', 'https://www.anstat.ci', RG, 'ANStat', A),
('CIV', "INS, ancien site", 'Répertoires des localités et recensements', 'Population par localité', 'quartier', 'https://www.ins.ci/', CE, 'ANStat', M),
('BEN', 'INStaD', 'Recensement 2013, cahiers des villages et quartiers', 'Population par quartier', 'quartier', 'https://instad.bj', ME + ' : répond « 503 »', 'INStaD', E),
('BEN', 'INStaD, site du recensement 5', 'Recensement en cours', 'Population par quartier', 'quartier', 'https://rgph5.instad.bj/', CE, 'INStaD', E),
('TGO', 'Open Data for Africa, portail du Togo', 'Tableaux du recensement', 'Population et logement', 'préfecture', 'https://togo.opendataforafrica.org/', AR, 'INSEED et BAD', "Peu utile maintenant : le recensement est pris sur inseed.tg"),
('MLI', 'INSTAT', 'Répertoire des localités, recensement 5', 'Population par village et quartier', 'quartier', 'https://instat-mali.org/laravel-filemanager/files/shares/rgph/repvil-rgph5_rgph.pdf', DI, 'INSTAT Mali', N),
('GHA', 'GSS', '216 rapports de district, recensement 2010', 'Population des 20 plus grandes localités de chaque district', 'quartier', 'https://www2.statsghana.gov.gh/docfiles/2010_District_Report/Greater Accra/AMA.pdf', DI + " (renvoi vers l'accueil)", 'Ghana Statistical Service', N),
('GHA', 'GSS', 'Rapport de district 2010, Ashaiman', 'Population par localité', 'quartier', 'https://www2.statsghana.gov.gh/docfiles/2010_District_Report/Greater%20Accra/ASHAIMAN%20MUNICIPAL.pdf', DI + " (renvoi vers l'accueil)", 'Ghana Statistical Service', N),
('GHA', 'GSS', 'Rapport de district 2010, Tema', 'Population par localité', 'quartier', 'https://www2.statsghana.gov.gh/docfiles/2010_District_Report/Greater Accra/Tema Metro.pdf', DI + " (renvoi vers l'accueil)", 'Ghana Statistical Service', N),
('MWI', 'National Statistical Office', 'Recensement 2018, rapport de Blantyre', 'Population et logement par quartier', 'quartier', 'https://cms.nsomalawi.mw/api/download/305/2018-Census-District-Report-Blantyre-City.pdf', ME + ' : répond « 502 »', 'NSO Malawi', E),
('MWI', 'National Statistical Office', 'Recensement 2018, rapport de Lilongwe', 'Population et logement par quartier', 'quartier', 'https://cms.nsomalawi.mw/api/download/297/2018-Census-District-Report-Lilongwe-City.pdf', ME + ' : répond « 502 »', 'NSO Malawi', E),
('EGY', 'CAPMAS, institut de statistique', 'Recensement 2017 : population du Caire, d\'Alexandrie et de 9 autres gouvernorats', 'Population par quartier (à vérifier)', 'quartier', 'https://censusinfo.capmas.gov.eg/Metadata-ar-v4.2/index.php/catalog/1723/download/5585', "Lien mort : le nouveau site affiche « N/A », l'ancien ne répond pas à notre machine", 'CAPMAS, centre de service aux usagers', "Une personne essaie le lien, ou demande au CAPMAS les fichiers « population » par gouvernorat"),
('EGY', 'CEDEJ-CAPMAS', 'Carte interactive des recensements égyptiens', 'Population par quartier et village', 'quartier', 'https://www.cedejcapmas.org', CO, 'CEDEJ, Le Caire', E),
('EGY', '10 Tooba', 'Indicateur de privation du cadre bâti (BEDI)', 'Logement, eau, assainissement', 'gouvernorat', 'https://10tooba.org/bedi/en/homepage/', ME + ' : répond « 500 »', '10 Tooba', E),
('EGY', 'City Population', 'Population des districts égyptiens, 1996 à 2023', 'Population par district', 'district', 'https://www.citypopulation.de/en/egypt/admin/', RG, 'City Population', 'Une personne ouvre la page et envoie le tableau'),
('EGY', 'OCHA, HDX', 'Population infranationale de l\'Égypte', 'Population par district (à vérifier)', 'district', 'https://data.humdata.org/dataset/cod-ps-egy', 'Réponse vide (« 202 »), probable vérification contre les robots', 'OCHA', 'Une personne ouvre le lien et télécharge à la main'),
('SSD', 'National Bureau of Statistics', 'Tableaux du recensement 2008', 'Population par comté', 'comté', 'https://nbs.gov.ss/wp-content/uploads/2021/05/South-Sudan-Census-Tables.pdf', DI, 'NBS Soudan du Sud', N),
('TZA', 'NBS / OCGS', 'Recensement 2022, volume 1C, Zanzibar', 'Population par quartier (shehia)', 'quartier', 'https://sensa.nbs.go.tz/publication/volume1c.pdf', DI + ' (page vide)', 'NBS Tanzanie', N),
('KEN', 'State Department for Housing', 'Kenya Housing Projects', 'Nom, lieu, nombre de logements', 'opération', 'https://housingandurban.go.ke/projects', CO, 'State Department for Housing', E),
('KEN', 'KNBS', 'Site de l\'institut de statistique', 'Recensements et enquêtes', 'quartier', 'https://www.knbs.or.ke/', CE, 'KNBS', M),
('KEN', 'KNBS', 'Recensement 2019 par sub-location', 'Population et logement', 'quartier', 'https://census.ke/dataset/afd66c20-35db-45d5-b7f5-f43839efbe91', DI, 'KNBS', 'Demander le tableur du volume II au KNBS'),
('AFRIQUE', 'African Cities Research Consortium', 'Urban Reform Database', 'Réformes urbaines, villes, dates', 'ville', 'https://african-cities-database.org/urc-record-index/', CO, 'ACRC, Université de Manchester', E),
('SEN', 'CETUD, site annexe', 'Plans de réinstallation du bus rapide de Dakar (études 2017)', 'Ménages déplacés, enquêtes de quartier', 'quartier', 'https://dev-cetud.com/wp-content/uploads/2024/11/PAR_Projet_BRT_Dakar_Janv_2017.pdf', ME + ' : le réseau est autorisé, mais le site ne répond pas (« 502 »)', 'CETUD', E),
('GHA', 'Université du Ghana, Legon', U, V, 'quartier', 'https://ugspace.ug.edu.gh/', CO, 'Bibliothèque', E),
('KEN', 'Université Kenyatta', U, V, 'quartier', 'https://ir-library.ku.ac.ke/', CO, 'Bibliothèque', E),
('KEN', 'Université de Nairobi', U, V, 'quartier', 'https://erepository.uonbi.ac.ke/', CE, 'Bibliothèque', M),
('ZAF', 'Université de Stellenbosch', U, V, 'quartier', 'https://scholar.sun.ac.za/', CO, 'Bibliothèque', E),
('ZAF', 'Université Nelson Mandela', U, V, 'quartier', 'https://dspacecris-nc1.mandela.ac.za/', RG, 'Bibliothèque', A),
('ZAF', 'Université DUT, Durban', U, V, 'quartier', 'https://openscholar.dut.ac.za/', AR, 'Bibliothèque', M),
('NAM', 'Université de Namibie', U, V, 'quartier', 'https://repository.unam.edu.na/', CO, 'Bibliothèque', E),
('MDG', "Université d'Antananarivo", U, V, 'quartier', 'https://biblio.univ-antananarivo.mg/', ME + ' : répond « 502 »', 'Bibliothèque', E),
('TZA', 'Université ouverte de Tanzanie', U, V, 'quartier', 'https://repository.out.ac.tz/', CO, 'Bibliothèque', E),
('DZA', "Ministère de l'Habitat", 'Programmes de logement', 'Nom, lieu, nombre de logements', 'opération', 'https://www.mhuv.gov.dz/', CO, "Ministère de l'Habitat", E),
('ZMB', 'Ministère du Logement', 'Programmes de logement', 'Nom, lieu, nombre de logements', 'opération', 'https://www.mihud.gov.zm/', CO, 'Ministère', E),
('EGY', 'SHMFF', 'Logement social par ville nouvelle', 'Nom, lieu, nombre de logements', 'opération', 'https://www.shmff.gov.eg', CE + ' (expiré)', 'SHMFF', 'Demande écrite : aucune base publiée'),
('ZWE', 'Ministère du Logement', 'Programmes de logement', 'Nom, lieu, nombre de logements', 'opération', 'https://www.nationalhousing.gov.zw/', CE, 'Ministère', M),
('BWA', 'Botswana Housing Corporation', 'Opérations de logement', 'Nom, lieu, nombre de logements', 'opération', 'https://bhc.bw/', RG, 'BHC', A),
('GAB', 'SNI Gabon', 'Opérations de logement', 'Nom, lieu, nombre de logements', 'opération', 'https://www.sni-gabon.com/', 'Règles du site : robots interdits', 'SNI', A)]
if sys.argv[1] == 'registre':
    R = list(csv.reader(open(P), delimiter=';')); k = lambda u: u.strip().rstrip('/').lower().replace('%20', ' '); neuf = {k(x[5]) for x in L}
    T = [r for r in R[1:] if k(r[5]) not in neuf and not r[5].startswith('https://www.ine.st')]
    assert all(len(x) == 9 and not any(';' in c for c in x) for x in L)
    with open(P, 'w', newline='') as o: w = csv.writer(o, delimiter=';'); w.writerow(R[0]); w.writerows(sorted(T + [list(x) for x in L], key=lambda r: (r[0] != 'AFRIQUE', r[0])))
else:
    from openpyxl import Workbook; from openpyxl.styles import Font, PatternFill, Alignment
    def cas(m):
        m = m.lower()
        for c, w in (('6. Payant', ('payant',)), ('5. Compte à créer', ('compte',)), ('1. Interdit aux robots', ('règles', 'anti', 'contre les robots', 'pare-feu')), ('2. En panne ou ne répond pas', ('panne', 'ne répond pas', '503', "page d'état")), ('3. Lien mort', ('lien mort', '404')), ('4. Certificat invalide ou accès réservé', ('certificat', 'réservé'))):
            if any(x in m for x in w): return c
        return '7. Rien en ligne : demande écrite'
    R = list(csv.reader(open(ici + '/../registre_acces_restreints.csv'), delimiter=';'))[1:]; test = {x[5] for x in L}
    X = sorted([cas(r[6]), r[0], r[1], r[2], r[6], r[8], r[5], r[7]] for r in R)
    wb = Workbook(); ws = wb.active; ws.title = 'Sites qui bloquent'; ws.append(['Cas', 'Pays', 'Site', 'Ce qui manque', 'Pourquoi ça bloque', 'Quoi faire', 'Lien', 'Responsable'])
    for r in X:
        ws.append(r); c = ws.cell(ws.max_row, 7)
        if r[6].startswith('http'): c.hyperlink = r[6].replace(' ', '%20'); c.font = Font(color='1B64BE', underline='single')
    for c, w in zip('ABCDEFGH', (30, 10, 34, 52, 50, 50, 60, 34)): ws.column_dimensions[c].width = w
    for c in ws[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='0E3D7E')
    for row in ws.iter_rows(min_row=2):
        for c in row: c.alignment = Alignment(wrap_text=True, vertical='top')
    ws.freeze_panes = 'A2'; ws.auto_filter.ref = ws.dimensions; wb.save(sys.argv[2])
    import collections; print(len(X), sorted(collections.Counter(x[0] for x in X).items()))
    for x in X: print(x[0][:2], x[1], '|', x[2][:40], '|', x[4][:70])
