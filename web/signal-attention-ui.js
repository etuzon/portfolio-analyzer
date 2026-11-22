(() => {
  const checkbox = document.getElementById("signalLiveHighlight");
  if (!checkbox) return;
  const storageKey = "accountsManager.signalLiveHighlight";
  const apply = () => document.documentElement.classList.toggle("signal-attention-enabled", checkbox.checked);

  try {
    checkbox.checked = localStorage.getItem(storageKey) !== "false";
  } catch {
    // The control remains usable when browser storage is unavailable.
  }
  apply();

  checkbox.addEventListener("change", () => {
    apply();
    try {
      localStorage.setItem(storageKey, String(checkbox.checked));
    } catch {
      // Keep the current choice for this page when storage is unavailable.
    }
  });

  window.addEventListener("storage", (event) => {
    if (event.key !== storageKey && event.key !== null) return;
    checkbox.checked = event.newValue !== "false";
    apply();
  });
})();
