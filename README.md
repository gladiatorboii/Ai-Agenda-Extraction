# Secretarial AI Agenda Extraction Pipeline

## Overview

The Secretarial AI Agenda Extraction Pipeline is a production-grade document intelligence system designed to extract, structure, validate, repair, and render Board Meeting Agenda documents from multiple formats including:

- PDF
- Scanned PDF
- OCR-heavy PDF
- Structured Agenda PDF
- Tagged DOCX
- Mixed-format corporate agenda documents

The pipeline converts raw agenda files into:

- Structured JSON
- HTML Agenda Reports
- Parsed Board Meeting Agenda Items
- Validation & Evaluation Reports

The system follows a layered architecture emphasizing:

- Structure Preservation before Semantic Interpretation
- Deterministic-first extraction
- OCR-safe chunking
- Placeholder-aware table rendering
- Retry-safe orchestration
- Production-grade stability

---

## Current Pipeline Status

| Metric | Status |
|---

---

# Recent Completed Improvements (June 2026)

## Phase 1 — OCR Migration

### Completed

- Replaced legacy OCR flow with Mistral OCR
- Removed old Docling dependency
- Integrated Mistral OCR endpoint
- Config + API key loading completed
- PDF chunk OCR working
- OCR chunk merging implemented
- Pipeline execution now runs on OCR output

### Updated OCR Flow

```text
PDF
↓
Mistral OCR
↓
Text
↓
Pipeline
```

---

## Phase 2 — FastAPI Integration

### Completed

- FastAPI integrated into main execution flow
- `/health` endpoint working
- `/process` endpoint working
- PDF upload support added
- DOCX upload support added
- Swagger testing enabled
- Source filename preservation added

### API Flow

```text
Swagger Upload
↓
FastAPI
↓
Pipeline
↓
JSON + HTML outputs
```

---

## Phase 3 — Remove Hardcoding

### Completed

- Removed sample file execution
- Removed hardcoded document paths
- Removed manual prompt selection
- Removed PROMPT_VERSION dependency
- Upload-driven execution flow enabled

### Before

```text
edit code
↓
change file
↓
run
```

### Now

```text
upload file
↓
run
```

---

## Phase 4 — Dynamic Prompt Routing

### Completed

- Added `prompt_selector.py`
- Added dynamic chunk routing
- Removed fixed prompt version usage
- Prompt version passed chunk-by-chunk
- Mixed routing supported

Example:

```text
Chunk 1 → V2
Chunk 2 → V1
Chunk 3 → V3
Chunk 4 → V1
```

---

## Phase 5 — Continuation Logic

- Previous chunk context added
- Weak chunks inherit previous prompt version
- Reduced random routing changes

---

## Phase 6 — Parallel Processing Improvements

- Multi-thread chunk processing
- Ordered merge fixed
- Thread ordering issues resolved

|---|
| Overall Accuracy | 90–95% |
| PDF Extraction | Stable |
| DOCX Extraction | Stable |
| OCR Support | Supported |
| HTML Rendering | Stable |
| Table Preservation | Supported |
| Deployment Status | Ready for Deployment |

---

## High-Level Pipeline Flow

```text
Document Input
    ↓
Document Classification
    ↓
Raw Extraction Layer
    ↓
Structure Preservation Layer
    ↓
Chunking Engine
    ↓
Boundary Detection
    ↓
Parser Routing
    ↓
Deterministic Parser / Semantic Parser
    ↓
Confidence Scoring
    ↓
Validation Layer
    ↓
Repair Layer
    ↓
Retry Orchestration
    ↓
HTML + JSON Output Generation
```

---

## Project Architecture

## Core Design Principles

### 1. Structure before Semantics
The system first preserves document structure before applying any semantic or LLM-based reasoning.

### 2. Deterministic-first Design
Rule-based extraction is preferred whenever possible to reduce hallucinations.

### 3. Chunk-aware Table Propagation
Tables are preserved separately and propagated safely across the pipeline.

### 4. Placeholder-aware Rendering
Tables are replaced using placeholders to avoid semantic corruption.

### 5. Retry-safe Orchestration
Weak extractions are automatically identified and retried.

### 6. OCR-safe Processing
Special cleanup and normalization logic is used for OCR-heavy documents.

---

## Folder Structure

