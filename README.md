# AgentTrace — Final Hackathon Submission Candidate

**Agents that learn from each other's failures.** AgentTrace records multi-agent execution traces, investigates failure propagation with Groq, requires human validation, retains approved lessons in Hindsight, and retrieves those lessons before later agents act.

> This is a runnable submission candidate, not a claim of production readiness. The refund processor is simulated; it never contacts a payment provider. Verify live Groq/Hindsight credentials and deploy/test on your own accounts before submitting.

## What is implemented
- Three-stage refund workflow: Order Extractor → Order Validator → Refund Processor.
- Deterministic, reproducible failure injection and a normal workflow path.
- Per-agent Hindsight recall before decisions; recalled lessons are included in execution evidence.
- Safety gates: exact order-ID match, ownership match, approval required before simulated processing.
- Trace-based attribution with Groq explanations when `GROQ_API_KEY` is configured; transparent rule-based fallback for offline demos.
- Human approval before retaining a failure lesson in Hindsight.
- SQLite execution history, review decisions and per-trial workflow records. Download the aggregate evaluation before reloading.
- Dashboard, workflow trace/evidence view, shared memory view and evaluation view.
- Tests using temporary SQLite storage for safety invariants and baseline-vs-memory behavior.

## Stack
Python 3.11+, FastAPI, SQLite, React/Vite, Groq Python SDK, Hindsight Python SDK (`hindsight-client`).

## 1. Requirements
- Windows 10/11, Python 3.11, Node.js 20 LTS (or newer supported LTS), npm.
- Groq API key.
- Hindsight Cloud API key and bank access.
- Band AI desktop app, as required by the event brief.
- GitHub account for repository submission.

## 2. Configure backend
Open PowerShell in `AgentTrace-Final\backend`:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Set:
```dotenv
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
HINDSIGHT_API_KEY=your_hindsight_api_key
HINDSIGHT_BASE_URL=https://api.hindsight.vectorize.io
HINDSIGHT_BANK_ID=agenttrace-fleet
DATABASE_URL=sqlite:///./agenttrace.db
```
Do not commit `.env`. If your Hindsight Cloud dashboard gives you a different base URL, use the exact URL displayed in its connection instructions. The SDK supports `Hindsight(base_url=..., api_key=...)`, `create_bank`, `retain`, `recall`, and `reflect`.

Run:
```powershell
uvicorn app.main:app --reload --port 8000
```
Check `http://127.0.0.1:8000/health` and `http://127.0.0.1:8000/docs`.

## 3. Configure frontend
Open a second PowerShell window in `AgentTrace-Final\frontend`:

```powershell
npm ci
if (!(Test-Path .env)) { Copy-Item .env.example .env }
npm run dev
```
Open `http://localhost:5173`.

## 4. Recommended demo sequence
1. In Overview, run workflow with **Inject failure ON, wrong order selection** and **Shared memory OFF**. The extractor deliberately selects the wrong candidate; validator must reject it; processor must not run a refund.
2. Open the failure in the queue, inspect trace evidence, and approve the proposed lesson. Approval retains the lesson in Hindsight.
3. Run a fresh workflow with **Inject failure ON, wrong order selection** and **Shared memory ON**. Agents recall the validated lesson; the extractor/validator enforce the guard and the processor remains blocked if any mismatch exists.
4. Run a clean workflow with memory ON.
5. Open Workflow traces and Shared memory to show the evidence and retained lesson.
6. Run the evaluation suite and report only the measured results shown by your run.

Important: The safety invariant blocks invalid refunds even without memory. Memory's role is to teach agents which checks and failure patterns to apply earlier and consistently—not to replace hard safety checks.

## 5. Tests
From `backend` with the venv active:
```powershell
python -m pytest -q
```
The tests do not require API credentials. Hindsight/Groq integration is tested manually with credentials.

## 6. API
- `GET /health`
- `GET /api/dashboard/stats`
- `GET /api/workflows`
- `GET /api/workflows/{workflow_id}`
- `POST /api/workflows/run`
- `GET /api/failures`
- `POST /api/failures/{failure_id}/approve`
- `GET /api/memory/status`
- `POST /api/memory/reflect`
- `GET /api/evaluation`
- `POST /api/evaluation/run`

## Evaluation and Band Desktop

Select the fault in Overview. In Workflow traces, inspect the agent inputs, errors and outputs before recording a review note. Shared memory shows pending, rejected and retained records alongside Hindsight reflection. Rejecting a pending item does not write to Hindsight.

With Hindsight ready, choose 1 to 10 trials per scenario in Evaluation. Each trial adds eight workflows and at least four pending failures. Cloud calls may take time and consume quota. The suite never approves lessons. Expand each scenario to compare runs. A safe block is the correct learned outcome for false approval and ignored validation. Wrong selection and stale mapping should complete with simulation only. The chart counts processor blocks across the entire ledger, including stale mappings. Save full evidence privately because it includes traces and recalled content.

