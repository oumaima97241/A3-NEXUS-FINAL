"""Evidence-first investigation and transparent budget estimates (EUR, illustrative assumptions)."""
import math
import unicodedata
import pandas as pd

FIELDS=['ID','Phénomène','M','Hypothèse','Contrôle','Action conditionnelle','Pièces (€)','Heures','Taux €/h','Autres (€)','Statut','Preuve']

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',str(s).lower()) if not unicodedata.combining(c))

def proposals(d):
    rows=[]
    # Dominant losses, then highest-impact atypical profile not already selected.
    selected=list(d.head(3).index)
    extra=d[d['Atypique ML'] & ~d.index.isin(selected)].head(1)
    selected+=list(extra.index)
    for i,idx in enumerate(selected,1):
        r=d.loc[idx]; n=str(r['Libellé']); s=norm(n)
        if 'setup' in s.replace(' ','').replace('-','') or 'reglage' in s:
            m,h,t,a,p,hours='Méthode','Calibration ou compatibilité du réglage insuffisamment maîtrisée','Chronométrer les étapes; comparer réglages et référence aux spécifications','Pilote de gabarit / repères et standard de réglage',100,8
        elif 'contre' in s or 'vis' in s or 'vibr' in s:
            m,h,t,a,p,hours='Machine','Jeu, usure ou maintien mécanique insuffisant','Mesurer jeu, état et serrage selon spécifications; comparer à une configuration conforme','Pilote de remise en état / maintien après diagnostic',150,6
        elif 'pinc' in s or 'tube' in s:
            m,h,t,a,p,hours='Matière','Positionnement ou géométrie du tube incompatible','Contrôler dimensions, positionnement et critères qualité','Pilote de guide ou contrôle de positionnement',80,6
        else:
            m,h,t,a,p,hours='Machine','Mécanisme de défaillance non identifié','Observer le cycle et examiner les rapports d’intervention','Diagnostic instrumenté puis pilote à définir',0,4
        rows.append([f'B{i:02}',n,m,h,t,a,p,hours,25.,20.,'À vérifier',''])
    return pd.DataFrame(rows,columns=FIELDS)

def empty_actions():
    return pd.DataFrame(columns=FIELDS)

def budget(df):
    if df.empty: return None,None,None
    nums=df[['Pièces (€)','Heures','Taux €/h','Autres (€)']].apply(pd.to_numeric,errors='coerce')
    if nums.isna().any().any() or (nums<0).any().any() or not all(math.isfinite(float(v)) for v in nums.to_numpy().flat): return None,None,None
    base=float((nums['Pièces (€)']+nums['Heures']*nums['Taux €/h']+nums['Autres (€)']).sum())
    return base*.8,base,base*1.3

def describe(df):
    lines=[]
    for _,r in df.iterrows():
        lines.append(f"{r['ID']} | {r['Phénomène']} → {r['Hypothèse']} | contrôle : {r['Contrôle']} | statut : {r['Statut']} | preuve : {r['Preuve'] or 'non fournie'} | action conditionnelle : {r['Action conditionnelle']}")
    return '\n'.join(lines)

def cost_text(df):
    lo,mid,hi=budget(df)
    if mid is None:return 'Budget non chiffré : compléter toutes les quantités et coûts.'
    return f'Budget conditionnel estimatif : {mid:.2f} EUR (sensibilité {lo:.2f} à {hi:.2f} EUR). Hypothèses modifiables, non devis; hors taxes et pertes de production sauf saisie explicite. Les actions non validées ne sont pas autorisées.\n'+'\n'.join(f"{r['ID']} | {r['Action conditionnelle']} : {float(r['Pièces (€)'])+float(r['Heures'])*float(r['Taux €/h'])+float(r['Autres (€)']):.2f} EUR" for _,r in df.iterrows())
