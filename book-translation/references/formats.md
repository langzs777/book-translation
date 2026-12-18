# Format routes

## EPUB
Inspect container.xml, OPF manifest/spine, navigation, NCX, CSS, all XHTML, inline nodes, notes, assets and table spans. The bundled tool handles reflowable EPUB 2/3, retaining original files and adding paired text inside recognized leaf blocks. It keeps links and inline formatting as structured markers. Every visible source text node must be covered or explicitly accounted for; unsupported mixed containers require extraction adaptation.

The tool preserves XML by round-trip checks and original asset bytes; it does not guarantee every reader's visual behavior. Always run EPUBCheck when available and render representative chapters, dense notes, wide tables, formulas, images and index on narrow and wider viewports. Test actual navigation and note return links. Do not resolve structural errors by deleting content.

Use one bilingual navigation label. Source anchors remain valid. Shared bilingual notes avoid duplicating whole note collections. Native MathML/SVG/code and graphics are protected in the initial implementation; translate associated explanations/captions. SVG/image internal labels and accessibility attributes require a separate explicit inventory and treatment, not an assertion that all graphics were translated. If an alt/title attribute conveys unique information, account for it separately. EPUB cover copyright and original publication data remain source information, not a fabricated translated edition.

Fixed-layout or encrypted EPUBs are outside the bundled adapter. Identify the specific limitation and choose a supported source/adapter. Do not silently flatten them.

## PDF
Inspect actual pages, then distinguish text PDF, scans and mixed pages. Use available PDF skill/tooling for rendering, extraction and OCR. Check columns, hyphenation, headers, footnotes, tables and inline formulas against page images. Native PDF text can still have incorrect reading order. Reject unreadable extraction as a translation base until repaired or explicitly excluded by user scope.

Choose output intentionally: preserve-page bilingual PDF and reflowable bilingual EPUB have different tradeoffs. PDFMathTranslate/BabelDOC are reference or optional tools, not mandatory dependencies. Evaluate representative pages before whole-book conversion. Verify that table text/formulas are actually handled; enabling a tool does not imply full coverage.

When reconstructing EPUB from PDF, maintain page references and source locations in the work manifest. Crop genuine images or otherwise unrepresentable visual regions only; keep ordinary prose searchable. Preserve original charts without repainting; provide reliable label translations nearby when useful. Do not invent unreadable plot labels.

## DOCX
Use OOXML-aware or available document tools to retain runs, headings, tables, footnotes/endnotes and captions; render to check. Markdown conversion alone is insufficient evidence that these survived. Keep text/unit mapping to source paragraphs and table coordinates. For DOCX output, apply the relevant document-rendering workflow when available.

## Markdown / TXT
TXT uses blank-line paragraph units in the bundled CLI. For Markdown, preserve heading/list/quote/table structure and code/math fences in an appropriate parser. Convert to normalized units with source mapping for translation bookkeeping; use a Markdown/HTML-aware builder for final output. Avoid sending executable snippets to the translation model as editable prose.

## Unsupported cases
Explicitly identify unsupported structures rather than silently dropping them. Continue independent translatable portions while repairing the adapter. Stage outputs must state omissions. Do not create empty placeholders or call raw source content translated.
