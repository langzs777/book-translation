# Research, adaptation and attribution

Reviewed 2026-12-09. These are design references, not all runtime dependencies or tested translation engines. Their popularity does not establish translation accuracy.

| Project | Reused or adapted | Deliberate adjustment |
|---|---|---|
| [JimLiu/baoyu-skills: baoyu-translate](https://github.com/JimLiu/baoyu-skills/tree/main/skills/baoyu-translate) | The critical review/revision excerpt is directly reused in upstream-review.md under MIT, with copyright/license in THIRD-PARTY-NOTICES.txt and retrieval fingerprint in sources.json. Analysis, shared terminology, critique and revision inform the workflow. | Preserve source voice; do not default every book to storytelling or silently insert interpretation. Do not require setup questions already answered by context. |
| [deusyu/translate-book](https://github.com/deusyu/translate-book) | Design reference for manifest-driven chunks, source fingerprints, adjacent context and resumption; no source code copied. | Keep native EPUB structure; allow sequential execution. Current glossary invalidation is conservative, not advertised as selective. |
| [yihong0618/bilingual_book_maker](https://github.com/yihong0618/bilingual_book_maker) | Design reference for explicit content classification, bilingual pairing and format routes; no source code copied. | Review explanatory apparatus explicitly; no automatic blanket note exclusion. |
| [andrewyng/translation-agent](https://github.com/andrewyng/translation-agent) | Design reference for draft → critique → revise; no source code copied. | Add book context, durable state, original/translation alignment and version-bound review. The upstream project identifies itself as a demonstration. |
| [BookFere Ebook Translator](https://github.com/bookfere/Ebook-Translator-Calibre-Plugin) | Design reference for caching and ebook-format handling; no source code copied. | Cache validity includes source/translation/glossary state; packaging and semantic review stay distinct. |
| [PDFMathTranslate](https://github.com/PDFMathTranslate/PDFMathTranslate), [BabelDOC](https://github.com/funstory-ai/BabelDOC) | Optional PDF routes and layout/formula handling references; no source code copied. | Verify actual parsing/coverage; do not promise native PDF support from this EPUB-oriented CLI. |
| [hydropix/TranslateBooksWithLLMs](https://github.com/hydropix/TranslateBooksWithLLMs) | Design reference for per-book glossary, format preservation and resume; no source code copied. | External engines are optional; a refinement pass does not replace source-comparison review. |

The bundled Python tools are newly implemented for this skill. They generalize requirements demonstrated in the user's earlier bilingual EPUB project; book-specific names, paths, chapter counts and acceptance counts are not embedded.
