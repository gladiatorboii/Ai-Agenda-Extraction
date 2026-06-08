# Secretarial AI Agenda Extraction Pipeline

## Overview

Secretarial AI Agenda Extraction Pipeline is a layered document intelligence system designed for extracting structured agenda information from board meeting documents, OCR-heavy PDFs, scanned agendas, and tagged DOCX files.

The pipeline prioritizes:

* Structure preservation before semantic interpretation
* Deterministic extraction where possible
* Validation-driven repair
* OCR-safe processing
* Stable rendering workflows

Supported outputs:

* Structured JSON
* HTML Agenda Reports
* Agenda Item Extraction
* Confidence Scoring Reports
* Validation Logs

---

## Supported Input Types

| Type                    | Support |
| ----------------------- | ------- |
| Structured Agenda PDF   | Yes     |
| OCR-heavy PDF           | Yes     |
| Scanned PDF             | Yes     |
| Tagged DOCX             | Yes     |
| Board Meeting Documents | Yes     |
| Generic Documents       | Partial |

---

## Current Architecture

Document Input

↓

Document Classification

↓

Extraction Layer

↓

Normalization Layer

↓

Table Reconstruction Layer

↓

Chunking Engine

↓

Boundary Detection

↓

Parser Routing

↓

Deterministic / Semantic Parsing

↓

Confidence Scoring

↓

Repair Layer

↓

Validation Layer

↓

Output Generation

---

## Architecture Layers

## 1. Input Layer

Handles:

* PDF
* OCR PDF
* DOCX
* Tagged DOCX

---

## 2. Extraction Layer

Responsible for:

* Raw text extraction
* OCR fallback
* PDF splitting
* DOCX parsing

---

## 3. Normalization Layer

Handles:

* OCR cleanup
* Text normalization
* Garbage removal
* Number repair

---

## 4. Table Layer

Responsible for:

* Table reconstruction
* OCR table repair
* Markdown normalization
* Row continuity

---

## 5. Chunking Layer

Chunking strategies:

* structured
* generic
* tagged_docx

Features:

* agenda chunking
* numbering preservation
* OCR-safe chunking

---

## 6. Boundary Detection

Extracts:

* item number
* heading
* preamble
* resolution

---

## 7. Parser Layer

Deterministic path:

tagged_docx
→ deterministic_parser.py

Semantic path:

generic docs
→ semantic_parser.py

---

## 8. Validation & Repair

Responsible for:

* numbering continuity
* duplicate removal
* confidence scoring
* low-confidence detection
* repair flows

---

## 9. Output Layer

Generates:

* extracted_output.json
* extracted_output.html
* logs

---

## Core Design Principles

1. Structure before semantics
2. Deterministic-first extraction
3. Validation-driven architecture
4. OCR-safe processing
5. Repair before rejection
6. Layered processing pipeline

---

## Running

Install:

pip install -r requirements.txt

Run:

python main.py

---

## Known Limitations

Current weak areas:

* Multi-column PDFs
* Highly graphical documents
* Extremely distorted scans
* Deep nested tables
* Non-agenda corporate documents

---

## Current Status

Current architecture is optimized primarily for:

* Board Meeting Agendas
* Secretarial Workflows
* Corporate Governance Documents
* Resolution Documents
* OCR-heavy Agenda Files

The pipeline uses layered extraction, deterministic parsing, semantic extraction, validation, and repair mechanisms to improve reliability across supported document classes.
