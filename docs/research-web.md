# Local research web app — Spec 007

The workspace provides dated Q&A with inspectable evidence, withheld-claim warnings,
and deterministic provision history. It is informational and educational, not legal
advice. It covers reviewed excerpts and a small historical subset, not the whole
Constitution's history or current legal force. The 2025 edition point is only
2025-11-21; a default date outside coverage will not extrapolate that text.

## Start locally

From the repository root, with the existing approved source artifacts and `.venv`:

```sh
.venv/bin/python -m src.api --port 8000
```

In another terminal:

```sh
cd web
npm ci
npm run build
npm start
```

Open http://127.0.0.1:3000. For frontend development use `npm run dev` instead.
Use the existing `.env` and ignored service-account credentials on the Python side.
No API keys belong in frontend environment variables. The Node proxy uses
server-only `LEXGRAPH_API_URL` (default http://127.0.0.1:8000), evaluated at runtime.

Article browsing uses validated local snapshots and does not need Docker or a
model. Q&A additionally needs the existing Postgres/vector stores and Vertex
configuration. Start Docker Desktop and `docker start lexgraph-pk-db` if required.
No migrations or new embeddings are created by this app. `LEXGRAPH_CACHE_ONLY=1`
on the Python process disables new model/embedding requests; missing cached
responses then produce an explicit error. Live calls use the accepted directed
retrieval and budget 16. There are no automatic retries or gold-judge calls.

The Python HTTP adapter listens only on loopback. This is local research
infrastructure, not a public deployment: publishing and licensing remain open.
Browser responses omit provider prompts, raw responses, SDK bodies and credentials.
Sources and model strings render as text; source links allow only HTTP(S).
Question requests are JSON-only, bounded and sequential; busy requests return 429.
Provider/configuration failures are surfaced without releasing unchecked claims.

## Read the interface

- Select the collection and as-of date before asking. UTC today is the initial
  date; buttons explicitly select a known reviewed date and example question.
- Click a claim citation to inspect its supplied passage, provenance and date
  interval. Coverage end dates are exclusive.
- Withheld claims are separate from the answer and expand to show their flags.
  Semantic support is a model assessment and can be wrong.
- Article history shows all stored reviewed versions, including future changes
  relative to your selected date. An absent version is reviewed absence; unknown
  coverage is not absence. Excerpts are never assembled into complete article text.

## Verification

```sh
.venv/bin/python -m pytest tests/test_web_api.py -q
cd web
npm test
npm run build
npm run typecheck
npm run test:e2e
```

Browser tests use a separate explicit synthetic Python service on port 18000 and
the production web server on port 3000. They never call a real model or present
synthetic wording as actual law. Local tests use installed Google Chrome. To use
Playwright Chromium: `npx playwright install chromium`, then run tests with
`LEXGRAPH_BROWSER_CHANNEL=chromium`. CI installs Chromium with its system libraries.
Stop local app servers before browser tests so the test ports are available.
Screenshots and test output stay ignored under `results/runs/` and `web/test-results/`.

See `research-web-acceptance.json` for actual validation, not an answer-quality
benchmark. Earlier legal, retrieval, generation and evaluation code remains frozen.
