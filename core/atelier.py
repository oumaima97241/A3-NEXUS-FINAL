"""État de l'enquête terrain indépendant du chargement de A et de l'analyse B."""
import json
import streamlit as st
from core.a3 import CLES, SECTIONS, TITRES
from core.expertise import (STATUSES, DOMAINS, cadre, scope, gap, profil, PROFILES,
                            suivant, enregistrer, synthese, diagnostic, approfondir)
from core.expertise import ajouter_cote, comparaison_cote, relever_cote
from core.llm import OPENAI
from causal import coach_diagrams
from report import export_pdf


def lire_session(data):
    if len(data)>2500000: raise ValueError('Sauvegarde trop grande.')
    obj=json.loads(data)
    if obj.get('version')!='C4': raise ValueError('Sélectionnez une sauvegarde du coach indépendant V4.')
    c=scope(obj['cadre'])
    log=[]
    if not isinstance(obj['dialogue'],list) or len(obj['dialogue'])>150: raise ValueError('Dialogue invalide.')
    for e in obj['dialogue']:
        q={k:e[k] for k in ('etape','question_banque','titre','question','motif','profil')}
        if not all(isinstance(x,str) for x in q.values()) or q['etape'] not in CLES: raise ValueError('Étape non reconnue.')
        if 'cote' in e:
            ajouter_cote(log,comparaison_cote(*e['cote']['valeurs'],e['cote']['source']))
            continue
        if e.get('mode')=='API': q['mode']='API'
        log.append(enregistrer(q,e['reponse'],e['statut'],e.get('source','')))
    return {'version':'C4','cadre':c,'dialogue':log,'validees':[k for k in CLES if k in obj.get('validees',[]) and suivant(c,log,k) is None]}


def fiche(session):
    c,log=session['cadre'],session['dialogue']
    sections=synthese(c,log)
    if not set(CLES[:7]).issubset(session['validees']):
        sections['etape_1']='BROUILLON · Revue incomplète\n'+sections['etape_1']
    return sections


def pdf_c(session):
    c,log=session['cadre'],session['dialogue']
    fish,why=coach_diagrams(log)
    return export_pdf('C',c['probleme'],fiche(session),None,None,c['cible'],[],fish,why,meta=diagnostic(c,log))


def depart(prefix,common):
    st.subheader('Cadrage par l’ingénieur')
    st.caption('Indiquez uniquement les faits disponibles au départ. Gardez les solutions historiques et les résultats du pilote hors du cadrage.')
    with st.form(prefix+'cadre'):
        sujet=st.text_input('Quel écart constatez-vous ?',max_chars=250,placeholder='Ex. Rebuts lors de l’assemblage E-K9')
        terrain=st.text_input('Périmètre observé',max_chars=300,placeholder='Référence, ligne, équipe et période connues')
        if common:
            kind,goal=common
            st.write(DOMAINS[kind]+' · Cible confirmée dans Dossier  '+str(goal)+(' min' if kind=='maintenance' else ' %'))
        else:
            kind=st.selectbox('Indicateur',list(DOMAINS),format_func=DOMAINS.get)
        st.caption('Saisissez les taux en pourcentage (0,42 pour 0,42 %) et le MTTR en minutes.')
        initial=st.number_input('Situation initiale',min_value=0.,value=None,format='%.4f',step=.01)
        if not common: goal=st.number_input('Objectif de l’ingénieur',min_value=0.,value=None,format='%.4f',step=.01)
        if st.form_submit_button('Démarrer l’enquête',type='primary'):
            try: c=cadre(sujet,kind,initial,goal,terrain)
            except ValueError as e: st.warning(str(e))
            else:
                st.session_state['enquete']={'version':'C4','cadre':c,'dialogue':[],'validees':[]}
                st.rerun()
    with st.expander('Reprendre une enquête V4 enregistrée'):
        save=st.file_uploader('Sauvegarde du coach',type=['json'],key=prefix+'backup')
        if save and st.button('Charger le dialogue',key=prefix+'restore'):
            try: restored=lire_session(save.getvalue())
            except Exception as exc: st.error(f'Sauvegarde non reconnue. {exc}')
            else:
                st.session_state['enquete']=restored
                st.rerun()


