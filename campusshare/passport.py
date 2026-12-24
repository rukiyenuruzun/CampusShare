import json
from datetime import datetime, timezone


SURVEY_CATEGORIES = {
    "electronics": {
        "id": "electronics",
        "en": "Electronics",
        "tr": "Elektronik",
        "q4": {
            "id": "E1",
            "en": "Screen, keys, ports or connections: any issue?",
            "tr": "Ekran, tuşlar, portlar veya bağlantılar: herhangi bir sorun var mı?",
            "options": [
                {"value": "0", "severity": 0, "en": "None (0)", "tr": "Yok (0)"},
                {"value": "1", "severity": 1, "en": "Cosmetic only (1)", "tr": "Yalnızca kozmetik (1)"},
                {"value": "2", "severity": 2, "en": "Non-core fault (2)", "tr": "Ana işlev dışı arıza (2)"},
                {"value": "3", "severity": 3, "en": "Main function fault (3)", "tr": "Ana işlev arızası (3)"},
            ],
        },
        "q5": {
            "id": "E2",
            "en": "Battery / power operation?",
            "tr": "Batarya / güç çalışması nasıl?",
            "options": [
                {"value": "0", "severity": 0, "en": "Normal (0)", "tr": "Normal (0)"},
                {"value": "1", "severity": 1, "en": "Moderate battery wear (1)", "tr": "Orta düzey batarya yıpranması (1)"},
                {"value": "2", "severity": 2, "en": "Limited but usable (2)", "tr": "Sınırlı ama kullanılabilir (2)"},
                {"value": "3", "severity": 3, "en": "Does not power on (3)", "tr": "Açılmıyor (3)"},
                {"value": "Pending", "severity": None, "pending": True, "en": "Not tested / Pending", "tr": "Test edilmedi / Beklemede"},
            ],
        },
    },
    "books": {
        "id": "books",
        "en": "Books",
        "tr": "Kitaplar",
        "q4": {
            "id": "B1",
            "en": "Pages and printed content?",
            "tr": "Sayfalar ve basılı içerik durumu?",
            "options": [
                {"value": "0", "severity": 0, "en": "Complete, clear (0)", "tr": "Eksiksiz, net (0)"},
                {"value": "1", "severity": 1, "en": "Few annotations (1)", "tr": "Az sayıda not (1)"},
                {"value": "2", "severity": 2, "en": "Many annotations, readable (2)", "tr": "Çok not var, okunabilir (2)"},
                {"value": "3", "severity": 3, "en": "Missing or illegible essential pages (3)", "tr": "Temel sayfalar eksik veya okunaksız (3)"},
            ],
        },
        "q5": {
            "id": "B2",
            "en": "Cover and binding?",
            "tr": "Kapak ve cilt durumu?",
            "options": [
                {"value": "0", "severity": 0, "en": "Intact (0)", "tr": "Sağlam (0)"},
                {"value": "1", "severity": 1, "en": "Slight wear (1)", "tr": "Hafif yıpranma (1)"},
                {"value": "2", "severity": 2, "en": "Marked wear, holds together (2)", "tr": "Belirgin yıpranma, dağılmıyor (2)"},
                {"value": "3", "severity": 3, "en": "Falling apart or obstructs use (3)", "tr": "Dağılıyor veya kullanımı engelliyor (3)"},
            ],
        },
    },
    "clothing": {
        "id": "clothing",
        "en": "Clothing",
        "tr": "Giyim",
        "q4": {
            "id": "C1",
            "en": "Fabric and visible damage?",
            "tr": "Kumaş ve görünür hasar durumu?",
            "options": [
                {"value": "0", "severity": 0, "en": "No defect (0)", "tr": "Kusur yok (0)"},
                {"value": "1", "severity": 1, "en": "Minor fading or pilling (1)", "tr": "Hafif solma veya tüylenme (1)"},
                {"value": "2", "severity": 2, "en": "Marked wear, wearable (2)", "tr": "Belirgin yıpranma, giyilebilir (2)"},
                {"value": "3", "severity": 3, "en": "Major tear or unusable (3)", "tr": "Büyük yırtık veya kullanılamaz (3)"},
            ],
        },
        "q5": {
            "id": "C2",
            "en": "Seams, buttons and zipper (if applicable)?",
            "tr": "Dikişler, düğmeler ve fermuar (varsa)?",
            "options": [
                {"value": "0", "severity": 0, "en": "All working (0)", "tr": "Hepsi çalışıyor (0)"},
                {"value": "1", "severity": 1, "en": "Slight wear (1)", "tr": "Hafif yıpranma (1)"},
                {"value": "2", "severity": 2, "en": "Minor repair needed, wearable (2)", "tr": "Küçük onarım gerekli, giyilebilir (2)"},
                {"value": "3", "severity": 3, "en": "Essential closure unusable (3)", "tr": "Temel kapama bozuk (3)"},
                {"value": "N/A", "severity": None, "na": True, "en": "Not applicable (N/A)", "tr": "Uygulanamaz (N/A)"},
            ],
        },
    },
    "academic_supplies": {
        "id": "academic_supplies",
        "en": "Academic & Technical Supplies",
        "tr": "Akademik ve Teknik Malzemeler",
        "q4": {
            "id": "T1",
            "en": "Tools, settings or measurement function?",
            "tr": "Araçlar, ayarlar veya ölçüm işlevi?",
            "options": [
                {"value": "0", "severity": 0, "en": "Fully functional (0)", "tr": "Tam çalışır durumda (0)"},
                {"value": "1", "severity": 1, "en": "Surface wear only (1)", "tr": "Yalnızca yüzey aşınması (1)"},
                {"value": "2", "severity": 2, "en": "Noncritical defect (2)", "tr": "Kritik olmayan kusur (2)"},
                {"value": "3", "severity": 3, "en": "Critical accuracy or function problem (3)", "tr": "Kritik doğruluk veya işlev sorunu (3)"},
                {"value": "Pending", "severity": None, "pending": True, "en": "Not tested / Pending", "tr": "Test edilmedi / Beklemede"},
            ],
        },
        "q5": {
            "id": "T2",
            "en": "Past laboratory contact / contamination?",
            "tr": "Geçmiş laboratuvar teması / kontaminasyon?",
            "options": [
                {"value": "0", "severity": 0, "en": "No lab contact / verified unused (0)", "tr": "Lab teması yok / kullanılmamış (0)"},
                {"value": "PolicyReview", "severity": 1, "safetyOverride": "Safety Hold", "en": "Normal clean academic use (Policy review)", "tr": "Normal temiz akademik kullanım (Politika incelemesi)"},
                {"value": "Pending", "severity": None, "pending": True, "safetyOverride": "Safety Hold", "en": "Unknown (Safety Hold)", "tr": "Bilinmiyor (Güvenlik Bekletme)"},
                {"value": "Rejected", "severity": 3, "safetyOverride": "Rejected", "en": "Suspected chemical/biological contamination (Reject)", "tr": "Kimyasal/biyolojik bulaş şüphesi (Red)"},
            ],
        },
    },
    "home_dorm": {
        "id": "home_dorm",
        "en": "Home & Dorm Essentials",
        "tr": "Ev ve Yurt Eşyaları",
        "q4": {
            "id": "H1",
            "en": "Structural integrity (cracks, joints, stability)?",
            "tr": "Yapısal bütünlük (çatlak, bağlantı, denge)?",
            "options": [
                {"value": "0", "severity": 0, "en": "Sound (0)", "tr": "Sağlam (0)"},
                {"value": "1", "severity": 1, "en": "Minor wear (1)", "tr": "Hafif yıpranma (1)"},
                {"value": "2", "severity": 2, "en": "Marked wear, still usable (2)", "tr": "Belirgin yıpranma, kullanılabilir (2)"},
                {"value": "3", "severity": 3, "en": "Broken, unstable or unusable (3)", "tr": "Kırık, dengesiz veya kullanılamaz (3)"},
            ],
        },
        "q5": {
            "id": "H2",
            "en": "Moving parts / attachments (if applicable)?",
            "tr": "Hareketli parçalar / ekler (varsa)?",
            "options": [
                {"value": "0", "severity": 0, "en": "Fully functional (0)", "tr": "Tam çalışır (0)"},
                {"value": "1", "severity": 1, "en": "Minor wear (1)", "tr": "Hafif yıpranma (1)"},
                {"value": "2", "severity": 2, "en": "Nonessential issue (2)", "tr": "Kritik olmayan sorun (2)"},
                {"value": "3", "severity": 3, "en": "Essential part failed (3)", "tr": "Temel parça arızalı (3)"},
                {"value": "N/A", "severity": None, "na": True, "en": "Not applicable (N/A)", "tr": "Uygulanamaz (N/A)"},
            ],
        },
    },
    "hobbies_leisure": {
        "id": "hobbies_leisure",
        "en": "Hobbies & Leisure",
        "tr": "Hobi ve Eğlence",
        "q4": {
            "id": "L1",
            "en": "Are the parts and accessories complete?",
            "tr": "Parçalar ve aksesuarlar eksiksiz mi?",
            "options": [
                {"value": "0", "severity": 0, "en": "All essential parts complete and intact (0)", "tr": "Tüm temel parçalar tam ve sağlam (0)"},
                {"value": "1", "severity": 1, "en": "All complete, minor wear (1)", "tr": "Tam, hafif yıpranmış (1)"},
                {"value": "2", "severity": 2, "en": "Nonessential accessories missing, usable (2)", "tr": "Kritik olmayan parça eksik, kullanılabilir (2)"},
                {"value": "3", "severity": 3, "en": "Essential component missing (3)", "tr": "Temel parça eksik (3)"},
                {"value": "Pending", "severity": None, "pending": True, "en": "Unknown (Pending)", "tr": "Bilinmiyor (Beklemede)"},
            ],
        },
        "q5": {
            "id": "L2",
            "en": "Does the item perform its intended hobby/recreation function?",
            "tr": "Ürün amaçlanan hobi/eğlence işlevini yerine getiriyor mu?",
            "options": [
                {"value": "0", "severity": 0, "en": "Fully functional (0)", "tr": "Tam çalışır (0)"},
                {"value": "1", "severity": 1, "en": "Cosmetic wear only (1)", "tr": "Yalnızca kozmetik yıpranma (1)"},
                {"value": "2", "severity": 2, "en": "Non-core issue, still usable (2)", "tr": "Ana işlev dışı sorun, kullanılabilir (2)"},
                {"value": "3", "severity": 3, "en": "Unusable or major malfunction (3)", "tr": "Kullanılamaz veya büyük arıza (3)"},
                {"value": "Pending", "severity": None, "pending": True, "en": "Not tested / Pending", "tr": "Test edilmedi / Beklemede"},
            ],
        },
    },
}

