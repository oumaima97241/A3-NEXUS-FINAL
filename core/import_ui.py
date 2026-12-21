"""Interface d'import. Les documents en mémoire restent propres à la session."""
import hashlib
import pandas as pd
import streamlit as st
from core.lecture_universelle import FORMATS, charger_fichier, verifier_archive, lire_membre
from core.analyse_flexible import byrow, from_col, manuel


def ouvrir():
    st.subheader('01 · Choisir la fiche historique')
    st.caption('A3 NEXUS 3.0  •  Excel, OpenDocument, CSV, JSON, Word, PDF, PowerPoint, HTML, texte, image ou ZIP. Limite de 40 Mo par fichier.')
    up=st.file_uploader('Fiche ou tableau de départ',type=[*FORMATS,'zip'],key='principal')
    if not up:
        st.info('Importez un fichier ou essayez un des deux exemples du dossier exemples.')
        st.stop()
    data,name=up.getvalue(),up.name
    if name.lower().endswith('.zip'):
        choices=verifier_archive(data)
        if not choices: raise ValueError('Aucun document compatible dans cette archive.')
        name=st.selectbox('Fichier à ouvrir dans le ZIP',choices)
        data=lire_membre(data,name)
    with st.expander('Ajouter des mesures à la fiche • facultatif'):
        other=st.file_uploader('Tableau complémentaire',type=['xlsx','xlsm','xls','xlsb','ods','csv','tsv','json','jsonl','txt'],key='appoint')
        pasted=st.text_area('Ou collez ici un tableau copié depuis Excel',placeholder='Défaut ; Taux de scrap (%)\nRayure ; 0,25 %\nCasse ; 0,10 %',key='collage')
    if other and pasted.strip(): raise ValueError('Conservez soit le tableau collé, soit le fichier complémentaire.')
    extra=other.getvalue() if other else pasted.encode() if pasted.strip() else None
    extname=other.name if other else 'Mesures.csv'
    sig=(name,hashlib.sha256(data).hexdigest(),extname,hashlib.sha256(extra or b'').hexdigest())
    key=hashlib.sha256(repr(sig).encode()).hexdigest()
    if st.session_state.get('loaded_key')!=key:
        with st.spinner('Lecture des cellules et des tableaux…'):
            raw,disp,meta=charger_fichier(data,name)
            if extra is not None:
                r,d,m=charger_fichier(extra,extname)
                if not m['tabulaire']: raise ValueError('Le complément ne contient pas de colonnes séparées.')
                for k in r:
                    title='Mesures • '+k
                    while title in raw: title+=' +'
                    raw[title]=r[k]; disp[title]=d[k]
                meta['tabulaire']=True
                meta['attention']='Mesures supplémentaires chargées. Contrôlez leur périmètre et leurs unités.'
            st.session_state['loaded_content']=(raw,disp,meta)
            st.session_state['loaded_key']=key
    return (name,key,*st.session_state['loaded_content'])


def choisir(raw,disp,kind,candidates):
    options=list(dict.fromkeys(c['onglet'] for c in candidates if kind!='maintenance' or c['tag']=='min'))
    available=[k for k,v in raw.items() if v]
    if kind=='indetermine':
        st.info('Choisissez le type de problème dans la liste pour analyser les mesures.')
        return None,[],None
    if options:
        manual=st.checkbox('Choisir moi-même les colonnes et les lignes',key='case_manual')
    else:
        manual=True
        st.info('Aucun tableau standard détecté. Sélectionnez les colonnes ci-dessous ou ajoutez des mesures.')
    source=st.selectbox('Tableau à analyser',available if manual else options,key='case_source_'+str(manual))
    if not manual:
        found=[c for c in candidates if c['onglet']==source and (kind!='maintenance' or c['tag']=='min')]
        return source,found,None
    data=byrow(raw[source]); cols=sorted({c for row in data.values() for c in row})
    demo=byrow(disp[source]); first=sorted(data)[:20]
    st.dataframe(pd.DataFrame([{ 'Ligne':i, **{from_col(c):demo[i].get(c,'') for c in cols[:40]}} for i in first]),hide_index=True)
    if len(cols)<(3 if kind=='maintenance' else 2):
        st.warning('Colonnes insuffisantes. Ajoutez un tableau via « Ajouter des mesures » en haut de la page.')
        return source,[],None
    prefix='case_col_'+kind+source
    left,right=st.columns(2)
    start=left.number_input('Première ligne de données',min_value=1,max_value=max(data),value=min(min(data)+1,max(data)),key=prefix+'_start')
    end=right.number_input('Dernière ligne de données',min_value=1,max_value=max(data),value=max(data),key=prefix+'_end')
    def title(c):
        return from_col(c)+' · '+str(demo.get(start-1,{}).get(c,demo.get(start,{}).get(c,'')))[:55]
    label=left.selectbox('Libellé ou référence',cols,format_func=title,key=prefix+'_a')
    val=right.selectbox('Durée totale en minutes' if kind=='maintenance' else 'Valeur mesurée',cols,index=1,format_func=title,key=prefix+'_b')
    count=None; factor=1.
    if kind=='maintenance':
        count=st.selectbox('Nombre de pannes',cols,index=2,format_func=title,key=prefix+'_c')
        tag='min'
    else:
        scale=st.selectbox('Unité de la mesure',['Pourcentage déjà affiché (0,15 signifie 0,15 %)','Fraction brute (0,0015 signifie 0,15 %)', 'Nombre de défauts' if kind=='scrap' else 'Pertes en pièces'],key=prefix+'_scale')
        factor=100. if scale.startswith('Fraction') else 1.
        tag='pct' if scale.startswith(('Pourcentage','Fraction')) else ('count' if kind=='scrap' else 'pieces')
        if factor==100 and any('%' in str(row.get(val,'')) for i,row in data.items() if start<=i<=end):
            st.warning('Pourcentage déjà formaté. Utilisez la première option.')
            return source,[],None
    try:
        tables,skipped=manuel(raw[source],source,start,end,label,val,tag,count,factor)
        if skipped: st.warning(f'{skipped} ligne(s) écartée(s) dans la plage. Vérifiez les totaux et valeurs manquantes.')
        return source,tables,tables
    except ValueError as exc:
        st.warning(str(exc))
        return source,[],None
