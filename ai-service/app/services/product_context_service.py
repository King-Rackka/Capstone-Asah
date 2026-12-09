
import re

import httpx


PRODUCT_ALIASES = {
    "pahas": "paha atas",
    "paha ats": "paha atas",
    "paha luhur": "paha atas"
}


def normalize_product_context(text: str) -> str:
    return " ".join(text.strip().casefold().split())


def extract_dynamic_product_context(
    stock_response: dict
) -> list[str]:

    if not isinstance(stock_response, dict):
        raise ValueError("Respons stock summary tidak valid")

    if stock_response.get("success") is not True:
        raise ValueError("Permintaan stock summary gagal")

    data = stock_response.get("data")

    if not isinstance(data, dict):
        raise ValueError("Data stock summary tidak valid")

    items = data.get("items")
    packages = data.get("paket_availability")

    if not isinstance(items, list):
        raise ValueError("Data produk tidak valid")

    if not isinstance(packages, list):
        raise ValueError("Data paket tidak valid")

    product_names = set()

    for records, field in (
        (items, "product_name"),
        (packages, "paket_nama")
    ):

        for record in records:

            if not isinstance(record, dict):
                raise ValueError("Data katalog tidak valid")

            name = record.get(field)

            if not isinstance(name, str) or not name.strip():
                raise ValueError("Nama produk atau paket tidak valid")

            product_names.add(
                normalize_product_context(name)
            )

    return sorted(
        product_names,
        key=lambda name: (-len(name), name)
    )


def build_product_variants(name: str) -> set[str]:

    variants = {name}

    for alias, canonical in PRODUCT_ALIASES.items():

        pattern = rf"(?<!\w){re.escape(canonical)}(?!\w)"

        if re.search(pattern, name):

            variants.add(
                re.sub(pattern, alias, name)
            )

    return variants


def match_dynamic_product_context(
    text: str,
    product_names: list[str]
) -> list[str]:

    if not isinstance(text, str) or not text.strip():
        return []

    normalized_text = normalize_product_context(text)

    normalized_names = {
        normalize_product_context(name)
        for name in product_names
        if isinstance(name, str) and name.strip()
    }

    candidates = {}

    for name in normalized_names:

        for variant in build_product_variants(name):

            pattern = rf"(?<!\w){re.escape(variant)}(?!\w)"

            for match in re.finditer(pattern, normalized_text):

                span = (match.start(), match.end())

                candidates.setdefault(span, set()).add(
                    (name, variant == name)
                )

    selected_spans = []
    matched_names = set()

    ordered_spans = sorted(
        candidates,
        key=lambda span: (
            -(span[1] - span[0]),
            span[0]
        )
    )

    for start, end in ordered_spans:

        overlaps = any(
            start < previous_end and end > previous_start
            for previous_start, previous_end in selected_spans
        )

        if overlaps:
            continue

        entries = candidates[(start, end)]

        exact_matches = {
            name
            for name, is_exact in entries
            if is_exact
        }

        if exact_matches:

            matched_names.update(exact_matches)

        else:

            matched_names.update(
                name for name, _ in entries
            )

        selected_spans.append((start, end))

    return sorted(
        matched_names,
        key=lambda name: (-len(name), name)
    )


async def fetch_dynamic_product_context(
    client: httpx.AsyncClient
) -> list[str]:

    response = await client.get(
        "internal/stock-summary"
    )

    response.raise_for_status()

    return extract_dynamic_product_context(
        response.json()
    )
