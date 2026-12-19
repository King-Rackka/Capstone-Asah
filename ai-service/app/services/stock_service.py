"""Read-only stock routing and templates for AI-06."""

import asyncio
import logging
import re
from typing import Annotated, Literal

import httpx
from pydantic import BaseModel, Field, StrictBool, StringConstraints, model_validator

from app.services.product_context_service import (
    build_product_variants,
    extract_dynamic_product_context,
    match_dynamic_product_context,
    normalize_product_context,
)


logger = logging.getLogger(__name__)


class StockDataUnavailable(RuntimeError):
    """Stock snapshot could not be obtained or validated."""


NonEmpty = Annotated[str, StringConstraints(strict=True, min_length=1, strip_whitespace=True)]
Quantity = Annotated[int, Field(strict=True, ge=0)]
Location = Literal["freezer", "etalase", "gudang"]


def _allowed_locations(category: str) -> set[str]:
    """Return permitted stock locations for a regular product."""
    if category == "potongan_ayam":
        return {"freezer", "etalase"}
    return {"gudang"}


class _StockRow(BaseModel):
    """Validate raw stock data before category-location isolation."""

    product_id: NonEmpty
    product_name: NonEmpty
    kategori: NonEmpty
    location: Location | None
    qty: Quantity | None
    unit: NonEmpty
    min_stock: Quantity | None
    is_below_min: StrictBool
    track_stock: StrictBool

    @model_validator(mode="after")
    def validate_stock(self):
        if self.kategori == "paket":
            raise ValueError("Paket tidak boleh berada di items")
        if not self.track_stock:
            if any(v is not None for v in (self.location, self.qty, self.min_stock)) or self.is_below_min:
                raise ValueError("Data produk tanpa pelacakan stok tidak valid")
        else:
            if self.location is None or self.qty is None:
                raise ValueError("Saldo atau lokasi stok tidak valid")
            if self.min_stock is None and self.is_below_min:
                raise ValueError("Status stok minimum tidak valid")
        return self


class StockItem(_StockRow):
    """A structurally valid stock row with a compatible location."""

    @model_validator(mode="after")
    def validate_category_location(self):
        if (
            self.track_stock
            and self.location not in _allowed_locations(self.kategori)
        ):
            raise ValueError("Saldo atau lokasi stok tidak valid")
        return self


class UnavailableStockProduct(BaseModel):
    """Catalog identity of an isolated product, without balances."""

    product_id: NonEmpty
    product_name: NonEmpty
    kategori: NonEmpty
    observed_locations: set[Location]


class PackageStock(BaseModel):
    paket_product_id: NonEmpty
    paket_nama: NonEmpty
    available: Quantity | None
    komponen_penghambat: NonEmpty | None


class StockSnapshot(BaseModel):
    as_of: NonEmpty
    business_date: NonEmpty
    items: list[StockItem]
    paket_availability: list[PackageStock]
    product_names: list[str]
    unavailable_products: list[UnavailableStockProduct] = Field(
        default_factory=list
    )


def parse_stock_summary(payload: dict) -> StockSnapshot:
    """Validate backend data and isolate category-location mismatches.

    All raw rows must pass structural validation before isolation.
    Only known locations incompatible with the product category
    are eligible for product-level isolation.

    Every balance belonging to an affected product is withheld.
    Catalog identities remain available to classification and
    guardrail services.
    """
    try:
        names = extract_dynamic_product_context(payload)
        data = payload["data"]

        raw_rows = [
            _StockRow.model_validate(row)
            for row in data["items"]
        ]

        seen = set()
        groups: dict[str, list[_StockRow]] = {}

        # Validate every row before isolating any product.
        for row in raw_rows:
            key = (row.product_id, row.location)
            if key in seen:
                raise ValueError("Baris stok duplikat")
            seen.add(key)

            groups.setdefault(row.product_id, []).append(row)

        affected_ids: set[str] = set()
        unavailable_products: list[UnavailableStockProduct] = []

        for product_id, rows in groups.items():
            first = rows[0]

            # Rows for one product must describe the same
            # product identity and stock configuration.
            identity = (
                first.product_name,
                first.kategori,
                first.unit,
                first.track_stock,
            )

            if any(
                (
                    row.product_name,
                    row.kategori,
                    row.unit,
                    row.track_stock,
                ) != identity
                for row in rows
            ):
                raise ValueError("Identitas produk tidak konsisten")

            mismatch = any(
                row.track_stock
                and row.location not in _allowed_locations(row.kategori)
                for row in rows
            )

            if not mismatch:
                continue

            affected_ids.add(product_id)

            unavailable_products.append(
                UnavailableStockProduct(
                    product_id=product_id,
                    product_name=first.product_name,
                    kategori=first.kategori,
                    observed_locations={
                        row.location
                        for row in rows
                        if row.location is not None
                    },
                )
            )

        valid_rows = [
            row.model_dump()
            for row in raw_rows
            if row.product_id not in affected_ids
        ]

        # Envelope, package data, and remaining stock items
        # must still pass normal strict snapshot validation.
        snapshot = StockSnapshot.model_validate({
            **data,
            "items": valid_rows,
            "product_names": names,
            "unavailable_products": unavailable_products,
        })

        if unavailable_products:
            logger.warning(
                "Stock data isolated due to category-location mismatch "
                "for %d product(s)",
                len(unavailable_products),
            )

        return snapshot

    except (ValueError, TypeError, KeyError) as exc:
        raise StockDataUnavailable("Data stok backend tidak valid") from exc


