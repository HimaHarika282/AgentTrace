# AgentTrace reviewer and deployment guide

[Back to the project](../README.md)

## Public dashboard and usage limits

- **Single workflow** lets you toggle memory and fault injection independently. Try a synthetic delivered order with injection off, then request more than its value. Ineligible orders should remain blocked.
- **Evaluate all four** runs eight standard simulations through the same decision logic and scoring as the reviewer evaluation. It uses at most four Hindsight reads. Results are transient.
- **Data boundary.** Public runs use the existing bank for read-only retrieval and check the existing approval records. Only the affected role can query using server-built prompts. Public output is limited to synthetic decisions, timing, counts and predefined rule explanations. No private trace, lesson text, reviewer notes or incident IDs are returned. Judge runs skip workflow commits, Groq investigations, memory retention and saved reports. Use the private dashboard for a supervised retention demonstration.
- **Limits.** The public service allows two simultaneous trials, 60 run requests per minute and up to 32 recall reservations per hour and 120 per day. These limits are shared per server process, reset on restart and multiply with replicas. They are not a hard billing cap. Set `JUDGE_LIVE_RECALL=false` to disable judge recall without changing reviewer access. Live calls can use provider quota. The static comparison remains available independently.

The guided comparison uses illustrative lessons in the browser. The public judge dashboard can query Hindsight. Use the private workspace for retention and saved evaluations.

### Showing live evidence to judges

In the signed-in dashboard, open **Overview** and choose **Compare outcomes** to open the latest saved comparison without running a new evaluation. Under **Scenario evidence**, expand the processor case. Compare the baseline and memory-enabled traces, the recalled lesson, the unsafe attempt and the safety interlock. The history selector follows the evidence. New evaluation controls are last and create additional simulated workflows only when run.

### Reading the dashboard

Overview groups each workflow once by its stored status. Completed, Blocked safely and Failed sum to the total when all runs have finished with a recognized outcome. Running and Other appear when needed. Validated lessons count approved review records separately. A pending review can belong to a finished workflow.

The Admin tools page shows processor blocks across the entire database. Evaluation compares the recorded outcomes of each pair with memory off and on. A failed workflow can include a blocked processor step. The recovery percentage belongs to the selected paired report. In one hosted standard evaluation, report #3 recovered all four controlled cases across eight simulations. This small test does not measure accuracy on unseen orders.

To check historical runs, choose **Download workflow inventory (private)** in Admin tools. It includes every workflow ID, status and recorded step count, even beyond the latest 100 shown in the workflow list. A finished three-agent run normally has three steps. Compare the inventory with a trusted earlier export and keep both private.

## Reviewer demonstration in a test environment

Use a separate test database and Hindsight bank for this exercise. It creates persistent workflows and stores an approved lesson. For read-only memory comparisons, use the [public judge dashboard](https://agenttrace-lya9.onrender.com/demo/#judge).

1. In Overview, run workflow with **Inject failure ON, wrong order selection** and **Shared memory OFF**. The extractor deliberately selects the wrong candidate; validator must reject it; processor must not run a refund.
2. Open the failure in the queue, inspect trace evidence, and approve the proposed lesson. Approval retains the lesson in Hindsight.
3. Run a fresh workflow with **Inject failure ON, wrong order selection** and **Shared memory ON**. Agents recall the validated lesson; the extractor/validator enforce the guard and the processor remains blocked if any mismatch exists.
4. Run a clean workflow with memory ON.
5. Open Workflow traces and Shared memory to show the evidence and retained lesson.
6. Run the evaluation suite and report only the measured results shown by your run.

Important: The safety invariant blocks invalid refunds even without memory. Memory's role is to teach agents which checks and failure patterns to apply earlier and consistently—not to replace hard safety checks.

## API
- `GET /health`
- `GET /judge/catalog` and `POST /judge/run` (public synthetic cases only)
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

### Windows handoff
Run `.\OPEN_BAND.ps1 -Report "$HOME\Downloads\AgentTrace-Band.md"` from the project root to launch Band Desktop and select the exported report in Explorer. If the Start menu entry is missing or ambiguous, add `-BandPath` with the full path to your installed Band executable. The script leaves room selection and sending to you.

### Reviewer access on Render

Render sets RENDER=true. The hosted service keeps GET /health open for monitoring. The root redirect, interactive comparison, judge catalog and restricted judge run endpoint are public. Reviewer routes return 503 until AGENTTRACE_PASSWORD is set to a strong, randomly generated ASCII password of at least 16 characters. In Render, open Environment and add this variable using Generate or a password manager. Save and deploy. Visit /dashboard/ over HTTPS and sign in as reviewer with the generated password. Use a private window and close it after the session because browsers cache HTTP Basic credentials. Rotate the password after judging.

Only trusted reviewers should have this password. It grants full review and cloud API usage. Verify anonymous access returns 401 before adding provider secrets. Use the same origin for the UI and API, and send Content-Type application/json for all POST requests, including evaluation. Local development remains unchanged when AGENTTRACE_PASSWORD and RENDER are unset. A free instance has temporary SQLite storage and a redeploy can clear its hosted records.

## Exploring the review dashboard

The guided comparison uses bundled scenario summaries. The judge dashboard uses live backend decisions. The signed-in dashboard shows the latest paired result, approved lessons, workflow outcomes and active simulation controls. Admin tools contains the workflow inventory, selected evaluation exports and operational counts. The existing reviewer account retains all private permissions.

- In Overview, enable the synthetic catalog to select one of 80 customers and 400 orders. Turn off failure injection to isolate eligibility checks. Try a partial refund, then a different requester. Amounts are whole INR. No payment is sent.
- Select a workflow step to inspect input, output, matching and timing. Older traces keep their original evidence. Corrections require an active fault and a retained approval for the relevant scenario and role. Legacy summaries without incident IDs use specific text patterns and cannot prove exact incident attribution.
- Memory insights counts matched steps and changed decisions among memory-enabled runs. First matches describe associated evidence, not individual causal effects. Older traces reflect their original matching rules.
- Evaluation can vary the customer across trials. Each trial adds eight simulated workflows. Completed reports are saved in a separate reviewer-only `evaluation_reports` table created at startup. Older workflows remain available in traces. History starts with the first evaluation after the update. Keep full evidence exports private.
