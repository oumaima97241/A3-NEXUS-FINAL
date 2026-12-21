import io
import json
import shutil
import unittest
import zipfile
from openpyxl import Workbook
from core.lecture_universelle import charger_fichier, verifier_archive, lire_membre
from core.analyse_flexible import analyser, detecter, manuel
from core.terrain import context, adaptive_question
from report import export_pdf
from docx import Document
from pptx import Presentation
from reportlab.pdfgen import canvas
from PIL import Image, ImageFont, ImageDraw

ROWS=[['Type de défaut','Taux de scrap (%)'],['Rayure','0,24%'],['Casse','0,10%']]

class Verification(unittest.TestCase):
    def analyse(self,content,name):
        raw,disp,m=charger_fichier(content,name)
        self.assertTrue(m['tabulaire'])
        self.assertEqual(list(raw),list(disp))
        domain=detecter(raw,name)
        self.assertEqual(domain['type'],'scrap')
        a,d,b,notes,meta=analyser(raw,domain,'Qualité',0.15)
        self.assertAlmostEqual(float(d.iloc[0]['Valeur']),0.24)
        return domain
    def test_pourcentages_ek9(self):
        w=Workbook(); sh=w.active;sh.title='Target Setting Scrap Rate'
        for row,label,val in [(5,'Situation Actuelle',.0042),(9,'Target',.0015)]:
            sh['B'+str(row)]=label;sh['C'+str(row)]=val;sh['C'+str(row)].number_format='0.00%'
        ws=w.create_sheet('STEP2 - Pareto 178140 S23')
        ws.append(ROWS[0]);ws.append(['Rayure',.0024]);ws.append(['Casse',.001])
        ws['B2'].number_format=ws['B3'].number_format='0.0000%'
        f=io.BytesIO();w.save(f)
        dom=self.analyse(f.getvalue(),'historique.xlsx')
        self.assertAlmostEqual(dom['initial'],0.42)
        self.assertAlmostEqual(dom['objectif'],0.15)
    def test_csv_anciens_encodages(self):
        for enc in ('cp1252','utf-8-sig','utf-16'):
            for sep in (';','|','\t',','):
                txt='\n'.join(sep.join('"'+c+'"' for c in row) for row in ROWS)
                self.analyse(txt.encode(enc),'test.tsv' if sep=='\t' else 'test.csv')
    def test_jsonl(self):
        data='\n'.join(json.dumps(dict(zip(ROWS[0],row))) for row in ROWS[1:])
        self.analyse(data.encode(),'test.jsonl')
    def test_html(self):
        data='<table>'+''.join('<tr>'+''.join('<td>'+c+'</td>' for c in row)+'</tr>' for row in ROWS)+'</table>'
        self.analyse(data.encode(),'test.html')
    def test_zip(self):
        f=io.BytesIO()
        with zipfile.ZipFile(f,'w') as z:
            z.writestr('projet/fiche.csv','\n'.join(';'.join(row) for row in ROWS));z.writestr('script.exe','')
        data=f.getvalue()
        self.assertEqual(verifier_archive(data),['projet/fiche.csv'])
        self.analyse(lire_membre(data,'projet/fiche.csv'),'fiche.csv')
    def test_word_ppt(self):
        doc=Document();doc.add_paragraph('Essai')
        slide=Presentation();page=slide.slides.add_slide(slide.slide_layouts[6])
        for file,table,ext in ((doc,doc.add_table(rows=3,cols=2),'docx'),(slide,page.shapes.add_table(3,2,1000,1000,5000000,3000000).table,'pptx')):
            for i,row in enumerate(ROWS):
                for j,val in enumerate(row):table.cell(i,j).text=val
            data=io.BytesIO();file.save(data)
            self.analyse(data.getvalue(),'test.'+ext)
    def test_pdf_table(self):
        f=io.BytesIO();c=canvas.Canvas(f);c.grid([40,180,350],[580,620,660,700])
        for i,row in enumerate(ROWS):
            for j,v in enumerate(row):c.drawString(45+j*140,680-i*40,v)
        c.save()
        self.analyse(f.getvalue(),'test.pdf')
    @unittest.skipUnless(shutil.which('tesseract'),'Tesseract facultatif')
    def test_ocr_image_et_pdf(self):
        from reportlab.lib.utils import ImageReader
        im=Image.new('RGB',(880,150),'white')
        ImageDraw.Draw(im).text((25,30),'Production 2026',font=ImageFont.load_default(size=60),fill='black')
        b=io.BytesIO();im.save(b,'PNG')
        p=io.BytesIO();c=canvas.Canvas(p);c.drawImage(ImageReader(im),10,400,width=550,height=95);c.save()
        for f,ext in [(b,'.png'),(p,'.pdf')]:
            r,_,m=charger_fichier(f.getvalue(),'test'+ext)
            self.assertIn('2026',str(r))
            self.assertFalse(m['tabulaire'])
    def test_manuel(self):
        raw,_,_=charger_fichier('Quoi;Valeur;Fréquence\nA;250;5\nB;50;1\nTotal;300;6'.encode(),'table.csv')
        name=next(iter(raw))
        tab,ignored=manuel(raw[name],name,2,4,1,2,'min',3)
        self.assertEqual(ignored,1)
        m,d,b,w,meta=analyser(raw,detecter(raw,'maintenance'),"Exemple",20,name,tables=tab)
        self.assertEqual(meta['valeur_initiale_calculee'],50)
        ctx=context('Exemple',m,d,20,w,name,name)
        self.assertIn('question',adaptive_question(None,'etape_1',ctx,[],[]))
        for k in 'ABC':
            data=export_pdf(k,'Test',b,m,d,20,w,meta=meta)
            self.assertTrue(data.startswith(b'%PDF'))
    def test_vide_ou_corrompu(self):
        for v,name in [(b'','a.xlsx'),(b'abc','a.xlsx'),(b'[]','a.json'),(b'  ','a.txt'),(b'x','a.exe')]:
            with self.assertRaises(ValueError):charger_fichier(v,name)
    def test_texte(self):
        for ext in ('md','txt'):
            r,d,m=charger_fichier('Observations\nLot 9'.encode(),'fiche.'+ext)
            self.assertFalse(m['tabulaire'])
            self.assertIn('Lot 9',str(d))
