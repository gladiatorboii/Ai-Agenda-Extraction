import re

from confidence import (
    is_low_confidence,
    score_item_confidence
)


# SHOULD RETRY?

def should_retry_item(
    item,
    threshold=70
):

    return is_low_confidence(
        item,
        threshold=threshold
    )


# FILTER LOW CONFIDENCE ITEMS
def get_retry_candidates(
    items,
    threshold=70
):

    retry_items = []

    for item in items:

        confidence = score_item_confidence(
            item
        )

        item["confidence_score"] = confidence

        if should_retry_item(
            item,
            threshold
        ):

            retry_items.append(item)

    return retry_items



# RETRY LIMIT CHECK
def can_retry(
    retry_count,
    max_retries=2
):

    return retry_count < max_retries


# RETRY SUMMARY
def summarize_retry_candidates(items):

    if not items:
        return

    print("\n=== RETRY CANDIDATES ===")

    for item in items:

        print(
            f"Item "
            f"{item.get('item_number')} "
            f"(score="
            f"{item.get('confidence_score')})"
        )