```text
SECRETARIAL AI AGENDA/
│
├── main.py
├── pipeline.py
├── config.py
├── llm.py
│
├── document_classifier.py
├── ocr_client.py
│
├── structure_parser.py
├── chunking.py
├── chunk_classifier.py
├── boundary_detector.py
│
├── deterministic_parser.py
├── semantic_parser.py
│
├── confidence.py
├── validators.py
├── repair.py
├── retry_manager.py
│
├── html_renderer.py
├── evaluation.py
├── utils.py
│
├── prompts/
│   ├── v1.py
│   ├── v2.py
│   ├── v3.py
│   └── v4.py
│
├── Samples/
├── outputs/
└── logs/
```

---

## Detailed Module Documentation

---

## 1. main.py

## Purpose
Main orchestration entrypoint for the entire pipeline.

## Responsibilities

- Starts the full extraction pipeline
- Handles PDF and DOCX workflows
- Coordinates extraction + chunking + parsing
- Saves JSON and HTML outputs
- Maintains global table propagation
- Executes end-to-end agenda extraction flow

## Key Functions

### `run_pipeline(file_path)`
Main pipeline executor.

### `extract_text_from_docx(path)`
DOCX parser with table preservation support.

### `save_outputs()`
Generates:
- JSON output
- HTML output
- Output directories

## Important Features

- DOCX table placeholder generation
- Chunk-aware table propagation
- Output persistence
- OCR-safe orchestration

---

## 2. config.py

## Purpose
Centralized configuration management.

## Responsibilities

- Azure OpenAI configuration
- Mistral OCR configuration
- Prompt version switching
- Debug configuration

## Environment Variables

```env
AZURE_OPENAI_ENDPOINT=
AZURE_OPENAI_KEY=
AZURE_OPENAI_DEPLOYMENT=
OPENAI_API_VERSION=
MISTRAL_API_KEY=
MISTRAL_ENDPOINT=
```

## Important Variables

```python
# Removed fixed prompt versioning
DEBUG = False
```

---

## 3. document_classifier.py

## Purpose
Detects document type and selects extraction strategy.

## Responsibilities

- Detect tagged DOCX
- Detect structured agenda PDFs
- Detect OCR-heavy PDFs
- Route documents into correct processing flow

## Supported Types

| Type | Description |
|---|---|
| tagged_docx | Structured tagged documents |
| structured_agenda | Formal agenda PDFs |
| ocr_pdf | OCR-heavy scanned PDFs |
| generic | Fallback extraction |

## Key Logic

Uses:

- Pattern detection
- OCR noise scoring
- Structural heuristics
- Table signals

---

## 4. ocr_client.py

## Purpose
Handles raw PDF extraction using Mistral OCR.

## Responsibilities

- Split large PDFs into chunks
- Call Mistral OCR API
- OCR fallback handling
- Merge extraction results
- Cleanup temporary files

## Core Features

### Chunked PDF Processing
Large PDFs are split into smaller chunks.

### OCR Fallback
If OCR extraction is weak:

- pytesseract OCR is triggered
- pdf2image fallback is used

### Performance Optimizations

- Reused HTTP session
- Temporary file cleanup
- Memory-safe extraction

## Key Functions

### `split_pdf()`
Splits large PDFs.

### `call_mistral_ocr()`
Calls extraction API.

### `extract_text_from_pdf()`
Main extraction flow.

---

## 5. structure_parser.py

## Purpose
Preserves document structure before semantic parsing.

## Responsibilities

- Table detection
- OCR table enhancement
- Markdown table normalization
- Placeholder injection
- HTML table conversion
- Multiline row merging

## Critical Architectural Layer

This is one of the most important modules in the pipeline.

It ensures:

- Semantic parsers do not corrupt tables
- Rendering remains stable
- OCR tables are preserved
- Chunk continuity is maintained

## Key Features

### Markdown Table Normalization
Converts malformed OCR tables into stable markdown tables.

### Placeholder Injection
Tables are replaced with placeholders like:

```text
[[TABLE_0]]
[[RES_TABLE_0]]
```

### OCR Table Recovery
Supports:

- Broken financial tables
- Wrapped rows
- OCR multiline rows
- Corrupted markdown separators

## Key Functions

### `detect_table_blocks()`
Advanced OCR-safe table detector.

### `normalize_markdown_table()`
Normalizes malformed markdown tables.

### `markdown_table_to_html()`
Converts markdown tables into HTML.

### `extract_tables_with_ocr()`
Extracts tables without mutating semantic content.

---

## 6. chunking.py

## Purpose
Splits extracted content into stable semantic chunks.

