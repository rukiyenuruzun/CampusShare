const { t, locale } = window.CampusI18n;

const requestDialog = document.querySelector("#request-dialog");

if (requestDialog) {
  const form = requestDialog.querySelector("[data-request-flow]");
  const steps = [...form.querySelectorAll("[data-step]")];
  const progressItems = [...form.querySelectorAll("[data-progress]")];
  const durationField = form.querySelector("[data-duration-field]");
  const durationSelect = durationField.querySelector("select");
  const noteField = form.querySelector("textarea[name='note']");
  const dateField = form.querySelector("[data-handover-date]");

  function showStep(stepNumber) {
    steps.forEach((step) => step.classList.toggle("active", step.dataset.step === String(stepNumber)));
    progressItems.forEach((item) => item.classList.toggle("active", item.dataset.progress === String(stepNumber)));
  }

  function updateDuration() {
    const requestType = form.querySelector("input[name='request_type']:checked")?.value;
    const isBorrowed = requestType === "Ödünç";
    durationField.hidden = !isBorrowed;
    durationSelect.required = isBorrowed;
  }

  document.querySelector("[data-open-request]").addEventListener("click", () => {
    showStep(1);
    requestDialog.showModal();
  });
  requestDialog.querySelector("[data-close-request]").addEventListener("click", () => requestDialog.close());
  requestDialog.addEventListener("click", (event) => {
    if (event.target === requestDialog) requestDialog.close();
  });
  form.querySelector("[data-next-step]").addEventListener("click", () => showStep(2));
  form.querySelector("[data-previous-step]").addEventListener("click", () => showStep(1));
  form.querySelectorAll("input[name='request_type']").forEach((input) => input.addEventListener("change", updateDuration));
  form.querySelectorAll("[data-quick-notes] button").forEach((button) => {
    button.addEventListener("click", () => {
      noteField.value = noteField.value ? `${noteField.value} ${button.textContent}.` : `${button.textContent}.`;
      noteField.focus();
    });
  });

  dateField.min = new Date().toISOString().split("T")[0];
  updateDuration();
}

const listingForm = document.querySelector("[data-listing-form]");

