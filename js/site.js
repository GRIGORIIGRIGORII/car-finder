// Replace these two placeholders before accepting requests.
const endpoint = "FORMSPREE_FORM_URL_HERE";
const payment = "STRIPE_PAYMENT_LINK_HERE";
const menu = document.querySelector("header button");
const nav = document.querySelector("nav");
function toggleMenu(open) {
  nav.classList.toggle("open", open);
  menu.setAttribute("aria-expanded", String(open));
}
menu.onclick = () => toggleMenu(!nav.classList.contains("open"));
nav.onclick = () => toggleMenu(false);
const ref = new URLSearchParams(location.search).get("ref");
if (ref) {
  for (const link of document.links) {
    const url = new URL(link.href);
    if (url.origin !== location.origin) continue;
    url.searchParams.set("ref", ref);
    link.href = url.href;
  }
  const field = document.querySelector('[name="Referral code"]');
  if (field) field.value = ref;
}
const params = new URLSearchParams(location.search);
const form = document.querySelector("form");
if (form?.elements.Service?.value === "Car") {
  for (const [key, name] of Object.entries({
    make: "Make",
    city: "ZIP code / city",
  })) {
    const field = form.elements[name];
    const value = params.get(key);
    if (value) field.value = value;
  }
}
if (form) {
  const radius = form.elements["Radius (miles)"];
  const area = form.elements["ZIP code / city"];
  const state = form.elements.State;
  if (radius && area && state) {
    const codes = "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY PR GU VI AS MP".split(" ");
    function validateArea() {
      area.setCustomValidity(radius.value && !area.value.trim() ? "Enter the ZIP code or city to measure from." : "");
      state.setCustomValidity(state.value && !codes.includes(state.value.toUpperCase()) ? "Enter a US state abbreviation, such as NY." : "");
    }
    for (const input of [area, radius, state]) input.addEventListener("input", validateArea);
    validateArea();
  }
  const low = form.elements["Budget from ($)"];
  const high = form.elements["Budget to ($)"];
  if (low && high && low.tagName === "SELECT") {
    const dollars = new Intl.NumberFormat("en-US", {
      style: "currency", currency: "USD", maximumFractionDigits: 0,
    });
    for (let amount = 10000; amount <= 100000; amount += 1000) {
      for (const field of [low, high]) {
        field.add(new Option(dollars.format(amount), String(amount)));
      }
    }
    const budget = params.get("budget");
    if (budget && [...high.options].some(option => option.value === budget)) {
      high.value = budget;
    }
    function syncBudget() {
      if (high.value && +high.value < +low.value) high.value = "";
      for (const option of high.options) {
        option.disabled = !!option.value && +option.value < +low.value;
      }
    }
    low.addEventListener("change", syncBudget);
    window.addEventListener("pageshow", syncBudget);
    syncBudget();
  }

  const from = form.elements["Year from"];
  const to = form.elements["Year to"];
  if (from && to) {
    // Next year's models can already be on the used market.
    for (let year = new Date().getFullYear() + 1; year >= 1900; year--) {
      from.add(new Option(year, year));
      to.add(new Option(year, year));
    }
    function syncYears() {
      for (const option of from.options)
        option.disabled = !!to.value && +option.value > +to.value;
      for (const option of to.options)
        option.disabled = !!option.value && +option.value < +from.value;
    }
    from.onchange = to.onchange = syncYears;
    window.addEventListener("pageshow", syncYears);
  }
  if (!form.hasAttribute("action")) form.onsubmit = async (event) => {
    event.preventDefault();
    const paid = form.elements.Service.value !== "Contact";
    const status = form.querySelector("p[role=status]");
    if (
      !endpoint.startsWith("https://") ||
      (paid && !payment.startsWith("https://"))
    ) {
      if (paid) {
        location.assign("payment.html");
        return;
      }
      status.textContent =
        "This form is not connected yet. Nothing was sent or charged.";
      return;
    }
    const button = form.querySelector("button[type=submit],button:not([type])");
    button.disabled = true;
    status.textContent = "Sending…";
    try {
      const response = await fetch(endpoint, {
        method: "POST",
        body: new FormData(form),
        headers: { Accept: "application/json" },
      });
      if (!response.ok) throw Error();
      if (paid) {
        location.assign(payment);
        return;
      }
      form.reset();
      status.textContent = "Thanks! Your message was sent.";
    } catch {
      status.textContent =
        "We couldn’t confirm delivery. Please try again or contact us.";
    } finally {
      button.disabled = false;
    }
  };
}

