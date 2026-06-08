
import re

# =========================================================
# ITEM NUMBER DETECTION
# =========================================================

def detect_item_number(chunk):

    patterns = [

        r'ITEM\s*NO\.?\s*(\d+)',

        r'AGENDA\s*ITEM\s*[-–:]?\s*(\d+)',

        r'Agenda\s*Item\s*[-–:]?\s*(\d+)',

        r'AGENDA\s*ITEM\s*[–-]\s*(\d+)'

    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            chunk,
            re.I
        )

        if match:
            return match.group(1)

    if match:
        return match.group(1)

    return ""

def detect_heading(chunk):

    if not chunk:
        return ""
    heading = ""

    # -----------------------------------------
    # Normalize raw text
    # -----------------------------------------

    text = chunk.strip()

    text = re.sub(
        r'\r',
        '\n',
        text
    )

    # Remove item prefixes
    text = re.sub(
        r'^AGENDA\s*ITEM\s*[-–:]?\s*\d+\s*',
        '',
        text,
        flags=re.I
    )

    text = re.sub(
        r'^ITEM\s*NO\.?\s*\d+\s*',
        '',
        text,
        flags=re.I
    )

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    if not lines:
        return ""

    # -----------------------------------------
    # Heading must begin with TO / CHAIRMAN etc.
    # -----------------------------------------

    first_line = lines[0]
    # Strip markdown headers anywhere in the line (handles "AGENDA ITEM - 2 ### TO ASCERTAIN")
    first_line = re.sub(r'#+\s*', '', first_line).strip()
    # Also strip any leftover AGENDA ITEM prefix after markdown removal
    first_line = re.sub(r'^AGENDA\s*ITEM\s*[-–:]?\s*\d+\s*', '', first_line, flags=re.I).strip()
    

    if not re.match(
        r'^(TO|CHAIRMAN|APPOINTMENT|APPROVAL|RATIFICATION|ANY|LEAVE|NOTED)',
        first_line,
        re.I
    ):
        # Still save short ALL-CAPS lines as heading (catches "CHAIRMAN OF THE MEETING" etc.)
        if first_line.isupper() and len(first_line.split()) <= 12:
            heading_parts = [first_line]
        else:
            return ""

    heading_parts = [first_line]

    # -----------------------------------------
    # Continue multiline OCR heading
    # -----------------------------------------

    for line in lines[1:]:

        clean = line.strip()

        # STOP CONDITIONS
        if re.match(
            r'^(RESOLVED THAT)',
            clean,
            re.I
        ):

            break

        # Stop only on strong narrative starts
        if re.match(
            r'^(The Board|Pursuant|As per|The Company|In terms of|Accordingly)',
            clean,
            re.I
        ):
            break

        # Continue heading if mostly uppercase
        # Continue heading if:
        # - uppercase heavy
        # - OR short continuation fragment
        # - OR no sentence-ending punctuation

        uppercase_ratio = sum(
            c.isupper() for c in clean
        ) / max(len(clean), 1)

        continuation_like = (

            uppercase_ratio > 0.40

            or re.match(
                r'^(FOR|OF|AND|UNDER|YEAR|QUARTER|ENDED|RECEIVED|COMPANY|SECRETARIES|FINANCIAL|MARCH|APRIL|SEBI|REGULATION)',
                clean,
                re.I
            )

            or (
                len(clean.split()) <= 12
                and clean.upper() == clean
            )

            or (
                not clean.endswith(".")
                and len(clean.split()) <= 10
            )
        )

        if continuation_like:

            heading_parts.append(clean)

        else:
            break
            
    heading = " ".join(heading_parts)
    # -----------------------------------------
    # Cleanup
    # -----------------------------------------

    heading = re.sub(
        r'\s+',
        ' ',
        heading
    ).strip()

    heading = re.sub(
        r'[\:\-\s]+$',
        '',
        heading
    )

    # Remove broken OCR quotes
    heading = heading.replace("'", "")

    # Hard limit
    words = heading.split()

    return heading


# =========================================================
# RESOLUTION DETECTION
# =========================================================

def detect_resolution(chunk):

    match = re.search(
        r'(RESOLVED THAT[\s\S]*)',
        chunk,
        re.I
    )

    if match:
        return match.group(1).strip()

    return ""


# =========================================================
# PREAMBLE DETECTION
# =========================================================

def detect_preamble(
    chunk,
    heading,
    resolution
):

    working = chunk.strip()

    # -----------------------------------------
    # Remove agenda item prefix
    # -----------------------------------------

    working = re.sub(
        r'^AGENDA\s*ITEM\s*[-:]?\s*\d+\s*',
        '',
        working,
        flags=re.I
    )

    working = re.sub(
        r'^ITEM\s*NO\.?\s*\d+\s*',
        '',
        working,
        flags=re.I
    )

    # -----------------------------------------
    # Remove heading ONLY from start
    # -----------------------------------------

    if heading:

        escaped_heading = re.escape(
            heading.strip()
        )

        working = re.sub(
            rf'^{escaped_heading}\.?\s*',
            '',
            working,
            flags=re.I
        ).strip()

    # -----------------------------------------
    # Remove resolution
    # -----------------------------------------

    if resolution:

        resolution_index = working.find(
            resolution
        )

        if resolution_index != -1:

            working = working[
                :resolution_index
            ].strip()

    # -----------------------------------------
    # Final cleanup
    # -----------------------------------------

    working = re.sub(
        r'^\.+',
        '',
        working
    )

    # Normalize whitespace ONLY at end
    # Preserve structural newlines
    working = re.sub(
        r'[ \t]+',
        ' ',
        working

    )

    working = re.sub(
        r'\n{3,}',
        '\n\n',
        working
    ).strip()

    working = re.sub(

        r'^#+\s*',

        '',

        working,

        flags=re.M

    )
    return working
    



# =========================================================
# FULL BOUNDARY DETECTOR
# =========================================================

def detect_boundaries(chunk):

    item_number = detect_item_number(chunk)

    heading = detect_heading(chunk)

    resolution = detect_resolution(chunk)

    preamble = detect_preamble(
        chunk,
        heading,
        resolution
    )



    return {

        "item_number": item_number,

        "heading": heading,

        "preamble": preamble,

        "resolution": resolution,


    }

