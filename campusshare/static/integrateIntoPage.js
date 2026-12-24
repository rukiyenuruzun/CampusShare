import {
  CATEGORIES,
  getCategoryQuestions,
  buildReusePassport,
  recordBuyerPostExchangeFeedback
} from "./campusshareEngine.js";

const { lang: pageLang, t } = window.CampusI18n;

const CATEGORY_LABEL_TO_KEY = {
  "Elektronik": "electronics",
  "Kitaplar": "books",
  "Kitap": "books",
  "Giyim": "clothing",
  "Akademik ve Teknik Malzemeler": "academic_supplies",
  "Kırtasiye": "academic_supplies",
  "Ev ve Yurt Eşyaları": "home_dorm",
  "Yurt Eşyası": "home_dorm",
  "Mutfak": "home_dorm",
  "Hobi ve Eğlence": "hobbies_leisure"
};

const GRADE_LABELS_TR = {
  A: "A · Yeni gibi",
  B: "B · İyi",
  C: "C · Kullanılabilir / Belirgin yıpranma",
  D: "D · Ağır hasarlı / İnceleme gerekli",
  Pending: "Beklemede (Eksik / Test edilmedi)"
};

const SAFETY_LABELS_TR = {
  Clear: "Temiz",
  "Safety Hold": "Güvenlik Bekletme",
  Rejected: "Reddedildi"
};

const PUBLICATION_LABELS_TR = {
  Published: "Yayında",
  Draft: "Taslak",
  "On Hold": "Beklemede",
  Rejected: "Reddedildi"
};

const VERIFICATION_LABELS_TR = {
  "Seller Reported": "Satıcı Beyanı",
  "Buyer Confirmed": "Alıcı Onayladı",
  Disputed: "İtiraz Edildi"
};

const GRADE_LABELS_EN = {
  A: "A · Like new",
  B: "B · Good",
  C: "C · Usable / Marked wear",
  D: "D · Heavily damaged / Needs review",
  Pending: "Pending (Incomplete / Not tested)"
};

const SAFETY_LABELS_EN = { Clear: "Clear", "Safety Hold": "Safety hold", Rejected: "Rejected" };
const PUBLICATION_LABELS_EN = { Published: "Published", Draft: "Draft", "On Hold": "On hold", Rejected: "Rejected" };

const GRADE_LABELS = pageLang === "en" ? GRADE_LABELS_EN : GRADE_LABELS_TR;
const SAFETY_LABELS = pageLang === "en" ? SAFETY_LABELS_EN : SAFETY_LABELS_TR;
const PUBLICATION_LABELS = pageLang === "en" ? PUBLICATION_LABELS_EN : PUBLICATION_LABELS_TR;

export function resolveCategoryKey(categoryValue) {
  if (!categoryValue) return "electronics";
  if (CATEGORIES[categoryValue]) return categoryValue;
  return CATEGORY_LABEL_TO_KEY[categoryValue] || "electronics";
}

// 1. Dynamically render questions when category changes in existing form
export function renderConditionQuestions(containerEl, categoryKey, lang = "tr") {
  const resolvedKey = resolveCategoryKey(categoryKey);
  const questions = getCategoryQuestions(resolvedKey);
  containerEl.innerHTML = questions
    .map(
      (q, index) => `
      <fieldset class="survey-question" data-qid="${q.id}">
        <legend><span class="survey-qid">${index + 1}. ${q.id}</span> ${q[lang]}</legend>
        <div class="survey-options">
          ${q.options
            .map(
              (opt, optIdx) => `
            <label class="survey-option">
              <input type="radio" name="survey_${q.id}" data-question-id="${q.id}" value="${opt.value}" ${optIdx === 0 ? "required" : ""} />
              <span>${opt[lang]}</span>
            </label>
          `
            )
            .join("")}
        </div>
      </fieldset>
    `
    )
    .join("");
}

// 2. Submit listing without re-entering shared product fields
export function handleListingSubmit(formData) {
  return buildReusePassport(formData);
}

// 3. Handle buyer confirmation or dispute after handover
export function handleBuyerReview(existingPassport, status, note) {
  return recordBuyerPostExchangeFeedback(existingPassport, status, note);
}