async def fetch_stock_summary(client: httpx.AsyncClient) -> StockSnapshot:
    """Fetch once, with a total 2-second deadline and no retry."""
    try:
        async with asyncio.timeout(2):
            response = await client.get("internal/stock-summary")
            response.raise_for_status()
            return parse_stock_summary(response.json())
    except (httpx.HTTPError, TimeoutError, ValueError) as exc:
        raise StockDataUnavailable("Data stok backend tidak tersedia") from exc


LOCATION_ALIASES = {
    "freezer": ("freezer", "frezer"),
    "etalase": ("etalase", "etalase matang"),
    "gudang": ("gudang",),
}
CATEGORY_ALIASES = {
    "potongan_ayam": ("ayam", "ayamnya", "potongan ayam"),
    "minuman": ("minuman",),
    "nasi": ("nasi",),
    "perkedel": ("perkedel",),
    "es_krim": ("es krim",),
    "lainnya": ("lauk", "lainnya"),
    "paket": ("paket",),
}
GENERAL_WORDS = set((
    "cek lihat tampilkan tunjukkan tolong mohon coba stok stock persediaan saldo jumlah "
    "berapa brp bagaimana kondisi apakah ada masih sisa tersisa habis tersedia "
    "tinggal potong ekor lagi stk "
    "semua seluruh total produk barang menu di dari pada untuk yang dan atau "
    "sekarang hari ini dong ya nih kah punya kita toko saya datanya stoknya aja sih "
    "freezer frezer etalase matang gudang"
).split())


LOW_STOCK_PATTERN = re.compile(
    r"\b(?:menipis|(?:mau|hampir|udah|sudah|yang|apa)\s+habis|"
    r"(?:perlu|harus)\s+(?:di)?(?:restock|restok)|direstock|direstok|"
    r"di\s*bawah\s+(?:batas\s+)?minimum)\b"
)
# "yang habis" asks for empty balances, "yang mau habis" for low ones.
EMPTY_ONLY_PATTERN = re.compile(r"\b(?:udah|sudah|yang|apa)\s+habis\b")
LOW_STOCK_WORDS = frozenset(
    "menipis mau hampir udah sudah habis perlu harus restock restok direstock "
    "direstok dibawah bawah batas minimum apa aja saja mana daftar list".split()
)


def _contains(text: str, phrase: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(phrase)}(?!\w)", text) is not None

def _requested_stock_words(text: str) -> list[str]:
    """Extract requested words while handling informal availability."""

    normalized = re.sub(
        r"\bada\s+nggak\b",
        "ada",
        text,
    )

    return [
        token
        for token in re.findall(r"\w+", normalized)
        if token not in GENERAL_WORDS
    ]


def _requested_locations(text: str) -> set[str]:
    """Resolve explicitly requested stock locations."""

    return {
        location
        for location, aliases in LOCATION_ALIASES.items()
        if any(
            _contains(text, alias)
            for alias in aliases
        )
    }