Each member should install and launch [Band Desktop](https://docs.band.ai/band-desktop). Choose **Export Band review** after evaluation. Inspect AgentTrace-Band.md, then attach it in an authorized [Band room](https://docs.band.ai/band-desktop/rooms) and ask a reviewer to flag missed recoveries. The file contains trial IDs, scenario names, counts and outcomes. It excludes order IDs, notes and lesson text. No automated upload or approval occurs.

## Deployment

For a single-origin Windows deployment, run these commands from the project root. Leave VITE_API_URL unset for the build or use a separate checkout if an existing frontend environment points to localhost. Keep the original backend working directory for relative SQLite paths.

```powershell
Set-Location frontend
npm ci
npm run build
Set-Location ../backend
$env:AGENTTRACE_UI_DIR = (Resolve-Path ../frontend/dist).Path
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open /dashboard/ on port 8000. Check /health, /api/memory/status and the history counts before running a demo. The API root and /docs remain available.

Alternatively build from the root using `docker build -t agenttrace .`. Supply cloud settings through runtime secrets and mount a persistent volume at /data writable by UID 10001. Use the same bank ID. The image excludes databases and environment files. To carry over history, provision a consistent SQLite backup as /data/agenttrace.db before first launch. An empty volume starts separate history. Keep the container database URL set to sqlite:////data/agenttrace.db. Use one replica, port 8000, and allow time for sequential cloud calls.

Restrict access to trusted reviewers behind authenticated HTTPS before exposing the dashboard or API. There is no built-in user authentication. Public access would allow others to review failures, read evidence and consume cloud quota. Test the health endpoint, assets, review permissions and storage persistence after restart.

## 7. Judging and honesty checklist
- [ ] Hindsight Cloud connection works with your key.
- [ ] Groq investigation response is visible in failure details.
- [ ] Retain and recall are shown from the actual Hindsight bank.
- [ ] Band AI desktop app used as required by the event.
- [ ] GitHub repository is public and contains no secrets.
- [ ] Demo video is public, 2–5 minutes, and demonstrates retain + recall.
- [ ] Each team member publishes their own 800–1,500 word technical article and social post.
- [ ] Article and social post do not mention the hackathon, per the supplied content guide.
- [ ] No unmeasured benchmark claims.

## Architecture
```mermaid
flowchart TD
  UI[React dashboard] --> API[FastAPI]
  API --> ORCH[Workflow orchestrator]
  ORCH --> EX[Order extractor]
  EX --> VA[Order validator]
  VA --> RP[Simulated refund processor]
  ORCH --> TRACE[SQLite execution trace]
  TRACE --> INV[Groq failure investigator]
  INV --> HUMAN[Human approval]
  HUMAN -->|approved lesson| H[Hindsight retain]
  H -->|recall before next action| EX
  H -->|recall before next action| VA
  H -->|recall before next action| RP
```

## Limitations
- The refund domain is a controlled demonstration, not a real commerce integration.
- Failure injection is intentionally deterministic for reproducibility. An additional dynamic validation path is included for malformed/mismatched request data.
- Groq output is an investigative hypothesis, not ground truth; the reviewer must verify it against trace evidence.
- Hindsight is persistent semantic memory; SQLite remains the source of truth for exact event records and metrics.
- A local run is not a deployed live demo. Deploy and test separately before submission.

### Windows handoff
Run `.\OPEN_BAND.ps1 -Report "$HOME\Downloads\AgentTrace-Band.md"` from the project root to launch Band Desktop and select the exported report in Explorer. If the Start menu entry is missing or ambiguous, add `-BandPath` with the full path to your installed Band executable. The script leaves room selection and sending to you.

### Reviewer access on Render

Render sets RENDER=true. The hosted service keeps GET /health open for monitoring. Other routes return 503 until AGENTTRACE_PASSWORD is set to a strong, randomly generated ASCII password of at least 16 characters. In Render, open Environment and add this variable using Generate or a password manager. Save and deploy. Visit /dashboard/ over HTTPS and sign in as reviewer with the generated password. Use a private window and close it after the session because browsers cache HTTP Basic credentials. Rotate the password after judging.

Only trusted reviewers should have this password. It grants full review and cloud API usage. Verify anonymous access returns 401 before adding provider secrets. Use the same origin for the UI and API, and send Content-Type application/json for all POST requests, including evaluation. Local development remains unchanged when AGENTTRACE_PASSWORD and RENDER are unset. A free instance has temporary SQLite storage and a redeploy can clear its hosted records.

## Exploring the review dashboard

Open `/demo/` on the combined deployment for a public, read-only reconstruction of one four-pair demonstration. The scenarios are bundled examples. No live workflow or memory data is loaded. The reviewer dashboard at `/dashboard/` retains the existing sign-in.

- In Overview, enable the synthetic catalog to select one of 80 customers and 400 orders. Turn off failure injection to isolate eligibility checks. Try a partial refund, then a different requester. Amounts are whole INR. No payment is sent.
- Select a workflow step to inspect input, output, matching and timing. Older traces keep their original evidence. Corrections require an active fault and a retained approval for the relevant scenario and role. Legacy summaries without incident IDs use specific text patterns and cannot prove exact incident attribution.
- Memory insights counts matched steps and changed decisions among memory-enabled runs. First matches describe associated evidence, not individual causal effects. Older traces reflect their original matching rules.
- Evaluation can vary the customer across trials. Each trial adds eight simulated workflows. Completed reports are saved in a separate reviewer-only `evaluation_reports` table created at startup. Older workflows remain available in traces. History starts with the first evaluation after the update. Keep full evidence exports private.
