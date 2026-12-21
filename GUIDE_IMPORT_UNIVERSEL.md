# Lecture et contrôle des sources

La lecture du contenu et le calcul d’un indicateur sont deux opérations distinctes. Les documents sans mesures restent consultables dans la fiche A. Dans « Ajouter des mesures », joignez une table ou collez des cellules copiées depuis Excel. Contrôlez la source du Pareto. Les mesures supplémentaires sont exclues par défaut de la transcription historique.

| Source | Contenu traité |
|---|---|
| XLSX, XLSM, XLS | Cellules et résultats enregistrés. Recalculez puis enregistrez le classeur si des résultats de formules sont absents. Macros, dessins, zones de texte et images intégrées exclus. |
| ODS, XLSB | Cellules via python-calamine. Vérifiez les dates, pourcentages et plages vides. |
| CSV, TSV, TXT | Virgule, point-virgule, barre verticale ou tabulation. UTF-8, UTF-16 et principaux encodages Windows occidentaux. |
| JSON, JSONL, NDJSON | Listes d’objets, listes de lignes ou données organisées par colonnes. Les sauvegardes du dialogue se restaurent dans IA coach. |
| MD, DOCX, PPTX, HTML, HTM | Texte ou tableaux structurés selon le format. Les diagrammes et images intégrées ne sont pas convertis en tableaux. |
| PDF | Texte, tableaux détectables avec bordures, reconnaissance optique pour les pages sans texte. Certains tableaux sans traits ou fusionnés nécessitent une reprise dans Excel. |
| PNG, JPG, JPEG, WEBP, BMP, TIF, TIFF | OCR avec Tesseract. Vérifiez manuellement le texte, les nombres et les décimales. |
| ZIP | Sélection d’un document compatible à la fois, sans exécuter ni extraire les autres fichiers sur le disque. |

## Si le tableau n’est pas reconnu

1. Choisissez le type de problème. Les calculs intégrés concernent le scrap, la maintenance, l’OEE ou TRS et l’efficacité.
2. Activez la sélection manuelle, choisissez la feuille puis les numéros de début et de fin. Excluez les titres et les totaux. Il faut au moins deux lignes valides.
3. Choisissez le libellé puis la valeur. Pour le MTTR, indiquez la durée totale en minutes et le nombre entier de pannes. Le MTTR global est le total des durées divisé par le total des pannes.
4. Pour la qualité, distinguez les nombres de défauts et les taux. Une cellule Excel au format pourcentage est déjà convertie. Si 0,0015 est une fraction brute signifiant 0,15 %, choisissez « Fraction brute ». Ne mélangez pas des périmètres différents. Le Pareto de taux représente des parts relatives, pas le taux global de l’usine. Pour OEE et efficacité, un taux de 85 % correspond à 15 points perdus sur 100.
5. Vérifiez les lignes affichées puis confirmez le cadrage. Pour une fiche en texte seul, ajoutez un tableau à partir de l’une des deux structures du dossier exemples.

## Scans et images

Sous Windows, installez Tesseract OCR si vous avez besoin des scans. Consultez [le guide Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html). Ajoutez les langues française, anglaise ou arabe utiles. Le programme recherche tesseract.exe dans le PATH et dans le dossier standard Program Files/Tesseract-OCR. Relancez l’application après installation. Un OCR lit du texte et peut mal reconnaître la structure des colonnes. Contrôlez les mesures et recopiez-les dans le complément si nécessaire.

## Limites

40 Mo par document, 300 000 cellules remplies pour les principales tables, 100 blocs ou pages au maximum, 10 pages scannées ou images par lot. Transparence de la lecture Excel via « Inspecter les cellules originales ». Pour conserver une fiche synthétique, la transcription A reprend au maximum les 400 premières lignes renseignées de chaque feuille. Les documents chiffrés, anciens DOC ou PPT et formats propriétaires non listés doivent être réenregistrés dans un format pris en charge. Pour les textes non latins, vérifiez le rendu des caractères dans les PDF et conservez également le JSON UTF-8.