# Recognize only explicit explanations of stock discrepancies.
# Other clauses remain available for normal request validation.
_STOCK_EXPLANATION_PATTERN = re.compile(
    r"(?:[?!.;]\s*|,\s*)"
    r"(?:soalnya|karena|sebab)\s+"
    r"(?:stok\s+)?fisik\s+"
    r"(?:sama|dan|dengan)\s+"
    r"(?:stok\s+)?(?:di\s+)?(?:aplikasi|sistem)\s+"
    r"(?:beda|berbeda|tidak\s+sama|nggak\s+sama|"
    r"tidak\s+sesuai|nggak\s+sesuai)"
    r"[.!?]?\s*$"
)


def _strip_stock_explanation(text: str) -> str:
    """Keep the request separate from a recognized explanation.

    Do not remove unknown products, additional requests, or
    location constraints from arbitrary trailing clauses.
    """
    match = _STOCK_EXPLANATION_PATTERN.search(text)

    if match is None:
        return text

    request = text[:match.start()].strip()

    if not request or not re.search(
        r"\b(?:berapa|brp|berapakah)\b", request
    ):
        return text

    if not _requested_stock_words(request):
        return text

    return request


def _split_stock_requests(
    text: str,
    product_names: list[str],
) -> list[str]:
    """Split coordinated requests without splitting catalog names.

    Exact catalog names and supported aliases protect their
    internal conjunctions from being interpreted as separators.
    """

    protected_spans: list[tuple[int, int]] = []

    for name in product_names:
        normalized_name = normalize_product_context(name)

        for variant in build_product_variants(normalized_name):
            pattern = (
                rf"(?<!\w){re.escape(variant)}(?!\w)"
            )

            for match in re.finditer(pattern, text):
                protected_spans.append(match.span())

    parts: list[str] = []
    cursor = 0

    for separator in re.finditer(
        r",|\b(?:dan|sama|atau)\b",
        text,
    ):
        start, end = separator.span()

        protected = any(
            start < protected_end
            and end > protected_start
            for protected_start, protected_end
            in protected_spans
        )

        if protected:
            continue

        part = text[cursor:start].strip()

        if part:
            parts.append(part)

        cursor = end

    remaining = text[cursor:].strip()

    if remaining:
        parts.append(remaining)

    return parts or [text]

def _category_words(
    categories: set[str],
) -> set[str]:
    """Return recognized words for the requested categories."""

    return {
        word
        for category in categories
        for alias in CATEGORY_ALIASES[category]
        for word in alias.split()
    }


def _match_partial_stock_names(
    text: str,
    snapshot: StockSnapshot,
    categories: set[str],
) -> set[str]:
    """Resolve partial product names for stock answers only.

    Exact product and alias matching must be attempted first.

    Partial matching uses complete words from the dynamic stock
    snapshot, without changing the shared Product Context matcher
    or guardrail behavior.

    Regular product queries do not implicitly include packages.
    Package partial matching requires an explicit package query.

    Unknown qualifiers are retained to avoid matching unrelated
    products based on only one recognized word.
    """

    requested_words = _requested_stock_words(text)

    if not requested_words:
        return set()

    category_words = _category_words(categories)

    # Category-only queries must continue using category routing.
    if not set(requested_words) - category_words:
        return set()

    # Category markers constrain the catalog scope but
    # are not necessarily part of the actual product name.
    requested_phrase = " ".join(
        word
        for word in requested_words
        if word not in category_words
    )

    candidate_names: set[str] = set()

    if "paket" in categories:
        # Explicit package query: match package names only.
        candidate_names.update(
            normalize_product_context(row.paket_nama)
            for row in snapshot.paket_availability
        )

    else:
        # Regular partial queries must not match package names.
        candidate_names.update(
            normalize_product_context(row.product_name)
            for row in snapshot.items
            if not categories or row.kategori in categories
        )

        # F47-04: isolated products remain valid catalog identities.
        candidate_names.update(
            normalize_product_context(row.product_name)
            for row in snapshot.unavailable_products
            if not categories or row.kategori in categories
        )

    matched_names: set[str] = set()

    for name in candidate_names:
        # Reuse existing aliases while retaining the original
        # catalog identity for stock and package responses.
        for variant in build_product_variants(name):
            normalized_variant = " ".join(
                re.findall(r"\w+", variant)
            )

            if _contains(
                normalized_variant,
                requested_phrase,
            ):
                matched_names.add(name)
                break

    return matched_names

