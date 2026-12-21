"""Détection explicite des indicateurs A3 sans imposer A/B/C ou un schéma unique.

Prend en charge maintenance/MTTR, scrap et pertes de productivité/OEE.
Une valeur extraite n'est pas une preuve causale ni un résultat post-intervention.
"""
import math
import re
import unicodedata
from dataclasses import dataclass
import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from engine import analyse as ancien_analyse


def norm(s):
    s=''.join(ch for ch in unicodedata.normalize('NFKD',str(s).lower()) if not unicodedata.combining(ch))
    return re.sub(r'[^a-z0-9]+',' ',s).strip()


def num(v):
    if isinstance(v,bool) or v is None: return None
    if isinstance(v,(int,float)):
        return float(v) if math.isfinite(float(v)) else None
    s=str(v).strip().replace('\u00a0','').replace(' ','')
    if not s or s.startswith('#'): return None
    s=s.replace('%','')
    if ',' in s and '.' in s:
        s=s.replace('.','').replace(',','.') if s.rfind(',')>s.rfind('.') else s.replace(',','')
    elif ',' in s: s=s.replace(',','.')
    try:
        val=float(s)
        return val if math.isfinite(val) else None
    except (ValueError,OverflowError):return None


def byrow(cells):
    rows={}
    for address,v in cells.items():
        m=re.fullmatch(r'([A-Z]+)(\d+)',address)
        if not m: continue
        col=0
        for c in m[1]: col=26*col+ord(c)-64
        rows.setdefault(int(m[2]),{})[col]=v
    return rows


def from_col(c):
    s=''
    while c: c, r=divmod(c-1,26);s=chr(65+r)+s
    return s


def detecter(raw, filename=""):
    names=' '.join(norm(x) for x in raw)
    # Les classeurs qui contiennent un onglet de coût scrap ne sont pas pour autant
    # des cas SCRAP ; il faut privilégier les titres métier et les tableaux.
    if any('gap analysis'==norm(k) for k in raw) and 'pareto des causes' in names:
        typ='maintenance'
    elif 'oee par ref' in names or any('oee' in norm(k) for k in raw):typ='oee'
    elif 'target setting scrap rate' in names or 'scrap' in names:typ='scrap'
    elif 'efficiency' in names or 'saving eff' in names:typ='efficacite'
    elif any('panne' in names or 'maintenance' in names for _ in [0]):typ='maintenance'
    else:typ='indetermine'
    if typ=='indetermine':
        title=norm(filename)
        # Cas importés sous des noms d'onglets très génériques (Feuil1, STEP3...).
        if 'scrap' in title or 'rebuts' in title: typ='scrap'
        elif 'oee' in title: typ='oee'
        elif 'efficiency' in title or 'efficacite' in title: typ='efficacite'
        elif 'maintenance' in title or 'panne' in title: typ='maintenance'
    if 'maintenance' in norm(filename) and typ=='oee' and not any('oee' in norm(k) for k in raw):
        typ='maintenance'
    if typ=='indetermine':
        headers=' '.join(norm(v) for sh in raw.values() for _,v in list(sh.items())[:90] if isinstance(v,str))
        if 'oee' in headers or 'trs' in headers.split():typ='oee'
        elif 'efficacite' in headers or 'efficiency' in headers:typ='efficacite'
        elif any(x in headers for x in ('scrap','taux de defaut','rebut','defect rate','non conformite')):typ='scrap'
        elif any(t in headers for t in ('mttr','downtime','panne','temps d arret')):typ='maintenance'
    # Les noms d'onglets seuls ne suffisent pas ; le bloc cible devient l'élément vérifiable.
    goal = objectif(raw,typ)
    return {'type':typ,'initial':goal.get('initial'),'objectif':goal.get('objectif'),
            'objectif_source':goal.get('source'),'unite':'min' if typ=='maintenance' else '%',
            'sens':'haut' if typ in ('oee','efficacite') else 'bas',
            'indicateur':{'maintenance':'MTTR','scrap':'Taux de scrap','oee':'OEE','efficacite':'Efficacité','indetermine':'Indicateur'}.get(typ)}


