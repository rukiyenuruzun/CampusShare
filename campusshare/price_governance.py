"""Category limits and comparable-price checks for CampusShare sales."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from statistics import median


CATEGORY_RULES = {
    "Elektronik": {"minimum": "10", "maximum": "100000", "margin": "0.15"},
    "Kitaplar": {"minimum": "1", "maximum": "5000", "margin": "0.20"},
    "Kitap": {"minimum": "1", "maximum": "5000", "margin": "0.20"},
    "Giyim": {"minimum": "5", "maximum": "25000", "margin": "0.20"},
    "Akademik ve Teknik Malzemeler": {
        "minimum": "5", "maximum": "100000", "margin": "0.15"
    },
    "Ev ve Yurt Eşyaları": {"minimum": "1", "maximum": "50000", "margin": "0.25"},
    "Yurt Eşyası": {"minimum": "1", "maximum": "50000", "margin": "0.25"},
    "Hobi ve Eğlence": {"minimum": "1", "maximum": "50000", "margin": "0.25"},
    "Mutfak": {"minimum": "1", "maximum": "30000", "margin": "0.25"},
    "Kırtasiye": {"minimum": "1", "maximum": "5000", "margin": "0.15"},
}

MIN_COMPARABLE_OBSERVATIONS = 5
OUTLIER_LOW_RATIO = Decimal("0.5")
OUTLIER_HIGH_RATIO = Decimal("2")
FLOOR_RATIO = Decimal("0.4")
MAX_INPUT = Decimal("1000000000")
CENT = Decimal("0.01")

LISTING_STATUS = {
    "APPROVED": "Aktif",
    "PILOT_APPROVED": "Aktif",
    "MANUAL_REVIEW": "İncelemede",
    "REVIEW_REQUIRED": "İncelemede",
    "INVALID_PRICE": "Reddedildi",
    "REJECTED": "Reddedildi",
}
BLOCKING_DECISIONS = {"INVALID_PRICE", "REJECTED"}


def _money(value):
    if isinstance(value, bool):
        raise ValueError("Geçersiz fiyat")
    try:
        amount = Decimal(str(value).strip())
    except (InvalidOperation, TypeError, ValueError) as error:
        raise ValueError("Geçersiz fiyat") from error
    if not amount.is_finite() or abs(amount) > MAX_INPUT:
        raise ValueError("Geçersiz fiyat")
    try:
        return amount.quantize(CENT, rounding=ROUND_HALF_UP)
    except InvalidOperation as error:
        raise ValueError("Geçersiz fiyat") from error


def _result(
    decision, status, reason, explanation,
    reference=None, ceiling=None, floor=None,
):
    return {
        "decision": decision,
        "price_status": status,
        "reference_price": float(reference) if reference is not None else None,
        "price_ceiling": float(ceiling) if ceiling is not None else None,
        "price_floor": float(floor) if floor is not None else None,
        "price_explanation": explanation,
        "reason_code": reason,
        "listing_status": LISTING_STATUS[decision],
        "blocked": decision in BLOCKING_DECISIONS,
    }


def public_price_limits():
    return {
        category: {
            "minimum": float(Decimal(rule["minimum"])),
            "maximum": float(Decimal(rule["maximum"])),
        }
        for category, rule in CATEGORY_RULES.items()
    }


def evaluate_price(
    category, asking_price, comparable_prices=None, allow_without_comparables=False,
):
    rule = CATEGORY_RULES.get(category)
    if rule is None:
        return _result(
            "MANUAL_REVIEW",
            "Manuel inceleme",
            "CATEGORY_RULE_MISSING",
            "Bu kategori için fiyat kuralı tanımlanmamış.",
        )

    try:
        asking = _money(asking_price)
    except ValueError:
        return _result(
            "INVALID_PRICE", "Geçersiz fiyat", "INVALID_PRICE",
            "Geçerli ve pozitif bir fiyat girin.",
        )
    if asking <= 0:
        return _result(
            "INVALID_PRICE", "Geçersiz fiyat", "INVALID_PRICE",
            "Fiyat sıfırdan büyük olmalıdır.",
        )

    minimum = Decimal(rule["minimum"])
    maximum = Decimal(rule["maximum"])
    if asking > maximum:
        return _result(
            "REJECTED", "Fiyat reddedildi", "PRICE_ABSURD_HIGH",
            f"{category} kategorisinde en fazla {maximum:g} TL girilebilir.",
        )
    if asking < minimum:
        return _result(
            "REJECTED", "Fiyat reddedildi", "PRICE_ABSURD_LOW",
            f"{category} kategorisinde fiyat en az {minimum:g} TL olmalıdır.",
        )

    values = []
    for item in comparable_prices or []:
        try:
            value = _money(item)
        except ValueError:
            continue
        if value > 0:
            values.append(value)

    if values:
        rough_reference = median(values)
        values = [
            value for value in values
            if rough_reference * OUTLIER_LOW_RATIO
            <= value
            <= rough_reference * OUTLIER_HIGH_RATIO
        ]

    if len(values) < MIN_COMPARABLE_OBSERVATIONS:
        if allow_without_comparables:
            return _result(
                "PILOT_APPROVED",
                "Pilot fiyat sınırından geçti",
                "ABSOLUTE_LIMIT_PASSED",
                f"Fiyat, {minimum:g}-{maximum:g} TL pilot kategori aralığında. "
                "Henüz dinamik referans fiyat için yeterli doğrulanmış işlem yok.",
            )
        return _result(
            "MANUAL_REVIEW",
            "Manuel inceleme",
            "INSUFFICIENT_COMPARABLE_DATA",
            f"Dinamik fiyat tavanı için en az {MIN_COMPARABLE_OBSERVATIONS} "
            f"doğrulanmış karşılaştırma gerekir. Kullanılabilir gözlem: {len(values)}.",
        )

    reference = _money(median(values))
    margin = Decimal(rule["margin"])
    ceiling = _money(reference * (Decimal("1") + margin))
    floor = _money(reference * FLOOR_RATIO)
    if asking > ceiling:
        return _result(
            "REVIEW_REQUIRED",
            "Fiyat incelemesi gerekli",
            "PRICE_ABOVE_CEILING",
            f"Girilen fiyat {asking:g} TL, {ceiling:g} TL üst sınırını aşıyor.",
            reference, ceiling, floor,
        )
    if asking < floor:
        return _result(
            "REVIEW_REQUIRED",
            "Fiyat incelemesi gerekli",
            "PRICE_BELOW_FLOOR",
            f"Girilen fiyat {asking:g} TL, {floor:g} TL alt sınırının altında.",
            reference, ceiling, floor,
        )
    return _result(
        "APPROVED",
        "Fiyat kontrolünden geçti",
        "WITHIN_PRICE_CEILING",
        f"Referans fiyat {reference:g} TL; dinamik üst sınır {ceiling:g} TL.",
        reference, ceiling, floor,
    )