def _resolve_stock_request(
    text: str,
    snapshot: StockSnapshot,
) -> tuple[set[str], set[str], str | None]:
    """Resolve one product or category request.

    Exact and alias matching retain priority within each
    request. Unresolved product words are returned explicitly
    instead of being silently discarded.
    """

    categories = {
        category
        for category, aliases in CATEGORY_ALIASES.items()
        if any(
            _contains(text, alias)
            for alias in aliases
        )
    }

    if "paket" in categories:
        # Explicit package requests must never fall back
        # to regular product balances.
        product_names = [
            row.paket_nama
            for row in snapshot.paket_availability
        ]
    else:
        product_names = snapshot.product_names

    matched = set(
        match_dynamic_product_context(
            text,
            product_names,
        )
    )

    if matched:
        return matched, set(), None

    matched = _match_partial_stock_names(
        text,
        snapshot,
        categories,
    )

    if matched:
        return matched, set(), None

    requested_words = _requested_stock_words(text)

    category_words = _category_words(categories)

    if set(requested_words) - category_words:
        return (
            set(),
            set(),
            " ".join(requested_words),
        )

    return set(), categories, None

def _stock_line(row: StockItem) -> str:
    if not row.track_stock:
        return f"{row.product_name}: Stok produk ini tidak dicatat di sistem."
    return f"{row.product_name} di {row.location} tersisa {row.qty} {row.unit}."


def _package_line(row: PackageStock) -> str:
    if row.available is None:
        return f"{row.paket_nama} tersedia, tidak dibatasi stok komponen."
    answer = f"{row.paket_nama} tersedia {row.available} paket."
    if row.komponen_penghambat:
        answer += f" Komponen penghambat: {row.komponen_penghambat}."
    return answer


def _unavailable_stock_line(row: UnavailableStockProduct) -> str:
    """Explain unavailable stock without inventing a balance."""
    return (
        f"Data stok {row.product_name} belum tersedia karena "
        "terdapat ketidaksesuaian data stok. "
        "Silakan periksa data persediaan di sistem."
    )


def _unavailable_package_line(row: PackageStock) -> str:
    """Withhold package availability when component integrity is uncertain."""
    return (
        f"Data ketersediaan {row.paket_nama} belum tersedia karena "
        "terdapat ketidaksesuaian data stok pada sistem. "
        "Silakan periksa data persediaan."
    )


def build_low_stock_answer(
    text: str,
    snapshot: StockSnapshot,
) -> str | None:
    """List empty and below-minimum balances, or None for other questions.

    A question naming a product keeps the regular balance answer.
    """
    normalized = normalize_product_context(text)
    if not LOW_STOCK_PATTERN.search(normalized):
        return None
    if match_dynamic_product_context(normalized, snapshot.product_names):
        return None

    remainder = " ".join(
        word
        for word in re.findall(r"\w+", normalized)
        if word not in LOW_STOCK_WORDS
    )
    matched, categories, unknown = _resolve_stock_request(remainder, snapshot)
    if matched or unknown or "paket" in categories:
        return None

    locations = _requested_locations(normalized)
    rows = [
        row
        for row in snapshot.items
        if row.track_stock
        and (not categories or row.kategori in categories)
        and (not locations or row.location in locations)
    ]
    empty = [row for row in rows if row.qty == 0]
    low = [row for row in rows if row.qty and row.is_below_min]

    lines = []
    if empty:
        names = ", ".join(f"{row.product_name} ({row.location})" for row in empty)
        lines.append(f"Habis: {names}.")
    if low:
        names = ", ".join(
            f"{row.product_name} di {row.location} sisa {row.qty} {row.unit}"
            for row in low
        )
        lines.append(f"Menipis: {names}.")
    # Name the filter, so "tidak ada" never covers stock that was not checked.
    scope = " ".join(
        ["stok", " dan ".join(CATEGORY_ALIASES[c][0] for c in sorted(categories))]
    ).strip()
    if locations:
        scope += f" di {' dan '.join(sorted(locations))}"
    unavailable = any(
        not categories or row.kategori in categories
        for row in snapshot.unavailable_products
    )
    # Missing balances only support a conclusion about the rows that were read.
    none = "Dari data yang bisa dicek, tidak ada" if unavailable else "Tidak ada"
    if not rows:
        lines.append(
            f"Belum ada data {scope} yang bisa dicek, jadi belum bisa dipastikan "
            "apakah ada yang habis atau menipis."
        )
    elif not lines:
        lines.append(f"{none} {scope} yang habis atau di bawah batas minimum.")
    elif not empty and EMPTY_ONLY_PATTERN.search(normalized):
        # Asked what ran out: say nothing did before listing low balances.
        lines.insert(0, f"{none} {scope} yang tercatat habis.")
    if unavailable:
        lines.append("Catatan: sebagian data stok belum dapat ditampilkan.")
    return "\n".join(lines)