// 4. Render disputed count and latest verification on profile / passport summary
export function renderProfileDisputeSummary(passport, containerEl, lang = "tr") {
  const count = Number(passport.disputed_count || 0);
  const label = lang === "tr" ? "İtiraz (Disputed) Sayısı" : "Disputed Count";
  const verificationLabel = lang === "tr" ? "Son Doğrulama" : "Latest Verification";
  const verificationText =
    lang === "tr"
      ? VERIFICATION_LABELS_TR[passport.exchange_verification] || passport.exchange_verification
      : passport.exchange_verification;

  containerEl.innerHTML = `
    <div class="profile-verification-box">
      <p><strong>${verificationLabel}:</strong> <span class="verification-pill verification-${String(passport.exchange_verification || "Seller Reported").toLowerCase().replace(/\s+/g, "-")}">${verificationText}</span></p>
      <p><strong>${label}:</strong> <span class="dispute-count-pill ${count > 0 ? "has-disputes" : ""}" data-disputed-count>${count}</span></p>
    </div>
  `;
}

// Auto-wire CampusShare pages when loaded as an ES module
function initNewListingSurvey() {
  const form = document.querySelector("[data-listing-form]");
  const surveyContainer = document.querySelector("[data-condition-survey]");
  if (!form || !surveyContainer) return;

  const categorySelect = form.querySelector("[data-primary-category]") || form.querySelector("select[name='category']");
  const titleInput = form.querySelector("input[name='title']");
  const brandInput = form.querySelector("input[name='brand']");
  const imageInput = form.querySelector("[data-image-input]");
  const defectNotesInput = form.querySelector("textarea[name='defect_notes']");
  const prohibitedInput = form.querySelector("input[name='safety_prohibited']");
  const hazardInput = form.querySelector("input[name='safety_hazard']");
  const sellerConfirmedInput = form.querySelector("input[name='seller_confirmed']");
  const passportPayloadInput = form.querySelector("input[name='passport_payload']");
  const answersJsonInput = form.querySelector("input[name='condition_answers_json']");
  const legacyGradeInput = form.querySelector("input[name='condition_grade']");

  const previewGradeEl = document.querySelector("[data-preview-grade]");
  const previewSafetyEl = document.querySelector("[data-preview-safety]");
  const previewStatusEl = document.querySelector("[data-preview-status]");
  const previewHintEl = document.querySelector("[data-preview-hint]");

  function collectAnswers() {
    const answers = {};
    surveyContainer.querySelectorAll("input[type='radio']:checked").forEach((input) => {
      answers[input.dataset.questionId] = input.value;
    });
    return answers;
  }

  function mapGradeToLegacy(grade) {
    if (grade === "A") return "Yeni gibi";
    if (grade === "B") return "İyi";
    if (grade === "C" || grade === "D") return "Yıpranmış";
    return "İyi";
  }

  function buildFormListingData() {
    const categoryKey = resolveCategoryKey(categorySelect.value);
    const hasPhoto = imageInput && imageInput.files && imageInput.files.length > 0;
    const selectedModes = [...form.querySelectorAll("input[name='exchange_modes']:checked")].map((i) => i.value);
    return {
      product_id: "draft",
      title: titleInput ? titleInput.value.trim() : "",
      brand: brandInput ? brandInput.value.trim() : "",
      category: categoryKey,
      photos: hasPhoto ? Array.from(imageInput.files).map((file) => file.name) : [],
      sharing_mode: selectedModes.join(", ") || "Ücretsiz",
      condition_answers: collectAnswers(),
      defect_notes: defectNotesInput ? defectNotesInput.value.trim() : "",
      safety_declaration: {
        prohibitedOrContaminated: Boolean(prohibitedInput && prohibitedInput.checked),
        hazardOrUnsure: Boolean(hazardInput && hazardInput.checked)
      },
      seller_confirmed: Boolean(sellerConfirmedInput && sellerConfirmedInput.checked)
    };
  }

  function updatePreview() {
    const listingData = buildFormListingData();
    const passport = handleListingSubmit(listingData);

    if (previewGradeEl) {
      previewGradeEl.textContent = GRADE_LABELS[passport.condition_grade] || passport.condition_grade;
      previewGradeEl.dataset.grade = passport.condition_grade;
    }
    if (previewSafetyEl) {
      previewSafetyEl.textContent = SAFETY_LABELS[passport.listing_safety] || passport.listing_safety;
      previewSafetyEl.dataset.safety = passport.listing_safety;
    }
    if (previewStatusEl) {
      previewStatusEl.textContent = PUBLICATION_LABELS[passport.publication_status] || passport.publication_status;
      previewStatusEl.dataset.status = passport.publication_status;
    }
    if (previewHintEl) {
      const hints = [];
      if (!listingData.photos.length) hints.push(t("Durum notunun kesinleşmesi için fotoğraf ekleyin."));
      if (!listingData.brand) hints.push(t("Marka alanını doldurun."));
      if (!listingData.seller_confirmed) hints.push(t("Yayınlamak için satıcı beyan onayını işaretleyin."));
      if (passport.listing_safety === "Safety Hold") hints.push(t("Güvenlik incelemesi nedeniyle ilan beklemede kaydedilecek."));
      if (passport.listing_safety === "Rejected") hints.push(t("Güvenlik ihlali / kontaminasyon şüphesi nedeniyle ilan reddedilecek."));
      if (passport.condition_grade === "D") hints.push(t("D notlu ürünler doğrudan yayınlanmaz, inceleme için bekletilir."));
      previewHintEl.textContent = hints.length ? hints.join(" ") : t("İlan yayınlanmaya hazır.");
    }

    if (passportPayloadInput) {
      passportPayloadInput.value = JSON.stringify(passport);
    }
    if (answersJsonInput) {
      answersJsonInput.value = JSON.stringify(listingData.condition_answers);
    }
    if (legacyGradeInput) {
      legacyGradeInput.value = mapGradeToLegacy(passport.condition_grade);
    }
  }

  function renderForCurrentCategory() {
    renderConditionQuestions(surveyContainer, categorySelect.value, pageLang);
    updatePreview();
  }

  categorySelect.addEventListener("change", renderForCurrentCategory);
  document.addEventListener("campusshare:category-change", renderForCurrentCategory);
  form.querySelectorAll("input[name='categories']").forEach((input) => {
    input.addEventListener("change", () => {
      const selected = form.querySelector("input[name='categories']:checked");
      if (selected) categorySelect.value = selected.value;
      renderForCurrentCategory();
    });
  });
  surveyContainer.addEventListener("change", updatePreview);
  [titleInput, brandInput, defectNotesInput].filter(Boolean).forEach((el) => {
    el.addEventListener("input", updatePreview);
  });
  [imageInput, prohibitedInput, hazardInput, sellerConfirmedInput].filter(Boolean).forEach((el) => {
    el.addEventListener("change", updatePreview);
  });

  form.addEventListener("submit", () => {
    updatePreview();
  });

  renderForCurrentCategory();

  // Form hatayla geri döndüyse önceki anket yanıtları yeniden işaretlenir.
  const savedAnswers = JSON.parse(surveyContainer.dataset.answers || "{}");
  surveyContainer.querySelectorAll("input[type='radio']").forEach((input) => {
    if (savedAnswers[input.dataset.questionId] === input.value) input.checked = true;
  });
  updatePreview();
}

