@echo off
setlocal
cd /d "%~dp0"
title A3 NEXUS 4.0
echo A3 NEXUS 4.0 - Initialisation
if not exist "app.py" goto missing
if not exist "requirements.txt" goto missing
if not exist "core\import_ui.py" goto missing
if not exist "config\questions_coach.json" goto missing
set "VENV=%LOCALAPPDATA%\A3_NEXUS_V4\venv"
set "PY=%VENV%\Scripts\python.exe"
if exist "%PY%" goto deps
echo Creation de l'environnement Python...
python -c "import sys;sys.exit(not ((3,10) <= sys.version_info[:2] <= (3,13)))" >nul 2>&1
if errorlevel 1 goto other
python -m venv "%VENV%"
if errorlevel 1 goto failed
goto deps
:other
for %%V in (3.12 3.11 3.10 3.13) do (
 py -%%V -m venv "%VENV%" >nul 2>&1
 if not errorlevel 1 goto deps
)
echo Installez Python 3.11 ou 3.12 depuis python.org et cochez Add Python to PATH.
goto failed
:deps
if not exist "%VENV%\nexus-ready.txt" goto install
fc /b requirements.txt "%VENV%\nexus-ready.txt" >nul
if errorlevel 1 goto install
"%PY%" -c "import streamlit,altair,reportlab,openpyxl,pandas,sklearn" >nul 2>&1
if not errorlevel 1 goto launch
:install
echo Installation des bibliotheques. Internet est necessaire la premiere fois.
"%PY%" -m pip install --disable-pip-version-check --prefer-binary --timeout 300 --retries 10 -r requirements.txt
if errorlevel 1 goto failed
"%PY%" -m compileall -q app.py core
if errorlevel 1 goto failed
echo Test de l'interface sur un exemple fictif...
"%PY%" verifier_interface.py
if errorlevel 1 (
 echo Test non concluant. Ouvrez aussi la plateforme pour verifier le resultat.
) else (
 copy /y requirements.txt "%VENV%\nexus-ready.txt" >nul
)
:launch
echo Ouverture de la plateforme. Laissez cette fenetre ouverte.
"%PY%" -m streamlit run app.py --server.address localhost --browser.gatherUsageStats false
if errorlevel 1 goto failed
exit /b 0
:missing
echo Fichiers manquants. Utilisez Extraire tout avant de lancer le projet.
:failed
echo Echec. Gardez le message affiche ci-dessus pour le diagnostic.
pause
exit /b 1
