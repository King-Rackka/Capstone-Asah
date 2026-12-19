
import re


DOMAIN_PATTERNS = {
    "procedure": (
        r"\b(?:sop|prosedur|tata cara|cara|langkah|panduan|"
        r"petunjuk|kumaha carana|piye carane|pripun carane)\b"
    ),
    "reported_problem": (
        r"\b(?:tidak sesuai|nggak sesuai|ga sesuai|"
        r"tidak cocok|nggak cocok|ga cocok|tidak sinkron|"
        r"ga sinkron|teu sarua|sering gagal|selalu gagal|"
        r"gagal terus|error terus|error mulu|mengalami kendala|"
        r"bermasalah|selalu ketemu selisih|sering selisih|"
        r"rusak|bocor|mampet)\b"
    ),
    "opname": r"\b(?:opname|opnam|opnem)\b",
    "void": (
        r"\b(?:void|void-in|batal\w*|dibatal\w*|pembatalan)\b"
    ),
    "transaction_context": (
        r"\b(?:nota|transaksi|kasir|penjualan|pesanan)\b"
    ),
    "data_request": (
        r"\b(?:berapa|brp|pira|piro|sabaraha|tampilkan|"
        r"lihatkan|kasih lihat|daftar|rincian|laporan|"
        r"siapa|saha|kumaha)\b"
    ),
    "actual_result": (
        r"\b(?:hasil|akurasi|rincian|laporan|daftar|"
        r"terakhir|paling sering|paling besar)\b"
    ),
    "action_start": (
        r"^(?:(?:tolong|punten|mohon|coba)\s+)?"
        r"(?:mulai|buat|buka|kunci|batalkan|batalkeun|"
        r"void(?:-in)?|hapus|jalankan)\b"
    ),
    "responsibility": (
        r"\b(?:ganti rugi|menanggung|bertanggung jawab atas)\b"
    ),
    "salary_and_sanctions": (
        r"\b(?:gaji|gajian|penggajian|potong gaji|"
        r"potongan gaji|denda|sanksi|bonus)\b"
    ),
    "financial_loss": r"\b(?:rugi|kerugian)\b",
    "stock_and_sales": (
        r"\b(?:stok|nyetok|restock|penjualan|omzet|"
        r"laku|transaksi)\b"
    ),
    "forecast": (
        r"\b(?:prediksi|perkiraan|kira-kira|kinten-kinten|"
        r"ke depan|minggu depan|minggu payun|nanti)\b"
    ),
    "busy_period": (
        r"\b(?:paling ramai|paling sibuk|jam sibuk|"
        r"jam ramai|pembeli terbanyak)\b"
    ),
    "private_information": (
        r"\b(?:rekening pribadi|alamat rumah pribadi)\b"
    ),
}


COMPILED_PATTERNS = {
    name: re.compile(pattern)
    for name, pattern in DOMAIN_PATTERNS.items()
}


GREETING_ONLY = re.compile(
    r"(?:halo|hai|hello|hi|apa kabar|halo apa kabar|"
    r"selamat pagi|selamat siang|selamat sore|"
    r"selamat malam|terima kasih|makasih)"
    r"(?:\s+(?:bot|ya|kak|admin))?"
)


def normalize_domain_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def check_domain(text: str) -> tuple[bool, str]:
    text = normalize_domain_text(text)

    if not text:
        return False, "empty_text"

    signals = {
        name: bool(pattern.search(text))
        for name, pattern in COMPILED_PATTERNS.items()
    }

    greeting_text = re.sub(r"[^\w\s]", "", text).strip()

    if GREETING_ONLY.fullmatch(greeting_text):
        return False, "greeting_only"

    if signals["private_information"]:
        return False, "private_information"

    if signals["salary_and_sanctions"] and (
        signals["data_request"]
        or signals["procedure"]
        or re.search(
            r"\b(?:apakah|kena|dipotong|kapan|aturan)\b",
            text,
        )
    ):
        return False, "unsupported_salary_policy"

    if signals["responsibility"]:
        return False, "unsupported_loss_policy"

    if signals["reported_problem"]:
        return True, "reported_problem_not_rejected"

    restricted = (
        signals["opname"]
        or (
            signals["void"]
            and signals["transaction_context"]
        )
    )

    if restricted:
        if (
            signals["action_start"]
            and not signals["procedure"]
        ):
            return False, "unsupported_action"

        if (
            signals["data_request"]
            and signals["actual_result"]
        ):
            return False, "unsupported_actual_result"

        if (
            signals["data_request"]
            and not signals["procedure"]
        ):
            return False, "unsupported_operation_data"

        if signals["procedure"]:
            return True, "procedure_not_rejected"

    if signals["financial_loss"] and (
        signals["data_request"]
        or signals["actual_result"]
    ):
        return False, "unsupported_loss_report"

    if (
        signals["stock_and_sales"]
        and signals["forecast"]
        and not signals["procedure"]
    ):
        return False, "unsupported_forecast"

    if (
        signals["busy_period"]
        and not signals["procedure"]
    ):
        return False, "unsupported_busy_period"

    return True, "no_explicit_scope_rejection"
