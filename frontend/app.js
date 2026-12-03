/* WheelRate frontend: communicates with FastAPI endpoints (/options, /health, /predict) */

const STORAGE_KEY = "wheelrate_saved_estimates_v1";

const state = {
  options: null,
  lastPrediction: null,
  lastPayload: null,
};

const els = {
  subtitle: document.getElementById("page-subtitle"),
  loadingBanner: document.getElementById("loading-banner"),
  form: document.getElementById("predict-form"),
  brand: document.getElementById("brand"),
  model: document.getElementById("model"),
  fuel: document.getElementById("fuel"),
  condition: document.getElementById("condition"),
  transactionType: document.getElementById("transaction_type"),
  registeredCity: document.getElementById("registered_city"),
  year: document.getElementById("year"),
  yearValue: document.getElementById("year-value"),
  yearMinLabel: document.getElementById("year-min-label"),
  yearMaxLabel: document.getElementById("year-max-label"),
  yearRangeNote: document.getElementById("year-range-note"),
  kmsDriven: document.getElementById("kms_driven"),
  kmsValue: document.getElementById("kms-value"),
  kmMinLabel: document.getElementById("km-min-label"),
  kmMaxLabel: document.getElementById("km-max-label"),
  kmsUnknown: document.getElementById("kms_unknown"),
  predictBtn: document.getElementById("predict-btn"),
  errorBox: document.getElementById("error-box"),
  resultBox: document.getElementById("prediction-result"),
  resultHeadline: document.getElementById("result-headline"),
  resultPkr: document.getElementById("result-pkr"),
  resultRange: document.getElementById("result-range"),
  resultBaseline: document.getElementById("result-baseline"),
  resultMarket: document.getElementById("result-market"),
  resultFootnote: document.getElementById("result-footnote"),
  saveBtn: document.getElementById("save-prediction-btn"),
  savedCount: document.getElementById("saved-count"),
  insightsModal: document.getElementById("insights-modal"),
  insightsBody: document.getElementById("insights-body"),
  savedModal: document.getElementById("saved-modal"),
  savedBody: document.getElementById("saved-body"),
};

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

const customSelects = new Map();

function closeAllCustomSelects(exceptSelect = null) {
  for (const [selectEl, entry] of customSelects.entries()) {
    if (selectEl !== exceptSelect) {
      entry.wrapper.classList.remove("is-open");
      entry.menu.classList.add("hidden");
      entry.trigger.setAttribute("aria-expanded", "false");
    }
  }
}

function setHighlightedOption(entry, idx) {
  const items = entry.menu.children;
  if (!items.length) {
    entry.highlightedIdx = -1;
    return;
  }
  const bounded = Math.max(0, Math.min(idx, items.length - 1));
  if (entry.highlightedIdx >= 0 && items[entry.highlightedIdx]) {
    items[entry.highlightedIdx].classList.remove("is-highlighted");
  }
  entry.highlightedIdx = bounded;
  const activeItem = items[bounded];
  activeItem.classList.add("is-highlighted");
  activeItem.scrollIntoView({ block: "nearest" });
}

function clearValidationPopover() {
  for (const entry of customSelects.values()) {
    entry.wrapper.classList.remove("is-invalid");
  }
  document.querySelectorAll(".validation-popover").forEach((el) => el.remove());
}