function initProfileDisputeSummaries() {
  document.querySelectorAll("[data-profile-dispute-summary]").forEach((el) => {
    const passport = {
      exchange_verification: el.dataset.exchangeVerification || "Seller Reported",
      disputed_count: Number(el.dataset.disputedCount || 0)
    };
    renderProfileDisputeSummary(passport, el, pageLang);
  });
}

function initBuyerVerificationPreview() {
  const feedbackForm = document.querySelector("[data-buyer-verification-form]");
  if (!feedbackForm) return;
  const statusInputs = feedbackForm.querySelectorAll("input[name='feedback_type']");
  const noteField = feedbackForm.querySelector("textarea[name='dispute_note']");
  const noteLabel = feedbackForm.querySelector("[data-dispute-note-label]");

  function syncNoteRequirement() {
    const selected = feedbackForm.querySelector("input[name='feedback_type']:checked")?.value;
    const isDisputed = selected === "Disputed";
    if (noteField) noteField.required = isDisputed;
    if (noteLabel) {
      noteLabel.textContent = isDisputed
        ? t("İtiraz açıklaması (zorunlu)")
        : t("Teslim sonrası not (isteğe bağlı)");
    }
  }

  statusInputs.forEach((input) => input.addEventListener("change", syncNoteRequirement));
  syncNoteRequirement();
}

document.addEventListener("DOMContentLoaded", () => {
  initNewListingSurvey();
  initProfileDisputeSummaries();
  initBuyerVerificationPreview();
});