def objectif(raw,typ):
    if typ=='maintenance':
        sheet=next((k for k in raw if norm(k)=='gap analysis'),None)
        if sheet:
            a=raw[sheet];return {'initial':num(a.get('H6')),'objectif':num(a.get('I6')),'source':f'{sheet}!H6:I6'}
    if typ=='scrap':
        sheet=next((k for k in raw if 'target setting scrap rate' in norm(k)),None)
        if sheet:
            rows=byrow(raw[sheet]);start=end=None;cs=[]
            for ri,vals in rows.items():
                t=norm(vals.get(2,''));v=num(vals.get(3))
                if v is None:continue
                if any(s in t for s in ('situation actuelle','current situation','current state')):start=v;cs.append(ri)
                if ('target' in t or 'objectif' in t) and 'ultimate' not in t:end=v;cs.append(ri)
            if start is not None and end is not None:
                factor=1  # Le lecteur applique déjà le format pourcentage des cellules.
                return {'initial':start*factor,'objectif':end*factor,'source':f'{sheet}!C{min(cs)}:C{max(cs)}'}
    return {'initial':None,'objectif':None,'source':None}


def _rank_candidates(raw,typ):
    candidates=[]
    for name,cells in raw.items():
        rows=byrow(cells)
        n=norm(name)
        if not rows:continue
        if typ=='indetermine' or any(x in n for x in ('target setting','saving','exemple','example','check results','objectif','step5','step6','step 5','step 6')): continue
        ordered=sorted(rows)
        for ri,header in list(rows.items()):
            if ri>80:continue
            if len(header)>256:continue
            parts={ci:norm(v) for ci,v in header.items() if isinstance(v,str)}
            if not parts: continue
            for labelcol, lab in parts.items():
                if not any(x in lab for x in ('type de defaut','etiquettes de lignes','reference','libelle','defaut','panne','mois','periode','categorie','cause','defect','failure','motif','category','poste','machine','produit','reason','designation','ligne','equipement','symptome','mode','article','type','station','code')):continue
                if lab=='rang':continue
                for valcol,val in parts.items():
                    if valcol==labelcol:continue
                    tag=None;coef=1.0
                    if typ=='maintenance':
                        if any(x in val for x in ('somme de down','down time','arrets','minutes','somme de dt','downtime','duree min','arret min','temps min')) and not any(x in val.split() for x in ('h','heure','heures','hours','sec','seconds','mttr')):tag='min'
                        elif ('panne' in val and any(t in val for t in ('nombre','nb','frequence'))) or val in ('pannes','count','failure count','occurrences','nb'):tag='count'
                    elif typ=='scrap':
                        if (any(t in val for t in ('scrap','defaut','defect','rebut','non conform')) and (any(x in val for x in ('taux','ventes','rate','pourcentage','pct')) or '%' in str(header[valcol]))) or val=='taux':tag='pct'
                        elif any(t in val for t in ('quantit','nombre','qty','count','volume','nb defaut','nb rebut','effectif')) or val in ('rebuts','defauts'):tag='count'
                    elif typ=='oee':
                        if val == 'ecart t r pieces' or 'ecart t r' in val:tag='pieces'
                        elif val in ('oee','trs'):tag='pct'
                    elif typ=='efficacite':
                        if 'efficiency' in val or 'efficacite' in val:tag='pct'
                        elif 'perte' in val or 'gap' in val:tag='count'
                    if not tag:continue
                    values=[]
                    last=None
                    for rno in ordered:
                        if rno<=ri: continue
                        dat=rows[rno];label=dat.get(labelcol);value=num(dat.get(valcol))
                        if len(values)>=2 and (norm(label) in ('reference','etiquettes de lignes','categorie','equipe','type de defaut','rang') or (last is not None and rno-last>6)):
                            break
                        if label is None or not str(label).strip() or value is None or value<0:continue
                        if any(x in norm(label) for x in ('total','objectif','target','ultimate','moyenne','cumul')):
                            if len(values)>=2: break
                            continue
                        if tag=='pct' and value>100:continue
                        values.append({'Libellé':str(label).strip(),'Valeur':value,'Ligne Excel':rno,'Source':f'{name}!{from_col(labelcol)}{rno}:{from_col(valcol)}{rno}'})
                        last=rno
                    if len(values)<2:continue
                    score=min(len(values),70)+ 160*('pareto' in n)+10*(tag in ('pct','min','pieces'))
                    if typ=='maintenance' and 'gap analysis' in n:score+=10
                    if typ=='maintenance' and tag=='min':score+=100
                    if len(candidates)>=80: return sorted(candidates,key=lambda x:x['score'],reverse=True)
                    if typ=='oee' and tag=='pieces':score+=20
                    candidates.append({'onglet':name,'tag':tag,'rows':values,'score':score,'header':ri})
    return sorted(candidates,key=lambda x:x['score'],reverse=True)


