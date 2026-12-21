"""Version A — fiche A3 classique : lue telle quelle dans l'Excel, sans IA et sans rien remplir.

Chaque onglet du classeur est rattaché à une section de la fiche commune (devinée d'après son nom,
modifiable). Le contenu d'une section = le texte des onglets rattachés, mis en forme pour être lisible
(pourcentages, dates et nombres comme dans Excel, sans erreurs Excel ni caractères parasites).
"""
import datetime
import re

from openpyxl import load_workbook
from openpyxl.utils.cell import column_index_from_string, coordinate_from_string

from core import a3
from core.texte import nettoyer

IGNORER = "ignorer"
CHOIX = a3.CLES + [IGNORER]

# Ordre important : les mots-clés de contenu passent avant la numérotation « STEPn »,
# car la numérotation des fiches de l'usine ne suit pas toujours les 7 étapes communes.
_REGLES = [
    (r"example|exemple", IGNORER),
    (r"^feuil\s*\d*$|^sheet\s*\d*$", IGNORER),
    (r"saving|benefit|cost|calcul sav|gain", "financier"),
    (r"target|objectif|cible", "etape_3"),
    (r"pareto|gap|synth|donn|oee par|mois le plus|scrap vs", "etape_2"),
    (r"fishbone|ishikawa|5\s*m\b|verification plan|5\s*why|why|root|cause|drc", "etape_4"),
    (r"analys", "etape_2"),
    (r"contermeasure|countermeasure|contre\s*mesure|action|road\s*map|planning|plan\b", "etape_5"),
    (r"check|follow|suivi|result", "etape_6"),
    (r"standard", "etape_7"),
    (r"a3 form|grille a3|^a3\b", "etape_1"),
    (r"step\s*0?1\b", "etape_1"),
    (r"step\s*0?2\b", "etape_2"),
    (r"step\s*0?3\b", "etape_5"),   # dans ces fiches, STEP3 = plan de projet
    (r"step\s*0?4\b", "etape_4"),
    (r"step\s*0?5\b", "etape_5"),
    (r"step\s*0?6\b", "etape_6"),
    (r"step\s*0?7\b", "etape_7"),
]


def _norm(nom: str) -> str:
    return re.sub(r"[\s\-_]+", " ", nom.lower()).strip()


def deviner_section(nom_onglet: str) -> str:
    n = _norm(nom_onglet)
    for motif, section in _REGLES:
        if re.search(motif, n):
            return section
    return IGNORER


# ---------------- Lecture lisible (avec les formats d'affichage d'Excel) ----------------
def _nombre_fr(x: float, decimales: int) -> str:
    s = f"{x:,.{decimales}f}".replace(",", " ").replace(".", ",")
    if "," in s:
        s = s.rstrip("0").rstrip(",")
    return s


def formater(valeur, format_excel: str = "General") -> str:
    """Valeur telle qu'un lecteur la verrait dans Excel."""
    if valeur is None:
        return ""
    if isinstance(valeur, bool):
        return "Oui" if valeur else "Non"
    if isinstance(valeur, datetime.datetime):
        return valeur.strftime("%d/%m/%Y") if valeur.time() == datetime.time(0) else valeur.strftime("%d/%m/%Y %H:%M")
    if isinstance(valeur, datetime.date):
        return valeur.strftime("%d/%m/%Y")
    if isinstance(valeur, datetime.time):
        return valeur.strftime("%H:%M")
    fmt = (format_excel or "General")
    if isinstance(valeur, (int, float)):
        if "%" in fmt:
            dec = len(fmt.split(".")[1].split("%")[0]) if "." in fmt else 0
            return f"{_nombre_fr(valeur * 100, max(dec, 0))} %"
        if isinstance(valeur, int) or float(valeur).is_integer():
            return _nombre_fr(float(valeur), 0)
        a = abs(valeur)
        dec = 2 if a >= 1 else (3 if a >= 0.01 else 4)
        return _nombre_fr(valeur, dec)
    s = str(valeur).replace("_x000D_", "").strip()
    return re.sub(r"\s+", " ", s)


def lire_affichage(chemin: str) -> dict:
    """{onglet: {coordonnée: texte affiché}} — formats Excel appliqués, cellules vides ignorées."""
    wb = load_workbook(chemin, data_only=True, read_only=True)
    res = {}
    try:
        for ws in wb.worksheets:
            cellules = {}
            for ligne in ws.iter_rows():
                for cell in ligne:
                    v = getattr(cell, "value", None)
                    if v is None or (isinstance(v, str) and not v.strip()):
                        continue
                    txt = formater(v, getattr(cell, "number_format", "General"))
                    if txt and not txt.startswith("#"):
                        cellules[cell.coordinate] = txt
            res[ws.title] = cellules
    finally:
        wb.close()
    return res


def _pos(coord: str):
    col, row = coordinate_from_string(coord)
    return row, column_index_from_string(col)


def texte_onglet(cellules: dict, max_lignes: int = 400) -> str:
    """Une ligne Excel = une ligne de texte. « Libellé : valeur » quand la ligne a un libellé suivi de valeurs."""
    par_ligne = {}
    for coord, v in cellules.items():
        r, c = _pos(coord)
        par_ligne.setdefault(r, []).append((c, str(v)))
    lignes = []
    for r in sorted(par_ligne)[:max_lignes]:
        vals = [v for _, v in sorted(par_ligne[r]) if v.strip()]
        if not vals:
            continue
        if len(vals) >= 2 and not re.match(r"^[-\d\s,.%]+$", vals[0]):
            lignes.append(f"{vals[0]} : {', '.join(vals[1:])}")
        else:
            lignes.append(", ".join(vals))
    return nettoyer("\n".join(lignes))


def construire_sections(classeur_affichage: dict, mapping: dict) -> dict:
    """{section: texte} à partir des onglets rattachés à chaque section."""
    res = {k: [] for k in a3.CLES}
    for onglet, cellules in classeur_affichage.items():
        section = mapping.get(onglet, deviner_section(onglet))
        if section in res and cellules:
            texte = texte_onglet(cellules)
            if texte:
                res[section].append(f"Onglet {onglet.strip()}\n{texte}")
    return {k: ("\n\n".join(v) if v else "Absent de la fiche classique") for k, v in res.items()}
