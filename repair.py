import re

# =========================================================
# REPAIR ITEM NUMBER FROM HEADING
# =========================================================

def repair_item_number_from_heading(item):

    item_number = str(
        item.get("item_number", "")
    ).strip()

    if item_number:
        return item

    heading = str(
        item.get("heading", "")
    ).strip()

    match = re.search(
        r'AGENDA\s*ITEM\s*[-:]?\s*(\d+)',
        heading,
        re.I
    )

    if match:

        repaired_number = match.group(1)

        item["item_number"] = repaired_number

        print(
            f"🔧 Repaired item number "
            f"from heading: "
            f"{repaired_number}"
        )

    return item


# =========================================================
# INFER MISSING ITEM NUMBER
# =========================================================

def infer_missing_item_number(
    previous_item_number
):

    try:
        return str(int(previous_item_number) + 1)

    except Exception:
        return None


# =========================================================
# REPAIR MISSING ITEM NUMBERS
# =========================================================

def repair_missing_item_numbers(items):

    repaired = []

    previous_number = None

    for item in items:

        current = str(
            item.get("item_number", "")
        ).strip()

        if not current:

            inferred = infer_missing_item_number(
                previous_number
            )

            if inferred:

                print(
                    f"🔧 Inferred missing item number: "
                    f"{inferred}"
                )

                item["item_number"] = inferred

        repaired.append(item)

        current_number = str(
            item.get("item_number", "")
        ).strip()

        if current_number:

            previous_number = current_number

    return repaired


# =========================================================
# REPAIR EMPTY HEADINGS
# =========================================================

def repair_empty_heading(item):

    heading = str(
        item.get("heading", "")
    ).strip()

    if heading:
        return item

    preamble = str(
        item.get("preamble", "")
    ).strip()

    # Use first line of preamble
    if preamble:

        first_line = (
            preamble.splitlines()[0]
            .strip()
        )

        first_line = re.sub(
            r'\s+',
            ' ',
            first_line
        )

        item["heading"] = first_line[:200]

        print(
            f"🔧 Repaired empty heading "
            f"using preamble"
        )

    return item


# =========================================================
# REPAIR HEADING DUPLICATED IN PREAMBLE
# =========================================================

# Pattern: preamble starts with "AGENDA ITEM – N\nHEADING TEXT"
# This happens at chunk boundaries where the heading line
# bleeds into the preamble field.
_AGENDA_HEADER_RE = re.compile(
    r'^AGENDA\s+ITEM\s*[-–]\s*\d+\s*\n.*?\n?',
    re.IGNORECASE
)


def repair_preamble_heading_bleed(item):
    """
    Remove duplicated agenda header from the start of
    the preamble field.

    Example (buggy):
        preamble = "AGENDA ITEM – 65\\nTO CONSIDER ANY..."
    After repair:
        preamble = ""   (or whatever follows the header)
    """
    preamble = str(item.get("preamble", "")).strip()

    if not preamble:
        return item

    cleaned = _AGENDA_HEADER_RE.sub("", preamble).strip()

    if cleaned != preamble:
        item["preamble"] = cleaned
        print(
            f"🔧 Removed duplicated agenda header "
            f"from preamble of item {item.get('item_number', '?')}"
        )

    return item


# =========================================================
# REPAIR RESOLUTION BLEEDING INTO TABLE
# =========================================================

# When the LLM does not close a markdown table row before
# writing "RESOLVED THAT ...", the resolution text ends up
# inside the last table cell.
#
# Pattern to detect: a pipe character followed (anywhere
# later in the same string) by "RESOLVED THAT" or
# "RESOLVED FURTHER THAT".
_RESOLUTION_IN_TABLE_RE = re.compile(
    r'(\|[^|]*?)(RESOLVED\s+(?:FURTHER\s+)?THAT\b.*)',
    re.DOTALL | re.IGNORECASE
)


def _split_resolution_from_table(text: str):
    """
    If 'text' contains a RESOLVED clause inside a markdown
    table cell, split it out.

    Returns (table_part, resolution_part).
    If no bleed is detected, returns (text, "").
    """
    match = _RESOLUTION_IN_TABLE_RE.search(text)
    if not match:
        return text, ""

    split_pos = match.start(2)
    table_part = text[:split_pos].rstrip("| \n")
    resolution_part = text[split_pos:].strip()

    return table_part, resolution_part


def repair_resolution_table_bleed(item):
    """
    Check both the 'resolution' and 'preamble' fields for
    resolution text that has bled into a markdown table cell,
    and move it to the correct field.
    """
    for source_field in ("resolution", "preamble"):

        text = str(item.get(source_field, "")).strip()
        if not text:
            continue

        table_part, resolution_part = _split_resolution_from_table(text)

        if not resolution_part:
            continue

        # Resolution text was found inside a table cell
        item[source_field] = table_part

        existing_resolution = str(
            item.get("resolution", "")
        ).strip()

        if existing_resolution:
            # Append to existing resolution (separated by newline)
            item["resolution"] = (
                existing_resolution + "\n" + resolution_part
            )
        else:
            item["resolution"] = resolution_part

        print(
            f"🔧 Extracted resolution text from table cell "
            f"in field '{source_field}' "
            f"of item {item.get('item_number', '?')}"
        )

    return item


# =========================================================
# CLEAN TRAILING JUNK
# =========================================================

def clean_trailing_junk(item):

    for field in ["heading", "preamble", "resolution"]:

        text = str(
            item.get(field, "")
        ).strip()

        text = re.sub(
            r"[-:\s]*'+\s*$",
            "",
            text
        )

        text = re.sub(
            r'[-:\s]+$',
            '',
            text
        )

        item[field] = text.strip()

    return item


# =========================================================
# REPAIR ITEMS
# =========================================================

def repair_items(items):

    repaired = []

    for item in items:

        item = repair_item_number_from_heading(item)
        item = repair_empty_heading(item)
        item = repair_preamble_heading_bleed(item)
        item = repair_resolution_table_bleed(item)
        item = clean_trailing_junk(item)

        repaired.append(item)

    repaired = sorted(
        repaired,
        key=lambda x: int(
            x.get("item_number", "9999")
        )
    )
    repaired = repair_missing_item_numbers(repaired)

    return repaired