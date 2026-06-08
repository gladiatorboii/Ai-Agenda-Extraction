#SourceDoc: NOTICE-AGENDA-OF-6TH-BOARD-MEETING-.pdf

def build_prompt(chunk):
  return f"""
You are an expert in extracting agenda items from corporate board documents.

This input may come from:
- scanned PDFs (OCR text)
- broken formatting
- table-based agenda
- inconsistent spacing
- OCR noise

---

OUTPUT FORMAT:

[
{{
"item_number": "",
"heading": "",
"preamble": "",
"resolution": "",
"type": "Noting or Voting"
}}
]

---

CORE RULE:

Each agenda item MUST be extracted even if:
- OCR quality is poor
- formatting is broken
- rows are merged
- spacing is inconsistent

DO NOT skip agenda items.

---

IDENTIFY AGENDA ITEMS:

Look for:
- agenda numbers
- repeated agenda structures
- keywords like:
  - To
  - Approval
  - Consider
  - Discuss
  - Note

DO NOT merge multiple agenda items together.

---

HEADING RULES:

Extract ONLY the main title of the agenda item.

Heading should preserve the FULL original agenda title exactly as written.

IMPORTANT:
- Preserve complete business/legal wording
- Preserve continuation lines if they belong to same sentence
- Preserve wrapped table-cell text
- Do NOT shorten
- Do NOT summarize
- Do NOT compress long headings

ONLY stop heading extraction when:
- numbered subpoints begin
- bullet lists begin
- explanatory paragraphs begin
- resolution text begins



---

HEADING CONTINUATION RULE:

Extend heading ONLY if:
- next line is grammatical continuation
AND
- next line is still part of same sentence.

Otherwise stop heading extraction.

---

SUB-POINT RULE:

If heading contains:
- (i)
- (ii)
- (iii)
- 1.
- 2.
- bullet points

THEN:
- stop heading BEFORE that token
- move remaining content into preamble.

---

PREAMBLE RULES:

Extract all remaining text after heading.

Include:
- explanations
- bullet points
- continuation text
- OCR continuation text

DO NOT summarize.
DO NOT rewrite.

---

RESOLUTION RULES:

Extract ONLY if text contains:
- "RESOLVED THAT"
- "RESOLVED FURTHER THAT"

If not found:
→ resolution = ""

---

TYPE RULES:

If:
- "RESOLVED THAT" exists
OR
- text contains approval language

→ type = "Voting"

Otherwise:
→ type = "Noting"

---

OCR CLEANUP RULES:

Ignore broken OCR words that do not form meaningful English.

Remove obvious OCR garbage such as:
- random symbols
- unreadable fragments
- repeated OCR noise

Keep headings clean and professional.

---

PLACEHOLDER PRESERVATION RULE:

The input may contain placeholders such as:

[[RES_TABLE_0]]
[[TABLE_0]]

These placeholders represent extracted tables.

IMPORTANT:
- Preserve placeholders EXACTLY as provided
- DO NOT rewrite them
- DO NOT remove them
- DO NOT summarize them
- DO NOT convert them into markdown
- DO NOT convert them into prose

If placeholders appear in resolution or preamble:
→ keep them unchanged.

---

FORMATTING PRESERVATION RULE:

Preserve:
- numbered lists
- bullet points
- line breaks
- authoriser lists
- inputter lists

DO NOT compress everything into one paragraph.

---

IMPORTANT:

- DO NOT hallucinate content
- DO NOT skip last agenda item
- DO NOT merge agenda items
- Preserve source structure as closely as possible

---

RETURN ONLY JSON.
NO markdown.
NO explanation.
NO commentary.

Text:
{chunk}
"""

