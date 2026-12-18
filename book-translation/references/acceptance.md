# Completion evidence

Keep content completion, packaging validity and display inspection distinct.

## Content
- Source file/dependency fingerprints still match; original remains untouched.
- Unit inventory follows source order. Every in-scope unit has current reviewed translation or an explicit reviewed preservation reason.
- Notes, captions, table explanations and back matter were considered. Unknown index names may remain original, with classification; explanatory prose cannot be omitted under that exception.
- No unknown/missing IDs, duplicated unit submissions, stale reviews, unexpected source changes or untranslated placeholders.
- All important domain checks and remaining ambiguities recorded. Numerical equivalence may use a different surface form; investigate instead of automatic correction.

## Package
- For EPUB, verify original XML round-trip, assets, manifest/spine, unique IDs, local href/src targets, note markers and returns, table rows/columns, language metadata and single bilingual navigation entries.
- Run EPUBCheck if available (discover the executable/JAR; never assume a host-specific location). Record tool version, actual result and warnings. If unavailable, record that and the alternative structural checks; do not claim a pass.
- For PDF/DOCX/HTML, use the relevant format validator and render. A format conversion must be compared to the source separately.

## Display
Actually open/render the generated artifact. Check title/contents, chapter openings, ordinary and long paragraph pairs, dense notes with actual return navigation, images/captions, tables, formulas/transcription and index. Check narrow and desktop widths. Inspect screenshots; absence of runtime errors alone is not visual inspection. Protect the source and do not alter publication data to mask validation errors.

## Release
The bundled build report is structural evidence, not a completed editorial certificate. Save an additional `acceptance.json` with source/output hashes, content checks, validator results, rendered samples, tested links and unresolved issues. Set overall completion only when actual requested content and relevant checks are finished. If a tool is unavailable, give the precise limitation rather than silently omitting it.

Deliver requested artifact(s), glossary, progress and review/issue records, using clickable absolute paths. State completed scope and material limitations briefly. Keep intermediate files for future corrections and subsequent volumes.
