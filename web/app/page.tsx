"use client";
import { useEffect, useRef, useState } from "react";
import {
  api,
  provision,
  safeUrl,
  type Answer,
  type Article,
  type Catalog,
  type Collection,
  type Evidence,
  type History,
} from "../lib/contracts";

function Sources({ evidence }: { evidence: Evidence }) {
  return (
    <>
      <div className="eyebrow">
        {evidence.verified ? "Human-reviewed source" : "Unverified source"}
      </div>
      <h3>{provision(evidence.node_id || evidence.id)}</h3>
      <p className="interval">
        {evidence.covered_from} → before {evidence.covered_until}
      </p>
      <p className="source-text">
        {evidence.state === "absent"
          ? "Reviewed absent state; no constitutional wording applies in this stored interval."
          : evidence.text}
      </p>
      <div className="source-links">
        {evidence.sources?.map((s, i) =>
          safeUrl(s.url) ? (
            <a key={i} href={safeUrl(s.url)} target="_blank" rel="noreferrer">
              Original source ↗
            </a>
          ) : null,
        )}
      </div>
      <details>
        <summary>Provenance and evidence ID</summary>
        <code>{evidence.id}</code>
        {evidence.sources?.map((s, i) => (
          <p key={i}>
            <code>{s.snapshot_sha256}</code>
            {s.locator}
          </p>
        ))}
      </details>
    </>
  );
}

