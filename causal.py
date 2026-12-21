"""Independent B rule-based hypotheses and C extraction of participant statements."""
import re
from investigation import norm
NAMES=['Machine','Matière','Milieu','Méthode','Main-d’œuvre']
MISSING='À documenter : aucune piste formulée pour cette rubrique.'

def classic_diagrams(d, unit=None):
    metric='Arrêts (min)' if 'Arrêts (min)' in d else 'Valeur'
    unit=unit or ('min' if metric=='Arrêts (min)' else 'unité du Pareto')
    fish={k:[] for k in NAMES}
    for _,r in d.head(5).iterrows():
        n=str(r['Libellé']); s=norm(n); compact=re.sub(r'[^a-z]','',s)
        if 'setup' in compact or 'reglage' in s or 'calibr' in s: k,h='Méthode','réglage ou calibration à contrôler'
        elif 'tube' in s or 'pinc' in s: k,h='Matière','géométrie et maintien à contrôler'
        else: k,h='Machine','état, jeu et fonctionnement à contrôler'
        fish[k].append(f'{n} ({r[metric]:g} {unit}) : {h}')
    for k,h in {'Machine':'Usure et jeu éventuels : inspection','Matière':'Dimensions et conformité des tubes : mesure','Milieu':'Conditions ambiantes : relevés','Méthode':'Répétabilité des réglages : audit','Main-d’œuvre':'Variabilité des pratiques : observation'}.items():
        if not fish[k]: fish[k].append(h)
    r=d.iloc[0]; n=str(r['Libellé']); s=norm(n); compact=re.sub(r'[^a-z]','',s)
    if 'setup' in compact or 'reglage' in s or 'calibr' in s:
        mechanisms=['Réglage possiblement hors spécification','Repères ou paramètres possiblement variables','Procédure de calibration possiblement insuffisante','Contrôle de répétabilité possiblement absent','Standard et contrôle de réglage potentiellement incomplets']
        tests=['Comparer paramètres aux spécifications','Mesurer dispersion des réglages','Auditer la procédure','Tester répétabilité entre équipes','Vérifier standard et historique de contrôles']
    elif any(x in s for x in ['contre','vis','vibr','fix']):
        mechanisms=['Instabilité mécanique possible','Jeu ou déplacement possible du composant','Maintien ou serrage potentiellement insuffisant','Vibrations ou usure potentiellement non maîtrisées','Standard de fixation ou contrôle préventif potentiellement insuffisant']
        tests=['Observer le cycle','Mesurer jeu et déplacement','Contrôler le couple selon spécifications','Mesurer vibration et usure','Auditer standards et maintenance']
    elif 'tube' in s or 'pinc' in s:
        mechanisms=['Positionnement du tube possiblement instable','Maintien ou géométrie potentiellement incompatible','Réglage de guidage possiblement inadapté','Contrôle dimensionnel ou de réglage possiblement insuffisant','Standard de changement de référence potentiellement incomplet']
        tests=['Observer positionnement','Contrôler dimensions et maintien','Comparer réglage aux spécifications','Auditer contrôles','Vérifier standard par référence']
    else:
        mechanisms=['Fonction du composant possiblement dégradée','État ou paramètre de fonctionnement à examiner','Mécanisme de dégradation à isoler','Contrôle préventif potentiellement insuffisant','Standard de surveillance à examiner']
        tests=['Observer cycle et dossier de panne','Mesurer paramètres','Tester mécanisme isolé','Auditer contrôles','Vérifier standard et historique']
    chain=[f'Hypothèse : {a}. Test : {b}.' for a,b in zip(mechanisms,tests)]
    chain[0]=f'{n} ({r[metric]:g} {unit}). '+chain[0]
    return {k:' ; '.join(v) for k,v in fish.items()},chain

# Recognize explicit 5M headings, including bullets, Markdown and apostrophe variants.
HEAD=re.compile(r'^\s*(?:[-•*]\s*)?(?:\*\*)?(Machine|Mati[eè]re|Milieu|M[eé]thode|Main[-\s]d[’\'œoeu\s-]*uvre|Main[-\s]d[’\'](?:œuvre|oeuvre))\s*(?:\*\*)?\s*[:–—-]\s*(?:\*\*)?\s*(.+)$',re.I)
WHY=re.compile(r'^\s*(?:[-•*]\s*)?(?:\*\*)?(?:\d+[.)]\s*)?Pourquoi\b',re.I)
def coach_diagrams(log):
    fish={k:[] for k in NAMES}; chain=[]
    for e in log:
        if e.get('etape')!='etape_4': continue
        text=str(e.get('reponse','')); lines=[x.strip() for x in text.splitlines() if x.strip()]
        candidate=[]
        for i,line in enumerate(lines):
            m=HEAD.match(line)
            if m:
                key=norm(m[1]); k=next((n for n in NAMES if norm(n)==key), 'Main-d’œuvre' if key.startswith('main') else None)
                if k and m[2] not in fish[k]:fish[k].append(m[2].strip('* '))
            if WHY.match(line):
                if '?' in line:
                    a=line.split('?',1)[1].strip(' *:–—-')
                    if not a and i+1<len(lines) and not WHY.match(lines[i+1]):a=lines[i+1]
                else:
                    a=re.sub(r'^.*?Pourquoi\s*\d*\s*[:–—-]\s*','',line,flags=re.I)
                    if a==line:a=''
                if a:candidate.append(a)
        if len(candidate)>=len(chain):chain=candidate[:5]
    return {k:('Pistes participant : '+' ; '.join(v) if v else MISSING) for k,v in fish.items()}, ['Hypothèse du participant : '+x+' | preuve à vérifier' for x in chain]+['Question à compléter avec le participant et preuve à recueillir']*(5-len(chain))
