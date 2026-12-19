"""Ask the owner back when a stock or sales question cannot be answered usefully (AI-13).

Every option carries a complete question, so choosing one is an ordinary new
request. No conversation state, LLM call, or extra backend request is needed.

The guardrail runs before this module. Rejected questions never reach it.
"""

import re
from datetime import date
from difflib import SequenceMatcher

from app.schemas.chat import Clarification, ClarificationOption, MAX_CLARIFICATION_OPTIONS
from app.services.product_context_service import (
    match_dynamic_product_context,
    normalize_product_context,
)
from app.services.sales_service import (
    DATE_PATTERN,
    MONTH_PATTERN,
    MONTHS,
    PERIOD_UNSUPPORTED,
    RELATIVE_PATTERN,
    SCOPE_UNSUPPORTED,
    UNSUPPORTED_PATTERN,
    _sales_scope_rejection,
    resolve_sales_period,
)
from app.services.stock_service import (
    CATEGORY_ALIASES,
    StockSnapshot,
    _category_words,
    _requested_locations,
    _requested_stock_words,
    _resolve_stock_request,
    _split_stock_requests,
    _strip_stock_explanation,
    build_stock_answer,
)


# A full listing up to this many lines is still readable on a phone.
BROAD_STOCK_LINE_LIMIT = 10

# "phaa" and "paha" score 0.75. Lower values start matching unrelated words.
WORD_SIMILARITY = 0.75

ALL_STOCK_PATTERN = re.compile(r"\b(?:semua|semuanya|seluruh|seluruhnya|total)\b")
DAY_ONLY_PATTERN = re.compile(r"\b(?:tanggal|tgl)\s+(?P<day>\d{1,2})\b(?!\s*[/-])")

# Sales are only available as a daily total. Offering a date for one of these
# requests would silently replace a partial figure with the total (SALES-03).
SALES_FILTER_PATTERN = re.compile(
    r"\b(?:qris|tunai|cash|transfer|debit|kredit|edc|"
    r"ojol|go\W?food|gojek|grab\w*|shopee\w*|wa|whatsapp|online|offline|"
    r"kasir|shift|jam|pagi|siang|sore|malam)\b"
)

BROAD_STOCK_QUESTION = "Mau cek stok yang mana?"
PRODUCT_QUESTION = "Produk mana yang dimaksud?"

MONTH_NAMES = {number: name.capitalize() for name, number in MONTHS.items()}


def _option(label: str, text: str) -> ClarificationOption:
    return ClarificationOption(label=label, text=text)


def _broad_stock_options(snapshot: StockSnapshot) -> list[ClarificationOption]:
    """Offer only groups that exist in the current snapshot."""
    tracked = [row for row in snapshot.items if row.track_stock]
    options = [
        _option(f"Ayam di {location}", f"Berapa stok ayam di {location}?")
        for location in ("freezer", "etalase")
        if any(
            row.kategori == "potongan_ayam" and row.location == location
            for row in tracked
        )
    ]
    if any(row.kategori == "minuman" for row in tracked):
        options.append(_option("Minuman", "Berapa stok minuman?"))
    if snapshot.paket_availability:
        options.append(_option("Paket", "Berapa stok paket?"))
    options.append(_option("Semua produk", "Berapa stok semua produk?"))
    return options


def _similarity(word: str, candidate: str) -> float:
    if word == candidate:
        return 1.0
    # Very short words ("es", "teh") are too easy to match by accident.
    if len(word) <= 3:
        return 0.0
    return SequenceMatcher(None, word, candidate, autojunk=False).ratio()


def _similar_products(text: str, snapshot: StockSnapshot) -> list[str]:
    """Return names in which every requested product word has a close match.

    One unrelated word is enough to return nothing: no suggestion is better
    than a wrong one.
    """
    requested = _requested_stock_words(text)
    wants_package = "paket" in requested
    ignored = _category_words({"potongan_ayam"}) | {"paket"}
    words = [word for word in requested if word not in ignored]
    if not words:
        return []

    if wants_package:
        names = [row.paket_nama for row in snapshot.paket_availability]
    else:
        names = [
            row.product_name
            for row in (*snapshot.items, *snapshot.unavailable_products)
        ]

    scored: dict[str, float] = {}
    for name in names:
        name_words = re.findall(r"\w+", normalize_product_context(name))
        if not name_words:
            continue
        scores = [
            max(_similarity(word, candidate) for candidate in name_words)
            for word in words
        ]
        if min(scores) >= WORD_SIMILARITY:
            scored[name] = sum(scores) / len(scores)

    return sorted(scored, key=lambda name: (-scored[name], name))


def clarify_stock(
    text: str,
    snapshot: StockSnapshot,
) -> tuple[str, Clarification] | None:
    """Return a question and its options, or None when stock can be answered."""
    normalized = _strip_stock_explanation(
        normalize_product_context(text)
    )
    requests = _split_stock_requests(normalized, snapshot.product_names)

    # "di freezer dan etalase" lists locations of one product, not two products.
    requests = [
        request
        for request in requests
        if _requested_stock_words(request) or not _requested_locations(request)
    ]

    # Lists of products are answered, or partly answered, by the stock service.
    if len(requests) != 1:
        return None

    matched, categories, unknown = _resolve_stock_request(requests[0], snapshot)
    if matched or categories:
        return None

    locations = _requested_locations(normalized)

    if unknown is None:
        if locations or ALL_STOCK_PATTERN.search(normalized):
            return None
        # Count the lines the owner would actually get, including products
        # without valid stock data and closing notes (IR53-02).
        total_lines = len(build_stock_answer(text, snapshot).splitlines())
        if total_lines <= BROAD_STOCK_LINE_LIMIT:
            return None
        return BROAD_STOCK_QUESTION, Clarification(
            options=_broad_stock_options(snapshot)
        )

    # Keep requested locations, so choosing a name does not widen the question.
    location = f" di {' dan '.join(sorted(locations))}" if locations else ""
    options = []
    for name in _similar_products(requests[0], snapshot):
        question = f"Berapa stok {name}{location}?"
        # An option must resolve to exactly the product on its label.
        if match_dynamic_product_context(question, snapshot.product_names) == [
            normalize_product_context(name)
        ]:
            options.append(_option(name, question))
    if not options:
        return None
    return PRODUCT_QUESTION, Clarification(
        options=options[:MAX_CLARIFICATION_OPTIONS]
    )


