"""Structure commune de la fiche A3 : les trois versions (A, B, C) ont exactement les mêmes sections."""

SECTIONS = [
    ("etape_1", "1. Clarification du problème et confinement"),
    ("etape_2", "2. Analyse de la situation actuelle"),
    ("etape_3", "3. Fixation de l'objectif"),
    ("etape_4", "4. Analyse des causes racines"),
    ("etape_5", "5. Développement et planification des contremesures"),
    ("etape_6", "6. Vérification des résultats"),
    ("etape_7", "7. Standardisation et partage"),
    ("financier", "Bloc financier (bénéfice, coût, rapport B/C)"),
]
CLES = [k for k, _ in SECTIONS]
TITRES = dict(SECTIONS)
ETAPES = CLES[:7]  # les 7 étapes coachées ; le bloc financier est rédigé avec l'étape 6

VERSIONS = {
    "A": "A3 classique (référence)",
    "B": "IA classique (machine learning)",
    "C": "IA explicative (chatbot coach)",
}

# Statut par défaut d'une section modifiée, selon la version
STATUT_DEFAUT = {"A": "Référence", "B": "Proposé", "C": "Généré – à valider"}


def section_vide(statut: str) -> dict:
    return {"contenu": "", "statut": statut, "valide_par": None, "date_validation": None, "commentaire": ""}


def version_vide(v: str) -> dict:
    return {"sections": {k: section_vide(STATUT_DEFAUT[v]) for k in CLES}, "meta": {"rev": 0}}


def est_remplie(texte: str) -> bool:
    t = (texte or "").strip().lower()
    return bool(t) and not t.startswith(("donnée manquante", "absent de la fiche", "non traité pendant"))