function showValidationPopover(selectEl, message = "Please select an item in the list.") {
  clearValidationPopover();
  closeAllCustomSelects();
  const entry = customSelects.get(selectEl);
  if (!entry) return;

  entry.wrapper.classList.add("is-invalid");

  const popover = document.createElement("div");
  popover.className = "validation-popover";
  popover.setAttribute("role", "alert");

  const icon = document.createElement("span");
  icon.className = "validation-icon";
  icon.textContent = "!";
  icon.setAttribute("aria-hidden", "true");

  const text = document.createElement("span");
  text.textContent = message;

  popover.append(icon, text);
  entry.wrapper.appendChild(popover);

  entry.trigger.focus();
  entry.wrapper.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function selectCustomOption(entry, idx) {
  const opt = entry.selectEl.options[idx];
  if (!opt) return;
  clearValidationPopover();
  const changed = entry.selectEl.value !== opt.value;
  entry.selectEl.value = opt.value;
  syncCustomSelect(entry.selectEl);
  closeAllCustomSelects();
  if (changed) {
    entry.selectEl.dispatchEvent(new Event("change", { bubbles: true }));
  }
}

function openCustomSelect(entry) {
  if (entry.selectEl.disabled) return;
  clearValidationPopover();
  closeAllCustomSelects(entry.selectEl);
  entry.wrapper.classList.add("is-open");
  entry.menu.classList.remove("hidden");
  entry.trigger.setAttribute("aria-expanded", "true");
  const selectedIdx = Math.max(0, entry.selectEl.selectedIndex);
  setHighlightedOption(entry, selectedIdx);
}

function syncCustomSelect(selectEl) {
  const entry = customSelects.get(selectEl);
  if (!entry) return;

  const opts = Array.from(selectEl.options);
  entry.menu.innerHTML = "";
  opts.forEach((opt, idx) => {
    const li = document.createElement("li");
    li.className = "custom-select-option";
    li.setAttribute("role", "option");
    li.textContent = opt.textContent;
    li.dataset.index = String(idx);
    if (idx === selectEl.selectedIndex) {
      li.classList.add("is-highlighted");
      li.setAttribute("aria-selected", "true");
    } else {
      li.setAttribute("aria-selected", "false");
    }
    li.addEventListener("mouseenter", () => setHighlightedOption(entry, idx));
    li.addEventListener("mousedown", (e) => {
      e.preventDefault();
      selectCustomOption(entry, idx);
      entry.trigger.focus();
    });
    entry.menu.appendChild(li);
  });

  const selectedOpt = selectEl.options[selectEl.selectedIndex];
  entry.label.textContent = selectedOpt ? selectedOpt.textContent : "";
  entry.trigger.disabled = selectEl.disabled;
  entry.highlightedIdx = Math.max(0, selectEl.selectedIndex);
  if (selectEl.disabled) {
    entry.wrapper.classList.remove("is-open");
    entry.menu.classList.add("hidden");
    entry.trigger.setAttribute("aria-expanded", "false");
  }
}

function initCustomSelects() {
  const selectEls = [
    els.brand,
    els.model,
    els.fuel,
    els.condition,
    els.transactionType,
    els.registeredCity,
  ];

  for (const selectEl of selectEls) {
    const wrapper = document.createElement("div");
    wrapper.className = "custom-select-wrapper";

    const trigger = document.createElement("button");
    trigger.type = "button";
    trigger.className = "custom-select-trigger";
    trigger.setAttribute("aria-haspopup", "listbox");
    trigger.setAttribute("aria-expanded", "false");

    const labelSpan = document.createElement("span");
    labelSpan.className = "custom-select-label";

    const caret = document.createElement("span");
    caret.className = "custom-select-caret";
    caret.setAttribute("aria-hidden", "true");

    trigger.append(labelSpan, caret);

    const menu = document.createElement("ul");
    menu.className = "custom-select-menu hidden";
    menu.setAttribute("role", "listbox");

    selectEl.parentNode.insertBefore(wrapper, selectEl);
    wrapper.append(selectEl, trigger, menu);
    selectEl.classList.add("native-select-hidden");
    selectEl.tabIndex = -1;
    selectEl.setAttribute("aria-hidden", "true");

    const entry = {
      wrapper,
      trigger,
      label: labelSpan,
      menu,
      selectEl,
      highlightedIdx: -1,
      searchBuffer: "",
      searchTimer: null,
    };
    customSelects.set(selectEl, entry);

    const labelEl = document.querySelector(`label[for="${selectEl.id}"]`);
    if (labelEl) {
      labelEl.addEventListener("click", (e) => {
        e.preventDefault();
        if (selectEl.disabled) return;
        trigger.focus();
        if (wrapper.classList.contains("is-open")) {
          closeAllCustomSelects();
        } else {
          openCustomSelect(entry);
        }
      });
    }

    trigger.addEventListener("click", () => {
      if (wrapper.classList.contains("is-open")) {
        closeAllCustomSelects();
      } else {
        openCustomSelect(entry);
      }
    });

    trigger.addEventListener("keydown", (e) => {
      const isOpen = wrapper.classList.contains("is-open");
      const count = selectEl.options.length;
      if (e.key === "ArrowDown") {
        e.preventDefault();
        if (!isOpen) openCustomSelect(entry);
        else setHighlightedOption(entry, entry.highlightedIdx + 1);
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        if (!isOpen) openCustomSelect(entry);
        else setHighlightedOption(entry, entry.highlightedIdx - 1);
      } else if (e.key === "Home" && isOpen) {
        e.preventDefault();
        setHighlightedOption(entry, 0);
      } else if (e.key === "End" && isOpen) {
        e.preventDefault();
        setHighlightedOption(entry, count - 1);
      } else if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        if (isOpen && entry.highlightedIdx >= 0) {
          selectCustomOption(entry, entry.highlightedIdx);
        } else {
          openCustomSelect(entry);
        }
      } else if (e.key === "Escape" || e.key === "Tab") {
        closeAllCustomSelects();
      } else if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) {
        entry.searchBuffer += e.key.toLowerCase();
        clearTimeout(entry.searchTimer);
        entry.searchTimer = setTimeout(() => {
          entry.searchBuffer = "";
        }, 600);
        const matchIdx = Array.from(selectEl.options).findIndex((opt) =>
          opt.textContent.toLowerCase().startsWith(entry.searchBuffer)
        );
        if (matchIdx >= 0) {
          if (isOpen) {
            setHighlightedOption(entry, matchIdx);
          } else {
            selectCustomOption(entry, matchIdx);
          }
        }
      }
    });

    syncCustomSelect(selectEl);
  }

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".custom-select-wrapper")) {
      closeAllCustomSelects();
      if (!e.target.closest("#predict-btn")) {
        clearValidationPopover();
      }
    }
  });
}

