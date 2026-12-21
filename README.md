# A3 NEXUS 3.0

## Démarrage sous Windows

1. Fermez l’ancienne plateforme avec Ctrl+C dans son terminal. Faites **Extraire tout** dans un nouveau dossier, par exemple Documents\\Nexus3.
2. Ouvrez le dossier extrait qui contient directement app.py et requirements.txt. Double-cliquez sur **LANCER_A3.cmd**. Python 3.10 à 3.13 est requis. Python 3.11 ou 3.12 est conseillé.
3. Internet est nécessaire lors de la première installation. Le lanceur crée un environnement isolé .venv, installe les bibliothèques, vérifie l’interface sur un exemple et ouvre Streamlit. Gardez la fenêtre ouverte. Si besoin, copiez l’adresse locale affichée dans le navigateur.
4. Vérifiez la mention « A3 NEXUS 3.0 » sous le bandeau. L’adresse de l’ancienne application peut rester ouverte dans un autre onglet.

Dans le terminal PowerShell de VS Code, ouvrez ce même dossier puis exécutez

```powershell
.\\LANCER_A3.cmd
```

Pour un lancement manuel sous Windows

```powershell
python -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install --timeout 300 --retries 10 -r requirements.txt
.\\.venv\\Scripts\\python.exe -m streamlit run app.py
```

## Premier essai

- Chargez exemples/Qualite_scrap.csv. Vous pouvez saisir une situation initiale de 0,42 % et un objectif de 0,15 % pour cette démonstration fictive. Entrez 0,15 et non 15.
- Dans Dossier, contrôlez les lignes reconnues, le problème et les unités. Cochez la confirmation et cliquez sur **Lancer l’analyse comparative**.
- **A** transcrit l’historique selon les rubriques sélectionnées. Un tableau de mesures seul ne reconstitue pas une étude humaine complète.
- **B** classe les pertes. Les groupes statistiques et anomalies sont exploratoires et dépendent du nombre de lignes et de la variabilité. Validez les hypothèses dans Investigation et coûts.
- **C** pose des questions. Répondez, puis cliquez sur **Construire la fiche C à partir des réponses**. Le coach adaptatif par défaut fonctionne sans clé. Le mode OpenAI facultatif transmet du contexte à un tiers avec votre accord et peut occasionner des frais.
- Dans Comparaison, saisissez les notes et temps mesurés. La simulation est hypothétique. Les exports PDF paysage sont en bas de page. Les versions incomplètes sont des brouillons. Sauvegardez le dialogue en JSON avant de changer la source ou le cadrage, qui réinitialisent le travail.
- Les deux exemples sont fictifs. Aucune fiche industrielle d’origine n’est distribuée.

## Dépannage et tests

Consultez GUIDE_IMPORT_UNIVERSEL.md pour les formats et les limites. Si pip affiche Read timed out, vérifiez Internet et relancez le même lanceur. Si une ancienne application signale encore une variable names absente, fermez son terminal et ouvrez le nouveau dossier.

Après installation, les vérifications peuvent être relancées dans le terminal

```powershell
.\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v
.\\.venv\\Scripts\\python.exe verifier_interface.py
```

Le second test utilise Streamlit AppTest et injecte un CSV fictif à la place du dépôt manuel.

## Streamlit Community Cloud

Déposez dans un dépôt GitHub le contenu décompressé avec app.py à la racine, requirements.txt, packages.txt, config, core et les autres fichiers sources. N’incluez aucun secret, document industriel, environnement .venv ou fichier de session. Dans share.streamlit.io, choisissez le dépôt, la branche et app.py avec Python 3.11 ou 3.12. packages.txt installe Tesseract sur l’hébergement Linux. Sur un espace public, utilisez exclusivement des données fictives ou autorisées. Les fichiers sont traités sur le serveur. L’application ne constitue pas un système d’archivage sécurisé.
