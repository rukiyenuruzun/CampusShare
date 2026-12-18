(() => {
  const wrap = document.querySelector("[data-notif-wrap]");
  if (!wrap) return;

  const trigger = wrap.querySelector("[data-notif-trigger]");
  const panel = wrap.querySelector("[data-notif-panel]");
  const badge = wrap.querySelector("[data-notif-badge]");
  const markAllButton = wrap.querySelector("[data-notif-mark-all]");
  const items = Array.from(wrap.querySelectorAll(".notif-item"));

  function updateUI() {
    const unreadCount = items.filter((item) => item.classList.contains("is-unread")).length;
    badge.textContent = unreadCount > 9 ? "9+" : String(unreadCount);
    badge.hidden = unreadCount === 0;
    markAllButton.disabled = unreadCount === 0;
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
      if (!item.classList.contains("is-unread")) return;
      item.classList.remove("is-unread");
      fetch(item.dataset.readUrl, { method: "POST", keepalive: true }).catch(() => {});
      updateUI();
    });
  });

  markAllButton.addEventListener("click", async () => {
    items.forEach((item) => item.classList.remove("is-unread"));
    updateUI();
    try {
      await fetch(markAllButton.dataset.url, { method: "POST" });
    } catch {
      window.location.reload();
    }
  });

  document.addEventListener("click", (event) => {
    if (!panel.hidden && !wrap.contains(event.target)) setOpen(false);
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !panel.hidden) setOpen(false);
  });
  updateUI();
})();
