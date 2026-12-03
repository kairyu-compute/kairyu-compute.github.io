(() => {
  const STORAGE_KEY = "color-scheme";
  const meta = document.querySelector('meta[name="color-scheme"]');
  const toggleBtn = document.querySelector("[data-theme-toggle]");
  const toggleLabel = document.querySelector("[data-theme-label]");
  const mql = window.matchMedia("(prefers-color-scheme: dark)");

  function systemScheme() {
    return mql.matches ? "dark" : "light";
  }

  function renderedScheme() {
    const val = meta ? meta.content : "light dark";
    if (val === "dark" || val === "light") return val;
    return systemScheme();
  }

  function syncThemeLabel() {
    if (!toggleBtn || !toggleLabel) return;
    const current = renderedScheme();
    const next = current === "dark" ? "light" : "dark";
    toggleLabel.textContent = next === "dark" ? "Dark" : "Light";
    toggleBtn.setAttribute("aria-label", `Switch to ${next} theme (currently ${current})`);
  }

  function applyStoredScheme() {
    let stored = null;
    try {
      stored = localStorage.getItem(STORAGE_KEY);
    } catch {
      stored = null;
    }
    if (meta) {
      meta.content = stored === "light" || stored === "dark" ? stored : "light dark";
    }
    syncThemeLabel();
  }

  if (toggleBtn && meta) {
    toggleBtn.addEventListener("click", () => {
      const target = renderedScheme() === "dark" ? "light" : "dark";
      const sys = systemScheme();
      if (target === sys) {
        try {
          localStorage.removeItem(STORAGE_KEY);
        } catch {
          // Ignore storage write restriction.
        }
        meta.content = "light dark";
      } else {
        try {
          localStorage.setItem(STORAGE_KEY, target);
        } catch {
          // Ignore storage write restriction.
        }
        meta.content = target;
      }
      syncThemeLabel();
    });

    mql.addEventListener("change", () => {
      syncThemeLabel();
    });

    window.addEventListener("storage", (ev) => {
      if (ev.key === STORAGE_KEY) applyStoredScheme();
    });

    syncThemeLabel();
  }

  const header = document.querySelector(".site-header");
  const inner = document.querySelector(".header-inner");
  const menu = document.getElementById("site-menu");
  const menuBtn = document.querySelector(".menu-button");

  if (header && inner && menu && menuBtn) {
    const hasPopover = Object.hasOwn(HTMLElement.prototype, "popover");
    let wasCollapsedOpen = false;
    let lastWidth = header.clientWidth;

    if (!hasPopover) {
      menuBtn.addEventListener("click", () => {
        menu.classList.toggle(":popover-open");
      });
    }

    function updateNavLayout(forceMeasure) {
      const currentlyWide = header.classList.contains("is-wide");
      const curWidth = header.clientWidth;
      if (!forceMeasure && !currentlyWide && curWidth <= lastWidth) {
        lastWidth = curWidth;
        return;
      }
      lastWidth = curWidth;

      if (hasPopover && !currentlyWide && menu.matches(":popover-open")) {
        wasCollapsedOpen = true;
      } else if (!hasPopover && !currentlyWide && menu.classList.contains(":popover-open")) {
        wasCollapsedOpen = true;
      }

      header.classList.add("is-measuring");
      header.classList.add("is-wide");
      menu.removeAttribute("popover");

      const fits = inner.scrollWidth <= inner.clientWidth;
      if (fits) {
        menu.classList.remove(":popover-open");
        wasCollapsedOpen = false;
      } else {
        header.classList.remove("is-wide");
        menu.setAttribute("popover", "auto");
        if (wasCollapsedOpen) {
          if (hasPopover) {
            try {
              menu.showPopover();
            } catch {
              // Ignore if not top-layer ready.
            }
          } else {
            menu.classList.add(":popover-open");
          }
          wasCollapsedOpen = false;
        }
      }

      requestAnimationFrame(() => {
        header.classList.remove("is-measuring");
      });
    }

    const ro = new ResizeObserver(() => updateNavLayout(true));
    ro.observe(header);
    ro.observe(menu);
    updateNavLayout(true);
  }
})();