const film = document.getElementById("film");
if (film) {
  const showcase = film.closest(".showcase");
  const perks = showcase.querySelector(".film-perks");
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(([entry]) => {
      document.body.classList.toggle("past-film", entry.boundingClientRect.bottom <= 0);
    }).observe(film);
    const reveal = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        perks.classList.add("in-view");
        reveal.disconnect();
      }
    });
    reveal.observe(perks);
  } else {
    document.body.classList.add("past-film");
  }
  const sound = document.getElementById("sound");
  function updateSound() {
    const audible = !film.muted && film.volume > 0;
    sound.classList.toggle("playing-sound", audible);
    sound.setAttribute("aria-label", audible ? "Mute video" : "Unmute video");
  }
  const preview = document.getElementById("film-preview");
  film.muted = true;
  preview.hidden = false;
  const startTimer = window.setTimeout(() => {
    // Keep the play button available if the browser blocks autoplay.
    film.play().catch(() => {});
  }, 3000);
  preview.addEventListener("click", () => {
    clearTimeout(startTimer);
    film.play().catch(() => { preview.hidden = true; });
  });
  film.addEventListener("playing", () => {
    clearTimeout(startTimer);
    preview.hidden = true;
  });
  sound.hidden = false;
  updateSound();
  film.addEventListener("volumechange", updateSound);
  sound.addEventListener("click", () => {
    clearTimeout(startTimer);
    const enable = film.muted || film.volume === 0;
    if (enable && film.volume === 0) film.volume = 1;
    film.muted = !enable;
    if (enable && film.paused)
      film.play().catch(() => {
        film.muted = true;
      });
  });
}

