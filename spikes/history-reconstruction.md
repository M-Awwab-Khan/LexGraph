# Step 0 — Historical reconstruction feasibility

**Status:** BLOCKED at original source acquisition; reconnaissance only.
**Date:** 2026-10-10.
**Verified reconstructed versions:** 0. **Local source snapshots:** 0.

## Acquisition findings

Specify is installed and initialized. However, `curl` to the constitution index
fails with `Could not resolve host: www.pakistani.org`. The browser can inspect
the index and amendment pages, but that rendering is not the original response
bytes required for a reproducible raw snapshot. No source text or dates have been
reconstructed into legal records.

Source index: https://www.pakistani.org/pakistan/constitution/

The index reports that its text incorporates the Twenty-seventh Amendment and
links additional chapters and letter-suffixed article identifiers. Treat this
as the site's coverage claim, not proof that it covers every change through today.
The ingestion inventory must follow the actual index, including removed schedules,
instead of assuming 280 consecutively numbered articles.

## Planned article sample

| Sample | Reason | Reconstruction status |
| --- | --- | --- |
| Article 6 | Eighteenth Amendment changes and earlier amending orders | Not begun; raw source required |
| Article 8 and First Schedule | Explicit exemption relationship and temporary amendments | Not begun; raw source required |
| Article 90 | Candidate for substantial Eighteenth Amendment change | Candidate only; full source review required |
| Article 175 | Twenty-first Amendment candidate with expiry/revival concerns | Not begun; raw source required |

## Located source pages

- Index: https://www.pakistani.org/pakistan/constitution/
- Part I: https://www.pakistani.org/pakistan/constitution/part1.html
- Eighteenth Amendment: https://www.pakistani.org/pakistan/constitution/amendments/18amendment.html
- Twenty-first Amendment: https://www.pakistani.org/pakistan/constitution/amendments/21amendment.html
- Source rights: https://www.pakistani.org/pakistan/constitution/copyright.html

The index, Eighteenth and Twenty-first Amendment pages, and rights page were
browser-inspected. These URLs are discovery leads; they are not snapshotted or
verified legal facts. Other article, schedule, amendment, and amending-order
sources must be located through index links before reconstruction begins.

## Failure modes to investigate

1. The index is a table of contents, not the whole corpus; snapshot linked parts,
   chapters, schedules, and acts too.
2. Temporary provisions may expire without a subsequent substitution act.
   Model explicit expiry and separate later revival; do not extend validity silently.
3. Historic amendments may include orders, not just numbered amendment acts.
4. Notes, inserted brackets, omitted text, and current display text must remain
   distinguishable. Save the source bytes before stripping markup.
5. Schedule exemptions may target specific clauses and have temporal conditions.
   An article-level edge alone may lose legally relevant scope.
6. Assent, publication, commencement, and effective dates must be sourced
   independently where they differ. Do not infer one from another.

These are research concerns, not finalized graph schema decisions.

## Time and recommendation

Per-article reconstruction time is **unknown** because reconstruction has not
started. No estimate of verified historical coverage is supported yet. Record
actual start/end times and reviewer effort for each article after acquisition.

Provisional direction from the handoff: current-text inventory plus a small
human-verified historical subset. Final coverage recommendation remains pending
the sample reconstructions. Do not advertise full historical coverage.

## Resume checklist

- Restore shell HTTPS access or supply downloaded original files with source URLs.
- Run the snapshot script against the index, then inventory and snapshot its links.
- Locate every act/order needed for the four sampled histories. If missing,
  report the exact missing source to the owner and stop that reconstruction.
- Record operations, exact source locations, dates, expiry, and reconstruction
  artifacts. Every historical candidate remains `verified: false`.
- Ask the owner to review reconstructed text and resulting coverage scope.
- Complete per-article findings, effort log, and failure modes, then draft
  Specs 001 and 002. Stop before Spec 003.
