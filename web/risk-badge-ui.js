/* Shared, read-only explanations for mouse, keyboard and touch. */
(() => {
  let source = null;
  let pinned = false;
  let hideTimer;
  let shownContent = null;
  let shownSections = null;
  let restoringFocus = false;
  const panel = () => document.getElementById("riskBadgeExplanation");
  const badge = (target) => target?.closest?.("[data-risk-explanation], [data-explanation]");
  function focusControl(control) {
    if (!control?.isConnected) return;
    restoringFocus = true;
    control.focus({preventScroll:true});
    restoringFocus = false;
  }
  function hide() {
    clearTimeout(hideTimer);
    if (panel()) panel().hidden = true;
    source?.setAttribute("aria-expanded", "false");
    source = null;
    pinned = false;
  }
  function explanationSections(encoded) {
    if (typeof encoded !== "string" || encoded.length > 48_000) return null;
    try {
      const sections = JSON.parse(encoded);
      return Array.isArray(sections) && sections.length > 0 && sections.length <= 8
        && sections.every(section => section && typeof section.title === "string" && section.title.length <= 160
          && (section.technical === true || Array.isArray(section.lines) && section.lines.length <= 20
            && section.lines.every(line => typeof line === "string" && line.length <= 2000))) ? sections : null;
    } catch { return null; }
  }
  function appendTechnicalText(container, content) {
    let list = null;
    for (const raw of String(content || "").split("\n")) {
      const line = raw.trim();
      if (!line) { list = null; continue; }
      const bullet = /^(?:•|\*|-)\s+(.+)$/.exec(line);
      if (bullet) {
        if (!list) { list = document.createElement("ul"); container.append(list); }
        const item = document.createElement("li");
        item.textContent = bullet[1];
        list.append(item);
      } else {
        list = null;
        const node = document.createElement(line.endsWith(":") ? "h5" : "p");
        node.textContent = line;
        container.append(node);
      }
    }
  }
  function renderExplanation(popup, content, encoded, preserveOpen) {
    const sections = explanationSections(encoded);
    if (!sections) {
      const returnFocus = preserveOpen && popup.contains(document.activeElement);
      popup.textContent = content;
      popup.classList.remove("risk-explanation-structured");
      popup.setAttribute("role", "tooltip");
      popup.removeAttribute("aria-label");
      if (returnFocus) focusControl(source);
      return;
    }
    const open = preserveOpen ? [...popup.querySelectorAll("details")].map(detail => detail.open) : [];
    const focusedSummary = preserveOpen ? [...popup.querySelectorAll("summary")].indexOf(document.activeElement) : -1;
    popup.replaceChildren();
    popup.classList.add("risk-explanation-structured");
    popup.setAttribute("role", "region");
    popup.setAttribute("aria-label", sections[0].title);
    sections.forEach(section => {
      const collapsed = section.collapsed === true || section.technical === true;
      const container = document.createElement(collapsed ? "details" : "section");
      container.className = "risk-explanation-section";
      const heading = document.createElement(collapsed ? "summary" : "h4");
      heading.textContent = section.title;
      container.append(heading);
      if (collapsed) container.open = open.shift() === true;
      if (section.technical === true) {
        const text = document.createElement("div");
        text.className = "risk-explanation-technical";
        appendTechnicalText(text, content);
        container.append(text);
      } else {
        const list = document.createElement("ul");
        for (const line of section.lines) {
          const item = document.createElement("li");
          item.textContent = line;
          list.append(item);
        }
        container.append(list);
      }
      popup.append(container);
    });
    if (focusedSummary >= 0) popup.querySelectorAll("summary")[focusedSummary]?.focus({preventScroll:true});
  }
  function position() {
    const popup = panel();
    if (!popup || popup.hidden || !source?.isConnected) return;
    // A browser resize can briefly report a 1px viewport. Keep the active
    // disclosure and keyboard focus until there is room to position the popup.
    if (innerHeight <= 24 || innerWidth <= 24) return;
    const rect = source.getBoundingClientRect();
    if (rect.bottom < 0 || rect.top > innerHeight) { hide(); return; }
    const viewportWidth = document.documentElement?.clientWidth || innerWidth;
    popup.style.maxWidth = `${Math.min(420, Math.max(0, viewportWidth - 24))}px`;
    const belowSpace = Math.max(0, innerHeight - rect.bottom - 20);
    const aboveSpace = Math.max(0, rect.top - 20);
    // Keep the score exposed so a second tap can close the explanation.
    popup.style.maxHeight = `${Math.min(460, Math.max(belowSpace, aboveSpace))}px`;
    const width = popup.getBoundingClientRect().width;
    const height = popup.getBoundingClientRect().height;
    const left = Math.max(12, Math.min(rect.left, viewportWidth - width - 12));
    const below = rect.bottom + 8;
    const top = height <= belowSpace || belowSpace >= aboveSpace ? below : Math.max(12, rect.top - height - 8);
    popup.style.left = `${left}px`;
    popup.style.top = `${top}px`;
  }
  function show(control) {
    clearTimeout(hideTimer);
    const popup = panel();
    if (!popup || !control) return;
    const content = control.dataset.explanation ?? control.dataset.riskExplanation;
    const encoded = control.dataset.riskExplanationSections;
    const sameSource = source === control;
    const changed = source !== control || shownContent !== content || shownSections !== encoded;
    if (source !== control) {
      source?.setAttribute("aria-expanded", "false");
      pinned = false;
    }
    source = control;
    if (changed) {
      renderExplanation(popup, content, encoded, sameSource);
      shownContent = content;
      shownSections = encoded;
    }
    popup.hidden = false;
    source.setAttribute("aria-expanded", "true");
    position();
    if (changed) popup.scrollTop = 0;
  }
  document.addEventListener("pointerover", (event) => {
    if (event.pointerType === "touch" || pinned) return;
    if (panel()?.contains(event.target)) { clearTimeout(hideTimer); return; }
    const control = badge(event.target);
    if (control) show(control);
  });
  document.addEventListener("pointerout", (event) => {
    if (pinned || !source || source === document.activeElement) return;
    if (source.contains(event.relatedTarget) || panel()?.contains(event.relatedTarget)) return;
    if (source.contains(event.target) || panel()?.contains(event.target)) {
      clearTimeout(hideTimer);
      hideTimer = setTimeout(() => { if (!pinned && source !== document.activeElement) hide(); }, 150);
    }
  });
  document.addEventListener("focusin", (event) => {
    if (restoringFocus || panel()?.contains(event.target)) return;
    const control = badge(event.target);
    if (control) show(control);
    else if (!pinned) hide();
  });
  document.addEventListener("focusout", (event) => {
    if (!pinned && source?.contains(event.target) && !source.contains(event.relatedTarget) && !panel()?.contains(event.relatedTarget)) hide();
  });
  document.addEventListener("click", (event) => {
    const control = badge(event.target);
    if (control?.dataset.explanationActivation === "navigate") {
      hide();
      return;
    }
    if (control) {
      if (source === control && pinned) hide();
      else { show(control); pinned = true; }
      return;
    }
    if (!panel()?.contains(event.target)) hide();
  });
  document.addEventListener("keydown", (event) => {
    const popup = panel();
    if (event.key === "Tab" && source && !popup?.hidden) {
      const summaries = [...popup.querySelectorAll("summary")];
      if (pinned && document.activeElement === source && !event.shiftKey && summaries.length) {
        event.preventDefault();
        summaries[0].focus();
        return;
      }
      if (summaries.length && popup.contains(document.activeElement)
          && (event.shiftKey && document.activeElement === summaries[0]
            || !event.shiftKey && document.activeElement === summaries.at(-1))) {
        event.preventDefault();
        const control = source;
        if (!event.shiftKey) hide();
        focusControl(control);
        return;
      }
    }
    if (source && !popup?.hidden && (document.activeElement === source || popup.contains(document.activeElement)) && popup.scrollHeight > popup.clientHeight) {
      const step = Math.max(40, popup.clientHeight - 40);
      const targets = { ArrowDown: popup.scrollTop + 40, ArrowUp: popup.scrollTop - 40,
        PageDown: popup.scrollTop + step, PageUp: popup.scrollTop - step, Home: 0, End: popup.scrollHeight - popup.clientHeight };
      if (Object.hasOwn(targets, event.key)) {
        event.preventDefault();
        event.stopImmediatePropagation();
        popup.scrollTop = Math.max(0, Math.min(targets[event.key], popup.scrollHeight - popup.clientHeight));
        return;
      }
    }
    if (event.key === "Escape" && source && !panel()?.hidden) {
      event.preventDefault();
      event.stopImmediatePropagation();
      const control = source, returnFocus = popup.contains(document.activeElement);
      hide();
      if (returnFocus) focusControl(control);
    }
  }, true);
  window.addEventListener("resize", position);
  document.addEventListener("toggle", event => { if (panel()?.contains(event.target)) position(); }, true);
  document.addEventListener("scroll", position, true);
  new MutationObserver((mutations) => {
    if (source && !source.isConnected) { hide(); return; }
    if (source && !panel()?.hidden && mutations.some((mutation) => mutation.type === "attributes" && mutation.target === source)) {
      const scrollTop = panel().scrollTop;
      show(source);
      panel().scrollTop = Math.min(scrollTop, Math.max(0, panel().scrollHeight - panel().clientHeight));
    }
  }).observe(document.body, { childList: true, subtree: true, attributes: true,
    attributeFilter: ["data-explanation", "data-risk-explanation", "data-risk-explanation-sections"] });
})();