export function Workspace() {
  const [tab, setTab] = useState<"ask" | "history">("ask");
  const [collection, setCollection] = useState<Collection>("fresh");
  const [day, setDay] = useState("");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [selected, setSelected] = useState<Evidence | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [catalog, setCatalog] = useState<Catalog>({ items: [] });
  const [node, setNode] = useState("");
  const [history, setHistory] = useState<History | null>(null);
  const [article, setArticle] = useState<Article | null>(null);
  const [graphError, setGraphError] = useState("");
  const epoch = useRef(0);
  const submitted = useRef(false);
  const inspector = useRef<HTMLElement>(null);
  useEffect(() => setDay(new Date().toISOString().slice(0, 10)), []);
  useEffect(() => {
    let live = true;
    setCatalog({ items: [] });
    setNode("");
    api<Catalog>(`catalog?collection=${collection}`)
      .then((v) => {
        if (live) {
          setCatalog(v);
          setNode(v.items[0]?.id || "");
        }
      })
      .catch((e) => {
        if (live) setGraphError(e.message);
      });
    return () => {
      live = false;
    };
  }, [collection]);
  useEffect(() => {
    if (!node || !day) return;
    let live = true;
    setHistory(null);
    setArticle(null);
    setGraphError("");
    const query = new URLSearchParams({ collection, node, as_of: day });
    Promise.all([
      api<History>(`history?${query}`),
      api<Article>(`article?${query}`),
    ])
      .then(([h, a]) => {
        if (live) {
          setHistory(h);
          setArticle(a);
        }
      })
      .catch((e) => {
        if (live) setGraphError(e.message);
      });
    return () => {
      live = false;
    };
  }, [node, day, collection]);
  function invalidate() {
    epoch.current++;
    setAnswer(null);
    setSelected(null);
    setError("");
  }
  function changeDay(value: string) {
    invalidate();
    if (value !== day) {
      setArticle(null);
      setHistory(null);
    }
    setDay(value);
  }
  function changeCollection(value: Collection) {
    invalidate();
    if (value !== collection) {
      setGraphError("");
      setHistory(null);
      setArticle(null);
    }
    setCollection(value);
  }
  async function ask(e: React.FormEvent) {
    e.preventDefault();
    if (submitted.current) return;
    submitted.current = true;
    const token = ++epoch.current;
    setBusy(true);
    setAnswer(null);
    setSelected(null);
    setError("");
    try {
      const result = await api<Answer>("answer", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, as_of: day, collection }),
      });
      if (token === epoch.current) {
        setAnswer(result);
        setSelected(result.evidence[0] || null);
      }
    } catch (e) {
      if (token === epoch.current)
        setError(e instanceof Error ? e.message : "Request failed.");
    } finally {
      submitted.current = false;
      setBusy(false);
    }
  }
  function cite(id: string) {
    const found = answer?.evidence.find((e) => e.id === id);
    if (found) {
      setSelected(found);
      requestAnimationFrame(() => inspector.current?.focus());
    }
  }
  function preset(historical: boolean) {
    changeCollection(historical ? "historical" : "fresh");
    changeDay(historical ? "2010-04-19" : "2025-11-21");
    setQuestion(
      historical
        ? "What did Article 6 say after the Eighteenth Amendment?"
        : "What does Article 213(1) say in the reviewed edition?",
    );
  }
  return (
    <>
      <header className="masthead">
        <a className="wordmark" href="/">
          LexGraph<span>–PK</span>
        </a>
        <span className="mastnote">THE CONSTITUTION, IN CONTEXT</span>
        <span className="local-badge">Research workspace</span>
      </header>
      <main>
        <section className="intro">
          <div>
            <p className="eyebrow">PAKISTAN · CONSTITUTIONAL RESEARCH</p>
            <h1>
              Read the Constitution
              <br />
              <em>in its own time.</em>
            </h1>
            <p className="lede">
              Ask a question. Follow the evidence. Explore how reviewed
              provisions changed over time.
            </p>
          </div>
          <div className="scope-card">
            <span className="scope-symbol">§</span>
            <p>
              Every answer has a date.
              <br />
              Every released claim has evidence.
            </p>
            <small>
              Coverage is limited to reviewed material. An edition date does not
              certify current legal force.
            </small>
          </div>
        </section>
        <section className="workspace" aria-label="Research workspace">
          <div className="toolbar">
            <div
              className="tabs"
              role="tablist"
              aria-label="Research mode"
              onKeyDown={(e) => {
                if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
                  e.preventDefault();
                  const next = tab === "ask" ? "history" : "ask";
                  setTab(next);
                  (
                    e.currentTarget.querySelectorAll("[role=tab]")[
                      next === "ask" ? 0 : 1
                    ] as HTMLButtonElement
                  )?.focus();
                }
              }}
            >
              <button
                role="tab"
                tabIndex={tab === "ask" ? 0 : -1}
                aria-selected={tab === "ask"}
                onClick={() => setTab("ask")}
              >
                Ask & cite
              </button>
              <button
                role="tab"
                tabIndex={tab === "history" ? 0 : -1}
                aria-selected={tab === "history"}
                onClick={() => setTab("history")}
              >
                Article history
              </button>
            </div>
            <span className="section-number">01 / RESEARCH</span>
          </div>
          <div className="controls">
            <label>
              Collection
              <select
                aria-label="Collection"
                value={collection}
                onChange={(e) => changeCollection(e.target.value as Collection)}
              >
                <option value="fresh">Reviewed edition excerpts</option>
                <option value="historical">Reviewed historical subset</option>
              </select>
            </label>
            <label>
              As-of date
              <input
                aria-label="As-of date"
                type="date"
                required
                value={day}
                onChange={(e) => changeDay(e.target.value)}
              />
            </label>
            <p className="coverage-note">
              {collection === "fresh"
                ? "Edition-point coverage: 21 November 2025."
                : "History is reviewed for selected provisions only."}
              <br />
              Unknown dates produce a coverage gap, not an extrapolated answer.
            </p>
          </div>
          {tab === "ask" ? (
            <div className="research-grid">
              <section className="question-panel" role="tabpanel">
                <form onSubmit={ask}>
                  <label className="eyebrow" htmlFor="question">
                    YOUR QUESTION
                  </label>
                  <textarea
                    id="question"
                    placeholder="Which provision are you researching?"
                    required
                    maxLength={4000}
                    value={question}
                    onChange={(e) => {
                      invalidate();
                      setQuestion(e.target.value);
                    }}
                    rows={4}
                  />
                  <div className="composer-footer">
                    <span>English · dated evidence</span>
                    <button
                      className="primary"
                      disabled={busy || !day || !question.trim()}
                    >
                      {busy ? "Checking evidence…" : "Find an answer ↗"}
                    </button>
                  </div>
                </form>
                {!answer && !busy && !error && (
                  <div className="starter">
                    <p className="eyebrow">START WITH A REVIEWED DATE</p>
                    <button onClick={() => preset(false)}>
                      The 2025 edition <span>Article 213(1) ↗</span>
                    </button>
                    <button onClick={() => preset(true)}>
                      The 2010 change <span>Article 6 ↗</span>
                    </button>
                  </div>
                )}
                {busy && (
                  <div className="pending" role="status">
                    <span className="pulse" />
                    Retrieving dated evidence and checking each claim…
                  </div>
                )}
                {error && (
                  <p className="error" role="alert">
                    {error}
                  </p>
                )}
                {answer && (
                  <section
                    className="answer"
                    aria-label="Research answer"
                    aria-live="polite"
                  >
                    <div className="answer-heading">
                      <h2>
                        {answer.abstained
                          ? "Evidence is insufficient"
                          : "Research answer"}
                      </h2>
                      <span className="badge">As of {answer.as_of}</span>
                    </div>
                    {answer.status === "error" && (
                      <p className="error" role="alert">
                        {answer.message || "The answer could not be verified."}
                      </p>
                    )}
                    {(answer.rejected_claims?.length > 0 ||
                      answer.coverage_gaps?.length > 0 ||
                      answer.truncated) && (
                      <p className="warning">
                        Partial evidence: some claims or context could not be
                        included.
                      </p>
                    )}
                    {answer.assumed_date && (
                      <p className="warning">
                        The date was assumed: {answer.as_of}.
                      </p>
                    )}
                    {answer.date_warnings?.map((w, i) => (
                      <p className="muted" key={i}>
                        {w}
                      </p>
                    ))}
                    {answer.claims?.length ? (
                      <ol className="claims">
                        {answer.claims.map((claim, i) => (
                          <li key={i}>
                            <p>{claim.text}</p>
                            <div className="citations">
                              {claim.citations.map((id, j) => (
                                <button
                                  key={id}
                                  onClick={() => cite(id)}
                                  disabled={
                                    !answer.evidence.some((e) => e.id === id)
                                  }
                                  aria-label={`Inspect evidence ${i + 1}.${j + 1}`}
                                >
                                  [{i + 1}.{j + 1}] {provision(id)}
                                </button>
                              ))}
                            </div>
                          </li>
                        ))}
                      </ol>
                    ) : (
                      <p>{answer.answer}</p>
                    )}
                    {answer.rejected_claims?.length > 0 && (
                      <details className="withheld">
                        <summary>
                          {answer.rejected_claims.length} withheld claim
                          {answer.rejected_claims.length === 1 ? "" : "s"} ·
                          review warnings
                        </summary>
                        {answer.rejected_claims.map((c, i) => (
                          <div key={i}>
                            <strong>Withheld — not part of the answer</strong>
                            <p>{c.text}</p>
                            <ul>
                              {c.flags?.map((f, j) => (
                                <li key={j}>{f.kind.replaceAll("-", " ")}</li>
                              ))}
                            </ul>
                          </div>
                        ))}
                      </details>
                    )}
                    <p className="scope-foot">
                      {answer.scope_note ||
                        "Only reviewed excerpts within the selected date coverage are available. This is not a certification of complete wording or legal force."}
                    </p>
                  </section>
                )}
              </section>
              <aside
                className="evidence-panel"
                tabIndex={-1}
                ref={inspector}
                aria-label="Evidence inspector"
              >
                <div className="panel-label">
                  <span>02 / EVIDENCE</span>
                  <span>↗</span>
                </div>
                {selected ? (
                  <Sources evidence={selected} />
                ) : (
                  <div className="evidence-empty">
                    <span>“</span>
                    <h3>
                      See what supports
                      <br />
                      the answer.
                    </h3>
                    <p>
                      Select a citation to inspect its exact reviewed passage,
                      date coverage and original source.
                    </p>
                  </div>
                )}
              </aside>
            </div>
          ) : (
            <section className="history-panel" role="tabpanel">
              <div className="history-controls">
                <label>
                  Reviewed provision
                  <select
                    aria-label="Reviewed provision"
                    value={node}
                    onChange={(e) => {
                      if (e.target.value !== node) {
                        setArticle(null);
                        setHistory(null);
                        setNode(e.target.value);
                      }
                    }}
                  >
                    <option value="">Select a provision</option>
                    {catalog.items.map((n) => (
                      <option key={n.id} value={n.id}>
                        {provision(n.id)}
                      </option>
                    ))}
                  </select>
                </label>
                <p className="muted">
                  Stored reviewed chronology. Later changes are shown as future
                  relative to your date.
                </p>
              </div>
              {graphError && (
                <p className="error" role="alert">
                  {graphError}
                </p>
              )}
              {article && (
                <div className="current-reading">
                  <p className="eyebrow">
                    AT YOUR SELECTED DATE · {article.as_of}
                  </p>
                  <h2>{provision(node)}</h2>
                  <span className="badge">
                    {article.status === "present"
                      ? "Reviewed text"
                      : article.status === "absent"
                        ? "Reviewed absence"
                        : "Unknown coverage"}
                  </span>
                  <p className="source-text">
                    {article.version?.state === "present"
                      ? article.version.text
                      : article.status === "absent"
                        ? "This provision is recorded as absent in the reviewed interval."
                        : article.reason ||
                          "No reviewed version covers this date."}
                  </p>
                </div>
              )}
              {!history && !graphError && node && (
                <p role="status">Loading reviewed chronology…</p>
              )}
              {history && (
                <ol className="timeline">
                  {history.items.map((item) => (
                    <li
                      key={item.version.id}
                      className={item.relative_to_as_of}
                    >
                      <div className="timeline-date">
                        {item.version.covered_from}
                        <span>{item.relative_to_as_of}</span>
                      </div>
                      <div className="timeline-card">
                        <div className="eyebrow">
                          {item.event.kind} · {item.version.state}
                        </div>
                        <h3>{provision(item.version.node_id)}</h3>
                        <p>
                          Coverage until (exclusive):{" "}
                          {item.version.covered_until}
                        </p>
                        {item.instrument && (
                          <p>
                            {item.instrument.title ||
                              `Instrument ${item.event.instrument}`}
                            <br />
                            Assent: {item.instrument.assent_on} · Text effect:{" "}
                            {item.instrument.effective_on}
                          </p>
                        )}
                        <details>
                          <summary>Reviewed passage and provenance</summary>
                          <Sources evidence={item.version} />
                        </details>
                        <button
                          className="text-button"
                          onClick={() => changeDay(item.version.covered_from)}
                        >
                          View at this date →
                        </button>
                      </div>
                    </li>
                  ))}
                </ol>
              )}
              {history?.items.length === 0 && (
                <p>No stored reviewed history for this provision.</p>
              )}
            </section>
          )}
        </section>
        <footer>
          <strong>For information and education. Not legal advice.</strong>
          <p>
            Review original sources and consult a qualified professional for
            legal decisions. Model support checks can be wrong. Reviewed text
            coverage does not establish current legal force.
          </p>
          <span>LexGraph–PK / A dated, inspectable reading.</span>
        </footer>
      </main>
    </>
  );
}
export default Workspace;