function populateSelect(selectEl, items, defaultValue = "", placeholderText = null) {
  selectEl.innerHTML = "";
  if (placeholderText) {
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = placeholderText;
    selectEl.appendChild(placeholder);
  }
  for (const item of items) {
    const opt = document.createElement("option");
    opt.value = item;
    opt.textContent = item;
    selectEl.appendChild(opt);
  }
  if (defaultValue && items.includes(defaultValue)) {
    selectEl.value = defaultValue;
  } else {
    selectEl.selectedIndex = 0;
  }
  syncCustomSelect(selectEl);
}

function populateBrands(brands) {
  els.brand.innerHTML = '<option value="">Select Brand</option>';
  for (const brand of brands) {
    const opt = document.createElement("option");
    opt.value = brand;
    opt.textContent = brand;
    els.brand.appendChild(opt);
  }
  syncCustomSelect(els.brand);
}

function updateYearBoundsForSelection() {
  if (!state.options) return;
  const brand = els.brand.value;
  const model = els.model.value;
  const stats = brand && model ? state.options.model_stats?.[`${brand}||${model}`] : null;
  const minYear = stats?.min_year ?? state.options.year_min;
  const maxYear = state.options.year_max;

  els.year.min = String(minYear);
  els.year.max = String(maxYear);
  els.yearMinLabel.textContent = String(minYear);
  els.yearMaxLabel.textContent = String(maxYear);
  els.yearRangeNote.textContent = stats ? `CSV min: ${stats.min_year}` : "";

  const currentYear = Number(els.year.value);
  if (Number.isNaN(currentYear) || currentYear < minYear) {
    els.year.value = String(minYear);
  } else if (currentYear > maxYear) {
    els.year.value = String(maxYear);
  }

  updateSlidersUI();
}

function updateModelsForBrand(brand, selectedModel = null) {
  clearError();
  const models = state.options?.brand_models?.[brand] || [];
  if (!brand || models.length === 0) {
    els.model.innerHTML = '<option value="">Select Brand first</option>';
    els.model.disabled = true;
    syncCustomSelect(els.model);
    updateYearBoundsForSelection();
    return;
  }
  els.model.disabled = false;
  populateSelect(els.model, models, selectedModel || "", "Select Model");
  updateYearBoundsForSelection();
}

function updateSlidersUI() {
  els.yearValue.textContent = els.year.value;
  if (els.kmsUnknown.checked) {
    els.kmsDriven.disabled = true;
    els.kmsValue.textContent = "Not listed";
  } else {
    els.kmsDriven.disabled = false;
    els.kmsValue.textContent = `${Number(els.kmsDriven.value).toLocaleString()} km`;
  }
}

function getSavedPredictions() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
  } catch {
    return [];
  }
}

function setSavedPredictions(items) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
  } catch {
    // Predictions still work when browser storage is disabled or full.
  }
  els.savedCount.textContent = String(items.length);
}

function showError(msg) {
  els.errorBox.textContent = msg;
  els.errorBox.classList.remove("hidden");
}

function clearError() {
  els.errorBox.textContent = "";
  els.errorBox.classList.add("hidden");
}

