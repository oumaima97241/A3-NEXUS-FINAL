import json
import unittest
from unittest.mock import patch
from core.expertise import *
from report import export_pdf
from io import BytesIO
import pdfplumber

class Expertise(unittest.TestCase):
    def setUp(self):
        self.c=cadre('Rebuts assemblage','scrap',0.42,0.15,'Ligne E-K9')
    def test_isolation(self):
        self.assertEqual(suivant(self.c,[],CLES[0]),suivant(dict(self.c,pareto='secret',fiche_A='x',conclusion_B='y'),[],CLES[0]))
        self.assertIn('64,29',gap(self.c))
    def test_adaptation(self):
        q=suivant(self.c,[],CLES[0])
        a=enregistrer(q,'Tube ovalisé après montage',STATUSES[0])
        b=enregistrer(q,'Rupture visible au démoulage',STATUSES[0])
        self.assertIn('cote',suivant(self.c,[a],CLES[0])['question'])
        self.assertIn('rupture',suivant(self.c,[b],CLES[0])['question'])
        self.assertNotIn('empreintes',synthese(self.c,[a])['etape_4'])
    def test_ignorance(self):
        q=suivant(self.c,[],CLES[0])
        a=enregistrer(q,'Je ne sais pas',STATUSES[0])
        self.assertEqual(a['statut'],'À vérifier')
        self.assertIn('recueillir',suivant(self.c,[a],CLES[0])['question'])
        with self.assertRaises(ValueError):enregistrer(q,'4 mm',STATUSES[1])
    def test_4_domaines(self):
        for k in DOMAINS:
            c=cadre('Essai',k,40,30 if k in ('maintenance','scrap') else 60,'Zone 2')
            log=[]
            for step in CLES:
                for _ in range(12):
                    q=suivant(c,log,step)
                    if q is None:break
                    log.append(enregistrer(q,'A vérifier',STATUSES[3]))
                else:self.fail('Relances infinies')
            self.assertEqual(set(CLES),set(synthese(c,log)))
    def test_api_sans_documents(self):
        q=suivant(self.c,[],CLES[0])
        with patch('core.expertise.appeler_llm',return_value='{"piste":"a ou b","controle":"test","question":"Quel lot ?"}') as model:
            approfondir({},dict(self.c,fiche_A='secret_a',pareto='secret_b'),[],q)
            self.assertNotIn('secret_',model.call_args.args[2])
    def test_pdf_independant(self):
        c=self.c
        # Des entrées externes accidentelles doivent rester sans effet.
        out=export_pdf('C',c['probleme'],synthese(c,[]),'donnees','donnees',.15,['INDICE_CONFIDENTIEL'],meta=diagnostic(c,[]))
        with pdfplumber.open(BytesIO(out)) as doc:
            txt=' '.join(p.extract_text() for p in doc.pages)
            self.assertNotIn('INDICE_CONFIDENTIEL',txt)
            self.assertNotIn('Pareto historique',txt)
            self.assertIn('64,29',txt)
            self.assertTrue(all(p.width>p.height for p in doc.pages))
    def test_controle_physique(self):
        for a,b,fragment in [(10,10.3,'intermédiaire'),(10.2,10.3,'amont'),(10,10.1,'autre critère'),(9,10,'instrument')]:
            log=[]
            ajouter_cote(log,comparaison_cote(9.9,10.1,a,b,'Cote X, plan témoin, pièce fictive'))
            self.assertIn(fragment,suivant(self.c,log,'etape_2')['question'])
            self.assertIn('mm',synthese(self.c,log)['etape_2'])
        with self.assertRaises(ValueError):comparaison_cote(10,9,10,10,'Source')
        with self.assertRaises(ValueError):comparaison_cote(9,10,10,10,'')
