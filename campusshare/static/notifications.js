/* CampusShare - Bildirim paneli (prototip önizleme mantığı) */
(() => {
  const wrap = document.querySelector("[data-notif-wrap]");
  if (!wrap) return;

  const trigger = wrap.querySelector("[data-notif-trigger]");
  const panel = wrap.querySelector("[data-notif-panel]");
  const badge = wrap.querySelector("[data-notif-badge]");
  const markAllBtn = wrap.querySelector("[data-notif-mark-all]");
  const emptyState = wrap.querySelector("[data-notif-empty]");
  const items = Array.from(wrap.querySelectorAll(".notif-item"));
  const STORAGE_KEY = "campusshare_demo_read_notifications_v1";

  const readIds = new Set();
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    if (Array.isArray(saved)) saved.forEach((id) => readIds.add(id));
  } catch {
    // localStorage erişilemezse yalnızca mevcut sayfada çalışır
  }

  function saveReadIds() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(Array.from(readIds)));
    } catch {
      // yoksay
    }
  }

  items.forEach((item) => {
    const id = item.dataset.notifId;
    if (id && readIds.has(id)) item.classList.remove("is-unread");
  });

  function updateUI() {
    const unreadCount = items.filter((item) => item.classList.contains("is-unread")).length;
    if (badge) {
      badge.textContent = unreadCount > 9 ? "9+" : String(unreadCount);
      badge.hidden = unreadCount === 0;
    }
    if (markAllBtn) markAllBtn.disabled = unreadCount === 0;
    if (emptyState) emptyState.hidden = items.length > 0;
  }

  function setOpen(open) {
    panel.hidden = !open;
    trigger.setAttribute("aria-expanded", String(open));
  }

  trigger.addEventListener("click", (event) => {
    event.stopPropagation();
    setOpen(panel.hidden);
  });

  items.forEach((item) => {
    item.addEventListener("click", () => {
      const id = item.dataset.notifId;
      if (item.classList.contains("is-unread")) {
        item.classList.remove("is-unread");
        if (id) {
          readIds.add(id);
          saveReadIds();
        }
        updateUI();
      }
    });
  });

  if (markAllBtn) {
    markAllBtn.addEventListener("click", () => {
      items.forEach((item) => {
        item.classList.remove("is-unread");
        if (item.dataset.notifId) readIds.add(item.dataset.notifId);
      });
      saveReadIds();
      updateUI();
    });
  }

  document.addEventListener("click", (event) => {
    if (!panel.hidden && !wrap.contains(event.target)) setOpen(false);
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !panel.hidden) {
      setOpen(false);
      trigger.focus();
    }
  });

  updateUI();
})();
