# Madhyastha — Multi-Agent AI Legal Negotiator

Madhyastha helps people prepare a counterproposal when a vendor sends them a contract. It surfaces clauses worth reviewing, drafts replacement wording, and explains the trade-offs. The reviewer decides what goes into the revised draft.

## How someone would use the deployed app

Suppose you buy software for ₹10,000 per month. The vendor's draft caps its liability at ₹30,000. You prefer ₹1,20,000 and set ₹60,000 as your minimum.

1. Upload the draft and select the liability clause. Enter your preference and minimum.
2. Review the simulated negotiation. The Buyer Agent might ask for ₹1,20,000. The Seller Agent models a possible vendor objection. The Arbiter might suggest ₹60,000 and explain the trade-off. If compliance with a hard constraint is unclear, the app flags it for review.
3. Approve the wording, edit it, or keep the original. Download a clean draft and a redline showing what changed. You can send the revised draft to the vendor yourself.

The simulated objection helps you prepare for the vendor's response. The redline and decision history make it easier to explain what you changed and why.

## Project status

- **Step 1.1 complete.** Installable Python backend, environment-based settings, and pytest setup.
- **Phase 1.2 complete.** Standalone Buyer Agent with a terminal demo and mocked tests. The FastAPI server also exposes a health endpoint.
- **Phase 1.3 complete.** Standalone Seller Agent with a terminal demo and mocked tests.
- **Phase 1.4 complete.** Standalone Arbiter Agent with a terminal demo and mocked tests.
- **Browser demo available.** Upload a contract, choose a passage, and run a review.
- **Word draft available.** Review one passage, choose the wording, and download a draft.
- **Visual redline available.** Download the same reviewed passage with insertions and deletions marked.
- **Planned.** Saved negotiation history.

## Current files

- [README.md](README.md) explains the product, Windows setup, verification, and roadmap.
- [.gitignore](.gitignore) keeps local credentials, environments, caches, and generated data out of Git.
- [.env.example](.env.example) lists the LLM settings. Copy it to a local `.env` when configuring a provider.
- [backend/pyproject.toml](backend/pyproject.toml) defines the installable package, dependency ranges, and pytest settings.
- [backend/madhyastha/__init__.py](backend/madhyastha/__init__.py) marks the backend as a Python package.
- [backend/madhyastha/config.py](backend/madhyastha/config.py) loads and validates settings, gives environment variables precedence over `.env`, and masks the API key.
- [backend/madhyastha/main.py](backend/madhyastha/main.py) creates the FastAPI app and serves `GET /health`. FastAPI exposes interactive documentation at `/docs`.
- [backend/madhyastha/agents/__init__.py](backend/madhyastha/agents/__init__.py) marks the agents subpackage.
- [backend/madhyastha/agents/buyer.py](backend/madhyastha/agents/buyer.py) defines the Buyer role and system prompt.
- [backend/madhyastha/agents/buyer_demo.py](backend/madhyastha/agents/buyer_demo.py) submits a sample liability clause to the Buyer Agent and prints the result as JSON.
- [backend/tests/test_config.py](backend/tests/test_config.py) checks configuration defaults, environment precedence, key handling, and timeout validation.
- [backend/tests/test_health.py](backend/tests/test_health.py) checks that the API health endpoint responds with HTTP 200 and the expected JSON.
- [backend/tests/test_buyer.py](backend/tests/test_buyer.py) mocks the model and checks decisions, hard-constraint escalation, invalid responses, timeouts, provider settings, and demo output.

### How the current pieces fit together

The terminal demo builds a request for one sample clause. The Buyer Agent sends the clause and negotiation preferences to the configured hosted model using LangChain. Pydantic validates the model response. The agent preserves exact wording on acceptance, escalates free-text hard constraints for verification, and flags every result for human review. The FastAPI health endpoint is a separate check that the server is up. The terminal is the current entry point for the Buyer Agent.

## Local development and deployment