SHARED_QUESTIONS = {
    "Q1": {
        "id": "Q1",
        "field": "physical_wear",
        "en": "What is the visible physical condition?",
        "tr": "Görünür fiziksel durum nedir?",
        "options": [
            {"value": "0", "severity": 0, "en": "None (0)", "tr": "Yok (0)"},
            {"value": "1", "severity": 1, "en": "Minor wear (1)", "tr": "Hafif yıpranma (1)"},
            {"value": "2", "severity": 2, "en": "Marked wear, usable (2)", "tr": "Belirgin yıpranma, kullanılabilir (2)"},
            {"value": "3", "severity": 3, "en": "Severe damage (3)", "tr": "Ciddi hasar (3)"},
        ],
    },
    "Q2": {
        "id": "Q2",
        "field": "core_function",
        "en": "Does the item perform its main intended function?",
        "tr": "Ürün temel kullanım amacını yerine getiriyor mu?",
        "options": [
            {"value": "0", "severity": 0, "en": "Yes, fully (0)", "tr": "Evet, tamamen (0)"},
            {"value": "2", "severity": 2, "en": "Non-core feature limited (2)", "tr": "Temel dışı özellik sınırlı (2)"},
            {"value": "3", "severity": 3, "en": "No (3)", "tr": "Hayır (3)"},
            {"value": "Pending", "severity": None, "pending": True, "en": "Not tested / unknown (Pending)", "tr": "Test edilmedi / bilinmiyor (Beklemede)"},
        ],
    },
    "Q3": {
        "id": "Q3",
        "field": "essential_parts",
        "en": "Are all parts essential for normal use present?",
        "tr": "Normal kullanım için gerekli tüm parçalar mevcut mu?",
        "options": [
            {"value": "0", "severity": 0, "en": "Yes (0)", "tr": "Evet (0)"},
            {"value": "2", "severity": 2, "en": "Nonessential accessory missing (2)", "tr": "Kritik olmayan aksesuar eksik (2)"},
            {"value": "3", "severity": 3, "en": "Essential component missing (3)", "tr": "Temel parça eksik (3)"},
            {"value": "Pending", "severity": None, "pending": True, "en": "Unknown (Pending)", "tr": "Bilinmiyor (Beklemede)"},
        ],
    },
}

