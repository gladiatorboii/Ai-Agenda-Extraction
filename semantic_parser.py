
import json
import os
import re
from prompts import get_prompts
from llm import call_llm
from prompts import get_prompts
from llm import call_llm
from boundary_detector import detect_boundaries


# =========================================================
# JSON CLEANER
# =========================================================

def clean_json_response(text):

    text = text.strip()

    if text.startswith("```"):

        text = (
            text
            .replace("```json", "")
            .replace("```", "")
            .strip()
        )

    return text


# =========================================================
# JSON REPAIR
# =========================================================

def repair_json(raw):

    raw = raw.strip()

    raw = raw.replace("```json", "")
    raw = raw.replace("```", "")

    raw = re.sub(
        r',(\s*[}\]])',
        r'\1',
        raw
    )

    return raw


# =========================================================
# RESOLUTION CLEANER
# =========================================================

def clean_resolution_text(text):

    if not text:
        return ""

    text = text.replace("“", '"')
    text = text.replace("”", '"')

    # Preserve structured formatting
    text = re.sub(
        r"[ \t]+",
        " ",
        text
    )

    # Preserve intentional line breaks
    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text
    )

    return text.strip()


# =========================================================
# OCR CLEANUP
# =========================================================

def clean_ocr_garbage(text):

    if not text:
        return ""

    garbage = [

        "a eel he",

        "spumy jenn",

        "Xueduos",
    ]

    for g in garbage:
        text = text.replace(g, "")

    text = re.sub(
        r'New Delhi.*?Kanpur\|?',
        '',
        text,
        flags=re.I
    )

    text = re.sub(
        r'\s*(\((?:i|ii|iii|iv|v|vi|vii|viii|ix|x|ili)\))',
        r'\n\1',
        text,
        flags=re.I
    )

    text = re.sub(
        r'[ \t]+',
        ' ',
        text
    )

    text = re.sub(
        r'\n+',
        '\n',
        text
    )

    return text.strip()


# =========================================================
# OCR NORMALIZATION
# =========================================================

def normalize_ocr_text(text):

    if not text:
        return ""

    fixes = {

        "Totake": "To take",

        "onrecords": "on records",

        "tobe": "to be",

        "(ili)": "(iii)",

        "(11i)": "(iii)",

        "Auditor s": "Auditor's",
    }

    for wrong, correct in fixes.items():
        text = text.replace(wrong, correct)

    text = re.sub(
        r'\btobe\b',
        'to be',
        text
    )

    return text


# =========================================================
# BUILD STRUCTURED CHUNK
# =========================================================

def build_structured_chunk(chunk):

    boundaries = detect_boundaries(chunk)
    item_number = boundaries.get(
        "item_number",
        ""
    )

    heading_candidate = boundaries.get(
        "heading",
        ""
    )

    preamble_candidate = boundaries.get(
        "preamble",
        ""
    )

    resolution_candidate = boundaries.get(
        "resolution",
        ""
    )

    detected_tables = boundaries.get(
        "tables",
        []
    )
    
    # =========================================
    # TABLE PLACEHOLDER INJECTION
    # =========================================

    table_placeholders = []

    for idx, table in enumerate(detected_tables):

        placeholder = f"[[TABLE_{idx}]]"

        table_placeholders.append(placeholder)

        table_content = table.strip()

        # Replace raw markdown table with placeholder
        if table_content in preamble_candidate:

            preamble_candidate = preamble_candidate.replace(
                table_content,
                placeholder
            )

        else:

            # fallback append ONLY if missing
            if placeholder not in preamble_candidate:

                preamble_candidate += (
                    f"\n\n{placeholder}\n"
                )

    structured_chunk = f"""
    HEADING:
    {heading_candidate}

    PREAMBLE:
    {preamble_candidate}

    RESOLUTION:
    {resolution_candidate}
    """

    return {

        "item_number": item_number,

        "structured_chunk": structured_chunk,

        "tables": detected_tables
    }

# =========================================================
# PARSE SINGLE CHUNK
# =========================================================