The current demo needs Python and a hosted LLM key for a live call. Tests run with mocked responses. For the planned browser app, React provides the interface and FastAPI calls the LLM on the server. SQLite on persistent storage suits a single-reviewer demo. PostgreSQL is an option for a shared deployment with concurrent reviewers or a managed database.

Docker is optional packaging for deployment. Colab is optional training infrastructure for the later RoBERTa clause classifier. The classifier is planned to run on CPU after training, and the negotiation workflow uses the hosted LLM.

## Windows PowerShell setup

Run these commands from the repository root. Use an installed 64-bit Python 3.12–3.14. Python 3.12 remains the proposed baseline for later ML dependencies. Step 1.1 runs on CPU with no GPU drivers, model downloads, or API credentials.

```powershell
python --version
python -m venv --copies .venv
.\.venv\Scripts\python.exe -m pip install -e './backend[test]'
if (-not (Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath .env.example -Destination .env }
```

The direct path to the virtual environment's Python works without changing PowerShell execution policy. Run from the repository root so the configuration loader can find `.env`. Environment variables take precedence over values in that file. Leave the default provider and blank credentials for basic setup. The Buyer demo requires hosted provider configuration.

If the system drive is full, keep the environment and pip temporary files on a drive with free space. From the repository root, substitute your writable path for the example below.

```powershell
$madhyasthaDev = 'D:\Madhyastha-dev'
New-Item -ItemType Directory -Force "$madhyasthaDev\tmp" | Out-Null
$env:TEMP = "$madhyasthaDev\tmp"
$env:TMP = $env:TEMP
python -m venv --copies "$madhyasthaDev\venv"
& "$madhyasthaDev\venv\Scripts\python.exe" -m pip install --no-cache-dir -e './backend[test]'
```

For verification with that environment, replace `.\.venv\Scripts\python.exe` below with `& "$madhyasthaDev\venv\Scripts\python.exe"`.

## Verify backend setup

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q backend
.\.venv\Scripts\python.exe -c "from madhyastha.config import Settings; s = Settings(); print(s.llm_provider, s.llm_timeout_seconds)"
```

A fresh setup prints `fake 30` in the last command. The tests check the example configuration, environment override precedence, API-key masking, and rejection of an invalid timeout.

## Run the API

Run from the project root using the same virtual environment. If you already set up Step 1.1, rerun the editable install above first to add the server and HTTP test dependencies.

```powershell
.\.venv\Scripts\python.exe -m uvicorn madhyastha.main:app --host 127.0.0.1 --port 8000
```

In a second PowerShell terminal, check the service.

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health' | ConvertTo-Json -Compress
```

