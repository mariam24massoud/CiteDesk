@echo off
setlocal
cd /d "%~dp0"
where gh >nul 2>&1 || (echo Install GitHub CLI first. & exit /b 1)
if exist .git (echo This folder is already a Git repository. Check git status and git remote -v. & exit /b 1)
gh auth status || exit /b 1
gh api user --jq .login || exit /b 1
gh api user --jq .login | findstr /I /X "mariam24massoud" >nul || (echo Switch GitHub CLI to mariam24massoud before publishing. & exit /b 1)
choice /M "Create a PRIVATE CiteDesk repository under the active account shown above"
if errorlevel 2 exit /b 1
git init -b main || exit /b 1
git add .github .gitignore .gitattributes .dockerignore Dockerfile README.md compose.yaml requirements*.txt app/*.py app/static/*.js app/static/*.css app/static/index.html app/static/handbook.txt tests/*.py deploy/*.py deploy/*.sh deploy/cloud.Dockerfile *.cmd evaluate.py || exit /b 1
git diff --cached --name-only
choice /M "Commit and upload the listed files"
if errorlevel 2 exit /b 1
git commit -m "Build CiteDesk document chat with FAISS, Ollama, tests and deployment" || exit /b 1
gh repo create mariam24massoud/CiteDesk --private --source=. --remote=origin --push
