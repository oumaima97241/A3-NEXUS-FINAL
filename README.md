# A3 NEXUS 4.0 · Coach terrain

## Si votre V3 est déjà sur Streamlit

Sauvegardez le dialogue existant avant de mettre à jour l’application. Une sauvegarde V3 reste consultable en JSON, mais ne se recharge pas dans ce nouveau parcours indépendant. Dans GitHub, ouvrez le dépôt qui contient app.py. Décompressez le ZIP de mise à jour V4, puis déposez son contenu à la racine en conservant le dossier core. Validez avec Commit changes. Streamlit reconstruit l’application si elle suit cette branche. Aucun changement de dépendances. Vérifiez que la page propose « Coach terrain · sans fiche ».

## Commencer la méthode C sans A ni B

1. Choisissez **Coach terrain · sans fiche**. L’ingénieur saisit le problème, le périmètre, l’indicateur, la valeur initiale et la cible. Tous ces éléments doivent être disponibles avant l’enquête.
2. Exemple de cadrage E-K9. Problème de rebut sur la ligne d’assemblage. Saisissez la référence et la période exactes. Entrez 0,42 et 0,15 si ces taux correspondent bien au périmètre étudié. La baisse visée est de 0,27 point, soit 64,29 % en valeur relative. Ne confondez pas un taux de rebut en pièces avec un ratio coût de rebut sur ventes.
3. Répondez à partir de vos observations. En l’absence de preuve, sélectionnez « À vérifier ». Une mesure documentée exige une source. Le statut est déclaré par le participant. La plateforme ne vérifie pas le document externe.
4. Si la pièce est déformée, le coach demande quelle cote change. À l’étape 2, vous pouvez comparer deux valeurs en mm pour une même pièce, avec les limites du plan. Utilisez uniquement des valeurs réelles et une cote comparable aux deux étapes. Les résultats sont descriptifs et ignorent l’incertitude instrumentale. Ne concluez ni à une cause ni à la conformité d’un lot sur cette seule base.
5. Relisez chaque étape. La validation indique une revue du contenu. Elle ne démontre pas la cause. Le PDF C contient la synthèse des réponses et présente séparément des contrôles possibles. Les propositions du coach restent des hypothèses. Sauvegardez le dialogue en JSON avant de fermer le navigateur ou de changer de session.

## Comparer sur un même scénario

Pour réduire le biais de mémorisation, faites travailler le participant C dans le parcours sans fiche avant de lui montrer l’historique ou B. Les onglets de comparaison sont visibles dans l’autre parcours. Cette séparation logique ne remplace pas un contrôle d’accès. Vous pouvez confier le fichier de sauvegarde C4 à l’évaluateur et utiliser une session distincte pour le participant.

Choisissez **Comparer A · B · C**, importez le dossier A puis contrôlez le tableau initial pour B. Confirmez l’objectif et lancez le calcul. Dans IA coach, utilisez l’enquête présente ou restaurez le JSON C4 sous « Reprendre une enquête V4 enregistrée ». Vérifiez que le produit, la période, le calcul, le périmètre et la valeur initiale sont identiques. Pour le MTTR, distinguez le mois critique de la moyenne pondérée. Cochez l’association de C. Vérifiez à nouveau après chaque modification.

Le lien avec la comparaison vérifie l’indicateur, la cible et, quand elle est disponible pour les pourcentages, la valeur initiale. La vérification du périmètre reste humaine. Le PDF C ne lit aucun tableau A ou B. Les renseignements ajoutés par l’évaluateur dans le module commun de restitution restent sous sa responsabilité. Gardez le PDF C indépendant pour conserver la version issue de l’enquête.

## Fonctionnement et limites

Le mode local utilise des règles de diagnostic, des calculs déterministes et les observations saisies. Il couvre notamment la géométrie, les ruptures, l’insertion, la détection, les réglages, la métrologie, les arrêts et les pertes de rendement. Il ne consulte ni normes en ligne ni manuels constructeur. Il peut manquer une nuance ou interpréter un mot hors contexte. Il ne remplace pas l’avis des responsables méthodes, qualité et sécurité. Aucun geste sur la machine ne doit découler directement de ses réponses.

L’approfondissement génératif est facultatif. Il nécessite une clé API, le consentement et un clic volontaire. Seuls le cadrage, la question et les douze dernières réponses avec statut et source sont transmis au service externe. Des frais peuvent s’appliquer. Utilisez uniquement des données autorisées et anonymisées. Les anciennes fonctions de la V3 dans core/terrain.py sont conservées pour compatibilité avec les tests historiques et ne sont plus appelées par le coach de l’application. Le nouveau moteur est dans core/expertise.py et son interface dans core/atelier.py.

## Exécution locale

Décompressez le ZIP complet dans un dossier neuf avec Python 3.10 à 3.13. Ouvrez ce dossier dans VS Code. Sous Windows, le lanceur LANCER_A3.cmd utilise un environnement dédié dans LOCALAPPDATA pour éviter les problèmes d’écriture dans Documents. Pour utiliser votre installation Python actuelle, exécutez dans PowerShell

```powershell
python -m pip install --user --timeout 300 --retries 10 -r requirements.txt
python -m streamlit run app.py
```

Pour les tests après installation, utilisez python -m unittest discover -s tests -v et python verifier_interface.py. Le guide d’import décrit les formats de la partie comparative. Aucune donnée d’entreprise n’est incluse dans ces archives.