function renderResult(data, payload) {
  els.resultHeadline.textContent = `Estimated Price: ${data.predicted_price_lakh.toFixed(2)} Lakh PKR`;
  els.resultPkr.textContent = `PKR ${data.predicted_price_pkr.toLocaleString()}`;
  els.resultRange.textContent = `${data.range_low_lakh.toFixed(2)} – ${data.range_high_lakh.toFixed(2)} Lakh`;
  els.resultBaseline.textContent = "Multiple Linear Regression";

  if (data.market_stats) {
    els.resultMarket.textContent = `${data.market_stats.count} ads · Med ${data.market_stats.median_lakh}L`;
  } else {
    els.resultMarket.textContent = "No matching stats";
  }

  const kmNote = data.kms_imputed
    ? `KMs estimated from similar training listings (${data.km_k_used}k km)`
    : `${data.km_k_used}k km`;
  const clampNote =
    data.raw_linear_price_lakh < 0.5
      ? ` · Raw linear output: ${data.raw_linear_price_lakh.toFixed(2)} Lakh (clamped to 0.50 Lakh minimum)`
      : "";
  els.resultFootnote.textContent =
    `${payload.year} ${payload.brand} ${payload.model} · ${kmNote} · Age = ${data.ref_year} − ${payload.year} = ${data.age_used} yrs` +
    ` · Historical dataset estimate; not a current market quote. Range is a rough guide based on test-set average error, not a guarantee.` +
    ` · Lab 06 slopes: b₀=${data.intercept_b0}, b_Age=${data.coef_age}, b_KM_k=${data.coef_km_k}${clampNote}`;

  els.saveBtn.textContent = "Save this prediction";
  els.saveBtn.disabled = false;
  els.resultBox.classList.remove("hidden");
}

