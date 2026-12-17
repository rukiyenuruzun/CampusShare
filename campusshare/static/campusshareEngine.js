export const CATEGORIES = {
  electronics: {
    id: "electronics",
    en: "Electronics",
    tr: "Elektronik",
    q4: {
      id: "E1",
      en: "Screen, keys, ports or connections: any issue?",
      tr: "Ekran, tuşlar, portlar veya bağlantılar: herhangi bir sorun var mı?",
      options: [
        { value: "0", severity: 0, en: "None (0)", tr: "Yok (0)" },
        { value: "1", severity: 1, en: "Cosmetic only (1)", tr: "Yalnızca kozmetik (1)" },
        { value: "2", severity: 2, en: "Non-core fault (2)", tr: "Ana işlev dışı arıza (2)" },
        { value: "3", severity: 3, en: "Main function fault (3)", tr: "Ana işlev arızası (3)" }
      ]
    },
    q5: {
      id: "E2",
      en: "Battery / power operation?",
      tr: "Batarya / güç çalışması nasıl?",
      options: [
        { value: "0", severity: 0, en: "Normal (0)", tr: "Normal (0)" },
        { value: "1", severity: 1, en: "Moderate battery wear (1)", tr: "Orta düzey batarya yıpranması (1)" },
        { value: "2", severity: 2, en: "Limited but usable (2)", tr: "Sınırlı ama kullanılabilir (2)" },
        { value: "3", severity: 3, en: "Does not power on (3)", tr: "Açılmıyor (3)" },
        { value: "Pending", severity: null, pending: true, en: "Not tested / Pending", tr: "Test edilmedi / Beklemede" }
      ]
    }
  },
  books: {
    id: "books",
    en: "Books",
    tr: "Kitaplar",
    q4: {
      id: "B1",
      en: "Pages and printed content?",
      tr: "Sayfalar ve basılı içerik durumu?",
      options: [
        { value: "0", severity: 0, en: "Complete, clear (0)", tr: "Eksiksiz, net (0)" },
        { value: "1", severity: 1, en: "Few annotations (1)", tr: "Az sayıda not (1)" },
        { value: "2", severity: 2, en: "Many annotations, readable (2)", tr: "Çok not var, okunabilir (2)" },
        { value: "3", severity: 3, en: "Missing or illegible essential pages (3)", tr: "Temel sayfalar eksik veya okunaksız (3)" }
      ]
    },
    q5: {
      id: "B2",
      en: "Cover and binding?",
      tr: "Kapak ve cilt durumu?",
      options: [
        { value: "0", severity: 0, en: "Intact (0)", tr: "Sağlam (0)" },
        { value: "1", severity: 1, en: "Slight wear (1)", tr: "Hafif yıpranma (1)" },
        { value: "2", severity: 2, en: "Marked wear, holds together (2)", tr: "Belirgin yıpranma, dağılmıyor (2)" },
        { value: "3", severity: 3, en: "Falling apart or obstructs use (3)", tr: "Dağılıyor veya kullanımı engelliyor (3)" }
      ]
    }
  },
  clothing: {
    id: "clothing",
    en: "Clothing",
    tr: "Giyim",
    q4: {
      id: "C1",
      en: "Fabric and visible damage?",
      tr: "Kumaş ve görünür hasar durumu?",
      options: [
        { value: "0", severity: 0, en: "No defect (0)", tr: "Kusur yok (0)" },
        { value: "1", severity: 1, en: "Minor fading or pilling (1)", tr: "Hafif solma veya tüylenme (1)" },
        { value: "2", severity: 2, en: "Marked wear, wearable (2)", tr: "Belirgin yıpranma, giyilebilir (2)" },
        { value: "3", severity: 3, en: "Major tear or unusable (3)", tr: "Büyük yırtık veya kullanılamaz (3)" }
      ]
    },
    q5: {
      id: "C2",
      en: "Seams, buttons and zipper (if applicable)?",
      tr: "Dikişler, düğmeler ve fermuar (varsa)?",
      options: [
        { value: "0", severity: 0, en: "All working (0)", tr: "Hepsi çalışıyor (0)" },
        { value: "1", severity: 1, en: "Slight wear (1)", tr: "Hafif yıpranma (1)" },
        { value: "2", severity: 2, en: "Minor repair needed, wearable (2)", tr: "Küçük onarım gerekli, giyilebilir (2)" },
        { value: "3", severity: 3, en: "Essential closure unusable (3)", tr: "Temel kapama bozuk (3)" },
        { value: "N/A", severity: null, na: true, en: "Not applicable (N/A)", tr: "Uygulanamaz (N/A)" }
      ]
    }
  },
  academic_supplies: {
    id: "academic_supplies",
    en: "Academic & Technical Supplies",
    tr: "Akademik ve Teknik Malzemeler",
    q4: {
      id: "T1",
      en: "Tools, settings or measurement function?",
      tr: "Araçlar, ayarlar veya ölçüm işlevi?",
      options: [
        { value: "0", severity: 0, en: "Fully functional (0)", tr: "Tam çalışır durumda (0)" },
        { value: "1", severity: 1, en: "Surface wear only (1)", tr: "Yalnızca yüzey aşınması (1)" },
        { value: "2", severity: 2, en: "Noncritical defect (2)", tr: "Kritik olmayan kusur (2)" },
        { value: "3", severity: 3, en: "Critical accuracy or function problem (3)", tr: "Kritik doğruluk veya işlev sorunu (3)" },
        { value: "Pending", severity: null, pending: true, en: "Not tested / Pending", tr: "Test edilmedi / Beklemede" }
      ]
    },
    q5: {
      id: "T2",
      en: "Past laboratory contact / contamination?",
      tr: "Geçmiş laboratuvar teması / kontaminasyon?",
      options: [
        { value: "0", severity: 0, en: "No lab contact / verified unused (0)", tr: "Lab teması yok / kullanılmamış (0)" },
        { value: "PolicyReview", severity: 1, safetyOverride: "Safety Hold", en: "Normal clean academic use (Policy review)", tr: "Normal temiz akademik kullanım (Politika incelemesi)" },
        { value: "Pending", severity: null, pending: true, safetyOverride: "Safety Hold", en: "Unknown (Safety Hold)", tr: "Bilinmiyor (Güvenlik Bekletme)" },
        { value: "Rejected", severity: 3, safetyOverride: "Rejected", en: "Suspected chemical/biological contamination (Reject)", tr: "Kimyasal/biyolojik bulaş şüphesi (Red)" }
      ]
    }
  },
  home_dorm: {
    id: "home_dorm",
    en: "Home & Dorm Essentials",
    tr: "Ev ve Yurt Eşyaları",
    q4: {
      id: "H1",
      en: "Structural integrity (cracks, joints, stability)?",
      tr: "Yapısal bütünlük (çatlak, bağlantı, denge)?",
      options: [
        { value: "0", severity: 0, en: "Sound (0)", tr: "Sağlam (0)" },
        { value: "1", severity: 1, en: "Minor wear (1)", tr: "Hafif yıpranma (1)" },
        { value: "2", severity: 2, en: "Marked wear, still usable (2)", tr: "Belirgin yıpranma, kullanılabilir (2)" },
        { value: "3", severity: 3, en: "Broken, unstable or unusable (3)", tr: "Kırık, dengesiz veya kullanılamaz (3)" }
      ]
    },
    q5: {
      id: "H2",
      en: "Moving parts / attachments (if applicable)?",
      tr: "Hareketli parçalar / ekler (varsa)?",
      options: [
        { value: "0", severity: 0, en: "Fully functional (0)", tr: "Tam çalışır (0)" },
        { value: "1", severity: 1, en: "Minor wear (1)", tr: "Hafif yıpranma (1)" },
        { value: "2", severity: 2, en: "Nonessential issue (2)", tr: "Kritik olmayan sorun (2)" },
        { value: "3", severity: 3, en: "Essential part failed (3)", tr: "Temel parça arızalı (3)" },
        { value: "N/A", severity: null, na: true, en: "Not applicable (N/A)", tr: "Uygulanamaz (N/A)" }
      ]
    }
  },
  hobbies_leisure: {
    id: "hobbies_leisure",
    en: "Hobbies & Leisure",
    tr: "Hobi ve Eğlence",
    q4: {
      id: "L1",
      en: "Are the parts and accessories complete?",
      tr: "Parçalar ve aksesuarlar eksiksiz mi?",
      options: [
        { value: "0", severity: 0, en: "All essential parts complete and intact (0)", tr: "Tüm temel parçalar tam ve sağlam (0)" },
        { value: "1", severity: 1, en: "All complete, minor wear (1)", tr: "Tam, hafif yıpranmış (1)" },
        { value: "2", severity: 2, en: "Nonessential accessories missing, usable (2)", tr: "Kritik olmayan parça eksik, kullanılabilir (2)" },
        { value: "3", severity: 3, en: "Essential component missing (3)", tr: "Temel parça eksik (3)" },
        { value: "Pending", severity: null, pending: true, en: "Unknown (Pending)", tr: "Bilinmiyor (Beklemede)" }
      ]
    },
    q5: {
      id: "L2",
      en: "Does the item perform its intended hobby/recreation function?",
      tr: "Ürün amaçlanan hobi/eğlence işlevini yerine getiriyor mu?",
      options: [
        { value: "0", severity: 0, en: "Fully functional (0)", tr: "Tam çalışır (0)" },
        { value: "1", severity: 1, en: "Cosmetic wear only (1)", tr: "Yalnızca kozmetik yıpranma (1)" },
        { value: "2", severity: 2, en: "Non-core issue, still usable (2)", tr: "Ana işlev dışı sorun, kullanılabilir (2)" },
        { value: "3", severity: 3, en: "Unusable or major malfunction (3)", tr: "Kullanılamaz veya büyük arıza (3)" },
        { value: "Pending", severity: null, pending: true, en: "Not tested / Pending", tr: "Test edilmedi / Beklemede" }
      ]
    }
  }
};

