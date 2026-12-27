(() => {
  const form = document.querySelector("#car-form");
  const { Make: make, Model: model } = form.elements;
  const get = (id) => document.getElementById(id);
  const dialog = get("catalog"),
    filter = get("filter"),
    list = get("options");
  const makeButton = get("choose-make"),
    modelButton = get("choose-model");
  const custom = get("custom");
  const collator = new Intl.Collator("en", {
    numeric: true,
    sensitivity: "base",
  });
  const makes = Object.keys(vehicleCatalog).sort(collator.compare);
  const normalize = (value) =>
    value
      .normalize("NFD")
      .toLowerCase()
      .replace(/[^a-z0-9]/g, "");
  const canonical = (value) =>
    makes.find((name) => normalize(name) === normalize(value)) || value.trim();
  let field, values;

  function refresh() {
    make.value = canonical(make.value);
    makeButton.textContent = make.value || "Any make";

    modelButton.textContent = make.value
      ? model.value || "Choose " + make.value + " model"
      : "Choose make & model";
    make.dispatchEvent(new Event("input", { bubbles: true }));
  }
  function select(value) {
    if (field === make && make.value !== value) model.value = "";
    field.value = value;
    refresh();
    if (field === make && make.value) {
      openPicker(model);
      return;
    }
    dialog.close();
  }
  function draw() {
    const raw = filter.value.trim(),
      key = normalize(raw);
    const results = values.filter((name) =>
      key
        ? normalize(name).includes(key)
        : !raw || name.toLowerCase().includes(raw.toLowerCase()),
    );
    list.replaceChildren();
    const noun = field === make ? "make" : "model";
    get("matches").textContent = results.length
      ? results.length + " " + noun + (results.length === 1 ? "" : "s")
      : "No matches. Enter your own " + noun + " above.";
    if (!raw) results.unshift("");
    for (const value of results) {
      const option = document.createElement("button");
      option.type = "button";
      option.textContent = value || "Any " + noun;
      option.setAttribute("aria-pressed", String(value === field.value));
      option.onclick = () => select(value);
      list.append(option);
    }
    list.scrollTop = 0;
    custom.textContent = raw
      ? "Use “" + raw + "”"
      : "Enter " + noun + " manually";
  }
  function openPicker(target) {
    field = target;
    const brand = field === make;
    values = brand
      ? makes
      : Object.prototype.hasOwnProperty.call(vehicleCatalog, make.value)
        ? [...vehicleCatalog[make.value]].sort(collator.compare)
        : [];
    get("catalog-title").textContent = brand
      ? "Choose a make"
      : make.value + " models";
    filter.placeholder = brand
      ? "Search or enter a make"
      : "Search or enter a model";
    filter.value = "";
    draw();
    if (!dialog.open) dialog.showModal();
    get("catalog-title").focus({ preventScroll: true });
    list
      .querySelector('[aria-pressed="true"]')
      ?.scrollIntoView({ block: "nearest" });
  }
  makeButton.onclick = () => openPicker(make);
  modelButton.onclick = () => openPicker(make.value ? model : make);
  get("close-picker").onclick = () => dialog.close();
  filter.oninput = draw;
  custom.onclick = () => {
    const raw = filter.value.trim();
    if (!raw) {
      filter.focus();
      return;
    }
    select(values.find((name) => normalize(name) === normalize(raw)) || raw);
  };
  filter.onkeydown = (e) => {
    if (e.key === "Enter" && !e.isComposing) {
      e.preventDefault();
      const only = list.children.length === 1 && filter.value.trim();
      if (only) list.firstElementChild.click();
      else custom.click();
    }
  };
  refresh();
  window.addEventListener("pageshow", refresh);
})();
