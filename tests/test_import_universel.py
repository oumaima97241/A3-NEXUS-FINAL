import unittest
from core.lecture_universelle import charger_fichier
from core.analyse_flexible import detecter, options_tables, analyser


class TestMoteurUniversel(unittest.TestCase):
    def test_csv_scrap_et_pareto(self):
        csv=("Type de défaut;Taux de scrap (%)\n"
             "Shape/Form Defect;0,24%\nBroken Defect;0,10%\n"
             "Assembly Defect;0,07%\n").encode('utf-8')
        raw,display,info=charger_fichier(csv,'data.csv')
        domain=detecter(raw,'data.csv')
        self.assertEqual(domain['type'],'scrap')
        self.assertEqual(info['format'],'.csv')
        m,d,B,w,meta=analyser(raw,domain,'Qualité',target=0.15)
        self.assertEqual(len(d),3)
        self.assertAlmostEqual(float(d.iloc[0]['Valeur']),0.24)
        self.assertIn('0.15',B['etape_3'])

    def test_csv_maintenance_et_mttr(self):
        data=("Panne;Durée (minutes);Nombre de pannes\n"
              "Roulement;120;5\nCapteur;80;4\nReglage;30;2\n").encode('utf-8')
        raw,_,_=charger_fichier(data,'machine.csv')
        domain=detecter(raw,'machine.csv')
        self.assertEqual(domain['type'],'maintenance')
        m,d,B,w,meta=analyser(raw,domain,'Maintenance',target=30)
        self.assertAlmostEqual(float(m['Arrêts (min)'].sum()/m.Pannes.sum()),230/11)
        self.assertIn('11 pannes',B['etape_2'])

    def test_historique_sans_table_pas_de_faux_ml(self):
        raw={'Étape 1':{'A1':'Description du problème sans données exploitables'}}
        domain=detecter(raw,'fiche_maintenance.xlsx')
        self.assertEqual(domain['type'],'maintenance')
        with self.assertRaises(ValueError):
            analyser(raw,domain,'Projet sans tableau',target=30)

    def test_json_tabulaire(self):
        raw,disp,meta=charger_fichier(b'[{' + b'"Type de defaut":"A","Taux de scrap (%)":"0,2%"},{"Type de defaut":"B","Taux de scrap (%)":"0,1%"}]','a.json')
        self.assertEqual(meta['format'],'.json')
        self.assertEqual(len(options_tables(raw,'scrap')),1)


if __name__=='__main__':
    unittest.main()