export const SHARED_QUESTIONS = {
  Q1: {
    id: "Q1",
    field: "physical_wear",
    en: "What is the visible physical condition?",
    tr: "Görünür fiziksel durum nedir?",
    options: [
      { value: "0", severity: 0, en: "None (0)", tr: "Yok (0)" },
      { value: "1", severity: 1, en: "Minor wear (1)", tr: "Hafif yıpranma (1)" },
      { value: "2", severity: 2, en: "Marked wear, usable (2)", tr: "Belirgin yıpranma, kullanılabilir (2)" },
      { value: "3", severity: 3, en: "Severe damage (3)", tr: "Ciddi hasar (3)" }
    ]
  },
  Q2: {
    id: "Q2",
    field: "core_function",
    en: "Does the item perform its main intended function?",
    tr: "Ürün temel kullanım amacını yerine getiriyor mu?",
    options: [
      { value: "0", severity: 0, en: "Yes, fully (0)", tr: "Evet, tamamen (0)" },
      { value: "2", severity: 2, en: "Non-core feature limited (2)", tr: "Temel dışı özellik sınırlı (2)" },
      { value: "3", severity: 3, en: "No (3)", tr: "Hayır (3)" },
      { value: "Pending", severity: null, pending: true, en: "Not tested / unknown (Pending)", tr: "Test edilmedi / bilinmiyor (Beklemede)" }
    ]
  },
  Q3: {
    id: "Q3",
    field: "essential_parts",
    en: "Are all parts essential for normal use present?",
    tr: "Normal kullanım için gerekli tüm parçalar mevcut mu?",
    options: [
      { value: "0", severity: 0, en: "Yes (0)", tr: "Evet (0)" },
      { value: "2", severity: 2, en: "Nonessential accessory missing (2)", tr: "Kritik olmayan aksesuar eksik (2)" },
      { value: "3", severity: 3, en: "Essential component missing (3)", tr: "Temel parça eksik (3)" },
      { value: "Pending", severity: null, pending: true, en: "Unknown (Pending)", tr: "Bilinmiyor (Beklemede)" }
    ]
  }
};

