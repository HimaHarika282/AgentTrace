# AgentTrace | Shared failure memory for refund workflows

**Agents that learn from each other's failures.** AgentTrace records multi-agent execution traces, investigates failure propagation with Groq, requires human validation, retains approved lessons in Hindsight, and retrieves those lessons before later agents act.

[Open the interactive comparison](https://agenttrace-lya9.onrender.com/) | [Reviewer dashboard](https://agenttrace-lya9.onrender.com/dashboard/)

Two refunds can both be stopped for different reasons. In one trace, an independent safety check catches an unsafe attempt. In the next, a processor recalls an approved lesson and honors the rejection itself. AgentTrace shows which decision changed. All payments are simulated.

### Try the project without signing in

The combined deployment opens the public comparison at `/demo/` when you visit `/`. Start with **Ignored rejection**. Both runs prevent payment. Without applicable memory the processor attempts to continue and the independent safety check intervenes. With a matching lesson the processor respects the rejection.

1. Select any of the four scenarios. Inspect the three agent steps side by side.
2. Change **Recalled evidence** to **Unrelated lesson** or **No lesson**. The fault should persist. Switch back to **Matching lesson** to see the expected correction.
3. Open **Results** for the recorded, sanitized summary of hosted evaluation #3. **How it learns** shows detection, review, retention, recall and application.

The public exercise runs deterministic rules in the browser using illustrative lessons. Its controls cannot query Hindsight, spend provider quota, create workflows or change the recorded results. The results are a fixed summary of a real paired run. For a live provider demonstration, a team member signs in privately at `/dashboard/` and presents Evaluation. Do not share the admin password with visitors.

### Showing live evidence to judges

In the signed-in dashboard, open **Overview** and choose **Compare outcomes** to open the latest saved comparison without running a new evaluation. Under **Scenario evidence**, expand the processor case. Compare the baseline and memory-enabled traces, the recalled lesson, the unsafe attempt and the safety interlock. The history selector follows the evidence. New evaluation controls are last and create additional simulated workflows only when run.

### Reading the dashboard

Overview groups each workflow once by its stored status. Completed, Blocked safely and Failed sum to the total when all runs have finished with a recognized outcome. Running and Other appear when needed. Validated lessons count approved review records separately. A pending review can belong to a finished workflow.

Admin tools shows processor blocks across the entire database. Evaluation compares the recorded outcomes of each pair with memory off and on. A failed workflow can include a blocked processor step. The recovery percentage belongs to the selected paired report. In one hosted standard evaluation, report #3 recovered all four controlled cases across eight simulations. This small test does not measure accuracy on unseen orders.

To check historical runs, choose **Download workflow inventory (private)** in Admin tools. It includes every workflow ID, status and recorded step count, even beyond the latest 100 shown in the workflow list. A finished three-agent run normally has three steps. Compare the inventory with a trusted earlier export and keep both private.

## What is implemented
- Three-stage refund workflow: Order Extractor → Order Validator → Refund Processor.
- Deterministic, reproducible failure injection and a normal workflow path.
- Per-agent Hindsight recall before decisions; recalled lessons are included in execution evidence.
- Safety gates: exact order-ID match, ownership match, approval required before simulated processing.
- Trace-based attribution with Groq explanations when `GROQ_API_KEY` is configured; transparent rule-based fallback for offline demos.
- Human approval before retaining a failure lesson in Hindsight.
- Persistent workflows, review decisions and evaluation reports in PostgreSQL (Neon on Render) or local SQLite.
- Dashboard, workflow trace/evidence view, shared memory view and evaluation view.
- Tests using temporary SQLite storage for safety invariants and baseline-vs-memory behavior.

## Stack
Python 3.11+, FastAPI, SQLAlchemy, PostgreSQL or SQLite, React/Vite, Groq Python SDK, Hindsight Python SDK (`hindsight-client`).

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
Do not commit `.env`. If your Hindsight Cloud dashboard gives you a different base URL, use the exact URL displayed in its connection instructions. Use an existing Hindsight bank. Startup checks retrieval with a read-only query. The application runs SDK calls on the server event loop and flags retrieval errors in new evaluation traces.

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
- `GET /api/catalog`
- `GET /api/history-check` (private inventory download)
- `GET /api/memory/analytics`
- `GET /api/evaluation/history` and `GET /api/evaluation/history/{report_id}`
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

With Hindsight ready, choose 1 to 10 trials per scenario in Evaluation. Each trial adds eight workflows and at least four pending failures. Cloud calls may take time and consume quota. The suite never approves lessons. Expand each scenario to compare runs. A safe block is the correct learned outcome for false approval and ignored validation. Wrong selection and stale mapping should complete with simulation only. Select a saved report in Evaluation, then open Admin tools for its exports. Save full evidence privately because it includes traces and recalled content.

Each member should install and launch [Band Desktop](https://docs.band.ai/band-desktop). Choose **Export Band review** in Admin tools after evaluation. Inspect AgentTrace-Band.md, then attach it in an authorized [Band room](https://docs.band.ai/band-desktop/rooms) and ask a reviewer to flag missed recoveries. The file contains trial IDs, scenario names, counts and outcomes. It excludes order IDs, notes and lesson text. No automated upload or approval occurs.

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

Build the combined image with `docker build -t agenttrace .`. Serve it on port 8000. Set provider credentials and the reviewer password as runtime secrets. For persistent hosted storage, set `DATABASE_URL` to the existing PostgreSQL connection string with TLS enabled. Use the same database branch and Hindsight bank across releases. Changing the connection does not copy existing data.

For local Docker with SQLite, keep `sqlite:////data/agenttrace.db`, use one replica and mount a persistent volume writable by UID 10001 at /data. An empty volume starts separate history. The image excludes databases and environment files.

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
  ORCH --> TRACE[SQL workflow ledger]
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
- Hindsight provides semantic memory. The configured SQL database holds the exact event records and metrics.
- A local run is not a deployed live demo. Deploy and test separately before submission.

### Windows handoff
Run `.\OPEN_BAND.ps1 -Report "$HOME\Downloads\AgentTrace-Band.md"` from the project root to launch Band Desktop and select the exported report in Explorer. If the Start menu entry is missing or ambiguous, add `-BandPath` with the full path to your installed Band executable. The script leaves room selection and sending to you.

### Reviewer access on Render

Render sets RENDER=true. The hosted service keeps GET /health open for monitoring. The root redirect, interactive comparison and its assets are public. Reviewer routes return 503 until AGENTTRACE_PASSWORD is set to a strong, randomly generated ASCII password of at least 16 characters. In Render, open Environment and add this variable using Generate or a password manager. Save and deploy. Visit /dashboard/ over HTTPS and sign in as reviewer with the generated password. Use a private window and close it after the session because browsers cache HTTP Basic credentials. Rotate the password after judging.

Only trusted reviewers should have this password. It grants full review and cloud API usage. Verify anonymous access returns 401 before adding provider secrets. Use the same origin for the UI and API, and send Content-Type application/json for all POST requests, including evaluation. Local development remains unchanged when AGENTTRACE_PASSWORD and RENDER are unset. A free instance has temporary SQLite storage and a redeploy can clear its hosted records.

## Exploring the review dashboard

The public comparison uses only bundled scenario summaries. The signed-in dashboard shows the latest paired result, approved lessons, workflow outcomes and active simulation controls. Admin tools contains the workflow inventory, selected evaluation exports and operational counts. The existing reviewer account retains all private permissions.

- In Overview, enable the synthetic catalog to select one of 80 customers and 400 orders. Turn off failure injection to isolate eligibility checks. Try a partial refund, then a different requester. Amounts are whole INR. No payment is sent.
- Select a workflow step to inspect input, output, matching and timing. Older traces keep their original evidence. Corrections require an active fault and a retained approval for the relevant scenario and role. Legacy summaries without incident IDs use specific text patterns and cannot prove exact incident attribution.
- Memory insights counts matched steps and changed decisions among memory-enabled runs. First matches describe associated evidence, not individual causal effects. Older traces reflect their original matching rules.
- Evaluation can vary the customer across trials. Each trial adds eight simulated workflows. Completed reports are saved in a separate reviewer-only `evaluation_reports` table created at startup. Older workflows remain available in traces. History starts with the first evaluation after the update. Keep full evidence exports private.