const byId = (id) => document.getElementById(id);
if (byId("car-form")) {
  const steps = [...form.querySelectorAll(".step")];
  const submit = form.querySelector("[type=submit]");
  const confirmPanel = byId("confirm");
  let current = 0;
  function show(i, focus = true) {
    current = i;
    const final = i === steps.length;
    steps.forEach((s, j) => (s.hidden = i !== j));
    byId("meter").hidden = final;
    byId("progress-label").textContent =
      "Step " + (i + 1) + " of " + steps.length;
    form.querySelector("progress").value = i + 1;
    for (const [j, item] of [...byId("milestones").children].entries()) {
      item.classList.toggle("passed", j < i);
      item.classList.toggle("active", j === i);
    }
    byId("back").hidden = i === 0;
    byId("next").hidden = i >= steps.length - 1;
    byId("checkout").hidden = i !== steps.length - 1;
    confirmPanel.hidden = submit.hidden = !final;
    for (const box of confirmPanel.querySelectorAll("input")) {
      box.checked = false;
      box.disabled = !final;
    }
    form.querySelector("p[role=status]").textContent = "";
    if (focus) {
      const target = final ? confirmPanel.querySelector("h2") : byId("meter");
      target.focus({ preventScroll: true });
      form.scrollIntoView({ block: "start" });
    }
  }
  function advance() {
    if (current === steps.length - 1) {
      for (const [index, step] of steps.entries()) {
        const invalid = [...step.elements].find(
          (field) => !field.validity.valid,
        );
        if (invalid) {
          if (index !== current) show(index);
          invalid.reportValidity();
          return;
        }
      }
      const list = confirmPanel.querySelector("dl");
      list.replaceChildren();
      for (const [key, value] of new FormData(form)) {
        if (key === "token" || key === "csrfmiddlewaretoken") continue;
        if (!String(value).trim()) continue;
        const term = document.createElement("dt"),
          detail = document.createElement("dd");
        term.textContent = key;
        detail.textContent = key === "Budget from ($)" || key === "Budget to ($)"
          ? form.elements[key].selectedOptions[0].textContent
          : value;
        list.append(term, detail);
      }
    }
    show(current + 1);
  }
  byId("next").onclick = byId("review").onclick = advance;
  byId("back").onclick = () => show(current - 1);
  form.addEventListener("keydown", (e) => {
    if (
      current < steps.length &&
      e.key === "Enter" &&
      e.target.matches("input") &&
      !e.isComposing
    ) {
      e.preventDefault();
      advance();
    }
  });
  show(0, false);
}
if (byId("hours")) {
  const money = new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
  });
  let previousValue, frame;
  function showValue(value) {
    cancelAnimationFrame(frame);
    const start = performance.now();
    const initial = previousValue;
    const label = byId("time-value");
    previousValue = value;
    if (
      value == null ||
      initial == null ||
      matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      label.textContent = value == null ? "—" : money.format(value);
      return;
    }
    function update(now) {
      const t = Math.max(0, Math.min(1, (now - start) / 180));
      label.textContent = money.format(
        t === 1 ? value : Math.round(initial + (value - initial) * t),
      );
      if (t < 1) frame = requestAnimationFrame(update);
    }
    frame = requestAnimationFrame(update);
  }
  function calculate() {
    const hours = byId("hours").valueAsNumber,
      rate = byId("rate").valueAsNumber;
    const value = Math.round(hours * rate * 100) / 100;
    const valid = hours >= 0 && rate >= 0 && Number.isFinite(value);
    const scale = Math.max(value, 299);
    document.querySelector(".graph i").style.width =
      (valid ? (100 * value) / scale : 0) + "%";
    document.querySelector(".fee i").style.width =
      (valid ? (100 * 299) / scale : 0) + "%";
    showValue(valid ? value : null);
    byId("difference").textContent = !valid
      ? "Enter two nonnegative numbers."
      : value === 299
        ? "Equal to the fee"
        : money.format(Math.abs(value - 299)) +
          (value > 299 ? " above" : " below") +
          " the fee";
  }
  for (const id of ["hours", "rate"]) {
    const field = byId(id),
      slider = document.createElement("input");
    slider.type = "range";
    slider.autocomplete = "off";
    slider.min = 0;
    slider.max = id === "hours" ? 80 : 200;
    slider.value = field.value;
    slider.setAttribute(
      "aria-label",
      id === "hours" ? "Adjust hours saved" : "Adjust hourly value",
    );
    field.parentElement.after(slider);
    slider.oninput = () => {
      field.value = slider.value;
      calculate();
    };
    field.oninput = () => {
      slider.value = field.value;
      calculate();
    };
  }
  calculate();
}
const code = byId("code");
if (code) {
  const link = byId("share-url"),
    copy = byId("copy"),
    share = byId("share-native"),
    status = byId("copy-status"),
    channels = document.querySelector(".channels");
  const invite =
    "FindCarsUSA searches used car listings and calls sellers for you. I may earn $20 if you order through my link.";
  share.hidden = !navigator.share;
  code.oninput = () => {
    const url = new URL("index.html", location.href);
    url.searchParams.set("ref", code.value.trim());
    link.value = code.value.trim() ? url.href : "";
    status.textContent = "";
    copy.disabled = share.disabled = channels.hidden = !link.value;
    const message = encodeURIComponent(invite + " " + link.value);
    channels.replaceChildren();
    for (const [label, href] of Object.entries({
      Email: "mailto:?subject=FindCarsUSA&body=" + message,
      WhatsApp: "https://wa.me/?text=" + message,
      Telegram:
        "https://t.me/share/url?url=" +
        encodeURIComponent(link.value) +
        "&text=" +
        encodeURIComponent(invite),
    })) {
      const a = document.createElement("a");
      a.textContent = label;
      a.href = href;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      channels.append(a);
    }
  };
  code.oninput();
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(link.value);
      status.textContent = "Link copied. Let friends know you may earn $20.";
    } catch {
      link.focus();
      link.select();
      status.textContent = "Copy the selected link.";
    }
  };
  share.onclick = async () => {
    try {
      await navigator.share({ text: invite, url: link.value });
    } catch (error) {
      if (error.name !== "AbortError")
        status.textContent = "Please use Copy link.";
    }
  };
}
const dock = document.querySelector(".dock");
if (dock)
  new IntersectionObserver(
    ([entry]) => (dock.hidden = entry.isIntersecting),
  ).observe(document.querySelector("header"));