export function getCategoryQuestions(categoryKey) {
  const cat = CATEGORIES[categoryKey];
  if (!cat) throw new Error(`Unsupported category: ${categoryKey}`);
  return [SHARED_QUESTIONS.Q1, SHARED_QUESTIONS.Q2, SHARED_QUESTIONS.Q3, cat.q4, cat.q5];
}

export function evaluateListing(listing) {
  const cat = CATEGORIES[listing.category];
  if (!cat) throw new Error(`Unsupported category: ${listing.category}`);

  const answers = listing.condition_answers || {};
  const safety = listing.safety_declaration || {};
  const reasonCodes = [];

  // 1. Independent safety evaluation (never overwritten by grade)
  let listingSafety = "Clear";
  if (safety.prohibitedOrContaminated === true || answers[cat.q5.id] === "Rejected") {
    listingSafety = "Rejected";
    reasonCodes.push("SAFETY_REJECTED");
  } else if (
    safety.hazardOrUnsure === true ||
    answers[cat.q5.id] === "Pending" ||
    answers[cat.q5.id] === "PolicyReview"
  ) {
    listingSafety = "Safety Hold";
    reasonCodes.push(answers[cat.q5.id] === "PolicyReview" ? "LAB_POLICY_REVIEW" : "SAFETY_HOLD");
  }

  // 2. Condition grading (N/A excluded; Pending if mandatory core info unknown/untested)
  const selectedOptions = [
    SHARED_QUESTIONS.Q1.options.find(o => o.value === answers.Q1),
    SHARED_QUESTIONS.Q2.options.find(o => o.value === answers.Q2),
    SHARED_QUESTIONS.Q3.options.find(o => o.value === answers.Q3),
    cat.q4.options.find(o => o.value === answers[cat.q4.id]),
    cat.q5.options.find(o => o.value === answers[cat.q5.id])
  ].filter(Boolean);

  const missingCore =
    !listing.title ||
    !listing.brand ||
    !Array.isArray(listing.photos) ||
    listing.photos.length === 0 ||
    selectedOptions.some(opt => opt.pending === true);

  let conditionGrade = "A";
  if (missingCore) {
    conditionGrade = "Pending";
    reasonCodes.push("CONDITION_PENDING");
  } else {
    const numericSeverities = selectedOptions
      .filter(opt => !opt.na && typeof opt.severity === "number")
      .map(opt => opt.severity);
    const maxSeverity = numericSeverities.length ? Math.max(...numericSeverities) : 0;
    const gradeMap = { 0: "A", 1: "B", 2: "C", 3: "D" };
    conditionGrade = gradeMap[maxSeverity] || "A";
    if (maxSeverity >= 2) reasonCodes.push(`SEVERITY_${maxSeverity}`);
  }

  // 3. Publication status
  let publicationStatus = "Draft";
  if (listingSafety === "Rejected") {
    publicationStatus = "Rejected";
  } else if (listingSafety === "Safety Hold") {
    publicationStatus = "On Hold";
  } else if (conditionGrade === "Pending" || listing.seller_confirmed !== true) {
    publicationStatus = "Draft";
  } else if (conditionGrade === "D") {
    publicationStatus = "On Hold";
  } else {
    publicationStatus = "Published";
  }

  return {
    condition_grade: conditionGrade,
    listing_safety: listingSafety,
    publication_status: publicationStatus,
    reason_codes: reasonCodes
  };
}