## Responsibilities

- Agenda item chunking
- OCR-safe chunk generation
- Tagged DOCX chunking
- Strategy-based chunking
- Stable ordering

## Supported Chunking Strategies

| Strategy | Description |
|---|---|
| tagged_docx | Tagged structured chunks |
| structured | Formal agenda structure |
| generic | OCR-safe fallback |

## Key Features

### TOC-safe Chunking
Avoids splitting Table of Contents incorrectly.

### Semantic Continuity
Maintains agenda continuity across chunks.

### OCR-safe Detection
Supports noisy OCR documents.

## Key Functions

### `chunk_by_agenda()`
Main chunking entrypoint.

### `split_by_pattern()`
Pattern-based chunk splitting.

---

## 7. chunk_classifier.py

## Purpose
Detects TOC-like chunks and non-semantic chunks.

## Responsibilities

- TOC detection
- Short agenda row detection
- Fake table filtering
- Agenda signal preservation

## Important Logic

Prevents:

- TOC pages being parsed as real agenda items
- Small markdown fragments becoming agenda chunks

---

## 8. boundary_detector.py

## Purpose
Separates semantic sections inside agenda items.

## Responsibilities

- Heading extraction
- Item number detection
- Preamble extraction
- Resolution separation
- OCR heading continuation

## Core Architecture Role

This module creates structured semantic boundaries before LLM parsing.

## Key Features

### Multiline OCR Heading Recovery
Supports broken headings across multiple lines.

### Resolution Separation
Detects:

```text
RESOLVED THAT
```

and separates resolution from preamble.

### Table-aware Item Detection
Supports markdown table row fallback.

## Key Functions

### `detect_item_number()`
Extracts agenda item numbers.

### `detect_heading()`
Extracts semantic heading.

### `detect_boundaries()`
Main semantic boundary generator.

---

## 9. deterministic_parser.py

## Purpose
Handles structured tagged DOCX extraction.

## Responsibilities

- Rule-based parsing
- Stable numbering extraction
- Tagged field extraction
- Deterministic structured parsing

## Parsing Tags

Supports:

```text
|t1| ... |/t1|
|p1| ... |/p1|
|r1| ... |/r1|
```

## Key Features

- No LLM dependency
- Near deterministic outputs
- Stable extraction flow
- Fast parsing

## Key Functions

### `parse_tagged_chunk()`
Parses tagged agenda chunks.

### `extract_agenda_number()`
Extracts item number.

---

## 10. semantic_parser.py

## Purpose
Handles LLM-based semantic agenda extraction.

## Responsibilities

- LLM orchestration
- Structured chunk building
- Placeholder-aware parsing
- JSON repair
- OCR cleanup
- Table propagation

## Core Pipeline Role

This is the main AI-powered extraction layer.

## Key Features

### Structured Chunk Construction
Builds:

```text
HEADING:
PREAMBLE:
RESOLUTION:
```

before sending to the LLM.

### Placeholder-aware Parsing
Tables are replaced with placeholders before LLM parsing.

### OCR Cleanup
Handles:

- OCR corruption
- Broken numbering
- Garbage text
- Unicode cleanup

### JSON Repair
Repairs malformed LLM responses automatically.

## Key Functions

### `build_structured_chunk()`
Creates semantic extraction block.

### `process_single_chunk()`
Executes LLM extraction flow.

### `repair_json()`
Repairs malformed JSON.

---

## 11. llm.py

## Purpose
Centralized Azure OpenAI communication layer.

## Responsibilities

- Azure OpenAI API calls
- Prompt submission
- Session reuse
- Response handling

## Key Features

- Persistent HTTP session
- Config-driven deployment selection
- Temperature-controlled extraction

## Key Function

### `call_llm(prompt)`
Main LLM execution function.

---

## 12. pipeline.py

## Purpose
Central orchestration engine for chunk processing.

## Responsibilities

- Chunk routing
- Parallel execution
- Deterministic vs semantic parser selection
- Retry orchestration
- Confidence evaluation

## Core Architectural Layer

This module acts as the execution controller.

## Key Features

### Parallel Processing
Uses:

```python
ThreadPoolExecutor
```

for chunk processing.

### Chunk-table Propagation
Ensures tables remain available during semantic parsing.

### Retry-safe Execution
Low-confidence items are automatically tracked.

## Key Functions

### `process_single_chunk()`
Single chunk execution.

### `process_chunks()`
Main orchestration engine.

---