CATEGORY_LABEL_TO_KEY = {
    "Elektronik": "electronics",
    "Kitaplar": "books",
    "Kitap": "books",
    "Giyim": "clothing",
    "Akademik ve Teknik Malzemeler": "academic_supplies",
    "Kırtasiye": "academic_supplies",
    "Ev ve Yurt Eşyaları": "home_dorm",
    "Yurt Eşyası": "home_dorm",
    "Mutfak": "home_dorm",
    "Hobi ve Eğlence": "hobbies_leisure",
}

GRADE_LABELS_TR = {
    "A": "A · Yeni gibi",
    "B": "B · İyi",
    "C": "C · Belirgin yıpranma",
    "D": "D · Ağır hasarlı / İnceleme gerekli",
    "Pending": "Beklemede",
}

SAFETY_LABELS_TR = {
    "Clear": "Temiz",
    "Safety Hold": "Güvenlik Bekletme",
    "Rejected": "Reddedildi",
}

PUBLICATION_LABELS_TR = {
    "Published": "Yayında",
    "Draft": "Taslak",
    "On Hold": "Beklemede",
    "Rejected": "Reddedildi",
}

VERIFICATION_LABELS_TR = {
    "Seller Reported": "Satıcı Beyanı",
    "Buyer Confirmed": "Alıcı Onayladı",
    "Disputed": "İtiraz Edildi",
}

