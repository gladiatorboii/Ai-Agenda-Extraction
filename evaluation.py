
import re

# SAFE NORMALIZATION

def normalize_text(text):

    if text is None:
        return ""

    text = str(text)

    text = text.lower()

    text = re.sub(
        r'\s+',
        ' ',
        text
    )

    text = re.sub(
        r'[^\w\s]',
        '',
        text
    )

    return text.strip()


# ITEM LOOKUP

def build_item_lookup(items):

    lookup = {}

    for item in items:

        item_number = str(
            item.get("item_number", "")
        ).strip()

        if item_number:
            lookup[item_number] = item

    return lookup

# HEADING MATCH SCORE

def heading_match_score(
    expected,
    actual
):

    expected = normalize_text(expected)
    actual = normalize_text(actual)

    if not expected or not actual:
        return 0

    expected_words = set(
        expected.split()
    )

    actual_words = set(
        actual.split()
    )

    overlap = expected_words.intersection(
        actual_words
    )

    score = (
        len(overlap)
        / max(len(expected_words), 1)
    ) * 100

    return round(score, 2)


# RESOLUTION COMPLETENESS

def resolution_completeness_score(
    expected,
    actual
):

    expected = normalize_text(expected)
    actual = normalize_text(actual)

    if not expected:
        return 100

    if not actual:
        return 0

    expected_words = expected.split()

    actual_words = actual.split()

    overlap = set(expected_words).intersection(
        actual_words
    )

    score = (
        len(overlap)
        / max(len(set(expected_words)), 1)
    ) * 100

    return round(score, 2)



# TABLE PRESERVATION

def table_preservation_score(item):

    tables = item.get("tables", [])

    if not tables:
        return 100

    preserved = 0

    for table in tables:

        if (
            isinstance(table, str)
            and "|" in table
        ):

            preserved += 1

    score = (
        preserved
        / max(len(tables), 1)
    ) * 100

    return round(score, 2)


# EVALUATE OUTPUTS
def evaluate_outputs(
    expected_items,
    actual_items
):

    expected_lookup = build_item_lookup(
        expected_items
    )

    actual_lookup = build_item_lookup(
        actual_items
    )

    total_expected = len(expected_lookup)

    matched_items = 0

    missing_items = []

    heading_scores = []

    resolution_scores = []

    table_scores = []

    for item_number, expected_item in (
        expected_lookup.items()
    ):

        actual_item = actual_lookup.get(
            item_number
        )

        if not actual_item:

            missing_items.append(item_number)

            continue

        matched_items += 1

        # Heading score

        heading_score = heading_match_score(

            expected_item.get(
                "heading",
                ""
            ),

            actual_item.get(
                "heading",
                ""
            )
        )

        heading_scores.append(
            heading_score
        )

        # Resolution score

        resolution_score = (
            resolution_completeness_score(

                expected_item.get(
                    "resolution",
                    ""
                ),

                actual_item.get(
                    "resolution",
                    ""
                )
            )
        )

        resolution_scores.append(
            resolution_score
        )

   
        # Table score

        table_score = table_preservation_score(
            actual_item
        )

        table_scores.append(table_score)


    # FINAL METRICS

    coverage_score = (
        matched_items
        / max(total_expected, 1)
    ) * 100

    avg_heading_score = (
        sum(heading_scores)
        / max(len(heading_scores), 1)
    )

    avg_resolution_score = (
        sum(resolution_scores)
        / max(len(resolution_scores), 1)
    )

    avg_table_score = (
        sum(table_scores)
        / max(len(table_scores), 1)
    )

    overall_score = (

        coverage_score * 0.40 +

        avg_heading_score * 0.25 +

        avg_resolution_score * 0.25 +

        avg_table_score * 0.10
    )

    return {

        "overall_accuracy": round(
            overall_score,
            2
        ),

        "coverage_score": round(
            coverage_score,
            2
        ),

        "heading_accuracy": round(
            avg_heading_score,
            2
        ),

        "resolution_accuracy": round(
            avg_resolution_score,
            2
        ),

        "table_accuracy": round(
            avg_table_score,
            2
        ),

        "missing_items": missing_items,

        "matched_items": matched_items,

        "total_expected_items": total_expected
    }


# PRINT REPORT

def print_evaluation_report(report):

    print("\n========== EVALUATION ==========\n")

    print(
        f"Overall Accuracy: "
        f"{report['overall_accuracy']}%"
    )

    print(
        f"Coverage Score: "
        f"{report['coverage_score']}%"
    )

    print(
        f"Heading Accuracy: "
        f"{report['heading_accuracy']}%"
    )

    print(
        f"Resolution Accuracy: "
        f"{report['resolution_accuracy']}%"
    )

    print(
        f"Table Accuracy: "
        f"{report['table_accuracy']}%"
    )

    print(
        f"Matched Items: "
        f"{report['matched_items']}/"
        f"{report['total_expected_items']}"
    )

    if report["missing_items"]:

        print(
            f"Missing Items: "
            f"{report['missing_items']}"
        )

    else:

        print("No Missing Items ✅")