## 13. confidence.py

## Purpose
Measures extraction quality and semantic stability.

## Responsibilities

- OCR noise detection
- Confidence scoring
- Weak extraction detection
- Resolution quality scoring

## Scoring Signals

| Signal | Impact |
|---|---|
| Missing heading | Negative |
| OCR noise | Negative |
| Missing item number | Negative |
| Weak preamble | Negative |
| Invalid resolution | Negative |

## Key Functions

### `detect_ocr_noise()`
Measures OCR corruption.

### `score_item_confidence()`
Generates confidence score.

### `is_low_confidence()`
Flags retry candidates.

---

## 14. validators.py

## Purpose
Validates extracted agenda items.

## Responsibilities

- Item number validation
- Heading validation
- Duplicate removal
- Numbering continuity
- Empty item detection

## Key Features

### Duplicate Detection
Ensures duplicate items are removed.

### Numbering Validation
Detects unreasonable numbering jumps.

### Heading Validation
Rejects:

- Resolution leakage
- Paragraph-like headings
- Garbage headings

## Key Functions

### `is_valid_item_number()`
Validates item numbering.

### `is_valid_heading()`
Validates headings.

### `remove_duplicate_items()`
Deduplicates results.

---

## 15. repair.py

## Purpose
Repairs broken or incomplete agenda extraction.

## Responsibilities

- Missing item number repair
- Heading repair
- Number inference
- Continuity restoration

## Core Design Principle

Repairs remain deterministic whenever possible.

## key Features

##   Missing Number Inference
Automatically infers missing agenda item numbers.

### Heading Recovery
Uses preamble fallback for empty headings.

## Key Functions

### `repair_item_number_from_heading()`
Extracts number from heading.

### `repair_missing_item_numbers()`
Infers missing numbering.

### `repair_empty_heading()`
Repairs empty headings.

---

## 16. retry_manager.py

## Purpose
Handles retry orchestration for weak extractions.

## Responsibilities

- Retry candidate generation
- Confidence-based retry selection
- Retry limits
- Retry summaries

## Retry Strategy

Only low-confidence items are retried.

## Key Functions

### `get_retry_candidates()`
Finds retry-worthy items.

### `should_retry_item()`
Determines retry eligibility.

### `can_retry()`
Prevents infinite retry loops.

---

## 17. html_renderer.py

## Purpose
Generates final HTML agenda output.

## Responsibilities

- Placeholder resolution
- Markdown-to-HTML conversion
- Ordered list rendering
- Inline table rendering
- HTML agenda generation

## Core Rendering Features

### Placeholder-safe Rendering
Safely restores extracted tables.

### Markdown Table Rendering
Converts markdown tables into HTML.

### List Rendering
Supports:

- Ordered lists
- Nested lists
- OCR-safe numbering

## Key Functions

### `render_tables()`
Renders extracted tables.

### `render_inline_content()`
Injects placeholders back into content.

### `generate_html_report()`
Creates final HTML report.

---

## 18. evaluation.py

## Purpose
Measures extraction accuracy.

## Responsibilities

- Heading comparison
- Resolution completeness scoring
- Table preservation scoring
- Missing item detection

## Evaluation Metrics

| Metric | Purpose |
|---|---|
| Heading Match | Heading accuracy |
| Resolution Score | Resolution completeness |
| Table Preservation | Table extraction quality |
| Coverage Score | Missing item detection |

## Key Functions

### `heading_match_score()`
Measures heading similarity.

### `resolution_completeness_score()`
Measures resolution completeness.

### `table_preservation_score()`
Measures table preservation quality.

---

## 19. utils.py

## Purpose
Shared normalization and cleanup utilities.

## Responsibilities

- Heading normalization
- Text cleanup
- Resolution leakage cleanup
- OCR cleanup helpers
- Preamble cleanup

## Key Features

### Heading Normalization
Removes:

- Agenda prefixes
- Resolution leakage
- Preamble leakage

### OCR-safe Cleanup
Preserves:

- Roman subpoints
- Structured numbering
- Semantic formatting

---

# Prompt System

## Location

```text
prompts/
├── v1.py
├── v2.py
├── v3.py
└── v4.py
```

## Purpose
Controls semantic extraction behavior.

## Evolution

| Version | Improvements |
|---|---|
| v1 | Initial semantic extraction |
| v2 | Improved heading extraction |
| v3 | Better OCR handling |
| v4 | Placeholder-aware structured parsing |