Expect HTTP 200 and `{"status":"ok"}`. Interactive API documentation is at [local Swagger UI](http://127.0.0.1:8000/docs). This endpoint checks API liveness. It requires no database, hosted LLM credentials, or GPU. Press Ctrl+C in the server terminal to stop it.

## Phase 1.2 — Buyer Agent demo

From the project root, run the following commands for the existing D: environment. Use the equivalent Python path if your environment is in the repository.

```powershell
$env:TEMP = 'D:\Madhyastha-dev\tmp'
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
$devPython = 'D:\Madhyastha-dev\venv\Scripts\python.exe'
& $devPython -m pip install --no-cache-dir -e './backend[test]'
& $devPython -m pip check
& $devPython -m pytest -q -p no:cacheprovider backend
if (-not (Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath .env.example -Destination .env }
notepad .env
```

In `.env`, set `LLM_PROVIDER=openai`, set `LLM_MODEL` to a model your account can access that supports structured output, and put your provider key in `LLM_API_KEY`. For an OpenAI-compatible hosted API, use `LLM_PROVIDER=openai-compatible` and set `LLM_BASE_URL` to the provider's HTTPS API base URL. That endpoint must support tool calling with a JSON schema. Send a provider's key only to its trusted endpoint.

Save the file, then run:

```powershell
& $devPython -m madhyastha.agents.buyer_demo
```

The demo sends one synthetic liability clause to the configured provider and prints JSON containing the decision, proposed clause, explanation, risks and review flag. A hosted call can consume API credits. Tests mock the LLM and require no API key.

The system prompt separates preferences from mandatory limits and instructs the model to avoid legal citations and enforceability claims. LangChain requests structured output and Pydantic checks its shape. The backend preserves the original text on acceptance and marks every result for review. With any free-text hard constraint it escalates, because this step has no deterministic way to verify compliance. An escalated clause may include tentative wording for review.

## Phase 1.3 — Seller Agent demo

The Seller Agent reviews a clause from the supplier's perspective. For the sample liability clause, it considers the Seller's preference for a six-month liability cap. It shares provider configuration and response validation with the Buyer Agent and uses a dedicated Seller prompt. Every response requires review, and free-text hard constraints trigger escalation.

With the same hosted provider settings as the Buyer demo, run this from the project root:

```powershell
$devPython = 'D:\Madhyastha-dev\venv\Scripts\python.exe'
& $devPython -B -m madhyastha.agents.seller_demo
```

- [clause_review.py](backend/madhyastha/agents/clause_review.py) handles the shared provider call, schemas, and review rules.
- [seller.py](backend/madhyastha/agents/seller.py) defines the Seller role and prompt.
- [seller_demo.py](backend/madhyastha/agents/seller_demo.py) runs the sample and prints JSON.
- [test_seller.py](backend/tests/test_seller.py) verifies the Seller prompt, response, and escalation with a mocked model.

## Phase 1.4 — Arbiter Agent demo

The Arbiter compares two supplied positions for one clause. The demo gives it a Buyer proposal for a twelve-month liability cap and a Seller proposal for six months. It can recommend a compromise or flag an impasse. A reviewer decides whether to use the wording. Free-text hard constraints trigger escalation.

Run from the project root with the same hosted provider setup as the Seller demo.

```powershell
& 'D:\Madhyastha-dev\venv\Scripts\python.exe' -B -m madhyastha.agents.arbiter_demo
```

- [arbiter.py](backend/madhyastha/agents/arbiter.py) defines the comparison inputs and Arbiter prompt.
- [arbiter_demo.py](backend/madhyastha/agents/arbiter_demo.py) sends two synthetic positions and prints the result.
- [test_arbiter.py](backend/tests/test_arbiter.py) verifies that both positions are sent and that constraints require human verification.

## Run all three agents together

The one-round terminal demo sends the same sample contract clause to the Buyer and Seller, passes their actual proposals to the Arbiter, and prints all three results. Every result is for human review. The demo uses the hosted model settings already in `.env` and makes one request per agent on a successful first attempt.

```powershell
& 'D:\Madhyastha-dev\venv\Scripts\python.exe' -B -m madhyastha.negotiation_demo
```

Use the interactive option to try your own clause. Paste the clause on one line, enter a category, and give each party's preferences. Separate multiple preferences with a pipe (`|`). Context is optional. This sends your inputs to the configured hosted model.

```powershell
& 'D:\Madhyastha-dev\venv\Scripts\python.exe' -B -m madhyastha.negotiation_demo --interactive
```

The entry point is [negotiation_demo.py](backend/madhyastha/negotiation_demo.py). Its [offline test](backend/tests/test_negotiation_demo.py) checks that both proposals reach the Arbiter.

## Review a clause from a Word contract

From the project root, update your existing environment once, then run the demo with a local Word file.

```powershell
$devPython = 'D:\Madhyastha-dev\venv\Scripts\python.exe'
& $devPython -m pip install --no-cache-dir -e './backend[test]'
& $devPython -X utf8 -B -m madhyastha.negotiation_demo --docx 'C:\path\to\contract.docx'
```

Choose a number from the body paragraphs shown in the terminal. Headings can appear in the list, so select the paragraph that contains the clause. Enter a category, each side's preferences, and optional context. Only the chosen paragraph and the information you enter are used in the negotiation requests. The original Word file is read locally and the results are printed in the terminal.

This first intake step uses [python-docx](https://python-docx.readthedocs.io/en/latest/api/document.html) to read ordinary body paragraphs. Table cells, headers, images, and Word export are later scope. See [document_intake.py](backend/madhyastha/document_intake.py) for extraction and file errors.

## Review a passage from a PDF contract

After updating the environment with the install command above, run:

```powershell
& 'D:\Madhyastha-dev\venv\Scripts\python.exe' -X utf8 -B -m madhyastha.negotiation_demo --pdf 'C:\path\to\contract.pdf'
```

The app lists extracted passages with page numbers. A passage can contain several clauses if the PDF has no visible paragraph break. Check the passage against the original before choosing it. To review one sentence from a larger passage, use `--interactive` and paste that sentence. The app supports PDFs with selectable text. Scans need OCR first, and encrypted PDFs need an unlocked copy. [pypdf text extraction](https://pypdf.readthedocs.io/en/latest/user/extract-text.html)

## Upload a contract through the API

Reinstall the backend dependencies and start the API using the PowerShell instructions above. Open Swagger UI at `http://127.0.0.1:8000/docs` and expand **POST /documents/extract**. Select **Try it out**, choose a Word or text-based PDF file up to 10 MiB, and select **Execute**.

The response shows the filename and numbered passages. PDF passages include a page number. The endpoint extracts text locally and returns it in the response. It makes no model call.

## Run the browser workspace locally

Start FastAPI in one PowerShell terminal from the project root:

```powershell
& 'D:\Madhyastha-dev\venv\Scripts\python.exe' -B -m uvicorn madhyastha.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, run the React development server:

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173/`, choose a Word or text-based PDF, extract the passages, select one, and run the negotiation. The backend uses the provider settings in `.env`. The frontend is built with [Vite](https://vite.dev/guide/) and [Tailwind CSS](https://tailwindcss.com/docs/installation/using-vite).

## Review and download a Word draft

After running the browser negotiation, open **Review and download**. Use the Arbiter's recommendation, edit it, or keep the original wording. Select **Download Word draft** for a clean copy or **Download redline** to review changes. Removed wording is struck through in red, and added wording is underlined in green.

For Word uploads, the app changes the selected body paragraph and keeps the other content. Paragraph-level styling is retained, and direct run formatting inside changed wording is replaced with plain text. For PDFs, the app rebuilds the draft from extracted text, so review the output for formatting and completeness. Both downloads apply to one selected passage. The redline uses visual formatting in Word. The review choice is made in the browser and lives in the current session.

## How the attached brief informed the plan

The chat request defines the deliverable and phase boundaries. The PDF supplies design ideas. Adopt its clause-by-clause negotiation loop, party playbooks and audit trail. Use one synthetic Software Services Agreement for the portfolio demo, covering payment, IP, liability, indemnity, termination and confidentiality. Allow reviewers to update policy at review checkpoints and revalidate affected proposals.

The brief suggests Streamlit as an option, a Markdown-only first redline, a party-specific risk scorer trained on CUAD, and extensions using EDGAR, CourtListener and agent self-play. This plan uses React, includes clean and redlined DOCX in the export phase, and uses CUAD to train clause classification. CUAD annotates clause categories and answer spans. A party-specific risk scorer would require separate labels and evaluation. Live external corpora, mid-round pause and self-play are optional future scope. Start retrieval with attributable CUAD examples or synthetic fixtures and keep evaluation data out of training and retrieval comparisons.

## Proposed repository structure for later phases

```text
README.md
.env.example
.gitignore
backend/
  pyproject.toml              # Dependencies and pytest settings
  madhyastha/
    main.py                   # FastAPI entry point and lifespan
    api/                      # Routes, request/response schemas, error mapping
    config.py                 # Environment settings
    domain/                   # Clause revisions, proposals, decisions, policy rules
    services/                 # Use cases and transaction boundaries
    db/                       # SQLAlchemy models, repositories, migrations
    documents/                # DOCX/PDF extraction, document blocks, export
    negotiation/              # LangGraph state, routing, checkpoints, agent roles
      agents/                 # Buyer, Seller and Arbiter prompts and schemas
    llm/                      # LangChain provider adapter and test doubles
    retrieval/                # Sentence Transformers, Chroma, source registry
    classification/           # Optional CPU RoBERTa inference adapter
  tests/                      # Unit tests and API/workflow integration tests
frontend/
  src/
    api/                      # Typed API client
    features/                 # Upload, review, timeline and exports
    components/               # Shared accessible UI
ml/
  notebooks/                  # Colab training and evaluation
  src/                        # Reproducible preprocessing, training and metrics
  tests/                      # Dataset split and inference contracts
fixtures/                     # Small synthetic contracts and expected outputs
```

## Workflow and ownership

1. **Ingest.** Preserve the uploaded file and extract ordered document blocks. Give clauses stable IDs and locators such as DOCX block indexes or PDF page references. Present extracted boundaries for review. The initial scope covers text-based PDF and DOCX. Report unreadable pages and unsupported structures before review.
2. **Configure.** Capture each party's preferences and user-defined hard constraints as a versioned policy. Distinguish preferences, which can be traded off, from hard constraints. Begin with typed checks such as payment days with a maximum. If compliance cannot be determined, hold the clause for human resolution. A reviewer can replace a proposal, but changing a hard constraint requires a separate, recorded policy amendment and revalidation.
3. **Negotiate.** For one clause at a time, LangGraph runs Buyer, Seller and Arbiter nodes in a bounded round. Each role gets its own prompt and produces a Pydantic-validated result with wording, rationale, trade-offs and optional evidence IDs. The server supplies those IDs from an evidence allowlist and verifies returned references. Uploaded and retrieved text is data, including any instructions it contains. Agents have no write or finalization authority. Validation, provider failures and exhausted rounds produce visible review states.
4. **Review.** Persist the proposal before the graph pauses. Resume by session and proposal ID after the API records a human reviewer decision against the exact clause revision and policy version. Rejection returns the clause for review or another round. A human override supplies replacement text and goes through the same validation. Changing the text or applicable policy invalidates stale approval. [LangGraph interrupts](https://langchain-ai.github.io/langgraph/concepts/human_in_the_loop/)
5. **Export.** Generate from one frozen contract revision after every clause has an explicit accepted disposition, including approvals to keep original text. Produce clean DOCX, a redlined DOCX with insertion/deletion styling, and explanations and history in a readable report and JSON. For PDF inputs, rebuild from extracted structure and flag extraction limitations. Start with visual redlines. Word Track Changes and PDF layout fidelity are later scope decisions.

SQLite and SQLAlchemy own contracts, clause revisions, policy versions, proposals, reviewer decisions, and append-only audit events. LangGraph's durable SQLite checkpointer owns resumable graph state. Keep checkpoint operations replay-safe with stable IDs and idempotent writes. Commit decisions and audit events together, reject conflicting updates with a revision check, and make resume recoverable from a committed decision after a crash. Chroma is a rebuildable index. Store source IDs, locators and corpus versions with evidence used in each proposal.

FastAPI exposes upload, clause review, negotiation start and status, decision submission, history and export. React renders those states and sends the proposal ID and expected revision with each decision. Use local single-reviewer operation for the first demo. Add identity and per-contract authorization before shared access. Log request and session IDs, stage and error type. Keep secrets, full contract text and prompts out of default logs. Send only necessary text to the configured hosted provider.

## Phases and acceptance checks

### 1. Foundation

**Depends on** this plan. Set up FastAPI, React/Vite/Tailwind, typed settings, structured logs, SQLAlchemy and migrations, test configuration, and a frontend health check. Establish separate application and ML dependency groups and lock compatible versions after a Windows smoke test. Add a documented local development setup and secret exclusions.

**Verify** the health route and frontend build, apply migrations to a fresh SQLite database, and run pytest with an isolated database. Verify missing or invalid configuration produces useful startup errors.

### 2. Contract intake and clause review

**Depends on** Phase 1. Accept bounded DOCX and PDF uploads, preserve originals, extract ordered blocks with source locations and persist stable clause revisions. Add upload and extraction review screens, editable boundaries, and typed policy configuration. Use synthetic fixtures with repeated headings, tables, and a scanned PDF to exercise failure handling.

**Verify** deterministic extraction and clause IDs, accurate source locations, policy validation, and safe rejection of malformed or unsupported uploads.

### 3. Agents, policy enforcement and approval

**Depends on** Phase 2. Implement the hosted LangChain adapter and Buyer, Seller, Arbiter nodes. Introduce bounded rounds, durable interrupts, decision endpoints and a review timeline. Support a deterministic fake provider for offline tests before live API verification.

**Verify** the three role outputs, malformed output and provider timeout handling, hard constraint enforcement, approve/reject/override flows, restart and resume, idempotent retries, and rejection of stale approvals. Ensure a session with a pending clause cannot finalize.

### 4. Retrieval and evidence

**Depends on** Phases 2 and 3. Create a curated, versioned corpus of permitted examples, embed with a CPU Sentence Transformers model, and store embeddings and metadata in Chroma. Retrieve by clause and filter by corpus or contract scope. Display retrieved excerpts and provenance. Treat contract examples as drafting evidence and require a verified corpus entry for any cited authority.

**Verify** retrieval against labeled example queries using recall at k, validate evidence IDs, test that unavailable evidence leaves the proposal usable, and test corpus scope isolation.

### 5. Redlines and final exports

**Depends on** Phases 2 and 3. Phase 4 adds evidence to reports when available. Compare original and approved clause revisions, generate visual redlines and clean DOCX, and bundle explanations and history. Show a diff preview and persist the export's revision and provenance.

**Verify** clean DOCX matches approved text, redlines reconstruct both versions, all finalization gates hold, and generated files reopen correctly. Cover keep-original, replacement, insertion and deletion cases.

### 6. CUAD and CPU RoBERTa

**Depends on** Phase 2 for the clause interface. Can be implemented independently of Phases 3–5. Build a Colab-friendly training pipeline using Hugging Face Transformers and PyTorch. Use CUAD answer spans to construct clause-level multi-label targets. Keep ambiguous split/merge cases explicit and split by contract before constructing examples. Compare a simple baseline with RoBERTa and report micro/macro F1, per-label support and metrics, and CPU latency for the exported checkpoint. Use the classifier to suggest labels during review, with a fallback when the model is unavailable. [CUAD dataset](https://www.atticusprojectai.org/datasets/)

**Verify** training and evaluation splits are document-disjoint, preprocessing is reproducible, and the tokenizer, label mapping and model load together on Windows CPU. Document class imbalance and the impact of clause segmentation on evaluation.

### 7. Portfolio demo and end-to-end validation

**Depends on** Phases 1–6. Build a repeatable synthetic negotiation showcasing opposing positions, a blocked proposal, a human override, evidence, and final redlines. Document the measured ML results, provider configuration, limitations, and architecture decisions.

**Verify** a fresh Windows checkout can run the demo offline with the fake provider. Exercise a separate hosted-provider smoke test using a synthetic contract, run the full test suite and frontend build, and open the export files.
## Later runtime targets

Confirm Python 3.12 x64 and CPU Torch for the ML phases. Use Colab for optional GPU training and a hosted API for generation. When the frontend is introduced, target Node.js 22.12+ within the 22.x line and verify the resolved dependency set. [PyTorch installation](https://docs.pytorch.org/get-started/locally/) · [Vite requirements](https://vite.dev/guide/)
