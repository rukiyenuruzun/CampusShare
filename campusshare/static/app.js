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
  const imageInput = listingForm.querySelector("[data-image-input]");
  const imagePreview = listingForm.querySelector("[data-image-preview]");
  const imagePlaceholder = listingForm.querySelector("[data-image-placeholder]");
  let previewObjectUrl;

  function updatePricePanel() {
    const saleSelected = saleInput.checked;
    pricePanel.hidden = !saleSelected;
    priceInput.required = saleSelected;
    if (!saleSelected) priceInput.value = "";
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
  imageInput.addEventListener("change", () => {
    const file = imageInput.files[0];
    if (previewObjectUrl) {
      URL.revokeObjectURL(previewObjectUrl);
      previewObjectUrl = undefined;
    }
    if (!file) {
      imagePreview.hidden = true;
      imagePlaceholder.hidden = false;
      return;
    }
    if (file.size > 4 * 1024 * 1024) {
      window.alert("Fotoğraf en fazla 4 MB olabilir.");
      imageInput.value = "";
      imagePreview.hidden = true;
      imagePlaceholder.hidden = false;
      return;
    }
    previewObjectUrl = URL.createObjectURL(file);
    imagePreview.src = previewObjectUrl;
    imagePreview.hidden = false;
    imagePlaceholder.hidden = true;
  });
  listingForm.addEventListener("submit", (event) => {
    if (!modeInputs.some((input) => input.checked)) {
      event.preventDefault();
      modeInputs[0].focus();
      window.alert("En az bir paylaşım seçeneği belirleyin.");
    }
  });

  updateSelectAllState();
  updatePricePanel();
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
    image.setAttribute("aria-label", `${image.alt} fotoğrafını büyüt`);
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
