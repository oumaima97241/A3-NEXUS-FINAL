"""Version C : IA explicative (coach). Elle questionne, elle ne remplit jamais la fiche."""
import json
import os

from core.llm import appeler_llm, parse_json

_CHEMIN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "config", "questions_coach.json")
with open(_CHEMIN, encoding="utf-8") as f:
    BANQUE = json.load(f)

TYPES = {"question", "relance", "etape_couverte"}
MOTS_VAGUES = ("je pense", "peut-être", "peut etre", "sûrement", "surement", "probablement",
               "je ne sais pas", "aucune idée", "on verra", "normalement", "à peu près", "environ")


def reponse_vague(texte: str) -> bool:
    t = (texte or "").strip().lower()
    if len(t) < 20:
        return True
    a_un_fait = any(ch.isdigit() for ch in t) or "!" in t or "onglet" in t
    return any(m in t for m in MOTS_VAGUES) and not a_un_fait


def questions_etape(etape: str) -> list:
    return BANQUE["etapes"][etape]["questions"]


def question_suivante_banque(etape: str, historique: list) -> dict:
    """Mode hors ligne : questions de l'annexe A dans l'ordre, relance si réponse vague."""
    if historique:
        dernier = historique[-1]
        if dernier.get("type") != "relance" and reponse_vague(dernier.get("reponse", "")):
            return {"type": "relance", "question_banque": dernier.get("question_banque", ""),
                    "question": "Pouvez-vous préciser avec un fait vérifiable : un chiffre, une date, "
                                "un onglet ou une observation terrain ?",
                    "motif": "Réponse jugée vague (aucun fait ni chiffre)."}
    deja = {h.get("question_banque") for h in historique}
    for q in questions_etape(etape) + BANQUE["transversales"]:
        if q not in deja:
            return {"type": "question", "question_banque": q, "question": q, "motif": "Banque de questions (annexe A)."}
    return {"type": "etape_couverte", "question_banque": "", "question": "",
            "motif": "Toutes les questions de l'étape ont été posées."}


SYSTEM_COACH = """Tu es un coach A3 (méthode Lean) qui accompagne une équipe. Tu es une IA EXPLICATIVE : tu fais réfléchir, tu ne produis pas.
RÈGLES ABSOLUES :
1. Une seule question à la fois, courte.
2. Tu ne donnes JAMAIS la réponse : aucune cause, aucun chiffre, aucune action, aucun texte à recopier dans la fiche.
3. Tu choisis tes questions dans la banque fournie pour l'étape en cours (ou dans les questions transversales). Tu peux la reformuler, ou donner un exemple générique d'une autre industrie si l'équipe bloque.
4. Si la dernière réponse est vague (opinion, pas de fait, pas de chiffre, pas de source), tu RELANCES sur le même point au lieu de passer à la suite.
5. Tu peux t'appuyer sur les données brutes et sur le brouillon de l'équipe pour repérer une incohérence (totaux qui diffèrent, cause du Pareto absente, objectif à deux valeurs...) et la questionner, en indiquant où regarder (onglet), sans donner la valeur correcte.
6. Quand les questions utiles de l'étape ont été traitées et que le brouillon est étayé, réponds type "etape_couverte".
Réponds uniquement par un objet JSON :
{"type": "question" | "relance" | "etape_couverte",
 "question": "la question posée à l'équipe (vide si etape_couverte)",
 "question_banque": "texte exact de la question de la banque dont elle découle",
 "motif": "une phrase courte : pourquoi cette question maintenant"}
Sois bref : une question de moins de 30 mots."""