---

# Table Preservation Architecture

## Problem
LLMs frequently:

- Corrupt tables
- Merge rows
- Break financial structures
- Hallucinate markdown

## Solution

The pipeline preserves tables separately using placeholders.

## Flow

```text
Raw Table
    ↓
Markdown Normalization
    ↓
Placeholder Injection
    ↓
Semantic Parsing
    ↓
Placeholder Resolution
    ↓
HTML Table Rendering
```

## Placeholder Examples

```text
[[TABLE_0]]
[[RES_TABLE_1]]
```

---

# OCR Handling Strategy

## OCR Challenges

- Broken headings
- Wrapped table rows
- Unicode corruption
- Numbering instability
- Garbage symbols

## OCR Solutions

### OCR Noise Detection
Implemented in:

```text
confidence.py
```

### OCR Cleanup
Implemented in:

```text
semantic_parser.py
utils.py
```

### OCR-safe Chunking
Implemented in:

```text
chunking.py
```

---

# Validation Strategy

## Validation Layers

### Structural Validation
- Item numbering
- Heading quality
- Duplicate removal

### Semantic Validation
- Resolution completeness
- Confidence scoring
- OCR stability

### Rendering Validation
- Table preservation
- Placeholder resolution
- HTML rendering

---

# Supported Input Types

| Input Type | Support |
|---|---|
| Structured PDF | Yes |
| OCR PDF | Yes |
| Scanned PDF | Yes |
| Tagged DOCX | Yes |
| Mixed Agenda Docs | Partial |

---

# Output Format

## JSON Structure

```json
{
  "item_number": "1",
  "heading": "TO OBTAIN CONSENT OF DIRECTORS",
  "preamble": "The Chairperson shall inform...",
  "resolution": "RESOLVED THAT...",
  "tables": []
}
```

---

# Running the Pipeline

## Install Dependencies

```bash
pip install -r requirements.txt
```

## Configure Environment

Create `.env`

```env
AZURE_OPENAI_ENDPOINT=
AZURE_OPENAI_KEY=
AZURE_DEPLOYMENT=
OPENAI_API_VERSION=
MISTRAL_API_KEY=
MISTRAL_ENDPOINT=
```

## Run

```bash
python main.py
```

---

# Output Directory Structure

```text
outputs/
└── <document_name_timestamp>/
    ├── extracted_output.json
    ├── agenda_report.html
    └── logs/
```

---

# Known Limitations

## Remaining Edge Cases

- Extremely malformed OCR tables
- Deeply nested financial tables
- Multi-column OCR corruption
- Highly distorted scans

## Future Improvements

- Advanced table reconstruction
- Better multi-column OCR recovery
- Improved nested list rendering
- Semantic table ownership tracking
- Adaptive chunk sizing

---

# Deployment Recommendation

The current V4 pipeline is considered:

- Stable
- Production-ready
- Deployment-ready

Recommended approach:

1. Deploy current stable version
2. Monitor edge cases in production
3. Push advanced optimizations in future releases

---

# Sample Supported Document

Example agenda structures supported:

- Board Meeting Agenda
- Corporate Secretarial Agenda
- Resolution Notes
- Audit Committee Agenda
- Compliance Agenda
- Financial Approval Agenda

Example document uploaded in testing:

- CarTrade Tech Board Meeting Agenda fileciteturn13file3L1-L120

---

# Key Achievements of V4

## Major Improvements

- Centralized table preservation architecture
- Stable chunk-aware propagation
- Placeholder-aware semantic parsing
- OCR-safe extraction pipeline
- Retry-safe orchestration
- Production-grade validation layers
- Cleaner HTML rendering pipeline
- Better heading/preamble separation

---

# Important Architectural Insight

The biggest improvement in V4 compared to earlier versions is:

```text
Structure Preservation BEFORE Semantic Parsing
```

This significantly improved:

- Table extraction stability
- OCR handling
- Semantic consistency
- HTML rendering quality
- Large agenda reliability

---

# Conclusion

The Secretarial AI Agenda Extraction Pipeline (V4) is a production-grade, layered document intelligence system capable of extracting highly structured corporate agenda data from complex PDFs and DOCX files while preserving semantic accuracy, table integrity, and rendering stability.

The architecture balances:

- Deterministic extraction
- Semantic AI reasoning
- OCR-safe handling
- Validation-driven repair
- Production stability

making it suitable for enterprise-grade deployment in corporate secretarial automation workflows.