def options_tables(raw,typ):
    return _rank_candidates(raw,typ)


def manuel(cells, sheet, start, end, label, measure, tag, count=None, factor=1.0):
    """Colonnes choisies explicitement, coordonnées source conservées."""
    if len({label,measure,count})<3: raise ValueError('Choisissez des colonnes distinctes.')
    records=[]; counts=[]; skipped=0
    for row,values in sorted(byrow(cells).items()):
        if not start<=row<=end: continue
        text=str(values.get(label,'')).strip()
        value=num(values.get(measure))
        freq=num(values.get(count)) if count else None
        if not text or norm(text).startswith(('total','grand total','cumul','moyenne')) or value is None or value<0 or (count and (not freq or freq<0 or not freq.is_integer())):
            skipped+=1
            continue
        value*=factor
        if tag=='pct' and value>100: raise ValueError(f'Pourcentage supérieur à 100 en ligne {row}. Vérifiez l’échelle.')
        rec={'Libellé':text,'Valeur':value,'Ligne Excel':row,'Source':sheet+'!'+','.join(from_col(c)+str(row) for c in (label,measure,count) if c)}
        records.append(rec)
        if count: counts.append({**rec,'Valeur':freq})
    if len(records)<2: raise ValueError('Sélectionnez au moins deux lignes numériques complètes, hors totaux.')
    def pack(t,r): return {'onglet':sheet,'tag':t,'rows':r,'header':start-1,'score':0}
    return [pack(tag,records)]+([pack('count',counts)] if count else []),skipped


