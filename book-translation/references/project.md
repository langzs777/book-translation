# Project protocol and CLI

Let `TOOL` be the absolute path to `scripts/book_project.py` and use an available Python interpreter. Quote filesystem arguments. Never put book text into shell interpolation; write UTF-8 JSON response files using file tools. EPUB routes require `lxml`; TXT and normalized JSON use only the standard library.

```text
python TOOL prepare INPUT --project PROJECT [--language zh-Hans]
python TOOL status PROJECT
python TOOL batch PROJECT --limit 12 --output BATCH.json
python TOOL import PROJECT RESPONSE.json
python TOOL review PROJECT REVIEW.json
python TOOL glossary PROJECT GLOSSARY.json
python TOOL build PROJECT --output RESULT.epub [--stage]
```

`prepare` reuses a matching source fingerprint without clearing work. A different file or target language requires a new project. The original is copied into `source/`; both original and copy are checked before batch/import/review/build. Keep project configuration and records under versioned backups if editing the tools.

Project contents: `project.json` with immutable unit inventory and source hashes; `profile.json` with book decisions; `glossary.json`; `records/ID.json`; `progress.json`; `build-report.json`; output artifacts. Workers do not write records directly. Hand-edited record payloads are rejected by hash verification; import edits through the protocol. Keep source-to-output evidence and all revision notes.

## Normalized inputs
For PDF, DOCX or Markdown, first extract with an appropriate layout-aware route. Preserve an independent original, images, native tables/formulas and a source-location map. The CLI can accept a JSON **work manifest**:

```json
{"title":"Sample", "source_files":["/absolute/path/book.pdf"], "units":[
  {"id":"chapter1-p1", "text":"Actual extracted paragraph.", "section":"1. Introduction", "location":"page 3, paragraph 1", "kind":"paragraph"}
]}
```

`source_files` are fingerprinted dependencies, not substituted source text. `units` are actual verified extracted content, never summaries. This generic route builds review HTML, not a format-faithful EPUB/PDF/DOCX by itself. Build the requested final artifact using a format-aware adapter and verify against the original. Do not present the review HTML as the promised ebook. Plain TXT imports paragraphs separated by blank lines and also builds review HTML.

## Batches and markup
`batch` emits pending/draft/stale units, hashes, surrounding source context, the book profile and glossary. Work in chapter order; reserve disjoint IDs for workers. Increase/decrease the batch size to fit full paragraphs and notation safely.

EPUB templates expose inline structure as paired markers `⟦0⟧...⟦/0⟧` and protected items as `⟦1/⟧`. Translate the content inside paired markers, preserving nesting and each marker exactly once. Protected markers stand for code, mathematics, pictures, line breaks or similar intact nodes. They must remain present; inspect the accompanying `inline` metadata to understand what they represent. Markers are an intermediate format only and must not appear in the rendered book.

Source text without a recognized paragraph container is reported as uncovered. Inspect it and adapt extraction deliberately; the builder refuses final publication with uncovered non-whitespace text. Do not remove coverage checks to make a book pass. Fixed-layout/encrypted EPUBs need a separate supported route.

## Importing drafts
Write a JSON array. `base_hash` is the existing translation hash from the batch (null for new work), preventing stale workers from overwriting newer edits. `source_hash` must match the unit.

```json
[
 {"id":"u000001", "source_hash":"FROM_BATCH", "base_hash":null,
  "target":"译文，含有⟦0⟧需要保留的格式⟦/0⟧。", "term_ids":["yield-bond"], "issues":[]},
 {"id":"u000002", "source_hash":"FROM_BATCH", "base_hash":null,
  "target":null, "preserve_reason":"纯参考文献著录，按原文保留。", "term_ids":[], "issues":[]}
]
```

A null target requires a reason and actual review. It is not permission to skip hard prose. Unsupported inline structures must be investigated, not erased. Import is prevalidated before any records are written; retries of already-imported identical entries are harmless. Revised entries invalidate review.

## Recording actual review
After comparing source and saved translation, and importing necessary corrections, write:

```json
[{"id":"u000001", "source_hash":"FROM_BATCH", "translation_hash":"FROM_STATUS_OR_RECORD",
  "context_hash":"FROM_BATCH_OR_STATUS", "reviewer":"agent/source-comparison", "checks":["完整性与逻辑","数字、术语和指代","行内标记"],
  "findings":["定位及实际修改；无问题时明确说明复核范围"], "open_issues":[]}]
```

The CLI checks hashes and required review fields. It cannot establish whether a review actually occurred: the agent must do the comparison and must not invent findings or a human reviewer. Review becomes stale after draft/glossary/profile changes. `context_hash` must match the profile and glossary actually read for this review; do not refresh it without comparing the changed context. Open issues can remain with a documented, faithful treatment; missing translation or unreadable source cannot be hidden as a resolved issue.

## Updating glossary
Input is an array of scoped term entries with unique `id`, `source`, `sense`, `target`; aliases, scope, status, evidence are recommended. The update invalidates all existing review conservatively, including chapters where new terminology could apply. Read the changed terms, locate affected passages and only retranslate those that need changes; reaffirm unchanged units after appropriate comparison. This first version deliberately prioritizes correctness over automatic selective invalidation.

## Building
Default final build requires every unit to be reviewed at its current source, translation and glossary hashes. `--stage` includes reviewed pairs only and marks title/description and report as incomplete. The report lists exactly which units remain. Do not mark a partial translation as final merely because build succeeded.

EPUB output defaults to target before original. Normalized/TXT output is HTML for review. Single-language output, other target formats or custom layouts require a deliberate adapter/change with original-preservation and link tests; do not claim an unsupported flag exists. Do not overwrite input, project source, or an unrelated output.
