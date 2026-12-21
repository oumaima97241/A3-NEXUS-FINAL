"""Appel générique aux modèles (Ollama local, OpenAI, Gemini) avec la bibliothèque standard."""
import json
import socket
import urllib.error
import urllib.request

OLLAMA = "Ollama (local – confidentiel)"
GEMINI = "Google Gemini (API)"
OPENAI = "OpenAI (API)"
AUCUN = "Aucun (hors ligne)"
FOURNISSEURS = [OLLAMA, GEMINI, OPENAI, AUCUN]


class ErreurLLM(Exception):
    pass


def _post(url: str, payload: dict, headers: dict, timeout: int) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        corps = e.read().decode("utf-8", "replace")[:500]
        raise ErreurLLM(f"Erreur HTTP {e.code} : {corps}") from e
    except urllib.error.URLError as e:
        raise ErreurLLM(f"Service IA injoignable : {e.reason}") from e
    except (socket.timeout, TimeoutError) as e:
        raise ErreurLLM("Le service IA n'a pas répondu à temps.") from e


def _ollama_stream(url: str, payload: dict, timeout: int, progression=None) -> str:
    """Appel Ollama en streaming : le délai s'applique à chaque morceau reçu, pas à la réponse entière,
    et la progression peut être affichée pendant la rédaction."""
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    morceaux = []
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            for ligne in r:
                if not ligne.strip():
                    continue
                obj = json.loads(ligne.decode("utf-8"))
                if obj.get("error"):
                    raise ErreurLLM(f"Ollama : {obj['error']}")
                morceaux.append(obj.get("message", {}).get("content", ""))
                if progression:
                    progression(sum(len(m) for m in morceaux))
                if obj.get("done"):
                    break
    except urllib.error.HTTPError as e:
        corps = e.read().decode("utf-8", "replace")[:500]
        raise ErreurLLM(f"Erreur HTTP {e.code} : {corps}") from e
    except urllib.error.URLError as e:
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            raise ErreurLLM(_MSG_DELAI.format(timeout=timeout)) from e
        raise ErreurLLM(f"Ollama injoignable ({e.reason}). Vérifiez qu'Ollama est lancé.") from e
    except (socket.timeout, TimeoutError) as e:
        raise ErreurLLM(_MSG_DELAI.format(timeout=timeout)) from e
    return "".join(morceaux)


_MSG_DELAI = ("Le modèle n'a rien renvoyé pendant {timeout} s. Sur un PC sans carte graphique, la lecture des "
              "données peut être très longue : augmentez le délai, réduisez les tables envoyées "
              "(bouton « Sélection légère »), ou utilisez un modèle plus petit.")


def tester(config: dict) -> str:
    """Petit appel pour vérifier que le moteur répond."""
    return appeler_llm(config, "Réponds en un mot.", "Dis bonjour.", json_mode=False, timeout=120)


def appeler_llm(config: dict, system: str, user: str, json_mode: bool = True,
                temperature: float = 0.1, timeout: int = None, progression=None, max_tokens: int = None) -> str:
    """max_tokens : longueur maximale de la réponse (réponses courtes = plus rapides, ex. une question du coach)."""
    timeout = int(timeout or config.get("timeout") or 300)
    f = config.get("fournisseur")
    modele = config.get("modele")
    cle = config.get("api_key", "")
    try:
        if f == OLLAMA:
            payload = {"model": modele, "stream": True,
                       "options": {"temperature": temperature, "num_ctx": int(config.get("num_ctx") or 32768),
                                   "num_predict": int(max_tokens or -1)},
                       "keep_alive": "30m",   # le modèle reste chargé entre deux questions
                       "messages": [{"role": "system", "content": system},
                                    {"role": "user", "content": user}]}
            if json_mode:
                payload["format"] = "json"
            url = f"{config.get('ollama_url', 'http://localhost:11434').rstrip('/')}/api/chat"
            return _ollama_stream(url, payload, timeout, progression)

        if f == OPENAI:
            if not cle:
                raise ErreurLLM("Clé API OpenAI manquante.")
            payload = {"model": modele, "temperature": temperature,
                       "messages": [{"role": "system", "content": system},
                                    {"role": "user", "content": user}]}
            if json_mode:
                payload["response_format"] = {"type": "json_object"}
            if max_tokens:
                payload["max_tokens"] = int(max_tokens)
            data = _post("https://api.openai.com/v1/chat/completions", payload,
                         {"Authorization": f"Bearer {cle}"}, timeout)
            return data["choices"][0]["message"]["content"]

        if f == GEMINI:
            if not cle:
                raise ErreurLLM("Clé API Gemini manquante.")
            gen = {"temperature": temperature}
            if max_tokens:
                gen["maxOutputTokens"] = int(max_tokens)
            if json_mode:
                gen["responseMimeType"] = "application/json"
            payload = {"systemInstruction": {"parts": [{"text": system}]},
                       "contents": [{"role": "user", "parts": [{"text": user}]}],
                       "generationConfig": gen}
            url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
                   f"{modele}:generateContent")
            data = _post(url, payload, {"x-goog-api-key": cle}, timeout)
            return data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError) as e:
        raise ErreurLLM(f"Réponse inattendue du service IA : {e}") from e

    raise ErreurLLM("Aucun moteur IA sélectionné (mode hors ligne).")


def parse_json(texte: str) -> dict:
    t = (texte or "").strip()
    if "```" in t:
        morceaux = t.split("```")
        if len(morceaux) >= 3:
            t = morceaux[1]
            if t.lower().startswith("json"):
                t = t[4:]
    t = t.strip()
    try:
        obj = json.loads(t)
    except json.JSONDecodeError:
        debut, fin = t.find("{"), t.rfind("}")
        if debut == -1 or fin <= debut:
            raise ErreurLLM("La réponse de l'IA n'est pas un JSON valide.")
        try:
            obj = json.loads(t[debut:fin + 1])
        except json.JSONDecodeError as e:
            raise ErreurLLM(f"La réponse de l'IA n'est pas un JSON valide : {e}") from e
    if not isinstance(obj, dict):
        raise ErreurLLM("La réponse de l'IA n'est pas un objet JSON.")
    return obj
