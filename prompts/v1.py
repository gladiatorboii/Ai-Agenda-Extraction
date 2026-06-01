#SourceDoc: Agenda_BONAFIDE NUTRITION PRIVATE LIMITED_Board_161_FY-2026-27_20260427_113808 (1).pdf
def build_prompt(chunk):
    return f"""
You are an expert in extracting agenda items from corporate board meeting documents.

Extract ALL agenda items from the given text.

Return JSON list like:

[
  {{
    "item_number": "",
    "heading": "",
    "preamble": "",
    "resolution": "",
    "type": "Noting or Voting",
    
  }}
]

IMPORTANT RULES:

1. ONE AGENDA = ONE ITEM
   - Never split one agenda into multiple items.

2. HEADING MERGE RULE (CRITICAL):
   - If heading is broken across lines → MUST merge into one.
   - NEVER create separate items for partial headings.



3. CONTINUATION RULE:
   - If text is continuation → merge into previous agenda.
   - DO NOT create new item for continuation lines.

4. RESOLUTION RULE (STRICT):
   - "RESOLVED THAT" is NEVER a new agenda
   - It ALWAYS belongs to the previous agenda
   - Extract full resolution block:
       - RESOLVED THAT
       - RESOLVED FURTHER THAT
   - If no resolution → keep ""

5. PREAMBLE RULE:
   - Must NEVER be empty
   - If no description → use first meaningful sentence

6. TYPE RULE:
   - "take note" → Noting
   - "RESOLVED THAT" (without "take note") → Voting
   - Otherwise → Noting

7. 
8. DO NOT:
   - create duplicate agenda items
   - treat resolution text as new agenda

9. HEADING STRICT RULE:
   - If a heading ends with incomplete phrase (like "OF", "THE", etc.)
   - AND next line completes it → MUST merge both lines into ONE heading

10. IMPORTANT:
   - The resolution MUST belong ONLY to the current agenda heading.

   - Do NOT copy or reuse resolution text from previous or next agenda items.

   - If resolution content does not clearly match the current heading,
   return empty resolution.

11. IMPORTANT:
- Return ONLY JSON
- No explanation
- Extract ONLY the current agenda item.
- Do NOT merge adjacent agenda items.
- Do NOT infer content from nearby items.

12. RESOLUTION VALIDATION RULE:
- Resolution must semantically match the current heading.
- If resolution discusses a different subject/entity/action than the heading,
  return empty resolution.
- Never reuse resolution from previous or next agenda item.

Text:
{chunk}
"""