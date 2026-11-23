# PDF Conversion Report

Generated: 2026-07-03

## Summary

- Project root searched: `C:\Users\qaisj\Desktop\graduation project`
- PDF files found: 7
- Markdown output folder: `docs/references/transcripts`
- Original PDF files were not deleted or modified.
- MarkItDown was used as the primary converter. PyMuPDF4LLM was used as a fallback comparison converter.

## Converted Files

| # | Converted PDF | Output Markdown | Pages | Selected Converter | Missing Images/Tables/Diagrams | Pages That May Need Manual Review |
|---|---|---|---:|---|---|---|
| 1 | `docs/references/manuals/732676111-Simonelli-Group-Part-Price-List-2023.pdf` | `docs/references/transcripts/732676111-Simonelli-Group-Part-Price-List-2023.md` | 62 | pymupdf4llm fallback | Images on pages 1 | 1 |
| 2 | `docs/references/manuals/Aurelia 2 group Spec Sheet.pdf` | `docs/references/transcripts/Aurelia 2 group Spec Sheet.md` | 1 | pymupdf4llm fallback | Images on pages 1; Vector diagrams/drawings on pages 1 | 1 |
| 3 | `docs/references/manuals/Aurelia 2008-02-12.pdf` | `docs/references/transcripts/Aurelia 2008-02-12.md` | 17 | pymupdf4llm fallback | Images on pages 1-2; Vector diagrams/drawings on pages 3-17; Detected tables/layouts on pages 3-17 | 1-17 |
| 4 | `docs/references/manuals/aurelia electrical.pdf` | `docs/references/transcripts/aurelia electrical.md` | 3 | pymupdf4llm fallback | Images on pages 1-3; Vector diagrams/drawings on pages 1-3; Detected tables/layouts on pages 1-3 | 1-3 |
| 5 | `docs/references/manuals/Aurelia User Manual (other one).pdf` | `docs/references/transcripts/Aurelia User Manual (other one).md` | 36 | pymupdf4llm fallback | Images on pages 1-36; Vector diagrams/drawings on pages 2-3, 5-36; Detected tables/layouts on pages 2, 6, 10, 12-13, 18, 23-24, 28-35 | 1-36 |
| 6 | `docs/references/manuals/Aurelia User Manual.pdf` | `docs/references/transcripts/Aurelia User Manual.md` | 36 | pymupdf4llm fallback | Images on pages 1-36; Vector diagrams/drawings on pages 2-3, 5-36; Detected tables/layouts on pages 2, 6, 10, 12-13, 18, 23-24, 28-35 | 1-36 |
| 7 | `docs/references/manuals/nuova-simonelli-aurelia-mcd-71691.pdf` | `docs/references/transcripts/nuova-simonelli-aurelia-mcd-71691.md` | 17 | pymupdf4llm fallback | Images on pages 1-2, 4; Vector diagrams/drawings on pages 3-17; Detected tables/layouts on pages 1, 5-6, 8, 10, 13-17 | 1-17 |

## Converter Comparison

| PDF | MarkItDown chars | MarkItDown table lines | MarkItDown part codes | Fallback chars | Fallback table lines | Fallback part codes | Selection Reason |
|---|---:|---:|---:|---:|---:|---:|---|
| `732676111-Simonelli-Group-Part-Price-List-2023.pdf` | 250326 | 1818 | 3126 | 204615 | 3119 | 3107 | Fallback preserved more structure, page layout markers, tables, part codes, or picture text. |
| `Aurelia 2 group Spec Sheet.pdf` | 2238 | 0 | 0 | 2426 | 0 | 0 | Fallback preserved more structure, page layout markers, tables, part codes, or picture text. |
| `Aurelia 2008-02-12.pdf` | 44392 | 112 | 874 | 41739 | 40 | 836 | Fallback preserved more structure, page layout markers, tables, part codes, or picture text. |
| `aurelia electrical.pdf` | 3005 | 21 | 0 | 2715 | 0 | 0 | Fallback preserved more structure, page layout markers, tables, part codes, or picture text. |
| `Aurelia User Manual (other one).pdf` | 96984 | 559 | 0 | 65313 | 137 | 0 | Fallback preserved more structure, page layout markers, tables, part codes, or picture text. |
| `Aurelia User Manual.pdf` | 96984 | 559 | 0 | 65313 | 137 | 0 | Fallback preserved more structure, page layout markers, tables, part codes, or picture text. |
| `nuova-simonelli-aurelia-mcd-71691.pdf` | 26780 | 299 | 390 | 20209 | 212 | 386 | Fallback preserved more structure, page layout markers, tables, part codes, or picture text. |

## Manual Review Notes

The conversion added explicit Markdown notes near the top of each output file for pages with images, vector diagrams, or table-heavy layouts. Those notes use these formats:

- `[IMAGE/DIAGRAM: image content or embedded graphic needs manual description from page X]`
- `[IMAGE/DIAGRAM: vector diagram or technical drawing needs manual description from page X]`
- `[TABLE/LAYOUT: table or parts-list layout may need manual review from page X]`

Manual review is especially important for electrical diagrams, exploded parts drawings, and dense parts-price tables because automated converters can extract labels without preserving visual relationships.

## Errors

No conversion errors were encountered.
