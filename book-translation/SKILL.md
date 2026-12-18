---
name: book-translation
description: "Translate supplied books or chapters across subject areas, with terminology management, source-comparison revision, resumable progress and bilingual ebook production. Use for whole-book or chapter translation, continuing a translation project, revising its glossary, or building a translated EPUB from EPUB/PDF/DOCX/Markdown/TXT sources. Not for book summaries, reading notes or translating a single short chat passage."
---

# Book Translation

Produce a complete, traceable translation from the user's actual source. Preserve the author's content, qualifications and voice; write natural target-language prose. Defaults for this user's books: Simplified Chinese before the original, paragraph pairs, reflowable EPUB, source-comparison revision, glossary and progress records. Explicit task instructions override these preferences. Do not silently reduce scope to summaries or initial drafts.

## Choose the workflow

1. Inspect the input and existing project before writing. Keep the original immutable. Identify edition, languages, actual chapter order, notes, figures, tables, formulas and back matter. Use EPUB spine/headings, not filenames. Continue matching projects; do not restart completed translation.
2. Create a short **book profile**: topics, intended readership, original voice, terminology decisions, output mode, annotation policy and difficult content. Read [domain guidance](references/domains.md) for the relevant subjects only. A trading memoir can combine financial checks with narrative voice. Do not infer voice solely from topic.
3. Read [project protocol](references/project.md) before preparing units or dispatching batches; read [format handling](references/formats.md) for the input/output route. The bundled CLI directly supports reflowable EPUB and TXT, plus explicit normalized-unit JSON for other sources. PDF/DOCX/Markdown require their own extraction/rendering route; do not claim the CLI natively preserves those formats.
4. Translate by sections in manageable batches of complete paragraphs. Supply chapter/section context, relevant glossary entries and adjacent source excerpts. Around 800–1500 source words is a starting point, adjusted for complexity and output limits. Context excerpts are not additional translation targets.
5. Save drafts, then read the original and saved draft together. Apply [review protocol](references/review.md); the MIT-licensed [upstream review criteria](references/upstream-review.md) provide a reusable critique checklist. Save specific findings and revisions. Record review against the exact translation version only after performing it.
6. Reconcile chapter and book consistency, build the requested format, and perform both content and rendering acceptance. Read [acceptance](references/acceptance.md). Report actual coverage, remaining issues and checks performed. A packaged file, model score or EPUBCheck pass alone does not prove semantic accuracy.

## Translation invariants

- Use the supplied source as the only translation base. External sources can establish a term or clarify a reference, with provenance; they do not replace or update the author's text. Preserve suspected source errors and record them.
- Preserve paragraph correspondence, argument order, negation, conditions, uncertainty, quotations and viewpoint attribution. Recast sentences naturally without adding conclusions or making claims more certain.
- Preserve formulas, code, transcription, identifiers, units, signs and meaningful typography. Translate their explanations. Distinguish illustrative data, predictions, model assumptions and observed results.
- Translate explanatory notes and captions. Preserve bibliographic records and pure identifiers when appropriate, with an explicit reason. Mixed notes require translation of their prose; a note class is not grounds to skip it.
- Keep additions visibly marked as translator's notes and separate from author notes. By default avoid explanatory expansion. Original-language text remains searchable and unchanged in a bilingual edition.
- Glossary entries describe **meanings/entities and scope**, not only word strings. Preserve polysemy and aliases. User-approved equivalents take precedence where the meaning matches. Do not globally replace unrelated occurrences.
- Preserve source anchors. Chinese and original references should lead to the same bilingual note; preserve clear return paths. Navigation entries are single bilingual labels, not doubled chapter lists.

## Long tasks and collaboration

All durable state lives in the project, not chat memory. Save after each batch. The CLI records source hashes and translation hashes; a changed translation or glossary invalidates the associated review. It does not perform semantic review itself.

Use subagents when available and authorized, with disjoint unit ownership and a coordinator for shared files. Workers produce separate response files and term proposals; only the coordinator imports them and edits the glossary. Give reviewers source plus draft, not an instruction to rubber-stamp. If unavailable, process sequentially with the same on-disk protocol. Do not require a fixed model, API provider or concurrency count.

Prefer agent-authored translation with deterministic scripts for extraction, bookkeeping and packaging. An explicitly chosen external translation engine is an optional backend; preserve the same revision and acceptance requirements. Do not silently switch providers or treat an engine's refinement flag as completed source comparison.

## Included tools and references

- `scripts/book_project.py`: inspect/prepare sources, emit batch context, import drafts, record hash-bound review, update glossary, report progress and build bilingual EPUB/HTML. Requires Python 3.10+; EPUB operations additionally require `lxml`. Detect an available interpreter rather than hard-coding this computer's runtime path.
- `scripts/test_book_project.py`: synthetic fixtures for source preservation, inline markup, references, tables, stale reviews and resume behavior. Run after tool changes.
- [Research and reuse](references/research.md): selected projects, decisions and third-party attribution. No external translation service is required by the skill itself.
- [Tool validation baseline](references/validation.json): synthetic test results and their limits; rerun after changes.

Use this installed skill folder as the script base; never assume a repository working directory. For actual commands and response schemas see the project protocol. Default output folders are beside the input and must not overwrite the source or an unrelated existing project.
