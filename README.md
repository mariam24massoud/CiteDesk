# CiteDesk

[Try the interactive demo](https://citedesk-mariam.plumpwoodpecker257.chatgpt.site) · [CI runs](https://github.com/mariam24massoud/CiteDesk/actions) · [Evaluation](#evaluation)

Ask a question about a document, then open the citation to check the passage behind the answer. The public demo runs keyword search in the browser on a fictional handbook. The full Docker application supports uploaded documents, semantic retrieval and local generation with Qwen2.5.

![CiteDesk in keyword preview mode with the sample handbook open at the annual leave policy](docs/preview.png)

## How it works

1. FastAPI reads text from PDF, DOCX, TXT or Markdown files up to 5 MB. Scanned PDFs require OCR first.
2. LangChain splits text into overlapping passages. Ollama generates embeddings with nomic-embed-text. SQLite stores the text and vectors.
3. FAISS retrieves similar passages. Keyword and section matches adjust their ranking.
4. For some question types, the application quotes the source directly or formats matching entries. Other questions go to Qwen2.5 3B. A second model call checks generated claims against the retrieved evidence.
5. The browser shows citations, elapsed time and conversation history. Short follow-ups can reuse the previous cited topic. A citation can include extra context, so inspect it before relying on an answer.

## Run in GitHub Codespaces or Linux

From the repository root, use Bash with Docker Compose installed. The first run downloads the images and model weights.

```bash
export CITEDESK_OLLAMA_URL=http://ollama:11434
docker compose --profile isolated up -d ollama
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec ollama ollama pull nomic-embed-text
docker compose --profile isolated up -d --build --wait
curl -fsS http://127.0.0.1:8001/api/models
```

Open port 8001 from the Codespaces Ports tab or visit http://127.0.0.1:8001 locally. Keep the forwarded port private. Check that the model endpoint reports ready, select AI mode and try the sample handbook. Re-export the Ollama URL in each new shell before recreating the API container.

Stop the services with `docker compose --profile isolated down`. Named volumes persist. Stop the Codespace separately when finished.

## Evaluation

The sample [handbook](app/static/handbook.txt) contains three numeric facts tested by [evaluate.py](evaluate.py). A fourth question asks about a policy absent from the handbook.

| Check | Latest reported Codespaces run |
| --- | --- |
| Expected number appeared in either of the top two passages | 3 of 3 |
| Answer and a cited passage contained the expected number | 3 of 3 |
| Declined to answer the missing policy question | Yes |
| Median round trip across all four requests | 85.15 ms |

The preceding run measured 146.60 ms. These are small smoke tests in AI mode. Direct quotations can bypass Qwen generation, so the timing does not measure typical LLM latency. Matching a number does not prove that every claim is correct.

Run the benchmark from the repository root. The helper writes to a temporary directory inside the API container and copies the report back to the workspace.

```bash
bash deploy/evaluate-container.sh
```

The report contains retrieved text. Git ignores it by default. For a separate generation check, ask a question that requires explanation and compare the answer with its sources.

## Testing and deployment

GitHub Actions runs pytest, builds the Docker image, checks Compose configuration and tests upload, search and deletion in preview mode. The workflow does not run live Qwen inference. The Docker application has been run in GitHub Codespaces. The Azure script below is an optional deployment path and has not been validated on a live subscription.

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

