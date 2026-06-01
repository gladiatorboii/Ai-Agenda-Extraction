#SourceDoc: CARTRADE TECH_Board Meeting_agenda.docx
def build_prompt(chunk):
    return f"""
You are an expert in extracting agenda items from corporate board documents.

The input may contain TWO TYPES of formats:

--------------------------------------------------
TYPE 1: TAGGED FORMAT (VERY IMPORTANT)

|t1| → Heading
|p1| → Preamble / description
|r1| → Resolution

RULES FOR TAGGED FORMAT:
- Extract content INSIDE tags
- |tX| → heading
- |pX| → preamble
- |rX| → resolution

- Tags with same number belong to ONE agenda item
- DO NOT mix different numbers

--------------------------------------------------
TYPE 2: NORMAL DOCUMENT FORMAT

Follow standard extraction rules like board meeting agendas.

--------------------------------------------------
OUTPUT FORMAT:

[
  {{ 
    "item_number": "",
    "heading": "",
    "preamble": "",
    "resolution": "",
    "type": "Noting or Voting",
    
  }}
]

--------------------------------------------------
STRICT RULES:

1. NEVER CREATE EXTRA ITEMS
2. ONE agenda = ONE object

--------------------------------------------------
TAGGED FORMAT RULES (PRIORITY):

- If |tX| exists → MUST use it as heading
- If |pX| exists → MUST use it as preamble
- If |rX| exists → MUST use it as resolution

- If |rX| is empty → resolution = ""

--------------------------------------------------
NORMAL FORMAT RULES:

HEADING:
- Extract only heading line

PREAMBLE:
- Extract all explanation text after heading
- Include "The Board is requested..." lines

RESOLUTION:
- Extract full text starting from:
  "RESOLVED THAT"
  "RESOLVED FURTHER THAT"

--------------------------------------------------
TYPE RULE (FIXED PRIORITY):

- If "RESOLVED THAT" exists → Voting (highest priority)
- Else if "take note" → Noting
- Else → Noting

--------------------------------------------------


--------------------------------------------------
CRITICAL:

- DO NOT generate text
- DO NOT summarize
- DO NOT modify wording
- Extract EXACT text

--------------------------------------------------
IMPORTANT:

- Return ONLY JSON
- No explanation

Text:
{chunk}
"""