from repair import repair_items
from validators import validate_items
import os
import re
import json
from deterministic_parser import parse_tagged_chunk
from confidence import ( score_item_confidence, is_low_confidence )
from semantic_parser import safe_process_chunk
from retry_manager import ( get_retry_candidates, summarize_retry_candidates )
from boundary_detector import detect_boundaries
from prompts import get_prompts
from llm import call_llm
from chunk_classifier import is_toc_chunk
from concurrent.futures import ThreadPoolExecutor, as_completed
from prompt_selector import (select_prompt_version)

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
# RESOLUTION CLEANER
# =========================================================

def clean_resolution_text(text):

    if not text:
        return ""

    text = text.replace("“", '"').replace("”", '"')

    text = re.sub(r"\s+", " ", text)

    return text.strip()


# =========================================================
# OCR CLEANUP (TEMPORARY — WILL BE MOVED LATER)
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

    text = re.sub(r'[ \t]+', ' ', text)

    text = re.sub(r'\n+', '\n', text)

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

    text = re.sub(r'\btobe\b', 'to be', text)

    return text


# =========================================================
# RESOLUTION SPLITTER
# =========================================================

def split_resolution_sections(chunk):

    match = re.search(
        r'(RESOLVED THAT[\s\S]*)',
        chunk,
        re.IGNORECASE
    )

    if match:

        resolution = match.group(1).strip()

        preamble = chunk[:match.start()].strip()

    else:

        resolution = ""

        preamble = chunk.strip()

    return preamble, resolution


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
# SINGLE CHUNK PROCESSOR (LLM FLOW)
# =========================================================

