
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
        item = clean_trailing_junk(item)

        repaired.append(item)

    repaired = repair_missing_item_numbers(repaired)

    return repaired

