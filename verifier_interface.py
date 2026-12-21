"""Exécute app.py avec les widgets Streamlit réels et une pièce jointe fictive."""
from pathlib import Path
import os
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
# Le composant de dépôt de fichier est le seul remplacé, pour injecter un CSV sans navigateur.
script="""
from pathlib import Path
from unittest.mock import patch
import io,streamlit as st
def upload(*a,**kw):
    if kw.get('key')!='principal':return None
    f=io.BytesIO(Path('exemples/Qualite_scrap.csv').read_bytes())
    f.name='Qualite_scrap.csv'
    return f
with patch.object(st,'file_uploader',upload):
    exec(compile(Path('app.py').read_text(encoding='utf-8'),'app.py','exec'),globals())
"""
if __name__=='__main__':
    at=AppTest.from_string(script,default_timeout=60)
    def verify():
        at.run()
        if at.exception or at.error:
            raise RuntimeError([e.value for e in [*at.exception,*at.error]])
    verify()
    at.radio(key='route_v4').set_value('Comparer A · B · C')
    verify()
    assert at.selectbox(key='case_inspection').value=='Données importées'
    at.checkbox(key='case_confirm').check()
    verify()
    at.button(key='case_launch').click()
    verify()
    assert at.session_state['case_B']['etape_2']
    assert 'enquete' not in at.session_state
    print('OK - Lecture, onglets, analyse et independance du coach.')