def _date_label(value: date) -> str:
    return f"{value.day} {MONTH_NAMES[value.month]} {value.year}"


def _recent_dates(day: int, today: date, count: int = 2) -> list[date]:
    """Return the latest past dates with this day number, newest first."""
    found: list[date] = []
    year, month = today.year, today.month
    for _ in range(12):
        try:
            candidate = date(year, month, day)
        except ValueError:
            candidate = None
        if candidate is not None and candidate <= today:
            found.append(candidate)
            if len(found) == count:
                break
        month -= 1
        if month == 0:
            year, month = year - 1, 12
    return found


def _has_sales_filter(text: str, product_names: list[str]) -> bool:
    """Detect a request for part of the sales, such as QRIS or one product."""
    product_words = {
        word
        for name in (*product_names, *sum(CATEGORY_ALIASES.values(), ()))
        for word in re.findall(r"\w+", normalize_product_context(name))
    }
    return (
        SALES_FILTER_PATTERN.search(text) is not None
        or not product_words.isdisjoint(re.findall(r"[^\W\d]+", text))
    )


# Words that only describe the period, removed before checking the scope.
PERIOD_FILLER_PATTERN = re.compile(
    rf"\b(?:ini|itu|lalu|kemarin|terakhir|tadi|kemaren|dari|ke|tanggal|tgl|"
    rf"se(?:minggu|bulan|tahun|pekan)|hari|{MONTH_PATTERN}|\d+)\b"
)
# A breakdown or another location is a partial figure too, even when the
# word itself is not a known product or payment filter.
SCOPE_BREAKDOWN_PATTERN = re.compile(
    r"\b(?:per|produk|menu|item|kategori|cabang|outlet|gerai|lokasi|"
    # Service types (IR53-01): delivery, dine in, takeaway, and local wording.
    r"delivery|deliv|antar|diantar|pesan\W?antar|dine\W?in|makan\W(?:di\W)?tempat|"
    r"take\W?away|takeaway|bungkus|dibungkus|pick\W?up|ambil\W(?:di\W)?tempat)\b"
)


def _period_scope_blocked(normalized: str, product_names: list[str]) -> bool:
    """Keep a filter from being dropped by the date options.

    "omzet per produk minggu ini" or "omzet cabang serang minggu ini" would
    otherwise get "Total omzet hari ini", which answers a different question
    (SALES-03, residual R14-R16 from the AI-13 review). Informal aggregate
    wording such as "sudah tembus berapa juta" still gets the options.
    """
    if SCOPE_BREAKDOWN_PATTERN.search(normalized):
        return True
    scope = UNSUPPORTED_PATTERN.sub(" ", normalized)
    scope = PERIOD_FILLER_PATTERN.sub(" ", scope)
    return (
        _sales_scope_rejection(scope, product_names=product_names)
        == SCOPE_UNSUPPORTED
    )


def clarify_sales(
    text: str,
    today: date,
    product_names: list[str] | None,
) -> tuple[str, Clarification] | None:
    """Return a question and its options, or None when sales can be answered.

    Without a catalog, product filters cannot be recognized, so unsupported
    periods get the plain explanation instead of options.
    """
    period = resolve_sales_period(text, today=today)
    if period.business_date is not None:
        return None

    normalized = normalize_product_context(text)

    if period.answer == PERIOD_UNSUPPORTED:
        if (
            product_names is None
            or _has_sales_filter(normalized, product_names)
            or _period_scope_blocked(normalized, product_names)
        ):
            return None

        # "3 November kemarin" already names a day, so offer that day.
        named = [
            resolve_sales_period(match.group(), today=today).business_date
            for match in DATE_PATTERN.finditer(normalized)
        ]
        if named:
            options = [
                _option(f"Total omzet {label}", f"Berapa total omzet tanggal {label}?")
                for label in dict.fromkeys(_date_label(d) for d in named if d)
            ][:MAX_CLARIFICATION_OPTIONS]
        else:
            options = [
                _option("Total omzet hari ini", "Berapa total omzet hari ini?"),
                _option("Total omzet kemarin", "Berapa total omzet kemarin?"),
            ]
        if not options:
            return None
        return PERIOD_UNSUPPORTED, Clarification(options=options)

    day_only = DAY_ONLY_PATTERN.search(normalized)
    if day_only is None:
        return None

    # Anything else that looks like a date, period, or filter is not a
    # missing month. Dropping it silently would answer a different question.
    remainder = DAY_ONLY_PATTERN.sub(" ", normalized, count=1)
    if (
        re.search(r"\d", remainder)
        or DATE_PATTERN.search(normalized)
        or RELATIVE_PATTERN.search(remainder)
        or UNSUPPORTED_PATTERN.search(remainder)
        or _sales_scope_rejection(remainder, product_names=product_names)
        is not None
    ):
        return None

    day = int(day_only.group("day"))
    options = [
        _option(label, f"Berapa omzet tanggal {label}?")
        for label in map(_date_label, _recent_dates(day, today))
    ]
    if not options:
        return None
    return f"Tanggal {day} bulan apa?", Clarification(options=options)