def atelier(common=None):
    ss=st.session_state
    st.header('C / Enquête technique terrain')
    st.caption('Le coach utilise le cadrage, les réponses et des règles métier locales. Les fiches A et B et leurs Pareto ne lui sont pas transmis.')
    if 'enquete' not in ss:
        depart('c4_'+str(ss.get('enquete_id',0)),common)
        return None
    session=ss.enquete
    c,log,done=session['cadre'],session['dialogue'],session['validees']
    st.subheader(c['probleme'])
    st.write(c['perimetre'])
    st.info(DOMAINS[c['domaine']]+'  •  '+gap(c))
    st.progress(len(set(done)&set(CLES[:7]))/7,text=f"{len(set(done)&set(CLES[:7]))} étapes relues sur 7")
    with st.expander('Sauvegarde et nouvelle enquête'):
        st.download_button('Enregistrer le dialogue JSON',json.dumps(session,ensure_ascii=False,indent=2),'Enquete_C4.json','application/json',key='c4_backup_save')
        if st.checkbox('Je souhaite fermer cette enquête après sauvegarde',key='c4_end'):
            if st.button('Revenir au cadrage',key='c4_reset'):
                ss.pop('enquete',None)
                ss.pop('conseil',None)
                ss['enquete_id']=ss.get('enquete_id',0)+1
                st.rerun()
    ix=next((i for i,k in enumerate(CLES) if k not in done),len(CLES)-1)
    step=st.selectbox('Étape à examiner',CLES[:ix+1],index=ix,format_func=TITRES.get,key=f"c4_step_{ix}_{ss.get('enquete_id',0)}")
    if step=='etape_2' and c['domaine']=='scrap':
        with st.expander('Contrôle dimensionnel facultatif · même pièce, même cote, même unité',expanded=profil(c,log)=='géométrie' and not relever_cote(log)):
            st.caption('Utilisez les limites du plan pour une cote comparable avant et après l’opération. Une seule pièce ne démontre aucune cause. Tenez compte de l’incertitude de mesure.')
            with st.form('c4_dim_'+str(len(log))):
                cols=st.columns(2)
                values=[cols[i%2].number_input(label,value=None,step=.001,format='%.5f') for i,label in enumerate(['Limite basse (mm)','Limite haute (mm)','Cote en entrée (mm)','Cote en sortie (mm)'])]
                preuve=st.text_input('Cote, pièce, plan et source des relevés',max_chars=300)
                if st.form_submit_button('Comparer et enregistrer les valeurs'):
                    try: result=comparaison_cote(*values,preuve)
                    except ValueError as exc: st.warning(str(exc))
                    else:
                        ajouter_cote(log,result)
                        done[:]=[k for k in done if k=='etape_1']
                        st.rerun()
    for idx,e in enumerate(log):
        if e['etape']!=step: continue
        with st.chat_message('assistant'): st.write(e['question'])
        with st.chat_message('user'):
            st.write(e['reponse'])
            st.caption(e['statut']+(' · '+e['source'] if e['source'] else ''))
            if 'cote' in e:
                st.info(e['cote']['piste'])
                if st.button('Retirer ce relevé',key='retirer_cote_'+str(idx)):
                    log.pop(idx)
                    done[:]=[k for k in done if k=='etape_1']
                    ss.pop('conseil',None)
                    st.rerun()
                continue
            with st.expander('Corriger cette réponse'):
                with st.form('c4_revoir_'+str(idx)):
                    val=st.text_area('Réponse révisée',e['reponse'],max_chars=3000)
                    status=st.selectbox('Nature',STATUSES,index=STATUSES.index(e['statut']))
                    source=st.text_input('Source du relevé',e['source'],max_chars=300)
                    if st.form_submit_button('Mettre à jour'):
                        try: log[idx]=enregistrer(e,val,status,source)
                        except ValueError as exc: st.warning(str(exc))
                        else:
                            done[:]=[k for k in done if CLES.index(k)<CLES.index(step)]
                            ss.pop('conseil',None)
                            st.rerun()
    q=suivant(c,log,step)
    if q:
        key=f"{ss.get('enquete_id',0)}_{step}_{len(log)}_{q['question_banque']}"
        with st.expander('Aide technique · pistes à départager',expanded=step in ('etape_2','etape_4')):
            st.markdown('**Hypothèses à tester**')
            st.write(diagnostic(c,log)['piste'])
            st.markdown('**Contrôle proposé**')
            st.write(diagnostic(c,log)['controle'])
            st.caption('Avant tout essai, faites valider le protocole et les conditions de sécurité par le responsable du site.')
        with st.expander('Approfondir avec un modèle génératif · facultatif'):
            st.caption('Le mode local fonctionne sans clé. Une demande externe peut être facturée. Anonymisez les données avant tout envoi.')
            api=st.text_input('Clé API OpenAI',type='password',key='c4_key')
            model=st.text_input('Modèle disponible sur votre compte','gpt-4o-mini',key='c4_model')
            consent=st.checkbox('J’autorise l’envoi du cadrage, de la question et des douze dernières réponses avec leurs sources.',key='c4_consent')
            if st.button('Demander un autre raisonnement technique',disabled=not (api and model and consent)):
                try:
                    cfg={'fournisseur':OPENAI,'modele':model,'api_key':api}
                    ss['conseil']=(key,approfondir(cfg,c,log,q))
                except Exception: st.warning('Réponse externe indisponible ou incomplète. La question locale reste disponible.')
        if ss.get('conseil',(None,))[0]==key and st.checkbox('Utiliser la relance générative',True,key='c4_use_'+key):
            q=ss.conseil[1]
        with st.chat_message('assistant'):
            st.markdown('**'+q['titre']+'**')
            st.write(q['question'])
            st.caption(q['motif'])
        with st.form('c4_answer_'+key):
            answer=st.text_area('Votre réponse terrain',max_chars=3000,placeholder='Décrivez ce que vous avez réellement observé. Si la mesure manque, dites-le.')
            a,b=st.columns(2)
            status=a.selectbox('Nature de la réponse',STATUSES,index={'etape_4':2,'etape_5':4}.get(step,0))
            source=b.text_input('Source ou preuve',max_chars=300,placeholder='Relevé, date, instrument, lot…')
            if st.form_submit_button('Envoyer la réponse',type='primary'):
                try: entry=enregistrer(q,answer,status,source)
                except ValueError as exc: st.warning(str(exc))
                else:
                    log.append(entry)
                    ss.pop('conseil',None)
                    st.rerun()
    elif step not in done:
        st.info('Relisez les éléments recueillis. Une revue ne prouve pas une cause.')
        if st.button('Valider la revue et continuer',type='primary'):
            done.append(step)
            st.rerun()
    else: st.success('Étape relue. Vous pouvez consulter les autres étapes.')
    if log:
        with st.expander('Fiche C · synthèse des réponses et réserves'):
            sections=fiche(session)
            for k,title in SECTIONS:
                st.markdown('**'+title+'**')
                st.text(sections[k])
            st.caption(diagnostic(c,log)['reserves'])
        st.download_button('Télécharger la fiche C · PDF A3 paysage',pdf_c(session),'A3_C_terrain.pdf','application/pdf',key='c4_pdf')
    return session