def analyser(raw,domain,subject,target=None,source=None,tables=None):
    kind=domain['type']; target=domain.get('objectif') if target is None else target
    if kind=='maintenance':
        g=next((k for k in raw if norm(k)=='gap analysis'),None)
        p=next((k for k in raw if norm(k)=='pareto des causes'),None)
        if g and p and tables is None and (not source or source==p):
            m,d,B,notes=ancien_analyse(raw,g,p,30 if target is None else target,subject)
            domain={**domain,'situation':g,'pareto':p,'mesure':'Arrêts (min)', 'source':f'{g} ; {p}', 'valeur_initiale_calculee':float(m['Arrêts (min)'].sum()/m.Pannes.sum())}
            return m,d,B,notes,domain
    candidates=_rank_candidates(raw,kind) if tables is None else tables
    if source: candidates=[v for v in candidates if v['onglet']==source]
    if not candidates:
        raise ValueError('Aucune table numérique structurée détectée pour cet indicateur. La fiche historique reste consultable, mais le ML et le Pareto demandent une table vérifiable. Consultez les onglets ou ajoutez une feuille « Données » avec libellé et mesure.')
    best=candidates[0]
    if kind=='maintenance':
        chosen=best
        companion=next((c for c in candidates if c['onglet']==chosen['onglet'] and c['tag']=='count' and c['header']==chosen['header']),None)
        if chosen['tag']!='min' or companion is None:
            raise ValueError('Pour le MTTR, la même table doit contenir des libellés, des durées d’arrêt et un nombre de pannes. Un simple nombre de pannes ne suffit pas.')
        freq={r['Ligne Excel']:r for r in companion['rows']}
        data=[]
        for rec in chosen['rows']:
            counter=freq.get(rec['Ligne Excel'])
            if not counter or counter['Libellé']!=rec['Libellé'] or counter['Valeur']<=0 or not float(counter['Valeur']).is_integer():continue
            data.append({'Libellé':rec['Libellé'],'Arrêts (min)':rec['Valeur'],'Pannes':counter['Valeur'],'Ligne Excel':rec['Ligne Excel'],'Source':rec['Source']})
        if len(data)<2:raise ValueError('Impossible de rapprocher les durées et les nombres de pannes sur des lignes communes.')
        d=pd.DataFrame(data).sort_values('Arrêts (min)',ascending=False).reset_index(drop=True)
        total=float(d['Arrêts (min)'].sum());count=float(d['Pannes'].sum())
        if total<=0: raise ValueError('Durée totale nulle. Vérifiez les colonnes et les unités.')
        d['MTTR (min)']=d['Arrêts (min)']/d['Pannes']
        d['Part (%)']=100*d['Arrêts (min)']/total;d['Cumul (%)']=d['Part (%)'].cumsum()
        d['Groupe ML']='Non calculé';d['Atypique ML']=False
        if len(d)>=10 and d['MTTR (min)'].nunique()>2:
            X=StandardScaler().fit_transform(np.log1p(d[['Pannes','MTTR (min)']]))
            d['Groupe ML']=KMeans(n_clusters=3,n_init=10,random_state=42).fit_predict(X).astype(str)
            d['Atypique ML']=IsolationForest(contamination=.1,random_state=42).fit_predict(X)==-1
        m=d[['Libellé','Arrêts (min)','Pannes','MTTR (min)']].rename(columns={'Libellé':'Période'}).copy()
        mttr=total/count; top=d.iloc[0]
        B={
         'etape_1':f'Cadrage fixé par l’ingénieur : {subject}. Données importées : {chosen["onglet"]}. Indicateur MTTR, objectif {target:g} min. Confinement à valider au poste.',
         'etape_2':f'Table importée : {len(d)} catégories, total {total:g} minutes, {count:g} pannes, MTTR pondéré {mttr:.2f} min. Premier phénomène : {top.Libellé} ({top["Arrêts (min)"]:g} minutes). Les catégories ne sont pas des causes prouvées.',
         'etape_3':f'Objectif commun fixé par l’ingénieur : MTTR ≤ {target:g} min. Référence calculée sur la table : {mttr:.2f} min.',
         'etape_4':f'Hypothèse de recherche : investiguer « {top.Libellé} », avec relevés, 5 Pourquoi et Ishikawa. Aucun lien causal prouvé.',
         'etape_5':'Plan conditionnel : inspection, mesure du mécanisme, pilote, responsable, date et contrôle à renseigner.',
         'etape_6':f'Mesurer le MTTR après pilote, sur le même périmètre, et le comparer à {target:g} min. Aucune amélioration future n’est déduite des données historiques.',
         'etape_7':'Standardiser seulement les contremesures confirmées expérimentalement ; suivre le MTTR et la fréquence des pannes.',
         'financier':'Dépenses et bénéfices réels non fournis. Ne pas inventer de gain.'}
        meta={**domain,'situation':chosen['onglet'],'pareto':chosen['onglet'],'mesure':'Arrêts (min)','source':chosen['onglet'],'valeur_initiale_calculee':mttr}
        return m,d,B,['Table unique utilisée pour le calcul initial et le Pareto : vérifier que chaque ligne est un événement ou une catégorie homogène.'],meta
    d=pd.DataFrame(best['rows'])
    if best['tag']!='pct':
        d=d.groupby('Libellé',as_index=False).agg({'Valeur':'sum','Ligne Excel':'min','Source':lambda x:', '.join(x)})
    elif kind in ('oee','efficacite'):
        d['Valeur']=100-d['Valeur']  # classer les pertes et non les meilleurs taux
    if d.Valeur.sum()<=0: raise ValueError('Pas de perte mesurable sur cette plage. Vérifiez le périmètre.')
    d=d.sort_values('Valeur',ascending=False).reset_index(drop=True)
    total=float(d.Valeur.sum());d['Part (%)']=d.Valeur/total*100 if total else 0;d['Cumul (%)']=d['Part (%)'].cumsum()
    d['Atypique ML']=False;d['Groupe ML']='Non calculé'
    if len(d)>=10 and d['Valeur'].nunique()>=3:
        x=StandardScaler().fit_transform(np.log1p(d[['Valeur']]))
        d['Groupe ML']=KMeans(n_clusters=min(3,len(d)),random_state=42,n_init=10).fit_predict(x).astype(str)
        d['Atypique ML']=IsolationForest(random_state=42,contamination=.1).fit_predict(x)==-1
    if kind=='scrap':unit='% de scrap' if best['tag']=='pct' else 'défauts';direction='réduire';measurement='Taux de scrap'
    elif kind=='oee':unit='pièces d’écart' if best['tag']=='pieces' else 'points perdus sur 100';direction='augmenter';measurement='OEE'
    else: unit='points perdus sur 100' if best['tag']=='pct' else 'unités perdues';direction='améliorer';measurement='Efficacité'
    top=d.iloc[0];value=float(top.Valeur); pct=float(top['Part (%)']);initial=domain.get('initial')
    initial_text=(f'{initial:.3f} %' if initial is not None else 'non identifié dans les données')
    target_text=(f'{target:g} %' if target is not None else 'non renseigné')
    m=pd.DataFrame([{'Période': 'Référence initiale','Valeur':float(initial) if initial is not None else float('nan')}])
    ref=f"{top.Source}"; warn=[f"Périmètre de Pareto analysé : {best['onglet']} ; vérifier les références, semaines et unités avant comparaison."]
    if kind in ('oee','efficacite') and best['tag']=='pct':warn.append('Le classement montre les pertes en points (100 moins le taux), avec pondération identique des lignes.')
    if kind=='oee' and best['tag']=='pieces':warn.append('Pareto des pertes en pièces : ne pas le confondre avec un Pareto de taux d’OEE.')
    B={
     'etape_1':f'**Cadrage commun saisi par l’ingénieur :** {subject}. Indicateur {measurement}. Situation initiale : {initial_text}. Objectif commun : {target_text}. Confirmer le produit, la période et les mesures de confinement sur le terrain.',
     'etape_2':f'**Analyse des données :** feuille {best["onglet"]} ; {len(d)} catégories numériques. Première catégorie : {top.Libellé}, valeur {value:.4g} {unit}, soit {pct:.1f}% du total des valeurs de ce Pareto [{ref}]. Pareto recalculé, sans attribution de causalité. '+ ('Les lignes peuvent représenter plusieurs références/semaine; ne pas additionner leurs taux entre périmètres différents.' if best['tag']=='pct' else ''),
     'etape_3':f'**Objectif fixé par l’ingénieur :** {target_text} (indicateur {measurement}). Valeur de départ documentaire : {initial_text}. L’IA ne modifie pas cette cible ; échéance à préciser.',
     'etape_4':f'**Hypothèses à confirmer :** rechercher pourquoi le phénomène « {top.Libellé} » est dominant dans le périmètre retenu. Effectuer observation, Ishikawa 5M, 5 Pourquoi, mesures de process et essais distincts. Une association statistique n’est pas une cause prouvée.',
     'etape_5':f'**Contremesures conditionnelles :** documenter un essai sur « {top.Libellé} » et les catégories suivantes ; définir une action, un responsable, un délai, le coût et le contrôle qualité. Validation par l’ingénieur requise avant application.',
     'etape_6':f'**Vérification future :** mesurer le même {measurement} après intervention, sur le même périmètre et la même définition, et le comparer à l’objectif {target_text}. Aucun résultat futur ne peut être déduit du seul Pareto historique.',
     'etape_7':'**Standardisation éventuelle :** si les essais confirment l’efficacité, documenter les paramètres de référence, les contrôles et la formation, puis suivre l’indicateur.',
     'financier':'Coûts et gains non mesurés. Les valeurs historiques de scrap, pertes ou OEE ne constituent pas un gain attribuable à une solution proposée.'}
    domain={**domain,'pareto':best['onglet'],'situation':best['onglet'],'mesure':'Valeur','unite_pareto':unit,'source':best['onglet'],'tag':best['tag'],'valeur_initiale_calculee':initial}
    return m,d,B,warn,domain