export function buildReusePassport(listing) {
  const evaluation = evaluateListing(listing);
  const existingDisputes = Array.isArray(listing.dispute_history)
    ? listing.dispute_history.length
    : Number(listing.disputed_count || 0);

  return {
    product_id: listing.product_id,
    title: listing.title,
    category: listing.category,
    subcategory: listing.subcategory || null,
    product_type: listing.product_type || null,
    brand: listing.brand,
    model: listing.model || null,
    color: listing.color || null,
    attributes: listing.attributes || {},
    photos: listing.photos || [],
    listed_at: listing.listed_at || new Date().toISOString(),
    sharing_mode: listing.sharing_mode || "sell",
    age_or_usage: listing.age_or_usage || null,
    material_identity: listing.material_identity || null,
    condition_answers: listing.condition_answers || {},
    defect_notes: listing.defect_notes || "",
    condition_grade: evaluation.condition_grade,
    condition_source: "Seller Reported",
    listing_safety: evaluation.listing_safety,
    publication_status: evaluation.publication_status,
    reason_codes: evaluation.reason_codes,
    exchange_count: Number(listing.exchange_count || 0),
    exchange_verification: listing.exchange_verification || "Seller Reported",
    disputed_count: existingDisputes,
    dispute_history: Array.isArray(listing.dispute_history) ? listing.dispute_history : [],
    dispute_notes: listing.dispute_notes || null,
    disclaimer: "Satıcı beyanına dayalı durum/güvenlik bildirimidir; profesyonel veya laboratuvar sertifikasyonu değildir."
  };
}

export function recordBuyerPostExchangeFeedback(passport, feedbackType, note = "") {
  if (!["Buyer Confirmed", "Disputed"].includes(feedbackType)) {
    throw new Error("Invalid post-exchange verification status.");
  }

  const prevHistory = Array.isArray(passport.dispute_history) ? passport.dispute_history : [];
  const nextHistory =
    feedbackType === "Disputed"
      ? [
          ...prevHistory,
          {
            note: note || "",
            recorded_at: new Date().toISOString()
          }
        ]
      : prevHistory;

  // Preserves original condition_grade and condition_source ("Seller Reported")
  return {
    ...passport,
    exchange_verification: feedbackType,
    disputed_count: nextHistory.length,
    dispute_history: nextHistory,
    dispute_notes: note || passport.dispute_notes,
    updated_at: new Date().toISOString()
  };
}
