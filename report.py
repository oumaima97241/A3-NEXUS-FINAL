"""Exports A3: one landscape A3 overview, followed by traceable detail pages."""
import io, re, zipfile, textwrap
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.colors import HexColor, white
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from core.a3 import SECTIONS
NAVY='#13264A'; BLUE='#315EE9'; TEAL='#007E83'; GOLD='#B34E35'; GRAY='#52627A'
COL={'A':BLUE,'B':TEAL,'C':GOLD}
NAMES={'A':'Expert humain | historique','B':'IA classique | propositions','C':'IA coach | synthèse participant'}

def clean(x):
 return str(x or '').replace('**','').replace('≤','<=').replace('≥','>=').replace('−','-').replace('→',' > ').replace('⌈','').replace('⌉','').replace('Σ','Somme').replace('×','x')

def human_summary(raw,A):
 # Les rubriques sont tirées du document choisi, sans nom de machine imposé.
 return A.copy()

def export_pdf(version, subject, sections, monthly, causes, target, warnings=(), fish=None, whys=None, actions=None, annex=None, meta=None):
 if version=='C':
  monthly,causes,warnings=None,None,()
 meta=meta or {}; maintenance=meta.get('type','maintenance')=='maintenance'; metric='Arrêts (min)' if maintenance else 'Valeur'; units='min' if maintenance else meta.get('unite_pareto','unité'); b=io.BytesIO(); W,H=landscape(A3); c=canvas.Canvas(b,pagesize=(W,H)); accent=COL[version]; page=0
 c.setTitle('A3 NEXUS - '+version+' - '+subject)
 def label(x,y,t,size=11,color=NAVY,bold=False):
  c.setFillColor(HexColor(color)); c.setFont('Helvetica-Bold' if bold else 'Helvetica',size); c.drawString(x,y,clean(t))
 def para(txt,x,y,w,size=11):
  p=Paragraph(escape(clean(txt)).replace('\n','<br/>'),ParagraphStyle('p',fontName='Helvetica',fontSize=size,leading=size*1.35,textColor=HexColor(NAVY),splitLongWords=True)); _,h=p.wrap(w,H); p.drawOn(c,x,y-h); return h
 def header(sub):
  nonlocal page
  page+=1;c.setFillColor(HexColor('#F7F8FC'));c.rect(0,0,W,H,fill=1,stroke=0);c.setFillColor(HexColor(NAVY));c.rect(0,H-83,W,83,fill=1,stroke=0);label(30,H-29,'A3 NEXUS  /  '+NAMES[version],12,'#8DF3DF',True);para_header=clean(subject)[:90];label(30,H-60,para_header,22,'#FFFFFF',True);label(30,18,sub+'  |  Validation terrain obligatoire',10,GRAY);label(W-90,18,f'{page:02d}',10,GRAY,True)
 def panel(x,y,w,h,title):
  c.setFillColor(white);c.setStrokeColor(HexColor('#DCE5F1'));c.roundRect(x,y,w,h,10,fill=1,stroke=1);c.setFillColor(HexColor(accent));c.roundRect(x+12,y+h-17,22,3,1,fill=1,stroke=0);label(x+12,y+h-35,title,12,NAVY,True)
 def excerpt(txt,x,y,w,h):
  t=clean(txt)
  if len(t)>3000: t=t[:3000]+' … [annexe]'
  p=Paragraph(escape(t).replace('\n','<br/>'),ParagraphStyle('s',fontName='Helvetica',fontSize=10.4,leading=13.5,textColor=HexColor(NAVY)));_,hh=p.wrap(w,H)
  if hh<=h: p.drawOn(c,x,y-hh);return
  words=t.split(); lo=0;hi=len(words)
  while lo<hi:
   mid=(lo+hi+1)//2;pp=Paragraph(escape(' '.join(words[:mid])+' … [annexe]'),p.style);_,z=pp.wrap(w,H)
   if z<=h:lo=mid
   else:hi=mid-1
  para(' '.join(words[:lo])+' … [annexe]',x,y,w,10.4)
 def bars(df,lab,val,x,y,w,h,ref=None):
  if df is None or df.empty: label(x,y+h/2,'Données non disponibles',10,GRAY);return
  rows=list(zip(df[lab],df[val])); mx=max([float(v) for _,v in rows]+[float(ref or 0),1])*1.12;step=h/len(rows)
  for i,(n,v) in enumerate(rows):
   yy=y+h-(i+1)*step+3; label(x,yy+3,clean(n)[:30],8,GRAY); bx=x+w*.43; bw=w*.45*float(v)/mx;c.setFillColor(HexColor(accent));c.roundRect(bx,yy,max(bw,.5),max(3,step-6),2,fill=1,stroke=0);label(bx+bw+4,yy+3,f'{v:.4f}' if abs(float(v))<1 else f'{v:.1f}',8)
  if ref is not None:
   xx=x+w*.43+w*.45*ref/mx;c.setStrokeColor(HexColor('#D64545'));c.setDash(3,2);c.line(xx,y,xx,y+h);c.setDash();label(xx-12,y+h+3,f'Cible {ref:g}',8,'#D64545')
 header('Synthèse A3 paysage - les détails non affichés figurent en annexe')
 margin=30;gap=12;cw=(W-2*margin-2*gap)/3; top=H-98; rh=(top-44-2*gap)/3
 blocks=[('01  Cadrage','etape_1'),('02  Situation initiale','etape_2'),('03  Objectif','etape_3'),('04  Causes et preuves','etape_4'),('05  Contremesures','etape_5'),('06  Vérification','etape_6'),('07  Standardisation','etape_7'),('08  Bilan financier','financier')]
 for i,(title,k) in enumerate(blocks):
  col=i%3;row=i//3;x=margin+col*(cw+gap);y=top-(row+1)*rh-row*gap;panel(x,y,cw,rh,title)
  if k=='etape_2' and maintenance and monthly is not None:
   excerpt(sections.get(k,'Non renseigné'),x+12,y+rh-46,cw-24,62);bars(monthly.head(5),'Période','MTTR (min)',x+12,y+15,cw-24,rh-125,target)
  else: excerpt(sections.get(k,'Non renseigné'),x+12,y+rh-46,cw-24,rh-58)
 if version=='C':
  x=margin+2*(cw+gap); y=top-3*rh-2*gap
  panel(x,y,cw,rh,'09  Réserves de l’enquête')
  excerpt(meta.get('reserves','Validation terrain requise.'),x+12,y+rh-46,cw-24,rh-58)
 else:
  x=margin+2*(cw+gap);y=top-3*rh-2*gap;panel(x,y,cw,rh,'09  Pareto initial | '+units);bars(causes.head(5) if causes is not None else None,'Libellé',metric,x+12,y+20,cw-24,rh-75);label(x+12,y+6,'Top 5 des libellés - pas une preuve causale',8,GRAY)
 c.showPage()
 # graphical root cause map, no unsupported causal conclusions
 header('Analyse des causes - catégories et vérification')
 panel(30, H-390,W-60,290,'Ishikawa 5M | pistes de vérification')
 cy=H-250; c.setStrokeColor(HexColor(accent));c.setLineWidth(2);c.line(70,cy,W-220,cy);c.line(W-230,cy+5,W-220,cy);c.line(W-230,cy-5,W-220,cy);para('Effet étudié : '+('arrêts / MTTR' if maintenance else meta.get('indicateur','Défaut')),W-210,cy+18,160,12)
 defaults={'Machine':'État, réglage, usure : à vérifier','Matière':'Conformité et géométrie : à vérifier','Milieu':'Conditions de production : à vérifier','Méthode':'Procédure, réglage et maintenance : à vérifier',"Main-d’œuvre":'Formation et maîtrise : à vérifier'}
 for i,(name,txt) in enumerate((fish or defaults).items()):
  xx=100+(i//2)*285; up=i%2==0; yy=cy+85 if up else cy-85;c.setStrokeColor(HexColor(accent));c.line(xx,yy,xx+100,cy);label(xx+12,yy+9 if up else yy-12,name,12,accent,True);excerpt(txt,xx+12,yy-3 if up else yy-20,225,55)
 panel(30,55,W-60,H-465,'5 Pourquoi | chaîne à établir et preuve à collecter')
 chain=whys or ['Quel phénomène exact est observé ?','Quel mécanisme immédiat explique le phénomène ?','Pourquoi ce mécanisme apparaît-il ?','Quelle condition technique ou organisationnelle le permet ?','Quelle cause contrôlable explique la récurrence ?']
 chain=list(chain[:5])+["Non établi - preuve à recueillir"]*max(0,5-len(chain))
 for i,t in enumerate(chain[:5]):
  xx=45+i*(W-90)/5; ww=(W-90)/5-12;c.setFillColor(HexColor('#EAF0FA'));c.roundRect(xx,155,ww,160,8,fill=1,stroke=0);label(xx+10,295,f'POURQUOI {i+1}',10,accent,True);excerpt(t,xx+10,278,ww-20,109)
  if i<4:
   c.setStrokeColor(HexColor(accent)); c.line(xx+ww+1,235,xx+ww+10,235)
 label(45,80,'Validation : observation, mesure ou essai contrôlé requis ; une chaîne non renseignée n’est pas une cause démontrée.',11,GRAY);c.showPage()
 # Evidence dashboard, Pareto cumulative percentage and ML profiles.
 if version=='C':
  header('Conseils techniques distincts des observations du participant')
  for index,(title,field) in enumerate([('Objectif fixé par le participant','objectif'),('Hypothèses techniques à départager','piste'),('Contrôle proposé, à autoriser sur site','controle'),('Points en attente de vérification','reserves')]):
   y=H-257-index*173
   panel(30,y,W-60,152,title)
   excerpt(meta.get(field,'À renseigner'),46,y+100,W-95,90)
  c.showPage()
 else:
  header('Données initiales communes - aide à la décision, pas preuve de causalité')
  panel(30,H-480,W-60,380,'Pareto historique | 10 premiers libellés et répartition relative')
  if causes is not None and not causes.empty:
   subset=causes.head(10); x0=355; yy=H-157; step=29; span=W-450; vmax=max(float(subset[metric].max()),1); points=[]
   for i,(_,r) in enumerate(subset.iterrows()):
    y=yy-i*step; label(45,y,clean(r['Libellé'])[:54],10,GRAY); bw=span*.62*float(r[metric])/vmax
    c.setFillColor(HexColor(accent));c.roundRect(x0,y-3,max(bw,1),12,3,fill=1,stroke=0);label(x0+bw+5,y,f"{r[metric]:.3g} {units}",9)
    xx=x0+span*float(r['Cumul (%)'])/100;points.append((xx,y+15))
   c.setStrokeColor(HexColor(GOLD));c.setLineWidth(1.5)
   for a,bp in zip(points,points[1:]):c.line(*a,*bp)
   for (xx,y),(_,r) in zip(points,subset.iterrows()):
    c.setFillColor(HexColor(GOLD));c.circle(xx,y,3,fill=1,stroke=0);label(xx+5,y+2,f"{r['Cumul (%)']:.1f}%",8,GOLD)
   label(45,H-463,'Barres : '+units+' | Courbe : part cumulée du Pareto sélectionné (source dans annexe)',10,GRAY)
  panel(30,55,W-60,H-550,'Profil statistique des pannes' if (version=='B' and maintenance) else 'Contrôles et données à confirmer')
  if version=='B' and maintenance and causes is not None and not causes.empty:
   x0=85;y0=85;ww=W-210;hh=max(35,H-630); xmax=max(float(causes['Pannes'].max()),1);ymax=max(float(causes['MTTR (min)'].max()),1)
   c.setStrokeColor(HexColor(GRAY));c.line(x0,y0,x0+ww,y0);c.line(x0,y0,x0,y0+hh)
   palette=[BLUE,TEAL,GOLD]
   for _,r in causes.iterrows():
    xx=x0+ww*float(r['Pannes'])/xmax; y=y0+hh*float(r['MTTR (min)'])/ymax; group=str(r['Groupe ML']); clr=palette[int(group)%3] if group.isdigit() else GRAY
    c.setFillColor(HexColor(clr));c.setStrokeColor(HexColor('#D64545' if r['Atypique ML'] else clr));c.circle(xx,y,4 if r['Atypique ML'] else 2.5,fill=1,stroke=1)
   label(x0,70,f'Fréquence : 0 à {xmax:g} pannes',9,GRAY);label(x0, y0+hh+6,f'MTTR : 0 à {ymax:.1f} min',9,GRAY);label(W-350,70,'Couleurs = groupes ; contour rouge = atypique',9,GRAY)
  else:
   excerpt('\n'.join(warnings) or 'Vérifier les unités, le périmètre, les preuves et les dates.',45,H-525,W-90,H-590)
  c.showPage()
 # detail pages with safe pagination
 header('Annexe - contenu intégral, traçabilité et limites'); yy=H-110
 def nextpage():
  nonlocal yy
  c.showPage();header('Annexe - suite');yy=H-110
 def write(title,txt):
  nonlocal yy
  if yy<100:nextpage()
  label(35,yy,title,13,accent,True);yy-=20
  for line in clean(txt).splitlines() or ['Non renseigné']:
   if not line.strip():continue
   for part in textwrap.wrap(line,width=145,break_long_words=True,break_on_hyphens=False) or ['']:
    if yy<55:nextpage()
    h=para(part,35,yy,W-70,11);yy-=h+3
  yy-=13
 for k,t in SECTIONS:write(t,sections.get(k,'Non renseigné'))
 if fish:write('Ishikawa 5M — détail', '\n'.join(f'{k} : {v}' for k,v in fish.items()))
 if whys:write('5 Pourquoi — détail', '\n'.join(f'{i+1}. {v}' for i,v in enumerate(whys)))
 if warnings:write('Contrôles de cohérence','\n'.join(warnings))
 if causes is not None and version=='B':write('ML exploratoire - observations atypiques',causes[['Libellé','Groupe ML','Atypique ML']].to_string(index=False))
 if annex:
  for k,t in SECTIONS:write('Original / '+t,annex.get(k,''))
 c.save();return b.getvalue()
