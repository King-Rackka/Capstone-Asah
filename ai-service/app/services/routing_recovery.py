"""Recover clearly worded in-scope questions after the locked guardrail (AI-09).

The classifier (E13) and guardrail (C2-R4B) stay exactly as evaluated. This
layer only looks at two leftovers from them:

1. the guardrail found no operational evidence or the confidence was low, or
2. the question was accepted, but nothing in its wording supports the
   predicted intent (for example "jumlah ayam di freezer" as a complaint).

Explicit domain rejections (salary, forecasts, void actions, greetings) are
never reconsidered. Without a clear cue the original decision is kept.

Stock and sales questions, and every rejected question, are recovered only when
each word is known store vocabulary. One unknown word ("di kebun binatang",
"toko sebelah") may move the question outside the store, so the original
decision stands.
"""

import re

from app.services.domain_rules import check_domain
from app.services.intent_evidence import (
    extract_intent_evidence,
    normalize_evidence_text,
)
from app.services.product_context_service import (
    build_product_variants,
    match_dynamic_product_context,
    normalize_product_context,
)
from app.services.sales_service import (
    AGGREGATE_SALES_WORDS,
    DATE_PATTERN,
    INFORMAL_SALES_PATTERN,
    SALES_FILTER_WORDS,
    UNSUPPORTED_PATTERN,
)
from app.services.stock_service import (
    CATEGORY_ALIASES,
    GENERAL_WORDS,
    LOW_STOCK_PATTERN,
    LOW_STOCK_WORDS,
)


RECOVERED_REASON = "recovered_by_rule"
RECOVERABLE_REJECTIONS = frozenset({"no_operational_evidence", "low_confidence"})

COUNT_REQUEST = re.compile(
    r"\b(?:berapa|brp|jumlah\w*|total|persediaan|cek|lihat)\b"
)
STOCK_SUBJECT = re.compile(
    r"\b(?:stok\w*|stk|persediaan|ayam(?:nya)?|paha|dada|sayap|"
    r"minuman|perkedel|paket)\b"
)
STOCK_WORDS = (
    GENERAL_WORDS
    | LOW_STOCK_WORDS
    | {word for names in CATEGORY_ALIASES.values() for name in names
       for word in name.split()}
    | frozenset(
        "paha dada sayap jumlahnya totalnya sisanya banyak banyaknya kira "
        "lagi mau pengen ingin tahu tau minta info kasih gimana kak min "
        "itu kami disini sini saat".split()
    )
)

# "minyak mau habis" is a report, "apa yang mau habis" is a question.
LOW_STOCK_QUESTION = re.compile(
    r"\b(?:apa|mana|berapa|brp|cek|lihat|daftar|list)\b|\?"
)

SALES_WORDS = AGGREGATE_SALES_WORDS | SALES_FILTER_WORDS | {"kemarin", "kemaren", "hari"}

PROCEDURE_REQUEST = re.compile(
    r"\b(?:cara(?:nya)?|prosedur(?:nya)?|sop|langkah|kapan|"
    r"berapa\s+(?:lama|jam|menit))\b"
)
# Covered by the SOP, but worded without a noun the guardrail recognizes.
PROCEDURE_TOPIC = re.compile(
    r"\b(?:(?:cara|prosedur|sop|langkah)\b.*\bpenggorengan|"
    r"suhu\s+(?:minyak|freezer|etalase)|"
    r"jam\s+(?:buka|tutup|operasional)\s+toko)\b"
)
SHELF_LIFE = re.compile(
    r"\b(?:tahan|disimpan|simpan)\b.*\bberapa\s+(?:lama|jam|menit|hari)\b|"
    r"\bberapa\s+(?:lama|jam|menit|hari)\b.*\b(?:tahan|disimpan|simpan)\b"
)

PROCEDURE_WORDS = STOCK_WORDS | frozenset(
    "cara caranya prosedur prosedurnya sop langkah langkahnya kapan lama "
    "jam menit derajat suhu minyak goreng menggoreng penggorengan catat "
    "mencatat pencatatan buka tutup operasional tahan simpan disimpan "
    "mentah benar".split()
)


def recover_intent(
    text: str,
    predicted_intent: str,
    accepted: bool,
    reason: str,
    product_names: list[str] | None,
) -> str | None:
    """Return a better supported intent, or None to keep the decision."""
    if not accepted and reason not in RECOVERABLE_REJECTIONS:
        return None
    # Low confidence is checked after the domain rules, but stay explicit.
    if not check_domain(text)[0]:
        return None

    normalized = normalize_evidence_text(text)
    names = product_names or []
    evidence = extract_intent_evidence(text, names)

    if not accepted and not (
        _uses_only(normalized, PROCEDURE_WORDS, names)
        or _is_store_sales(normalized, names)
    ):
        return None

    if SHELF_LIFE.search(normalized) and evidence["tanya_sop"]:
        return "tanya_sop" if not evidence["keluhan"] else None

    if accepted and evidence[predicted_intent]:
        return None
    # A reported problem stays a complaint, whatever else it mentions.
    if evidence["keluhan"]:
        return None

    if PROCEDURE_TOPIC.search(normalized) or (
        PROCEDURE_REQUEST.search(normalized) and evidence["tanya_sop"]
    ):
        return "tanya_sop"

    if INFORMAL_SALES_PATTERN.search(normalized):
        if COUNT_REQUEST.search(normalized) and _is_store_sales(normalized, names):
            return "cek_omzet"
        return None

    if not _uses_only(normalized, STOCK_WORDS, names):
        return None

    if LOW_STOCK_PATTERN.search(normalized) and LOW_STOCK_QUESTION.search(
        normalized
    ):
        return "cek_stok_potongan"

    if not COUNT_REQUEST.search(normalized):
        return "cek_stok_potongan" if _bare_stock_request(normalized) else None

    if STOCK_SUBJECT.search(normalized) or match_dynamic_product_context(
        normalized, names
    ):
        return "cek_stok_potongan"
    return None


def _uses_only(text: str, vocabulary: frozenset[str], names: list[str]) -> bool:
    """Check that every word is store vocabulary or part of a product name."""
    product_words = {
        word
        for name in names
        for variant in build_product_variants(normalize_product_context(name))
        for word in variant.split()
    }
    return set(re.findall(r"\w+", text)) <= vocabulary | product_words


def _is_store_sales(text: str, names: list[str]) -> bool:
    """Ignore the sales wording and its period, then check what is left."""
    for pattern in (DATE_PATTERN, UNSUPPORTED_PATTERN, INFORMAL_SALES_PATTERN):
        text = pattern.sub(" ", text)
    return _uses_only(text, SALES_WORDS, names)


def _bare_stock_request(text: str) -> bool:
    """Recognize short requests such as "stok hari ini"."""
    return re.fullmatch(
        r"(?:stok|stk|persediaan)(?:\s+(?:barang|ayam|toko|hari ini|sekarang))*"
        r"\s*[?.!]*",
        text,
    ) is not None
