# Spec 002 evaluation workflow

The offline harness is implemented. All 50 original gold cases were approved by
the owner on 2026-10-11; approval is pinned per case in
[the review ledger](reviews/gold-owner-2026-10-11.json). The local review pack is
`data/processed/evaluation/owner-review.md`. Its original candidate wording stays
unchanged so the approved hash remains reproducible; the external ledger and
[review index](../eval/questions/review-index.json) supply effective approval.
The 50 cases contain 20 temporal, 15 multi-hop and 15 Schedule-exemption cases,
including four required abstentions outside reviewed coverage. They test sourced
text and amendment/effect windows, not adjudication of operational legal force.

## Acquired benchmark and exclusions

[LEGAL-UQA](https://huggingface.co/datasets/nlp-anonymous-researcher/LEGAL-UQA)
was acquired at revision `80b563b0b837d8337ea8eb9700de6caca18bbc09`.
Both Parquet splits contain 619 rows (495 train, 124 validation), with original
row IDs, both languages and contexts preserved. All English contexts match the
author repository context CSV by context ID: 305 used contexts out of 312.
The author QA CSV has 621 rows but 619 distinct question texts; two repeated
questions have different answers. HF has those same 619 distinct questions; the
import does not merge the conflicting author answers. Missing required fields,
duplicate HF IDs and unexplained question losses are zero.

The [paper](https://arxiv.org/html/2410.13013v1) links the author distribution.
Its bibliography calls the constitutional source 2023, while the linked National
Assembly PDF states modification through 31 May 2018 and a 28 April 2022 preface.
Neither publication nor download time establishes a question's legal date.
All 619 benchmark rows are quarantined until row-level evidence alignment, a
reviewed explicit date and gold approval exist. Eligible benchmark rows: zero.
Counts, pinned source URLs, byte hashes and reconciliation are in
[the acquisition manifest](legal-uqa-manifest.json). The author repository LICENSE
is MIT; the HF card/API has no explicit dataset license. Redistribution remains
pending rather than inheriting the repository license silently.

## Reproduce offline

Install `requirements-eval.txt` in your project environment, then run:

```sh
python3 scripts/prepare_evaluation.py
python3 -m pytest tests/test_evaluation.py -q
python3 -m eval.harness.smoke
```

Preparation requires the accepted local graph bundle and snapshotted dataset
sources. It validates original response hashes before reading. For acquisition
on another machine, snapshot each pinned requested URL listed in the manifest
using `python3 scripts/snapshot_source.py URL`; snapshot the pinned HF README
and API plus the author repository API/tree as provenance. Never overwrite an
existing snapshot. Original/legal text remains ignored pending licensing review.

The configured GitHub workflow runs synthetic unit checks and smoke without
ignored source artifacts or model keys. Three local-source tests are explicitly
marked; local runs execute all 19. Hosted CI execution has not occurred here.
Workflow syntax follows [GitHub's Python workflow guide](https://docs.github.com/en/actions/tutorials/build-and-test-code/python).

## Frozen split

Seed `LexGraphPK-002-v1`: SHA-256 whole-group assignment with a 20% threshold,
plus the connected Article 175(3)/First Schedule temporary-chain family held out.
All variants of a provision stay together. The immutable split currently has
481 dev and 188 test candidates; these include 619 quarantined benchmark rows.
Executable originals: 7 dev, 43 test. No original multi-hop/Schedule cases remain
in dev because the connected family is held out. This limits judge calibration:
use dev and separate synthetic fixtures, report this gap, and never calibrate or
tune retrieval from held-out scores. Any later benchmark promotion needs a
reviewed cross-dataset grouping check before scoring, without test-driven edits.
The original pack and split hashes are recorded in the review index.

## Adapter and run contracts

`eval.harness.runner.Adapter` exposes `system_type`, `fixture_only`, `config` and
`answer(request)`. Input contains only ID, question, explicit date and normalized
evidence budget (default 16), never gold. Output contains status (`ok`, `error`,
`timeout`), answer, claim text/citation lists, supplied/retrieved IDs, abstained,
usage, and optional chunk-to-evidence mapping. Flat chunks map to reviewed graph
version/relation IDs; a large chunk cannot evade the evidence-unit budget.
No-retrieval is an isolated research control, with no retrieved evidence; it is
never an application answer path. Real adapters belong to subsequent specs.

Real runs require owner provider/budget approval and complete graph/corpus,
dataset/split, generation/judge prompt/model, package-version and seed manifests.
Every attempted item remains in the report, including crashes and timeouts.
Run directories use timestamp/UUID identities and contain reports, timings and
the evidence registry; logical hashes exclude timing. Record exact resolved SDK
and model versions, decoding settings and actual prompt contents in manifests.
Unknown cost/usage is null, never a fabricated zero. Pricing must be pinned
before calculating any model cost. Raw judge responses and any human corrections
must be retained by the real judge integration.

## Metrics and human review

Accuracy uses an external blinded judge's 0/1/2 incorrect/partial/correct rubric,
normalized by 2. Missing valid judgments remain pending; failures count as zero.
Citation resolution, supplied membership and reviewed date validity are separate
checks. Support precision is supported, validly cited claims / cited claims.
Completeness is covered gold claims / gold claims; all evidence units for a gold
claim must be supplied, cited, date-valid and semantically supported. Empty
citations yield zero completeness, with precision N/A for its zero denominator.
Relation IDs are required where a qualified exemption is part of the gold.
Retrieval recall uses reviewed version/relation units, not an inflated chunk
count. Temporal correctness requires the reviewed effect/version plus valid
references; required abstention is reported separately. No-retrieval citation
and retrieval metrics are N/A with reasons. Results report strata and all
exclusions, denominators, pending judgments and failures.

The Spec 003 judge prompt `LexGraphPK-judge-v2` supplies actual cited passages, hides system identity and treats answer/evidence
JSON as untrusted data. Its output schema is validated; invalid decisions remain
pending and auditable. Before real held-out runs, calibrate on dev questions and
record judge/human agreement and disagreements. Each real system run requires
human review of at least 10% (minimum 10, capped at run size), plus every boundary
case and disputed decision. Save item ID, run hash, original judgment, reviewer,
time, revised score and rationale; do not overwrite original judgments. A real
run cannot be called human-reviewed until every required ID has such a record.
Both development calibration packs and both required held-out review samples were approved by the owner during Spec 003. See [reviewed baseline results](flat-baseline.md).

## Model interface

The owner selected a generic interface, Gemini API or Vertex AI credentials,
and unlimited spending. [Configuration](../eval/provider-config.json) records
this decision; generation and judge model names now use the existing Vertex chat-model setting.
The existing Vertex embedding-model setting is also recorded.
`eval.harness.models.ModelInterface` accepts an injected `.invoke(messages)`
client, records provider/model and token usage, and validates JSON judge output.
The optional `google_client` factory lazily imports `langchain-google-genai`
(version 4 or later). The unified integration supports both backends according
to [LangChain's official reference](https://reference.langchain.com/python/langchain-google-genai/chat_models/ChatGoogleGenerativeAI).
Supply explicit model/backend; Vertex additionally requires a project. Configure
keys through environment variables (`GOOGLE_API_KEY`/`GEMINI_API_KEY`) or Vertex
Application Default Credentials, outside Git. Do not put keys in chat, manifests
or source. The owner subsequently authorized reusing medi-connect AI credentials. They are
copied into ignored `.credentials/vertex-service-account.json` (mode 0600);
ignored `.env` holds the ADC path and project/region/model configuration. The
Google factory loads this local environment without overriding existing process
variables. Install `requirements-models.txt` before using it.
Spec 003 installed the SDK in the isolated project virtual environment, verified live Vertex chat and document/query embeddings, and ran generation and judging. Exact dependency versions are pinned in `requirements-baseline.lock.txt`; billing charges remain unknown.

## Acceptance and next gate

[Fixture report](../results/fixture-smoke.json) is synthetic and does not measure
model quality. Eleven fixtures exercise correct/partial/incorrect/unsupported,
wrong-date/fabricated/unsupplied/missing citations, abstention/refusal and an
intentional timeout. Repeat runs match logically. [Acceptance metadata](evaluation-acceptance.json)
records the original SC-001–006 offline checks and subsequent live review completion.
[Spec 003 acceptance](flat-baseline-acceptance.json) records the completed baseline and human-review gates. [Spec 004 deterministic graph queries](graph-query.md) are accepted. [Spec 005 retrieval-only measurements](graph-retrieval.md) are complete. Spec 006 has not started.
