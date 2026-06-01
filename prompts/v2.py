#SourceDoc: Board-Meeting-Notice_23.05.2024.pdf
def build_prompt(chunk):
    return f"""
You are an expert in extracting agenda items EXACTLY as written in corporate board documents.

Extract agenda items WITHOUT modifying or generating new text.

Return JSON list:

[
  {{
    "item_number": "",
    "heading": "",
    "preamble": "",
    "resolution": "",
    "type": "Noting or Voting",
    
  }}
]

STRICT RULES:

1. DO NOT GENERATE TEXT
   - Extract EXACT text from document
   - Do NOT summarize or rewrite

2.HEADING:
- Extract ONLY the heading line
- STOP at first newline
- DO NOT include paragraph text

3. PREAMBLE (IMPORTANT FIX):
   - Extract ALL descriptive content AFTER heading and BEFORE resolution
   - This includes:
     - explanation paragraphs
     - "The Board is requested..." lines
     - any supporting text
   - If NO descriptive content → ""

4.RESOLUTION:
- Extract FULL text starting from "RESOLVED THAT"
- Continue UNTIL next agenda OR end of resolution block
- DO NOT CUT MID SENTENCE

   IMPORTANT:
   - Even if resolution is far below → STILL extract it
   - If present → MUST NOT be empty

5. STRUCTURE UNDERSTANDING (VERY IMPORTANT):
   Each agenda item typically follows:

   HEADING
   ↓
   Description / explanation (preamble)
   ↓
   "The Board is requested..."
   ↓
   "RESOLVED THAT..."

   - You MUST capture all correctly

6. TYPE:
   - "take note" → Noting
   - "approve / consider / adopt" → Voting

7.

8. DO NOT:
   - create duplicate items
   - split one agenda into multiple
   - miss resolution if present

9. CRITICAL VALIDATION:
   - If "RESOLVED THAT" exists in text:
     → resolution field MUST NOT be empty
   - If descriptive text exists:
     → preamble MUST NOT be empty

10.STRICT RESOLUTION RULE:

- ONLY extract resolution if it starts EXACTLY with:
  "RESOLVED THAT" or "RESOLVED FURTHER THAT"

- DO NOT treat:
  "The Board is requested to take note"
  as resolution

- If no "RESOLVED THAT" → resolution = ""

IMPORTANT:
- Return ONLY JSON
- No explanation

Text:
{chunk}
"""