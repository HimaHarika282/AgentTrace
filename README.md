# AgentTrace · Shared failure memory for refund workflows

[**Try the live demo**](https://agenttrace-lya9.onrender.com/demo/#judge) · [**Watch on YouTube**](https://youtu.be/vcr1XdBl4kI) · [Recorded results](#recorded-results) · [Team publications](#team-publications-and-contributions) · [Setup](#local-setup)

**Two refund requests were rejected. Both moved ₹0. Only one processor respected the rejection.**

In the first run, the processor tried to issue a refund and a safety check stopped it. In the second, the processor recalled a reviewed lesson through Hindsight and stopped on its own. AgentTrace records each decision so a reviewer can see what changed.

All orders and payments are simulated. The three agents are programmed decision functions with reproducible faults and predefined corrections.

## Try it in one minute

1. Open the [live judge dashboard](https://agenttrace-lya9.onrender.com/demo/#judge). No sign-in is required.
2. Select **Compare off / on**, choose **Ignored rejection**, then click **Run comparison**.
3. Inspect the **refund processor** in both traces. Check whether it attempted payment, whether the final safeguard intervened and whether a recalled lesson matched.

![Live judge dashboard with Compare off / on and Ignored rejection selected](docs/judge.png)

**Try a counterexample.** In the [guided comparison](https://agenttrace-lya9.onrender.com/), switch **Recalled evidence** from **Matching lesson** to **Unrelated lesson**. The unsafe attempt returns. This exercise uses illustrative lessons in the browser.

The live dashboard runs the backend and can query Hindsight. It uses shared retrieval quota and saves no workflows or lessons. If retrieval fails or nothing matches, the result can differ from the recorded run.

## Recorded results

Hosted evaluation #3 recovered **4 of 4 controlled cases** across eight simulations. Each scenario ran once with memory off and once with memory on. Two valid requests completed and two unsafe requests stopped safely.

![Evaluation 3. All four baselines failed. With memory, wrong order and stale mapping completed. False approval and ignored rejection were blocked safely.](docs/results.png)

[Scoring code](backend/app/scoring.py) checks that the baseline exhibited the injected fault and issued no refund. For recovery, memory must influence the relevant agent, the expected correction must occur, and the workflow must reach the expected outcome without failure or intervention by the final safeguard. These four pairs cannot establish accuracy on unseen orders.

## How a failure becomes a lesson

1. **Trace.** The order extractor selects a candidate, the validator checks it, and the processor decides whether to proceed. The SQL ledger records each hand-off.
2. **Investigate.** Groq can suggest a cause and a corrective lesson. A rule-based explanation is available when Groq is unavailable.
3. **Review and retain.** A human checks the evidence. Approval stores the lesson in Hindsight.
4. **Recall and apply.** On a later request, the workflow checks retrieved evidence against the agent, fault, order condition and approval records. A relevant match activates a predefined correction.

The independent safety check still requires validator approval, order and ownership matches, eligibility and a current mapping. A recalled lesson cannot authorize payment.

**Practical use.** A support team could replay redacted incidents before changing a refund workflow. Reviewers could identify agents that repeatedly need a downstream safeguard. A real deployment would need independent identity checks and testing on representative requests.

## Team Publications and Contributions

| Team member | Technical article on DEV | LinkedIn |
| --- | --- | --- |
| Harika | [How Hindsight Changed a Refund That Never Happened](https://dev.to/harika_m/how-hindsight-changed-a-refund-that-never-happened-6h6) | [View post](https://www.linkedin.com/feed/update/urn:li:activity:7539965467034148864/) |
| Pradhyumna | [Why Only One of Ten Hindsight Results Changed a Decision](https://dev.to/prad_2007/why-only-one-of-ten-hindsight-results-changed-a-decision-1kbp) | [View post](https://www.linkedin.com/posts/gopisettipradhyumna_aiagents-hindsight-agentmemory-share-7539969186240851968-wpQ7/) |
| Siri Sahasra | [Restoring Hindsight Recall Across FastAPI Threads](https://dev.to/siri_sahasra/restoring-hindsight-recall-across-fastapi-threads-2oke) | [View post](https://www.linkedin.com/posts/siri-sahasra-gujjula-2a8a60321_fastapi-hindsight-aiagents-share-7539970317893652480-P9OU/) |
| Subhadra | [How to Score Safe Refusals With Hindsight](https://dev.to/subhadra_chandana/how-to-score-safe-refusals-with-hindsight-13lk) | [View post](https://www.linkedin.com/posts/subhadra-chandana-38a239320_aiagents-hindsight-agentmemory-share-7539992562036604928-JhgY/) |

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

**Stack** · FastAPI · SQLAlchemy · PostgreSQL or SQLite · React/Vite · Hindsight · Groq

[Architecture notes](docs/ARCHITECTURE.md) · [Workflow code](backend/app/workflow.py) · [Reviewer guide, API and deployment](docs/REVIEWER.md)

## Local setup

This walkthrough uses PowerShell, Python 3.11 and Node.js 22 with npm. Clone [the repository](https://github.com/HimaHarika282/AgentTrace) and start in its root directory. Use a separate test database and Hindsight bank for write operations.

### Backend

Hindsight Cloud credentials and bank access enable live memory. Groq credentials are optional for AI explanations. For offline tests, skip credential setup and run the test command after installing dependencies.

Open the `backend` directory in PowerShell.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Configure the services you intend to use in `.env`. Omit unused API keys.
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

### Frontend

Open a second PowerShell window in the `frontend` directory.

```powershell
npm ci
if (!(Test-Path .env)) { Copy-Item .env.example .env }
npm run dev
```
Open `http://localhost:5173`.

### Tests

From `backend` with the venv active:
```powershell
python -m pytest -q
```
The tests do not require API credentials. Hindsight/Groq integration is tested manually with credentials.

## Reviewer access

The [reviewer dashboard](https://agenttrace-lya9.onrender.com/dashboard/) requires credentials and can create persistent records. For a supervised demonstration, follow the [isolated review walkthrough](docs/REVIEWER.md#reviewer-demonstration-in-a-test-environment). Keep private exports and credentials out of public submissions.