def process_single_chunk(
    chunk,
    prompt_version,
    global_tables=None
):

    print("\n=== CHUNK AFTER TABLE EXTRACTION ===\n")

    boundaries = detect_boundaries(chunk)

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

    prompt_module = get_prompts(
        prompt_version
    )

    structured_chunk = f"""
    HEADING:
    {heading_candidate}

    PREAMBLE:
    {preamble_candidate}

    RESOLUTION:
    {resolution_candidate}
    """

    prompt = prompt_module.build_prompt(structured_chunk)

    response = call_llm(prompt)
    os.makedirs("logs", exist_ok=True)

    with open(
        "logs/latest_llm_response.txt",
        "w",
        encoding="utf-8"
    ) as f:

        f.write(response)

    response = clean_json_response(response)

    try:

        parsed = json.loads(response)


    except Exception as e:

        print("JSON PARSE FAILED")
        print(e)

        repaired = repair_json(response)

        print("\n===== REPAIRED JSON =====\n")
        print(repaired[:5000])

        parsed = json.loads(repaired)

    if isinstance(parsed, dict):
        parsed = [parsed]

    # Remove duplicated parsed items
    unique_items = []

    seen = set()

    for item in parsed:

        key = (
            str(item.get("item_number", "")),
            str(item.get("heading", "")),
        )

        if key in seen:
            continue

        seen.add(key)

        unique_items.append(item)

    parsed = unique_items

    results = []

    for item in parsed:

        if not isinstance(item, dict):
            continue

        # -------------------------------------------------
        # Resolution cleanup
        # -------------------------------------------------

        res = item.get("resolution")

        if isinstance(res, list):
            item["resolution"] = " ".join(res)

        item["resolution"] = clean_resolution_text(
            item.get("resolution", "")
        )

        if isinstance(res, str):

            if "RESOLVED THAT" not in res.upper():
                item["resolution"] = ""

        else:
            item["resolution"] = ""

        # -------------------------------------------------
        # Heading cleanup
        # -------------------------------------------------

        heading = str(item.get("heading", "")).strip()

        heading = re.split(
            r'\s+\((?:i|ii|iii|iv|v|vi|vii|viii|ix|x)\)\s+',
            heading,
            maxsplit=1,
            flags=re.I
        )[0].strip()

        heading = re.sub(r'\s{2,}', ' ', heading).strip()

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

        boundary_heading = boundaries.get(
            "heading",
            ""
        ).strip()

        if boundary_heading:

            cleaned_boundary_heading = boundary_heading

            # Remove agenda prefixes
            cleaned_boundary_heading = re.sub(
                r'^(AGENDA\s*ITEM|ITEM)\s*(NO\.?)?\s*[-:]*\s*\d+\s*',
                '',
                cleaned_boundary_heading,
                flags=re.I
            )

            # Remove trailing preamble leakage
            cleaned_boundary_heading = re.split(
                r'(RESOLVED THAT|The Board|Pursuant to|In view of)',
                cleaned_boundary_heading,
                maxsplit=1,
                flags=re.I
            )[0]

            # Normalize whitespace
            cleaned_boundary_heading = re.sub(
                r'\s+',
                ' ',
                cleaned_boundary_heading
            ).strip()

            # Hard heading length limit
            if len(cleaned_boundary_heading.split()) > 45:
                cleaned_boundary_heading = " ".join(
                    cleaned_boundary_heading.split()[:25]
                )

            item["heading"] = normalize_ocr_text(
                clean_ocr_garbage(
                    cleaned_boundary_heading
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

        normalized_preamble = re.sub(
            r'\s+',
            ' ',
            preamble_text
        ).strip()

        if normalized_preamble.upper().startswith(
            normalized_heading.upper()
        ):

            normalized_preamble = normalized_preamble[
                len(normalized_heading):
            ].strip()

        item["preamble"] = normalized_preamble

        # -------------------------------------------------
        # Item number cleanup + robust fallback
        # -------------------------------------------------

        item_number = str(
            boundaries.get(
                "item_number",
                ""
            )
        ).strip()

        item_number = re.sub(
            r"[^\d]",
            "",
            item_number
        )

        # Fallback 1:
        if not item_number:

            match = re.search(

                r'AGENDA\s*ITEM\s*[-–:]?\s*(\d+)',

                chunk,

                re.I
            )

            if match:

                item_number = match.group(1)

        # Fallback 2:
        if not item_number:

            match = re.search(

                r'ITEM\s*[-–:]?\s*(\d+)',

                chunk,

                re.I
            )

            if match:

                item_number = match.group(1)

        # Fallback 3:
        if not item_number:

            heading_text = str(
                boundaries.get(
                    "heading",
                    ""
                )
            )

            match = re.search(
                r'(\d+)',
                heading_text
            )

            if match:

                item_number = match.group(1)

        item["item_number"] = item_number

        # -----------------------------------------
        # Table row fallback
        # -----------------------------------------

        item["item_number"] = item_number
        item["prompt_version"] = prompt_version

        # STRUCTURE TRACEABILITY
        item["source_chunk_hash"] = hash(chunk)

        # Tables
      
        # -------------------------------------------------
        # Tables
        # -------------------------------------------------

        # no table attachment architecture anymore
        item.pop("tables", None)

        # -------------------------------------------------
        # Remove empty junk
        # -------------------------------------------------

        if (
            not item.get("heading")
            and not item.get("preamble")
        ):
            continue

        results.append(item)

    return results


def process_chunk_worker(args):

    idx, chunk, previous_version, document_type, global_tables = args
    parsed_results = []

    try:

        os.makedirs("logs", exist_ok=True)

        # =========================================
        # OPTIONAL DEBUG LOGGING
        # =========================================

        ENABLE_DEBUG_LOGS = False

        if ENABLE_DEBUG_LOGS:

            with open(
                f"logs/chunk_{idx+1}.txt",
                "w",
                encoding="utf-8"
            ) as f:

                f.write(chunk)

        print(
            f"PROCESSING CHUNK {idx+1}"
        )

        # =========================================
        # SKIP TOC
        # =========================================

        if is_toc_chunk(chunk):

            print("⏭️ Skipping TOC chunk")

            return []

        # =========================================
        # TAGGED DOCX FLOW
        # =========================================

        if document_type == "tagged_docx":

            parsed_results = [
                parse_tagged_chunk(chunk)
            ]

        # =========================================
        # NORMAL FLOW
        # =========================================

        else:

            version = select_prompt_version(
                chunk,
                previous_version
            )

            print(
                f"[Prompt Version] {version}"
            )

            parsed_results = safe_process_chunk(
                chunk,
                version,
            )
        if not parsed_results:
            return []

        processed_items = []

        for item in parsed_results:

            heading = str(
                item.get("heading", "")
            ).strip()
            if not item.get("item_number"):

                print("\n====================")
                print("MISSING ITEM NUMBER")
                print("====================")

                print(
                    "CHUNK INDEX:",
                    idx + 1
                )

                print(
                    chunk[:2000]
                )

                print("====================\n")

            if not item.get("item_number"):

                print(
                    "\nMISSING ITEM NUMBER CHUNK:\n"
                )

                print(
                    chunk[:1500]
                )

            print(
                "PROCESSING:",
                item.get("item_number"),
                heading
            )

            confidence = score_item_confidence(
                item
            )

            item["confidence_score"] = (
                confidence
            )

            if is_low_confidence(item):

                print(
                    f"⚠️ Low confidence extraction: "
                    f"{item.get('item_number')} "
                    f"(score={confidence})"
                )

            processed_items.append(item)

        return processed_items

    except Exception as e:

        print(
            f"CHUNK {idx+1} FAILED:",
            e
        )

        return []
    
# =========================================================
# MAIN CHUNK PROCESSOR
# =========================================================

def process_chunks(
    chunks,
    document_type="generic",
    global_tables=None
):

    if not chunks:
        return []
    results = []

    MAX_WORKERS = 3

    previous_versions = []
    prev = None

    for chunk in chunks:

        version = select_prompt_version(
            chunk,
            prev
        )

        previous_versions.append(
            version
        )
        prev = version

    worker_args = [
        (
            idx,
            chunk,
            previous_versions[idx],
            document_type,
            global_tables
        )

        for idx, chunk in enumerate(
            chunks
        )
    ]

    with ThreadPoolExecutor(
        max_workers=MAX_WORKERS
    ) as executor:

        futures = {

            executor.submit(
                process_chunk_worker,
                arg
            ): arg[0]

            for arg in worker_args
        }

        ordered_results = {}

        for future in as_completed(
            futures
        ):

            idx = futures[future]

            ordered_results[idx] = (
                future.result()
            )

        for idx in sorted(
            ordered_results.keys()
        ):

            chunk_results = ordered_results[idx]

            if chunk_results:

                results.extend(
                    chunk_results
                )

        print(
            "\nRAW PARSED ITEMS:",
            len(results)
        )

        print(
            "RAW ITEM NUMBERS:"
        )

        print(
            sorted([
                str(
                    x.get(
                        "item_number",
                        ""
                    )
                )

                for x in results
            ])
        )

    deduped = {}

    for item in results:

        num = item.get(
            "item_number",
            ""
        )

        if not num:
            continue

        existing = deduped.get(num)

        if not existing:

            deduped[num] = item

        else:

            old_len = len(
                existing.get(
                    "preamble",
                    ""
                )
            )

            new_len = len(
                item.get(
                    "preamble",
                    ""
                )
            )

            if new_len > old_len:

                deduped[num] = item

    results = list(
        deduped.values()
    ) 
    print(
        "\nAFTER DEDUPE:",
        len(results)
    )

    print(
        sorted([
            str(
                x.get(
                    "item_number",
                    ""
                )
            )

            for x in results
        ])
    )   
    # REPAIR
    results = repair_items(results)

    print(
        f"AFTER REPAIR: "
        f"{len(results)} items"
    )

    # FINAL VALIDATION
    results = validate_items(results)
    print(
        f"AFTER FINAL VALIDATION: "
        f"{len(results)} items"
    )

    # RETRY CANDIDATES 
    retry_candidates = get_retry_candidates(results) 
    summarize_retry_candidates(retry_candidates)
    
    return results


