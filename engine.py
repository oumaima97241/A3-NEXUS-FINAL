import io, math, re
import pandas as pd
import numpy as np
from openpyxl import load_workbook
from sklearn.ensemble import IsolationForest
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from core.fiche_classique import lire_affichage, construire_sections, deviner_section
from core.a3 import CLES

def read_book(data):
    w=load_workbook(io.BytesIO(data),read_only=True,data_only=True)
    try: raw={s.title:{c.coordinate:c.value for row in s.iter_rows() for c in row if c.value is not None} for s in w}
    finally: w.close()
    return raw,lire_affichage(io.BytesIO(data))

def numeric(v): return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)

def analyse(raw, gap, pareto, target, subject):
    g=raw[gap]; p=raw[pareto]; monthly=[]; causes=[]
    for r in range(4,10000):
        a,b,c=(g.get(f'{x}{r}') for x in 'ABC')
        if isinstance(a,str) and not any(z in a.lower() for z in ['total','étiquette']) and numeric(b) and numeric(c) and b>=0 and c>0: monthly.append((a,b,c,b/c,r))
        if r>max([int(re.search(r'\d+',k).group()) for k in g] or [0]): break
    for r in range(4,max([int(re.search(r'\d+',k).group()) for k in p] or [4])+1):
        a,b,c=(p.get(f'{x}{r}') for x in 'ABC')
        if isinstance(a,str) and 'total' not in a.lower() and numeric(b) and numeric(c) and b>=0 and c>0: causes.append((a.strip(),b,c,r))
    m=pd.DataFrame(monthly,columns=['Période','Arrêts (min)','Pannes','MTTR (min)','Ligne Excel'])
    d=pd.DataFrame(causes,columns=['Libellé','Arrêts (min)','Pannes','Ligne Excel'])
    if m.empty or d.empty: raise ValueError('Tables incompatibles : colonnes A (libellé), B (minutes), C (nombre) à partir de la ligne 4 requises.')
    d=d.sort_values('Arrêts (min)',ascending=False).reset_index(drop=True)
    total=d['Arrêts (min)'].sum(); d['Part (%)']=100*d['Arrêts (min)']/total if total else 0; d['Cumul (%)']=d['Part (%)'].cumsum()
    d['MTTR (min)']=d['Arrêts (min)']/d['Pannes']; d['Groupe ML']='Non calculé'; d['Atypique ML']=False
    if len(d)>=10:
        X=StandardScaler().fit_transform(np.log1p(d[['Pannes','MTTR (min)']]))
        if len(np.unique(X,axis=0))>=3: d['Groupe ML']=KMeans(n_clusters=3,random_state=42,n_init=10).fit_predict(X).astype(str)
        d['Atypique ML']=IsolationForest(random_state=42,contamination=.1).fit_predict(X)==-1
    peak=m.loc[m['Arrêts (min)'].idxmax()]; mt=peak['MTTR (min)']; top=d.iloc[0]; share=top['Part (%)']; warnings=[]
    if mt<=0: raise ValueError('Aucune durée positive dans le tableau de référence.')
    if 'Le mois le plus impacté' in raw:
        other=raw['Le mois le plus impacté'].get('B9');
        if numeric(other) and abs(other-m['Arrêts (min)'].sum())>.01: warnings.append(f'Total mensuel divergent : {m["Arrêts (min)"].sum():g} min ({gap}) contre {other:g} min (Le mois le plus impacté!B9).')
    for r in range(4, max([int(re.search(r'\d+',k).group()) for k in p] or [4])+1):
        label=p.get(f'E{r}'); val=p.get(f'F{r}'); hits=d[d.Libellé==str(label).strip()]
        if numeric(val) and len(hits)==1 and abs(float(hits.iloc[0]['Arrêts (min)'])-val)>.01: warnings.append(f'Pareto : {label} — colonne B {hits.iloc[0]["Arrêts (min)"]:g} min, colonne F {val:g} min.')
    warnings.append(f'Le périmètre des causes ({total:g} min) diffère du total mensuel ({m["Arrêts (min)"].sum():g} min) ; rapprochement nécessaire.' if abs(total-m['Arrêts (min)'].sum())>.01 else 'Les totaux des deux tables concordent.')
    B={
    'etape_1':f'**Problème :** {subject}.\n\nLe mois le plus impacté dans la table sélectionnée est {peak["Période"]} : {peak["Arrêts (min)"]:g} min pour {peak.Pannes:g} pannes [{gap}!B{peak["Ligne Excel"]}:C{peak["Ligne Excel"]}].\n\n**Confinement proposé :** suivre chaque arrêt et sécuriser les interventions selon les procédures du site ; validation terrain requise.',
    'etape_2':f'**MTTR du mois de référence :** {mt:.2f} min (arrêts / pannes). MTTR pondéré de la table : {m["Arrêts (min)"].sum()/m.Pannes.sum():.2f} min.\n\nPareto recalculé sur A:C, sans utiliser les pourcentages historiques. Premier libellé : {top.Libellé}, {top["Arrêts (min)"]:g} min, {share:.1f}% du total des causes [{pareto}!A{top["Ligne Excel"]}:C{top["Ligne Excel"]}].\n\nML exploratoire : K-means et Isolation Forest sur fréquence et MTTR (log1p, standardisation). Les groupes et anomalies ne démontrent aucune causalité.',
    'etape_3':f'**Objectif de travail saisi :** MTTR ≤ {target:g} min. Écart au mois de référence : {mt-target:+.2f} min. Réduction nécessaire : {max(0,1-target/mt)*100:.1f}%. Échéance et responsable à convenir.',
    'etape_4':f'**Hypothèses à tester :** examiner le phénomène « {top.Libellé} » en premier ; vérifier état de l’outillage, réglages, méthode et conditions opératoires. Réaliser 5 pourquoi et essais contrôlés. Aucun lien causal confirmé par le ML.',
    'etape_5':'**Plan proposé :** 1. Vérifier la cohérence des libellés et des durées. 2. Observer les arrêts dominants au poste. 3. Tester une contremesure ciblée après validation maintenance/HSE. 4. Documenter le pilote. Responsables, coûts et dates à renseigner.',
    'etape_6':f'**Protocole futur :** mesurer les minutes et le nombre de pannes après le pilote, calculer le MTTR pondéré et comparer à {target:g} min sur un périmètre identique. Aucun résultat post-intervention attribuable à B disponible.',
    'etape_7':'**Standardisation proposée :** après validation du pilote, mettre à jour les instructions, former les équipes et définir une revue périodique du MTTR. Aucun déploiement constaté.',
    'financier':'Donnée manquante : coûts du pilote et gains incrémentaux propres à B. Calcul futur : bénéfice net = gains − coûts ; B/C = gains / coûts si coûts positifs.'}
    # Use the learned outlier flags to prioritize distinct verification tasks,
    # without treating clusters as evidence of causality.
    atyp=d[d['Atypique ML']].sort_values('Arrêts (min)',ascending=False)
    if len(atyp):
        items=' ; '.join(f"{r['Libellé']} ({r['Pannes']:g} pannes, MTTR {r['MTTR (min)']:.1f} min)" for _,r in atyp.head(4).iterrows())
        B['etape_4']+='\n\nContrôles ML complémentaires : '+items+'. Examiner les dossiers d’intervention et la durée des réparations ; anomalies à confirmer.'
    priorities=d.head(3)
    B['etape_5']+='\n\n'+ '\n'.join(f"P{i+1} | {r['Libellé']} : observer les événements, tester le mécanisme suspecté et définir un pilote avec maintenance ; indicateur : MTTR et fréquence. Responsable / date / coût à valider." for i,(_,r) in enumerate(priorities.iterrows()))
    return m,d,B,warnings
