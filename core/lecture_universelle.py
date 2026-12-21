"""Import local. Aucune macro, formule ou liaison externe n'est exécutée."""
import csv
import io
import json
import os
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from core.fiche_classique import formater

IMAGES = ('png', 'jpg', 'jpeg', 'webp', 'tif', 'tiff', 'bmp')
FORMATS = ('xlsx','xlsm','xls','xlsb','ods','csv','tsv','txt','md','json','jsonl',
           'ndjson','docx','pptx','pdf','html','htm',*IMAGES)
ALLOWED = tuple('.'+x for x in FORMATS)
MAX_BYTES = 40*1024*1024
MAX_CELLS = 300000


def verifier_archive(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        entries = z.infolist()
        if len(entries)>4000 or sum(x.file_size for x in entries)>180*1024*1024:
            raise ValueError("Archive trop volumineuse. Isolez le document ou le tableau utile.")
        if any(x.flag_bits & 1 for x in entries):
            raise ValueError("Archive protégée. Fournissez une copie déverrouillée.")
        return [x.filename for x in entries if not x.is_dir() and
                Path(x.filename).suffix.lower() in ALLOWED and
                not Path(x.filename).name.startswith(('~$', '._')) and '__MACOSX' not in x.filename]


def lire_membre(data, name):
    if name not in verifier_archive(data):
        raise ValueError("Fichier absent du ZIP ou format non accepté.")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if z.getinfo(name).file_size > MAX_BYTES:
            raise ValueError('Ce document dépasse 40 Mo.')
        return z.read(name)


def _text(data):
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        return data.decode('utf-16')
    if b'\x00' in data[:200]:
        if data[1:200:2].count(0)>len(data[:200])//5: return data.decode('utf-16-le')
        if data[:200:2].count(0)>len(data[:200])//5: return data.decode('utf-16-be')
        raise ValueError('Contenu binaire. Vérifiez le format réel du fichier.')
    for enc in ('utf-8-sig','cp1252','latin-1'):
        try: return data.decode(enc)
        except UnicodeDecodeError: pass


def _delimited(text, ext):
    text=text.strip('\r\n')
    first,_,rest=text.partition('\n')
    if re.match(r'(?i)^sep=.$', first.strip()):
        sep=first.strip()[-1]
        text=rest
    elif ext=='.tsv': sep='\t'
    elif ext=='.md':
        return [[line] for line in text.splitlines()]
    else:
        try: sep=csv.Sniffer().sniff(text[:8192],delimiters=';\t|,').delimiter
        except csv.Error:
            sep=next((d for d in ('\t',';','|',',') if d in first),None)
        if not sep or (ext=='.txt' and sep==',' and ',' not in first):
            return [[line] for line in text.splitlines()]
    return csv.reader(io.StringIO(text,newline=''),delimiter=sep)


def _ocr(image):
    exe=shutil.which('tesseract')
    if not exe:
        for base in ('ProgramFiles','LOCALAPPDATA'):
            if not os.getenv(base): continue
            path=Path(os.environ[base])/'Tesseract-OCR'/'tesseract.exe'
            if path.is_file(): exe=str(path); break
    if not exe:
        raise ValueError("Ce document nécessite Tesseract OCR. Installez-le (voir README), ou exportez le texte en PDF indexé ou CSV.")
    buf=io.BytesIO()
    image.convert('RGB').save(buf,'PNG')
    available=subprocess.check_output([exe,'--list-langs'],timeout=10).decode(errors='ignore').split()
    langs='+'.join(k for k in ('fra','eng','ara') if k in available)
    if not langs: raise ValueError('Installez une langue Tesseract (fra, eng ou ara).')
    run=subprocess.run([exe,'stdin','stdout','-l',langs,'--psm','6'],
                       input=buf.getvalue(),capture_output=True,timeout=45)
    if run.returncode: raise ValueError('Échec OCR. Essayez un scan mieux contrasté.')
    return run.stdout.decode('utf-8',errors='replace').strip()


def charger_fichier(data: bytes, filename: str):
    ext=Path(filename).suffix.lower()
    if not data: raise ValueError('Le fichier est vide.')
    if len(data)>MAX_BYTES: raise ValueError('Limite de 40 Mo par document. Séparez les feuilles ou les pages.')
    if ext not in ALLOWED: raise ValueError('Format non reconnu. Exportez en XLSX, CSV, DOCX ou PDF.')
    if ext in ('.xlsx','.xlsm','.xlsb','.ods','.pptx','.docx'):
        if not data.startswith(b'PK'):
            raise ValueError('Document protégé, endommagé ou extension incorrecte. Réenregistrez-le dans son logiciel d’origine.')
        verifier_archive(data)
    raw,display,notes={}, {}, []
    total=0
    def add(title, rows):
        nonlocal total
        r,d={},{}
        for i,row in enumerate(rows,1):
            if i>300000: raise ValueError('Trop de lignes. Isolez le tableau utile.')
            for j,value in enumerate(row,1):
                if value is None or not str(value).strip(): continue
                total+=1
                if total>MAX_CELLS or j>16384: raise ValueError('Table trop grande. Limitez le nombre de colonnes ou de cellules.')
                pos=f'{get_column_letter(j)}{i}'
                r[pos]=value
                d[pos]=str(value)
        if r: raw[title],display[title]=r,d
    def lines(title,txt):
        add(title,([x.strip()] for x in txt.splitlines() if x.strip()))
    stream=io.BytesIO(data)
    if ext in ('.xlsx','.xlsm'):
        wb=load_workbook(stream,read_only=True,data_only=True,keep_links=False)
        errors=0
        try:
            for ws in wb.worksheets:
                # Éviter les dimensions artificielles de feuilles formatées jusqu'à XFD.
                ws.reset_dimensions()
                r,d={},{}
                for row in ws.iter_rows():
                    for c in row:
                        if c.value is None or (isinstance(c.value,str) and not c.value.strip()): continue
                        if c.data_type=='e':
                            errors+=1
                            continue
                        total+=1
                        if total>MAX_CELLS: raise ValueError('Classeur trop grand. Isolez les feuilles utiles.')
                        v=c.value
                        # Conserver les unités dans les valeurs lues par le moteur.
                        if isinstance(v,(float,int)) and '%' in c.number_format:
                            v=f'{v*100:.12g}%'
                        r[c.coordinate]=v
                        d[c.coordinate]=formater(c.value,c.number_format)
                raw[ws.title],display[ws.title]=r,d
        finally: wb.close()
        notes.append('Valeurs enregistrées dans Excel. Si des formules manquent, recalculez et enregistrez le classeur dans Excel. Dessins et macros exclus.')
        if errors: notes.append(f'{errors} cellules en erreur ignorées.')
    elif ext=='.xls':
        import xlrd
        book=xlrd.open_workbook(file_contents=data,on_demand=True,formatting_info=True)
        try:
            for sheet in book.sheets():
                def convert(c):
                    if c.ctype==xlrd.XL_CELL_ERROR: return None
                    if c.ctype==xlrd.XL_CELL_DATE: return xlrd.xldate_as_datetime(c.value,book.datemode)
                    if c.ctype==xlrd.XL_CELL_NUMBER:
                        fmt=book.format_map.get(book.xf_list[c.xf_index].format_key)
                        if fmt and '%' in fmt.format_str: return f'{c.value*100:.12g}%'
                    return c.value
                add(sheet.name,([convert(c) for c in sheet.row(i)] for i in range(sheet.nrows)))
        finally: book.release_resources()
    elif ext in ('.ods','.xlsb'):
        from python_calamine import CalamineWorkbook
        with CalamineWorkbook.from_filelike(stream) as wb:
            for name in wb.sheet_names:
                sheet=wb.get_sheet_by_name(name)
                if sheet.height*sheet.width>1000000: raise ValueError('Réduisez la plage de données.')
                add(name,sheet.to_python(skip_empty_area=False))
        notes.append('Vérifiez les dates et l’échelle des pourcentages dans l’aperçu.')
    elif ext in ('.csv','.tsv','.txt','.md'):
        add('Données importées',_delimited(_text(data),ext))
    elif ext in ('.json','.jsonl','.ndjson'):
        txt=_text(data)
        obj=json.loads(txt) if ext=='.json' else [json.loads(s) for s in txt.splitlines() if s.strip()]
        if isinstance(obj,dict) and 'dialogue' in obj:
            raise ValueError('Restaurez cette sauvegarde dans IA coach après avoir chargé la fiche source.')
        tables=([(k,v) for k,v in obj.items() if isinstance(v,list)] if isinstance(obj,dict) else [('Données importées',obj)])
        if isinstance(obj,dict) and obj and all(isinstance(v,list) and all(not isinstance(x,(list,dict)) for x in v) for v in obj.values()):
            from itertools import zip_longest
            add('Données importées',[list(obj),*zip_longest(*obj.values())])
        else:
            for k,v in tables:
                if not isinstance(v,list) or not v: continue
                if all(isinstance(item,dict) for item in v):
                    keys=list(dict.fromkeys(key for item in v for key in item))
                    if len(keys)*len(v)>2000000: raise ValueError('Trop de colonnes JSON distinctes.')
                    add(k,[keys]+[[item.get(key) for key in keys] for item in v])
                elif all(isinstance(item,list) for item in v): add(k,v)
            if not raw and obj: lines('Document JSON',json.dumps(obj,indent=2,ensure_ascii=False))
    elif ext=='.docx':
        from docx import Document
        doc=Document(stream)
        add('Document Word',([p.text] for p in doc.paragraphs))
        for i,t in enumerate(doc.tables,1): add(f'Tableau Word {i}',([c.text for c in row.cells] for row in t.rows))
    elif ext=='.pptx':
        from pptx import Presentation
        for i,slide in enumerate(Presentation(stream).slides,1):
            add(f'Diapositive {i}',([s.text] for s in slide.shapes if s.has_text_frame))
            for j,s in enumerate(slide.shapes,1):
                if s.has_table: add(f'Tableau {i}.{j}',([c.text for c in row.cells] for row in s.table.rows))
    elif ext in ('.html','.htm'):
        from lxml import html
        root=html.fromstring(_text(data),parser=html.HTMLParser(no_network=True))
        for t in root.xpath('//script|//style'): t.drop_tree()
        for i,t in enumerate(root.xpath('//table'),1):
            add(f'Tableau HTML {i}',([c.text_content().strip() for c in row.xpath('./td|./th')] for row in t.xpath('.//tr')))
        if not raw: lines('Texte HTML',root.text_content())
    elif ext=='.pdf':
        import pdfplumber
        with pdfplumber.open(stream) as book:
            if len(book.pages)>100: raise ValueError('Limitez le PDF à 100 pages par import.')
            scans=0
            for i,page in enumerate(book.pages,1):
                txt=page.extract_text() or ''
                if txt.strip():
                    lines(f'Page {i}',txt)
                    try: tables=page.extract_tables()
                    except Exception: tables=[]; notes.append(f'Tableaux non reconnus page {i}.')
                    for j,t in enumerate(tables,1): add(f'Tableau page {i}.{j}',t)
                else:
                    scans+=1
                    if scans>10: raise ValueError('Séparez le document en lots de 10 pages scannées.')
                    try:
                        dpi=min(180,int(2600*72/max(page.width,page.height)))
                        if dpi<10: raise ValueError('Dimensions de page excessives.')
                        txt=_ocr(page.to_image(resolution=dpi).original)
                        lines(f'OCR page {i}',txt)
                    except Exception as exc: notes.append(f'Page {i} illisible. {exc}')
                page.close()
            if scans: notes.append('OCR sur pages sans texte. Vérifiez chaque nombre.')
    elif ext[1:] in IMAGES:
        from PIL import Image, ImageOps, ImageSequence
        with Image.open(stream) as source:
            for i,page in enumerate(ImageSequence.Iterator(source),1):
                if i>10 or page.width*page.height>24000000: raise ValueError('Limitez à 10 images de 24 mégapixels chacune.')
                im=ImageOps.exif_transpose(page)
                im.thumbnail((3200,3200))
                lines(f'OCR {i}',_ocr(im))
        notes.append('OCR automatique. Vérifiez chiffres et décimales avant toute analyse.')
    if not any(raw.values()):
        raise ValueError(' '.join(notes)+' Aucun contenu lisible. Vérifiez les cellules, le contraste ou le mot de passe.')
    tab=any(any(not re.match(r'^A[0-9]+$',addr) for addr in sheet) for sheet in raw.values())
    if not tab: notes.append('Texte de référence uniquement. Ajoutez un tableau de mesures pour les calculs B. Le coach C fonctionne sans fiche.')
    if len(raw)>100: raise ValueError('Plus de 100 blocs. Isolez les feuilles ou les pages nécessaires.')
    return raw,display,{'format':ext,'tabulaire':tab,'attention':' '.join(notes) or 'Contrôlez les unités et les lignes détectées avant de confirmer.'}
