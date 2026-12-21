"""Texte propre pour l'affichage et les PDF : aucun signe non reconnu.

Le contenu enregistré garde ses sources [Table!Cellule] (pour le contrôle des chiffres) ;
seul l'affichage et l'impression passent par nettoyer().
"""
import re
import unicodedata

RE_CITATION = re.compile(r"\s*\[\s*'?[^\[\]!']+?'?\s*!\s*\$?[A-Za-z]{1,3}\$?\d+(?::\$?[A-Za-z]{1,3}\$?\d+)?\s*\]")
RE_ERREUR_EXCEL = re.compile(r"#(?:DIV/0!|N/A|REF!|VALUE!|VALEUR!|NAME\?|NOM\?|NUM!|NULL!|NUL!)")
RE_CLE_TECHNIQUE = re.compile(r"^\s*[a-z]+(?:_[a-z0-9]+)+\s*:\s*", re.IGNORECASE)

REMPLACEMENTS = {
    " ": " ", " ": " ", " ": " ", "​": "", "‍": "", "﻿": "", "️": "",
    "_x000D_": "", "\r": "", "\t": " ",
    "→": "-", "⇒": "-", "➜": "-", "▶": "", "►": "", "▸": "", "◆": "", "■": "", "□": "", "●": "",
    "≈": "environ ", "≃": "environ ", "≤": "<=", "≥": ">=", "≠": "différent de ", "×": "x", "÷": "/",
    "✓": "", "✔": "", "✗": "", "✘": "", "✏": "", "⚠": "Attention :",
    "“": "\"", "”": "\"", "‘": "'", "’": "'", "…": "...", "—": "-", "–": "-",
}


def _sans_symboles(s: str) -> str:
    """Supprime emojis et pictogrammes (catégories Unicode So / Cs / Co)."""
    return "".join(ch for ch in s if unicodedata.category(ch) not in ("So", "Cs", "Co", "Cn"))


def nettoyer(texte: str, sources: bool = False) -> str:
    """Texte lisible : sans sources (sauf demande), sans markdown, sans emojis, puces uniformes."""
    s = str(texte or "")
    for a, b in REMPLACEMENTS.items():
        s = s.replace(a, b)
    if not sources:
        s = RE_CITATION.sub("", s)
    s = RE_ERREUR_EXCEL.sub("", s)
    s = _sans_symboles(s)
    lignes = []
    for ligne in s.split("\n"):
        l = ligne.strip()
        l = re.sub(r"^#{1,6}\s*", "", l)                 # titres markdown
        l = l.replace("**", "").replace("__", "").replace("`", "")
        l = RE_CLE_TECHNIQUE.sub("", l)                   # « action_1 : … » -> « … »
        puce = re.match(r"^(?:[-*•·]|\d+[.)])\s+", l)
        if puce:
            num = re.match(r"^(\d+)[.)]\s+", l)
            l = (f"{num.group(1)}. " if num else "• ") + l[puce.end():].strip()
        l = re.sub(r"\s{2,}", " ", l)
        l = re.sub(r"(\s*\|\s*)+", " | ", l).strip(" |")     # barres orphelines
        l = re.sub(r"\s+([,.)])", r"\1", l).replace("( ", "(").replace("()", "")
        l = re.sub(r"(?<=\w):", " :", l) if re.search(r"\w:\s", l) else l
        lignes.append(l)
    # pas plus d'une ligne vide de suite, pas de doublons consécutifs
    propre = []
    for l in lignes:
        if (not l and propre and not propre[-1]) or (l and propre and l == propre[-1]):
            continue
        propre.append(l)
    return "\n".join(propre).strip()


def compatible_police(texte: str, police_unicode: bool) -> str:
    """Pour une police standard PDF (Helvetica = Windows-1252), remplace ce qu'elle ne sait pas dessiner."""
    if police_unicode:
        return texte
    out = []
    for ch in texte:
        try:
            ch.encode("cp1252")
            out.append(ch)
        except UnicodeEncodeError:
            base = unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode()
            out.append(base)
    return "".join(out)