if (listingForm) {
  const modeInputs = [...listingForm.querySelectorAll("input[name='exchange_modes']")];
  const nonSaleInputs = modeInputs.filter((input) => input.value !== "Satış");
  const saleInput = listingForm.querySelector("[data-sale-mode]");
  const selectAllInput = listingForm.querySelector("[data-select-all-modes]");
  const pricePanel = listingForm.querySelector("[data-price-panel]");
  const priceInput = listingForm.querySelector("[data-price-input]");
  const priceLimitHint = listingForm.querySelector("[data-price-limit-hint]");
  const categoryInput = listingForm.querySelector("[data-primary-category]");
  const categoryCheckboxes = [...listingForm.querySelectorAll("input[name='categories']")];
  const priceLimits = JSON.parse(pricePanel.dataset.priceLimits || "{}");
  const imageInput = listingForm.querySelector("[data-image-input]");
  const imagePreviews = listingForm.querySelector("[data-image-previews]");
  const imagePlaceholder = listingForm.querySelector("[data-image-placeholder]");
  const addPhotoButton = listingForm.querySelector("[data-add-photo]");
  let previewObjectUrls = [];
  let selectedFiles = [];

  function updatePricePanel() {
    const saleSelected = saleInput.checked;
    pricePanel.hidden = !saleSelected;
    priceInput.required = saleSelected;
    if (!saleSelected) priceInput.value = "";
  }

  function updatePriceLimits() {
    const limits = priceLimits[categoryInput.value];
    if (!limits) {
      priceInput.removeAttribute("max");
      priceLimitHint.textContent = t("Bu kategori için fiyat ekip kontrolüne gönderilir.");
      return;
    }
    priceInput.min = String(limits.minimum);
    priceInput.max = String(limits.maximum);
    priceLimitHint.textContent = t("Bu kategoride izin verilen pilot fiyat aralığı {min}–{max} TL.", {
      min: limits.minimum.toLocaleString(locale),
      max: limits.maximum.toLocaleString(locale)
    });
  }

  function syncPrimaryCategory() {
    const selected = categoryCheckboxes.find((input) => input.checked);
    if (selected) categoryInput.value = selected.value;
    updatePriceLimits();
    document.dispatchEvent(new Event("campusshare:category-change"));
  }

  function updateSelectAllState() {
    selectAllInput.checked = nonSaleInputs.every((input) => input.checked);
    selectAllInput.indeterminate = !selectAllInput.checked && nonSaleInputs.some((input) => input.checked);
  }

  selectAllInput.addEventListener("change", () => {
    nonSaleInputs.forEach((input) => {
      input.checked = selectAllInput.checked;
    });
    updateSelectAllState();
  });
  nonSaleInputs.forEach((input) => input.addEventListener("change", updateSelectAllState));
  saleInput.addEventListener("change", updatePricePanel);
  categoryCheckboxes.forEach((input) => input.addEventListener("change", syncPrimaryCategory));
  addPhotoButton.addEventListener("click", (event) => {
    event.preventDefault();
    event.stopPropagation();
    imageInput.click();
  });
  imageInput.addEventListener("change", () => {
    const incomingFiles = Array.from(imageInput.files);
    const mergedFiles = [...selectedFiles, ...incomingFiles].filter((file, index, files) =>
      files.findIndex((item) => item.name === file.name && item.size === file.size && item.lastModified === file.lastModified) === index
    );
    previewObjectUrls.forEach((url) => URL.revokeObjectURL(url));
    previewObjectUrls = [];
    imagePreviews.replaceChildren();
    if (!mergedFiles.length) {
      imagePreviews.hidden = true;
      imagePlaceholder.hidden = false;
      addPhotoButton.hidden = false;
      return;
    }
    if (mergedFiles.length > 5) {
      window.alert(t("En fazla 5 fotoğraf ekleyebilirsin."));
      imageInput.value = "";
      return;
    }
    if (mergedFiles.some((file) => file.size > 4 * 1024 * 1024)) {
      window.alert(t("Her fotoğraf en fazla 4 MB olabilir."));
      imageInput.value = "";
      return;
    }
    selectedFiles = mergedFiles;
    const transfer = new DataTransfer();
    selectedFiles.forEach((file, index) => {
      transfer.items.add(file);
      const objectUrl = URL.createObjectURL(file);
      previewObjectUrls.push(objectUrl);
      const preview = document.createElement("div");
      preview.className = "photo-preview-item";
      preview.innerHTML = `<img src="${objectUrl}" alt="${t("Seçilen ürün fotoğrafı {n}", { n: index + 1 })}"><button type="button" aria-label="${t("Fotoğrafı kaldır")}">×</button>`;
      preview.querySelector("button").addEventListener("click", (event) => {
        event.preventDefault();
        event.stopPropagation();
        selectedFiles = selectedFiles.filter((_item, itemIndex) => itemIndex !== index);
        const nextTransfer = new DataTransfer();
        selectedFiles.forEach((file) => nextTransfer.items.add(file));
        imageInput.files = nextTransfer.files;
        selectedFiles = [];
        imageInput.dispatchEvent(new Event("change"));
      });
      imagePreviews.append(preview);
    });
    imageInput.files = transfer.files;
    imagePreviews.hidden = false;
    imagePlaceholder.hidden = true;
    addPhotoButton.hidden = selectedFiles.length >= 5;
  });
  listingForm.addEventListener("submit", (event) => {
    if (!modeInputs.some((input) => input.checked)) {
      event.preventDefault();
      modeInputs[0].focus();
      window.alert(t("En az bir paylaşım seçeneği belirleyin."));
    }
  });

  updateSelectAllState();
  updatePricePanel();
  updatePriceLimits();
}

const imageLightbox = document.querySelector("[data-image-lightbox]");

if (imageLightbox) {
  const lightboxPreview = imageLightbox.querySelector("[data-lightbox-preview]");
  const lightboxCaption = imageLightbox.querySelector("[data-lightbox-caption]");
  const closeButton = imageLightbox.querySelector("[data-lightbox-close]");
  let sourceImage;

  function openImageLightbox(image) {
    sourceImage = image;
    lightboxPreview.src = image.currentSrc || image.src;
    lightboxPreview.alt = image.alt;
    lightboxCaption.textContent = image.alt;
    imageLightbox.showModal();
    closeButton.focus();
  }

  function closeImageLightbox() {
    imageLightbox.close();
    sourceImage?.focus();
  }

  document.querySelectorAll("[data-lightbox-image]").forEach((image) => {
    image.setAttribute("role", "button");
    image.setAttribute("aria-label", t("{title} fotoğrafını büyüt", { title: image.alt }));
    image.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();
      openImageLightbox(image);
    });
    image.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        event.stopPropagation();
        openImageLightbox(image);
      }
    });
  });

  closeButton.addEventListener("click", closeImageLightbox);
  imageLightbox.addEventListener("click", (event) => {
    if (event.target === imageLightbox) closeImageLightbox();
  });
}

document.querySelectorAll("form[data-confirm]").forEach((form) => {
  form.addEventListener("submit", (event) => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
});

const editForm = document.querySelector("[data-edit-form]");

if (editForm) {
  const saleMode = editForm.querySelector("input[value='Satış']");
  const editPrice = editForm.querySelector("[data-edit-price]");
  const updateEditPrice = () => {
    editPrice.hidden = !saleMode.checked;
    editPrice.querySelectorAll("input").forEach((input) => { input.disabled = !saleMode.checked; });
    editForm.elements.price.required = saleMode.checked;
  };
  saleMode.addEventListener("change", updateEditPrice);
  updateEditPrice();
}
