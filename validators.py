import re


# =========================================================
# ITEM NUMBER VALIDATION
# =========================================================

def is_valid_item_number(value):

    if value is None:
        return False

    value = str(value).strip()

    return bool(re.fullmatch(r'\d+', value))


# =========================================================
# HEADING VALIDATION
# =========================================================

def is_valid_heading(heading):

    if not heading:
        return False

    heading = str(heading).strip()

    # Reject headings containing resolutions
    if "RESOLVED THAT" in heading.upper():
        return False

    # Reject headings too long
    if len(heading.split()) > 100:
        return False

    # Reject paragraph-like headings
    if heading.count(".") >= 12:
        return False

    # Too short
    if len(heading) < 4:
        return False

    # Garbage symbols only
    if re.fullmatch(r'[\W_]+', heading):
        return False

    return True


# =========================================================
# RESOLUTION VALIDATION
# =========================================================

def has_valid_resolution(item):

    resolution = str(
        item.get("resolution", "")
    ).strip()

    if not resolution:
        return False

    # Tiny garbage resolution
    if len(resolution.split()) < 3:
        return False

    return True


# =========================================================
# NUMBERING JUMP DETECTION
# =========================================================

def numbering_jump_is_unreasonable(
    previous_num,
    current_num,
    max_jump=10
):

    try:

        previous_num = int(previous_num)
        current_num = int(current_num)

    except Exception:
        return False

    jump = abs(current_num - previous_num)

    return jump > max_jump


# =========================================================
# DUPLICATE DETECTION
# =========================================================

def remove_duplicate_items(items):

    seen = set()

    cleaned = []

    for item in items:

        item_number = str(
            item.get("item_number", "")
        ).strip()

        if not item_number:
            continue

        if item_number in seen:
            continue

        seen.add(item_number)

        cleaned.append(item)

    return cleaned


# =========================================================
# SORT ITEMS SAFELY
# =========================================================

def sort_items(items):

    def safe_sort_key(item):

        value = str(
            item.get("item_number", "")
        ).strip()

        match = re.search(r'\d+', value)

        if match:
            return int(match.group())

        return 9999

    return sorted(
        items,
        key=safe_sort_key
    )


# =========================================================
# EMPTY ITEM DETECTION
# =========================================================

def is_empty_item(item):

    heading = str(
        item.get("heading", "")
    ).strip()

    preamble = str(
        item.get("preamble", "")
    ).strip()

    resolution = str(
        item.get("resolution", "")
    ).strip()

    return (
        not heading
        and not preamble
        and not resolution
    )


# =========================================================
# FULL ITEM VALIDATION
# =========================================================

def validate_item(item):

    if not isinstance(item, dict):
        return False

    item_number = item.get("item_number")
    heading = item.get("heading")

    if not is_valid_item_number(item_number):
        return False

    # Allow recovery if preamble exists
    if not is_valid_heading(heading):

        preamble = str(
            item.get("preamble", "")
        ).strip()

        resolution = str(
            item.get("resolution", "")
        ).strip()

        if not preamble and not resolution:
            return False

    if is_empty_item(item):
        return False

    return True


# =========================================================
# VALIDATE ALL ITEMS
# =========================================================

def validate_items(items):

    valid = []

    previous_number = None

    for item in items:

        if not validate_item(item):

            print(
                f"DROPPED ITEM -> "
                f"{item.get('item_number')} | "
                f"{item.get('heading','')[:80]}"
            )

            continue
        valid.append(item)

        current_number = item.get("item_number")

        # Detect suspicious numbering jumps
        if (
            previous_number
            and numbering_jump_is_unreasonable(
                previous_number,
                current_number
            )
        ):
            print(
                f"⚠️ Suspicious numbering jump: "
                f"{previous_number} → {current_number}"
            )

        previous_number = current_number

    valid = remove_duplicate_items(valid)

    valid = sort_items(valid)

    return valid