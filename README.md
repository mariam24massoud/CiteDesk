# CiteDesk

Ask questions about a PDF, DOCX, Markdown or text file. CiteDesk shows the source passages next to each answer and can reuse evidence for short follow-ups. Use the included fictional employee handbook for demos.

## Run with Docker Desktop on Windows

Use Linux containers. Open this folder in VS Code. Start Docker Desktop and keep your existing Ollama server running. In PowerShell, run

```powershell
.\docker-test.cmd
```

Open http://127.0.0.1:8001 and select Try sample handbook. Ask “How many days of paid annual leave do full-time employees get?” The handbook specifies 24. Check the cited evidence. Port 8001 keeps the original Python server on port 8000 available.

The API uses host.docker.internal to reach Ollama. If ready is false, preview search still works. First check the original Ollama process and models. To run an isolated Ollama server instead, run the following in the same terminal. This option downloads separate model copies into a Docker volume and uses CPU by default. Keep the model server private.

```powershell
$env:CITEDESK_OLLAMA_URL="http://ollama:11434"
docker compose --profile isolated up -d ollama
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec ollama ollama pull nomic-embed-text
.\docker-test.cmd
```

Stop the containers with `docker compose --profile isolated down`. Named volumes remain. Native Windows development uses Python 3.12, `.\setup.cmd`, then `.\start.cmd`. Native and Docker instances have separate document databases.

## Test

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe deploy/smoke.py http://127.0.0.1:8001
.\.venv\Scripts\python.exe evaluate.py --mode ai --url http://127.0.0.1:8001
```

The first command needs the native development dependencies installed by setup.cmd. Smoke tests use preview mode. The AI evaluation checks three numeric facts and one unavailable fact. It measures retrieval, supported numbers and median response time on that small sample. Some answers use direct quotes, so these scores do not establish general LLM accuracy.

## Publish to GitHub

Use the clean extracted folder, outside any existing repository. Install Git and GitHub CLI if needed. In a fresh PowerShell terminal run

```powershell
gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git
gh api user --jq .login
.\publish.cmd
```

Sign in as mariam24massoud. Check the active account and staged file list before confirming. The helper creates a new private CiteDesk repository, pushes main and leaves existing repositories alone. If the name already exists, inspect it before proceeding. The Actions tab shows Python tests, image build, Compose validation and a container smoke test. No cloud credentials are required for CI. Review all files before making the repository public.

## Azure Container Apps demo

This step costs money. Run only with a subscription where you can create resources and assign roles. Check spending limits and regional availability first. The deployment creates a dedicated group, a Basic registry, managed identity with AcrPull, Container Apps environment and a single CPU app with HTTPS ingress. Model downloads occur during the registry build. The image is large. ACR Tasks must be allowed. The cloud Dockerfile and live deployment need validation in your account.

Upload the original clean ZIP to Azure Cloud Shell in Bash mode, or clone the source at the commit you want to deploy. From the ZIP use

```bash
az account show --query '{name:name,id:id}' -o table
unzip CiteDesk-Windows.zip -d citedesk-release
cd citedesk-release/CiteDesk
bash deploy/azure.sh
```

The default region is eastus. Set LOCATION before running to change it. The script requires typing DEPLOY. Do not share the terminal password. Check that /api/models returns ready, then use the sample handbook in AI mode. Test a generated answer and review its source. A health check alone does not test inference. Initial startup and CPU inference may be slow. If the build or deployment fails, inspect the dedicated resource group because resources can remain billable.

The app has one shared demo login, no per-user isolation or rate limits. Use only non-sensitive samples. The cloud database is ephemeral and can disappear at restart or scale-to-zero. Browser history includes excerpts and document tokens. Local documents expire after 24 hours and are cleaned up on database access. For production, add individual authentication, quotas and durable storage. To stop demo charges, review the dedicated resource group printed by the script and remove it in the Azure portal when finished. This deletes all resources in that group.

## How it works

FastAPI accepts one text-based document up to 5 MB per conversation. LangChain splits text into overlapping chunks. Ollama generates nomic-embed-text vectors. FAISS cosine search and keyword scoring rank passages. Some requests use extractive rules, including selected CV formats. Other questions use Qwen2.5 3B with evidence checks. Short follow-ups reuse the last cited topic. Citations can be incomplete or include passages that only provide context. Scanned pages require OCR separately.

Explore the OpenAPI interface at /docs. Endpoints include GET /health, GET /api/models, POST /api/documents, POST /api/ask and DELETE /api/documents/{token}.