def question_suivante_ia(config: dict, etape: str, titre: str, historique: list,
                         brouillon: str, donnees: str) -> dict:
    """Question suivante du coach.
    Pour la vitesse : contexte court, réponse limitée, et parties fixes AU DÉBUT du message
    (données puis banque de l'étape) : Ollama réutilise alors le calcul déjà fait à la question précédente."""
    hist = "\n".join(f"- [{h['type']}] Coach : {h['question']}\n  Équipe : {h['reponse']}" for h in historique[-6:]) \
        or "(aucun échange pour l'instant)"
    user = (f"{donnees}\n\n"
            f"Étape en cours : {titre}\nBanque de questions de cette étape :\n" +
            "\n".join(f"- {q}" for q in questions_etape(etape)) +
            "\nQuestions transversales :\n" + "\n".join(f"- {q}" for q in BANQUE["transversales"]) +
            f"\n\nÉchanges sur cette étape :\n{hist}\n\n"
            f"Ce que l'équipe a déjà répondu :\n{brouillon.strip() or '(rien)'}")
    rep = parse_json(appeler_llm(config, SYSTEM_COACH, user, temperature=0.3, max_tokens=220, timeout=None))
    t = str(rep.get("type", "question")).strip().lower()
    if t not in TYPES:
        t = "question"
    q = str(rep.get("question", "")).strip()
    if t != "etape_couverte" and not q:
        raise ValueError("Le coach n'a renvoyé aucune question.")
    if q.count("?") > 1:
        q = q[:q.index("?") + 1]
    return {"type": t, "question": q, "question_banque": str(rep.get("question_banque", "")).strip(),
            "motif": str(rep.get("motif", "")).strip()}


def effet_sur_fiche(avant: str, apres: str) -> str:
    a, b = (avant or "").strip(), (apres or "").strip()
    if a == b:
        return "aucun"
    if not a or b.startswith(a):
        return "ajouté"
    return "modifié"


# ---------------- Génération finale de la fiche C à partir des réponses de l'équipe ----------------
SYSTEM_SYNTHESE_C = """Tu mets en forme la fiche A3 d'une équipe à partir de SES réponses aux questions d'un coach.
RÈGLES ABSOLUES :
1. Utilise UNIQUEMENT ce que l'équipe a répondu. N'ajoute aucun fait, chiffre, cause, action, nom ou date qui ne figure pas dans ses réponses.
2. Garde les chiffres et les sources exactement comme l'équipe les a écrits (ex. [ML!C7], [Table!B12]).
3. Reformule seulement pour rendre le texte clair : phrases courtes ou listes avec des tirets. Pas de titre, pas de gras, pas d'emoji.
4. Si une étape n'a reçu aucune réponse utile, écris exactement : "Non traité pendant le coaching".
5. Le bloc financier reprend uniquement les montants donnés par l'équipe ; sinon "Non traité pendant le coaching".
Réponds uniquement par un objet JSON avec les clés demandées."""


def _reponses_utiles(journal: list, etape: str) -> list:
    """Réponses retenues : ni passées, ni jugées vagues (une réponse suivie d'une relance est remplacée par la suivante)."""
    ech = [e for e in journal if e["etape"] == etape]
    res = []
    for i, e in enumerate(ech):
        if not e["reponse"].strip() or e["reponse"] == "(question passée)":
            continue
        if i + 1 < len(ech) and ech[i + 1].get("type") == "relance":
            continue
        res.append(e)
    return res


def generer_fiche_C(config: dict, journal: list, sections: list, progression=None) -> dict:
    blocs = []
    for k, titre in sections:
        if k == "financier":
            continue
        rep = _reponses_utiles(journal, k)
        blocs.append(f"### {k} — {titre}\n" + ("\n".join(f"Q : {e['question']}\nR : {e['reponse']}" for e in rep)
                                                 or "(aucune réponse)"))
    cles = "\n".join(f'- "{k}" : {t}' for k, t in sections)
    user = "\n\n".join(blocs) + f"\n\nRéponds par un objet JSON avec exactement ces clés :\n{cles}"
    from core.generation import normaliser
    brut = appeler_llm(config, SYSTEM_SYNTHESE_C, user, temperature=0.1, progression=progression)
    return normaliser(parse_json(brut), "Non traité pendant le coaching"), brut


def generer_fiche_C_auto(journal: list, sections: list) -> dict:
    """Sans modèle de langage : les réponses de l'équipe, mises en liste, étape par étape."""
    res = {}
    for k, _ in sections:
        src = "etape_6" if k == "financier" else k
        rep = _reponses_utiles(journal, src)
        if k == "financier":
            rep = [e for e in rep if any(m in e["reponse"].lower() for m in ("€", "mad", "dh", "coût", "cout", "bénéfice", "benefice", "gain"))]
        res[k] = "\n".join(f"- {e['reponse'].strip()}" for e in rep) or "Non traité pendant le coaching"
    return res