PASSPORT_DISCLAIMER_TR = (
    "Satıcı beyanına dayalı durum/güvenlik bildirimidir; "
    "profesyonel veya laboratuvar sertifikasyonu değildir."
)

# Arayüz etiketleri: PASSPORT_LABELS["en"]["grade"]["A"] gibi kullanılır.
PASSPORT_LABELS = {
    "tr": {
        "grade": GRADE_LABELS_TR,
        "safety": SAFETY_LABELS_TR,
        "publication": PUBLICATION_LABELS_TR,
        "verification": VERIFICATION_LABELS_TR,
        "disclaimer": PASSPORT_DISCLAIMER_TR,
    },
    "en": {
        "grade": {
            "A": "A · Like new",
            "B": "B · Good",
            "C": "C · Marked wear",
            "D": "D · Heavily damaged / Needs review",
            "Pending": "Pending",
        },
        "safety": {
            "Clear": "Clear",
            "Safety Hold": "Safety hold",
            "Rejected": "Rejected",
        },
        "publication": {
            "Published": "Published",
            "Draft": "Draft",
            "On Hold": "On hold",
            "Rejected": "Rejected",
        },
        "verification": {
            "Seller Reported": "Seller reported",
            "Buyer Confirmed": "Buyer confirmed",
            "Disputed": "Disputed",
        },
        "disclaimer": (
            "This is a condition and safety statement reported by the seller; "
            "it is not a professional or laboratory certification."
        ),
    },
}


def resolve_category_key(category_name):
    if category_name in SURVEY_CATEGORIES:
        return category_name
    return CATEGORY_LABEL_TO_KEY.get(category_name, "electronics")


def get_category_questions(category_name):
    cat = SURVEY_CATEGORIES[resolve_category_key(category_name)]
    return [
        SHARED_QUESTIONS["Q1"],
        SHARED_QUESTIONS["Q2"],
        SHARED_QUESTIONS["Q3"],
        cat["q4"],
        cat["q5"],
    ]


def map_grade_to_legacy_condition(grade):
    if grade == "A":
        return "Yeni gibi"
    if grade == "B":
        return "İyi"
    if grade in ("C", "D"):
        return "Yıpranmış"
    return "İyi"