def process_single_chunk(
    chunk,
    prompt_version,
    global_tables=None
):

    print("\n=== SEMANTIC PARSER ===\n")

    boundary_data = build_structured_chunk(
        chunk
    )
    boundary_item_number = boundary_data.get(
        "item_number",
        ""
    )

    structured_chunk = boundary_data[
        "structured_chunk"
    ]

    detected_tables = boundary_data[
        "tables"
    ]

    prompt_module = get_prompts(
        prompt_version
    )

    prompt = prompt_module.build_prompt(
        structured_chunk
    )

    response = call_llm(prompt)

    os.makedirs("logs", exist_ok=True)

    with open(
        "logs/latest_llm_response.txt",
        "w",
        encoding="utf-8"
    ) as f:

        f.write(response)

    response = clean_json_response(
        response
    )

    try:

        parsed = json.loads(response)

    except Exception:

        repaired = repair_json(response)

        parsed = json.loads(repaired)

    if isinstance(parsed, dict):
        parsed = [parsed]

    results = []

    for item in parsed:

        if not isinstance(item, dict):
            continue

        # =================================================
        # RESOLUTION CLEANUP
        # =================================================

        res = item.get("resolution")

        if isinstance(res, list):

            item["resolution"] = " ".join(res)

        item["resolution"] = clean_resolution_text(
            item.get("resolution", "")
        )

        if isinstance(res, str):

            if (
                "RESOLVED THAT"
                not in res.upper()
            ):

                item["resolution"] = ""

        else:

            item["resolution"] = ""

        # =================================================
        # HEADING CLEANUP
        # =================================================

        heading = str(
            item.get("heading", "")
        ).strip()

        heading = re.split(
            r'\s+\((?:i|ii|iii|iv|v|vi|vii|viii|ix|x)\)\s+',
            heading,
            maxsplit=1,
            flags=re.I
        )[0].strip()

        heading = re.sub(
            r'\s{2,}',
            ' ',
            heading
        ).strip()

        heading = re.sub(
            r':?\s*(Approval|Noting|Discuss)\s*$',
            '',
            heading,
            flags=re.I
        ).strip()

        item["heading"] = normalize_ocr_text(
            clean_ocr_garbage(heading)
        )
        # -------------------------------------------------
        # FREEZE DETERMINISTIC HEADING
        # -------------------------------------------------

        boundary_heading = boundary_data.get(
            "heading",
            ""
        ).strip()

        if boundary_heading:

            item["heading"] = normalize_ocr_text(
                clean_ocr_garbage(
                    boundary_heading
                )
            )

        item["preamble"] = normalize_ocr_text(
            clean_ocr_garbage(
                item.get("preamble", "")
            )
        )

        # -------------------------------------------------
        # REMOVE DUPLICATED HEADING FROM PREAMBLE
        # -------------------------------------------------

        heading_text = str(
            item.get("heading", "")
        ).strip()

        preamble_text = str(
            item.get("preamble", "")
        ).strip()

        normalized_heading = re.sub(
            r'\s+',
            ' ',
            heading_text
        ).strip()

        # Preserve numbered/bulleted list structure
        normalized_preamble = re.sub(
            r'[ \t]+',
            ' ',
            preamble_text
        )

        # ONLY preserve REAL multiline numbered lists
        normalized_preamble = re.sub(
            r'\n\s*(\d+[\.\)])\s+',
            r'\n\1 ',
            normalized_preamble
        )

        # DO NOT create new numbered lists from inline prose
        # Prevent fake list conversion like:
        # "2024. Pursuant..." -> list item

        # Add line breaks before bullet-style dashes
        normalized_preamble = re.sub(
            r'\s+-\s+([A-Z])',
            r'\n- \1',
            normalized_preamble
        )

        normalized_preamble = re.sub(
            r'\n{2,}',
            '\n',
            normalized_preamble
        ).strip()

        if normalized_preamble.upper().startswith(
            normalized_heading.upper()
        ):

            normalized_preamble = normalized_preamble[
                len(normalized_heading):
            ].strip()

        item["preamble"] = normalized_preamble

        # =================================================
        # ITEM NUMBER CLEANUP
        # =================================================

        item_number = str(
            boundary_item_number
        ).strip()

        item_number = re.sub(
            r'[^\d]',
            '',
            item_number
        )

        if item_number.isdigit():

            item_number = str(
                int(item_number)
            )

        if not item_number:

            match = re.search(
                r'AGENDA\s*ITEM\s*[-–]?\s*(\d+)',
                chunk,
                re.IGNORECASE
            )

            if match:
                item_number = match.group(1)
                
        # =================================================
        # TABLES
        # =================================================
        
        item["item_number"] = item_number
        item["tables"] = [
            {
                "content": table
            }
            for table in detected_tables
        ]

        item["preamble_tables"] = []

        item["resolution_tables"] = []

        # =================================================
        # EMPTY FILTER
        # =================================================

        if (
            not item.get("heading")
            and not item.get("preamble")
        ):

            continue

        results.append(item)

    return results


# =========================================================
# SAFE PROCESSOR
# =========================================================

def safe_process_chunk(
    chunk,
    prompt_version,
    retries=3,
    global_tables=None
):

    for attempt in range(retries):

        try:

            result = process_single_chunk(
                chunk,
                prompt_version,
                global_tables=global_tables
            )

            if result:
                return result

        except Exception as e:

            print(
                f"[RETRY {attempt+1}] Failed:",
                e
            )

    return []