async function handleSubmit(event) {
  event.preventDefault();
  clearError();
  clearValidationPopover();

  const requiredSelects = [
    els.brand,
    els.model,
    els.fuel,
    els.condition,
    els.transactionType,
    els.registeredCity,
  ];
  for (const selectEl of requiredSelects) {
    if (!selectEl.value) {
      showValidationPopover(selectEl, "Please select an item in the list.");
      return;
    }
  }

  updateYearBoundsForSelection();

  const payload = {
    brand: els.brand.value,
    model: els.model.value,
    fuel: els.fuel.value,
    condition: els.condition.value,
    transaction_type: els.transactionType.value,
    registered_city: els.registeredCity.value,
    year: Number(els.year.value),
    kms_driven: els.kmsUnknown.checked ? null : Number(els.kmsDriven.value),
  };

  els.predictBtn.disabled = true;
  els.predictBtn.textContent = "Predicting...";

  try {
    const res = await fetch("/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const body = await res.json();
    if (!res.ok) {
      throw new Error(body.detail || "Prediction request failed.");
    }
    state.lastPrediction = body;
    state.lastPayload = payload;
    renderResult(body, payload);
  } catch (err) {
    showError(err.message || "Could not reach prediction API.");
  } finally {
    els.predictBtn.disabled = false;
    els.predictBtn.textContent = "Predict Price";
  }
}

async function openInsightsModal() {
  els.insightsModal.classList.remove("hidden");
  try {
    const res = await fetch("/health");
    const data = await res.json();
    const rowsHtml = data.model_comparison
      .map((row) => {
        const cls = row.model === data.best_model_name ? ' class="selected-row"' : "";
        return `<tr${cls}>
          <td>${escapeHtml(row.model)}${row.model === data.best_model_name ? " (Active)" : ""}</td>
          <td>${row.mae_lakh.toFixed(3)}</td>
          <td>${row.rmse_lakh.toFixed(3)}</td>
          <td>${row.r2.toFixed(4)}</td>
          <td>${row.negative_preds}</td>
        </tr>`;
      })
      .join("");

    els.insightsBody.innerHTML = `
      <p class="muted">
        Trained on <strong>${data.train_rows.toLocaleString()}</strong> rows and evaluated on
        <strong>${data.test_rows.toLocaleString()}</strong> test rows from the full CSV
        (<strong>${data.feature_count}</strong> one-hot features, reference year <strong>${data.ref_year}</strong>).
      </p>
      <table class="metrics-table">
        <thead>
          <tr>
            <th>Model</th>
            <th>Test MAE (Lakh)</th>
            <th>Test RMSE (Lakh)</th>
            <th>Test R²</th>
            <th>Neg Preds</th>
          </tr>
        </thead>
        <tbody>${rowsHtml}</tbody>
      </table>
    `;
  } catch {
    els.insightsBody.innerHTML = '<p class="muted">Unable to load metrics from /health.</p>';
  }
}

function openSavedModal() {
  const items = getSavedPredictions();
  if (items.length === 0) {
    els.savedBody.innerHTML = '<p class="muted">No saved predictions yet. Submit a car estimate and click "Save this prediction".</p>';
  } else {
    const listHtml = items
      .map((item, idx) => `
        <div class="saved-item">
          <div>
            <strong>${escapeHtml(item.payload.year)} ${escapeHtml(item.payload.brand)} ${escapeHtml(item.payload.model)}</strong>
            <div class="muted">${escapeHtml(item.payload.fuel)} · ${escapeHtml(item.payload.condition)} · ${escapeHtml(item.payload.registered_city)} · ${item.payload.kms_driven ? Number(item.payload.kms_driven).toLocaleString() + " km" : "KMs not listed"}</div>
          </div>
          <div style="display:flex;align-items:center;gap:0.65rem;">
            <span class="saved-price">${item.predicted_price_lakh.toFixed(2)} Lakh</span>
            <button type="button" class="btn-small" data-remove-saved="${idx}">Remove</button>
          </div>
        </div>
      `)
      .join("");
    els.savedBody.innerHTML = `
      ${listHtml}
      <div style="margin-top:1rem;text-align:right;">
        <button type="button" class="btn-small" id="clear-saved-btn">Clear all</button>
      </div>
    `;
  }
  els.savedModal.classList.remove("hidden");
}

function bindEvents() {
  els.brand.addEventListener("change", () => updateModelsForBrand(els.brand.value));
  els.model.addEventListener("change", () => {
    clearError();
    updateYearBoundsForSelection();
  });
  els.year.addEventListener("input", () => {
    clearError();
    updateSlidersUI();
  });
  els.kmsDriven.addEventListener("input", updateSlidersUI);
  els.kmsUnknown.addEventListener("change", updateSlidersUI);
  els.form.addEventListener("submit", handleSubmit);

  els.saveBtn.addEventListener("click", () => {
    if (!state.lastPrediction || !state.lastPayload) return;
    const current = getSavedPredictions();
    current.unshift({
      payload: state.lastPayload,
      predicted_price_lakh: state.lastPrediction.predicted_price_lakh,
      saved_at: new Date().toISOString(),
    });
    setSavedPredictions(current.slice(0, 20));
    els.saveBtn.textContent = "Saved!";
    els.saveBtn.disabled = true;
  });

  document.getElementById("open-insights-btn").addEventListener("click", openInsightsModal);
  document.getElementById("open-saved-btn").addEventListener("click", openSavedModal);

  document.querySelectorAll("[data-close-modal]").forEach((el) => {
    el.addEventListener("click", () => {
      document.getElementById(el.dataset.closeModal).classList.add("hidden");
    });
  });

  els.savedBody.addEventListener("click", (e) => {
    if (e.target.id === "clear-saved-btn") {
      setSavedPredictions([]);
      openSavedModal();
    } else if (e.target.dataset.removeSaved !== undefined) {
      const idx = Number(e.target.dataset.removeSaved);
      const items = getSavedPredictions();
      items.splice(idx, 1);
      setSavedPredictions(items);
      openSavedModal();
    }
  });
}

async function init() {
  setSavedPredictions(getSavedPredictions());
  initCustomSelects();
  bindEvents();

  try {
    const res = await fetch("/options");
    if (!res.ok) throw new Error("Failed to fetch /options");
    const options = await res.json();
    state.options = options;

    els.subtitle.textContent = `Estimate based on ${options.data_stats.raw_rows.toLocaleString()} historical listings in pakistan_used_cars_clean.csv (reference year ${options.ref_year}); not a current market quote.`;

    populateBrands(options.brands);
    populateSelect(els.fuel, options.fuels, "", "Select Fuel Type");
    populateSelect(els.condition, options.conditions, "", "Select Condition");
    populateSelect(els.transactionType, options.transaction_types, "", "Select Transaction Type");
    populateSelect(els.registeredCity, options.registered_cities, "", "Select Registered City");

    els.year.value = String(options.defaults.year);
    updateYearBoundsForSelection();

    els.kmsDriven.min = String(options.km_min);
    els.kmsDriven.max = String(options.km_max);
    els.kmsDriven.value = String(options.defaults.kms_driven);
    els.kmMinLabel.textContent = `${options.km_min.toLocaleString()} km`;
    els.kmMaxLabel.textContent = `${options.km_max.toLocaleString()} km`;

    updateSlidersUI();
    els.loadingBanner.classList.add("hidden");
    els.form.classList.remove("hidden");
  } catch (err) {
    els.loadingBanner.innerHTML = `<span style="color:#991b1b;">Error loading car options: ${err.message}</span>`;
  }
}

init();