def map_publication_to_listing_status(publication_status):
    mapping = {
        "Published": "Aktif",
        "Draft": "Taslak",
        "On Hold": "Beklemede",
        "Rejected": "Reddedildi",
    }
    return mapping.get(publication_status, "Taslak")


def evaluate_listing(listing):
    category_key = resolve_category_key(listing.get("category"))
    cat = SURVEY_CATEGORIES[category_key]
    answers = listing.get("condition_answers") or {}
    safety = listing.get("safety_declaration") or {}
    reason_codes = []

    q5_id = cat["q5"]["id"]
    q5_answer = answers.get(q5_id)

    # 1. Independent safety evaluation (never overwritten by grade)
    listing_safety = "Clear"
    if safety.get("prohibitedOrContaminated") is True or q5_answer == "Rejected":
        listing_safety = "Rejected"
        reason_codes.append("SAFETY_REJECTED")
    elif (
        safety.get("hazardOrUnsure") is True
        or q5_answer == "Pending"
        or q5_answer == "PolicyReview"
    ):
        listing_safety = "Safety Hold"
        reason_codes.append("LAB_POLICY_REVIEW" if q5_answer == "PolicyReview" else "SAFETY_HOLD")

    # 2. Condition grading
    questions = [
        SHARED_QUESTIONS["Q1"],
        SHARED_QUESTIONS["Q2"],
        SHARED_QUESTIONS["Q3"],
        cat["q4"],
        cat["q5"],
    ]
    selected_options = []
    for question in questions:
        ans_val = answers.get(question["id"])
        for opt in question["options"]:
            if opt["value"] == ans_val:
                selected_options.append(opt)
                break

    photos = listing.get("photos") or []
    missing_core = (
        not listing.get("title")
        or not listing.get("brand")
        or not isinstance(photos, list)
        or len(photos) == 0
        or any(opt.get("pending") is True for opt in selected_options)
    )

    if missing_core:
        condition_grade = "Pending"
        reason_codes.append("CONDITION_PENDING")
    else:
        severities = [
            opt["severity"]
            for opt in selected_options
            if not opt.get("na") and isinstance(opt.get("severity"), (int, float))
        ]
        max_severity = max(severities) if severities else 0
        grade_map = {0: "A", 1: "B", 2: "C", 3: "D"}
        condition_grade = grade_map.get(max_severity, "A")
        if max_severity >= 2:
            reason_codes.append(f"SEVERITY_{max_severity}")

    # 3. Publication status
    if listing_safety == "Rejected":
        publication_status = "Rejected"
    elif listing_safety == "Safety Hold":
        publication_status = "On Hold"
    elif condition_grade == "Pending" or listing.get("seller_confirmed") is not True:
        publication_status = "Draft"
    elif condition_grade == "D":
        publication_status = "On Hold"
    else:
        publication_status = "Published"

    return {
        "condition_grade": condition_grade,
        "listing_safety": listing_safety,
        "publication_status": publication_status,
        "reason_codes": reason_codes,
    }


def parse_json_field(raw_value, default):
    if raw_value is None or raw_value == "":
        return default
    if isinstance(raw_value, (dict, list)):
        return raw_value
    try:
        return json.loads(raw_value)
    except (TypeError, ValueError):
        return default


def format_condition_answers(category_name, raw_answers, language="tr"):
    answers = parse_json_field(raw_answers, {})
    if not answers:
        return []
    questions = get_category_questions(category_name)
    formatted = []
    for question in questions:
        value = answers.get(question["id"])
        if value is None:
            continue
        label = value
        for opt in question["options"]:
            if opt["value"] == value:
                label = opt[language]
                break
        formatted.append(
            {
                "id": question["id"],
                "question": question[language],
                "answer": label,
            }
        )
    return formatted


def record_buyer_feedback_state(existing_history, feedback_type, note=""):
    if feedback_type not in ("Buyer Confirmed", "Disputed"):
        raise ValueError("Geçersiz doğrulama durumu.")

    prev_history = list(existing_history) if isinstance(existing_history, list) else []
    if feedback_type == "Disputed":
        next_history = prev_history + [
            {
                "note": note or "",
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            }
        ]
    else:
        next_history = prev_history

    return {
        "exchange_verification": feedback_type,
        "disputed_count": len(next_history),
        "dispute_history": next_history,
        "dispute_notes": note or None,
    }