def _split_implicit_stock_request(
    text: str,
    snapshot: StockSnapshot,
) -> list[str]:
    """Split unambiguous product lists using the active catalog.

    Preserve existing exact names, category requests, explicit
    package scope, location scope, and unknown qualifiers.
    """

    if _contains(text, "paket"):
        return [text]

    if _requested_locations(text):
        return [text]

    if any(
        _contains(text, alias)
        for category, aliases in CATEGORY_ALIASES.items()
        if category != "paket"
        for alias in aliases
    ):
        return [text]

    regular_names = {
        normalize_product_context(row.product_name)
        for row in snapshot.items
    }

    regular_names.update(
        normalize_product_context(row.product_name)
        for row in snapshot.unavailable_products
    )

    words = tuple(_requested_stock_words(text))

    if len(words) < 2:
        return [text]

    phrase = " ".join(words)

    # Keep complete catalog names and aliases intact.
    if match_dynamic_product_context(
        text,
        list(regular_names),
    ):
        exact_names = match_dynamic_product_context(
            phrase,
            list(regular_names),
        )

        if any(
            phrase in build_product_variants(name)
            for name in exact_names
        ):
            return [text]

    # Build full and contiguous partial phrases from the
    # dynamic catalog, never from hard-coded product names.
    phrases: set[tuple[str, ...]] = set()

    for name in regular_names:
        for variant in build_product_variants(name):
            tokens = tuple(re.findall(r"\w+", variant))

            for start in range(len(tokens)):
                for end in range(start + 1, len(tokens) + 1):
                    candidate = tokens[start:end]

                    if candidate:
                        phrases.add(candidate)

    # Preserve any valid single-product partial phrase.
    if words in phrases:
        return [text]

    # Longest-first matching. Accept a split only when
    # every requested word is covered by the catalog.
    ordered_phrases = sorted(
        phrases,
        key=lambda value: (-len(value), value),
    )

    parts: list[str] = []
    cursor = 0

    while cursor < len(words):
        selected = next(
            (
                candidate
                for candidate in ordered_phrases
                if words[
                    cursor:cursor + len(candidate)
                ] == candidate
            ),
            None,
        )

        if selected is None:
            return [text]

        parts.append(" ".join(selected))
        cursor += len(selected)

    return parts if len(parts) > 1 else [text]


