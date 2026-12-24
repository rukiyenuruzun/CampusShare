/* CampusShare - Favoriler (localStorage prototip mantığı) */
(() => {
  const { t } = window.CampusI18n;
  const STORAGE_KEY = "campusshare_demo_favorites_v1";
  const HEART_SVG =
    '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path>' +
    "</svg>";

  const trigger = document.querySelector("[data-fav-trigger]");
  const drawer = document.querySelector("[data-fav-drawer]");
  const backdrop = document.querySelector("[data-fav-backdrop]");
  const closeBtn = document.querySelector("[data-fav-close]");
  const badge = document.querySelector("[data-fav-badge]");
  const listEl = document.querySelector("[data-fav-list]");
  const emptyEl = document.querySelector("[data-fav-empty]");
  if (!trigger || !drawer || !listEl || !emptyEl) return;

  // Çekmeceyi header dışına taşıyarak tam ekran açılmasını garantiler
  if (backdrop) document.body.appendChild(backdrop);
  document.body.appendChild(drawer);

  function loadFavorites() {
    try {
      const raw = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
      return Array.isArray(raw) ? raw : [];
    } catch {
      return [];
    }
  }

  function saveFavorites(items) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
    } catch {
      // localStorage kapalıysa yalnızca mevcut oturumda çalışır
    }
  }

  function isSafeHref(url) {
    if (!url) return false;
    return (
      (url.startsWith("/") && !url.startsWith("//")) ||
      url.startsWith("https://") ||
      url.startsWith("http://")
    );
  }

  let favorites = loadFavorites();
  const cardButtons = new Map();

  function hasFavorite(id) {
    return favorites.some((item) => item.id === id);
  }

  function toggleFavorite(entry) {
    if (hasFavorite(entry.id)) {
      favorites = favorites.filter((item) => item.id !== entry.id);
    } else {
      favorites = [entry, ...favorites];
    }
    saveFavorites(favorites);
    renderUI();
  }

  function setDrawerOpen(open) {
    drawer.hidden = !open;
    if (backdrop) backdrop.hidden = !open;
    trigger.setAttribute("aria-expanded", String(open));
    if (open && closeBtn) closeBtn.focus();
  }

  function extractListingData(card) {
    const href = card.getAttribute("href") || "";
    const id = card.pathname || href;
    const title = card.querySelector("h2, h3")?.textContent.trim() || t("İlan");
    const modes = (card.querySelector(".product-modes")?.dataset.modes || "").split("|").join(" · ");
    // Favoriler Türkçe değerlerle saklanır, gösterilirken seçili dile çevrilir.
    const priceEl = card.querySelector(".product-card-footer strong:not([data-no-price])");
    const price = priceEl?.textContent.trim() || "Fiyat yok";
    const imgSrc = card.querySelector(".product-media img")?.getAttribute("src") || "";

    return {
      id,
      url: isSafeHref(href) ? href : "#",
      title,
      modes,
      price,
      image: isSafeHref(imgSrc) ? imgSrc : ""
    };
  }

  document.querySelectorAll("a.product-card").forEach((card) => {
    if (card.closest(".fav-card-slot")) return;
    const entry = extractListingData(card);
    if (!entry.id) return;

    const slot = document.createElement("div");
    slot.className = "fav-card-slot";
    card.parentNode.insertBefore(slot, card);
    slot.appendChild(card);

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "fav-heart-btn";
    btn.innerHTML = HEART_SVG;
    btn.setAttribute("aria-label", t("{title} ilanını favorilere ekle", { title: entry.title }));
    btn.setAttribute("aria-pressed", String(hasFavorite(entry.id)));

    btn.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();
      toggleFavorite(entry);
    });

    slot.appendChild(btn);
    if (!cardButtons.has(entry.id)) cardButtons.set(entry.id, []);
    cardButtons.get(entry.id).push({ btn, title: entry.title });
  });

  function renderUI() {
    cardButtons.forEach((entries, id) => {
      const saved = hasFavorite(id);
      entries.forEach(({ btn, title }) => {
        btn.classList.toggle("is-saved", saved);
        btn.setAttribute("aria-pressed", String(saved));
        btn.setAttribute(
          "aria-label",
          saved
            ? t("{title} ilanını favorilerden çıkar", { title })
            : t("{title} ilanını favorilere ekle", { title })
        );
      });
    });

    if (badge) {
      badge.textContent = favorites.length > 9 ? "9+" : String(favorites.length);
      badge.hidden = favorites.length === 0;
    }

    listEl.textContent = "";
    emptyEl.hidden = favorites.length > 0;
    listEl.hidden = favorites.length === 0;

    favorites.forEach((item) => {
      const row = document.createElement("div");
      row.className = "fav-item";

      const thumb = document.createElement("div");
      thumb.className = "fav-item-thumb";
      if (isSafeHref(item.image)) {
        const img = document.createElement("img");
        img.src = item.image;
        img.alt = item.title;
        thumb.appendChild(img);
      } else {
        thumb.textContent = (item.title || "?").charAt(0).toUpperCase();
      }

      const info = document.createElement("div");
      info.className = "fav-item-info";
      const link = document.createElement("a");
      link.href = isSafeHref(item.url) ? item.url : "#";
      link.textContent = item.title;
      const meta = document.createElement("span");
      meta.textContent = item.modes
        ? item.modes.split(" · ").map((mode) => t(mode)).join(" · ")
        : t("Kampüs ilanı");
      const price = document.createElement("strong");
      price.textContent = t(item.price);
      info.append(link, meta, price);

      const removeBtn = document.createElement("button");
      removeBtn.type = "button";
      removeBtn.className = "fav-remove-btn";
      removeBtn.textContent = t("Kaldır");
      removeBtn.addEventListener("click", () => toggleFavorite(item));

      row.append(thumb, info, removeBtn);
      listEl.appendChild(row);
    });
  }

  trigger.addEventListener("click", () => setDrawerOpen(drawer.hidden));
  if (closeBtn) closeBtn.addEventListener("click", () => setDrawerOpen(false));
  if (backdrop) backdrop.addEventListener("click", () => setDrawerOpen(false));
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !drawer.hidden) {
      setDrawerOpen(false);
      trigger.focus();
    }
  });

  renderUI();
})();
