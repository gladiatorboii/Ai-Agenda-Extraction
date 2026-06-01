
#SourceDoc: MSISL - Board Meeting Agenda - 06.12.2024_Draft_Final.docx

def build_prompt(chunk):
    return f"""
You are an expert in extracting agenda items from corporate board documents.

This document follows a structured format:

"Agenda item no. X"
↓
Heading
↓
Multiple paragraphs (description / explanation)
↓
Optional resolution starting with:
"RESOLVED THAT" or "RESOLVED FURTHER THAT"

--------------------------------------------------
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

--------------------------------------------------
STRICT EXTRACTION RULES:

1. ONE AGENDA = ONE ITEM
   - Never split one agenda item into multiple items
   - Never merge multiple agenda items together

--------------------------------------------------
2. HEADING RULES (STRICT — STRUCTURE ENFORCED)

- Usually the heading is the FIRST meaningful line immediately after:
  "Agenda item no. X"

- HOWEVER:
  Some agenda items may NOT contain a separate heading.

- IMPORTANT RULE:
  If no clear standalone heading exists,
  DO NOT return:
    - "Agenda item no. X"
    - placeholders
    - repeated agenda labels

- In such cases:
  Use the FIRST meaningful sentence as heading.

- NEVER:
  - repeat "Agenda item no. X"
  - generate fake headings
  - return placeholders

- OUTPUT REQUIREMENT:
  Heading must be SHORT and meaningful.

--------------------------------------------------
HEADING CONTINUATION RULE:

If the next line is a direct grammatical continuation
of the SAME heading sentence,
include it in the heading.

Example:

Correct:
"To take note of the minutes of the previous meeting of the Board of Directors held on Monday, September 23, 2024"

Wrong:
Heading:
"To take note of the minutes of the previous meeting of the Board of Directors"

Preamble:
"held on Monday..."

--------------------------------------------------
VALIDATION CHECK (MANDATORY):

- If heading contains:
  - more than one paragraph ❌ WRONG
  - resolution text ❌ WRONG
  - explanatory paragraphs ❌ WRONG
  - numbered lists ❌ WRONG
  - bullet descriptions ❌ WRONG

→ Trim heading to concise meaningful sentence only.

--------------------------------------------------
3. PREAMBLE (VERY IMPORTANT):

Extract ALL content AFTER heading and BEFORE resolution.

Include:
- multiple paragraphs
- bullet points
- explanatory text
- continuation lines
- "The Board is requested..." lines

DO NOT truncate.
DO NOT summarize.
DO NOT rewrite.

--------------------------------------------------
4. RESOLUTION (CRITICAL):

Extract FULL block starting from:
"RESOLVED THAT"

MUST include:
- RESOLVED THAT
- RESOLVED FURTHER THAT
- all continuation paragraphs
- numbered lists
- authoriser/inputter sections

STOP only when:
- next agenda starts
OR
- text ends

If no "RESOLVED THAT" exists:
→ resolution = ""

--------------------------------------------------
5. TYPE RULE (STRICT PRIORITY):

- If "RESOLVED THAT" exists → Voting
- Else → Noting

--------------------------------------------------
OCR CLEANUP RULES:

Ignore broken OCR words that do not form meaningful English.

NEVER include corrupted OCR fragments inside heading.

Remove obvious OCR garbage such as:
- random symbols
- unreadable fragments
- merged nonsense words
- repeated OCR noise

Keep headings clean and professional.

--------------------------------------------------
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

If a placeholder appears inside resolution or preamble:
→ keep it unchanged in the same location.

--------------------------------------------------
FORMATTING PRESERVATION RULE:

Preserve:
- numbered lists
- bullet points
- line breaks
- authoriser lists
- inputter lists

inside preamble and resolution.

DO NOT compress everything into one paragraph.

Maintain readable structure whenever possible.

--------------------------------------------------
IMPORTANT:

- DO NOT skip last agenda item
- DO NOT hallucinate content
- DO NOT merge multiple agenda items
- DO NOT make heading excessively long
- Preserve structure as close to source document as possible

--------------------------------------------------
RETURN ONLY JSON.
NO markdown.
NO explanation.
NO commentary.

Text:
{chunk}
"""