def build_stock_answer(
    text: str,
    snapshot: StockSnapshot,
) -> str:
    """Build a factual answer from the same snapshot used by the guardrail."""

    normalized = _strip_stock_explanation(
        normalize_product_context(text)
    )

    locations = _requested_locations(normalized)

    explicit_requests = _split_stock_requests(
        normalized,
        snapshot.product_names,
    )

    requests = [
        part
        for request in explicit_requests
        for part in _split_implicit_stock_request(
            request,
            snapshot,
        )
    ]

    matched: set[str] = set()
    categories: set[str] = set()
    unresolved: list[str] = []
    active_requests: list[str] = []

    # Resolve each coordinated product request independently.
    # Exact matching for one product must not prevent partial
    # matching or unknown-name reporting for another product.
    for request in requests:
        (
            request_matches,
            request_categories,
            unknown_name,
        ) = _resolve_stock_request(
            request,
            snapshot,
        )

        matched.update(request_matches)
        categories.update(request_categories)

        if unknown_name and unknown_name not in unresolved:
            unresolved.append(unknown_name)

        if (
            request_matches
            or request_categories
            or unknown_name
        ):
            active_requests.append(request)

    # A trailing location may apply to a coordinated product
    # list, for example "paha dan dada di freezer".
    #
    # If earlier products specify different location scopes,
    # do not silently apply all locations to every product.
    if len(active_requests) > 1:
        request_locations = [
            _requested_locations(request)
            for request in active_requests
        ]

        if (
            any(request_locations[:-1])
            and any(
                scope != locations
                for scope in request_locations
            )
        ):
            return (
                "Lokasi stok yang diminta belum jelas. "
                "Silakan tanyakan setiap produk beserta "
                "lokasi stoknya secara terpisah."
            )

    # Mixed explicit product and category requests require
    # clarification rather than silently expanding the scope.
    if categories and (matched or unresolved):
        return (
            "Cakupan stok yang diminta belum jelas. "
            "Silakan tanyakan nama produk atau kategori "
            "produk secara terpisah."
        )

    # Unknown-only requests must never become full catalog
    # answers just because no product could be matched.
    if not matched and not categories and unresolved:
        return (
            "Produk itu belum terdaftar di sistem "
            "berdasarkan pencocokan nama. "
            "Coba gunakan nama produk sesuai katalog."
        )

    groups: dict[str, list[StockItem]] = {}

    for row in snapshot.items:
        if (
            matched
            and normalize_product_context(
                row.product_name
            ) not in matched
        ):
            continue

        if categories and row.kategori not in categories:
            continue

        groups.setdefault(
            row.product_id,
            [],
        ).append(row)

    lines: list[str] = []
    incomplete = False

    for rows in groups.values():
        if not rows[0].track_stock:
            if matched or categories or not locations:
                lines.append(
                    _stock_line(rows[0])
                )

            continue

        selected = [
            row
            for row in rows
            if not locations or row.location in locations
        ]

        if matched or categories:
            missing = locations - {
                row.location
                for row in rows
            }

            if missing:
                valid = _allowed_locations(
                    rows[0].kategori
                )

                impossible = missing - valid
                absent = missing & valid

                if impossible:
                    lines.append(
                        f"{rows[0].product_name} tidak memiliki "
                        f"lokasi stok {', '.join(sorted(impossible))} "
                        "sesuai kategorinya."
                    )

                if absent:
                    lines.append(
                        f"Data saldo {rows[0].product_name} "
                        f"di {', '.join(sorted(absent))} "
                        "tidak tersedia pada respons backend."
                    )

                # Show existing balances rather than
                # inventing a zero.
                selected = rows

        lines.extend(
            _stock_line(row)
            for row in selected
        )

    # F47-04: isolated products keep their catalog identities,
    # but no balances from these products may be displayed.
    for row in snapshot.unavailable_products:
        if (
            matched
            and normalize_product_context(
                row.product_name
            ) not in matched
        ):
            continue

        if categories and row.kategori not in categories:
            continue

        if locations and not matched:
            relevant_locations = (
                _allowed_locations(row.kategori)
                | row.observed_locations
            )

            if not locations.intersection(
                relevant_locations
            ):
                continue

        lines.append(
            _unavailable_stock_line(row)
        )

        incomplete = True

    for row in snapshot.paket_availability:
        if (
            matched
            and normalize_product_context(
                row.paket_nama
            ) not in matched
        ):
            continue

        if categories and "paket" not in categories:
            continue

        if locations and not (
            matched or "paket" in categories
        ):
            continue

        if locations:
            lines.append(
                f"{row.paket_nama} tidak memiliki saldo "
                "per lokasi; ketersediaannya dihitung "
                "dari komponen."
            )

        # F47-04: the current endpoint does not expose
        # complete package composition. Affected packages
        # cannot be identified reliably.
        if snapshot.unavailable_products:
            lines.append(
                _unavailable_package_line(row)
            )

            incomplete = True

        else:
            lines.append(
                _package_line(row)
            )

    # Report unresolved names without discarding the
    # available answers for successfully matched products.
    for unknown_name in unresolved:
        lines.append(
            f'Produk "{unknown_name}" tidak ditemukan '
            "berdasarkan pencocokan nama pada katalog."
        )

    if not lines:
        return (
            "Tidak ada data stok dalam cakupan yang "
            "diminta pada respons backend."
        )

    if incomplete and (
        not matched or len(matched) > 1
    ):
        lines.append(
            "Catatan: sebagian data stok "
            "belum dapat ditampilkan."
        )

    return "\n".join(lines)