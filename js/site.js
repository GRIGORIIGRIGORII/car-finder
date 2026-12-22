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
if (form?.elements.Service.value === "Car") {
  for (const [key, name] of Object.entries({
    make: "Make",
    body: "Body type",
    budget: "Budget to ($)",
  })) {
    const field = form.elements[name];
    const value = params.get(key);
    if (
      value &&
      (key !== "body" ||
        [...field.options].some((option) => option.value === value))
    )
      field.value = value;
  }
}
if (form) {
  for (const label of ["Budget", "Year"]) {
    const suffix = label === "Budget" ? " ($)" : "";
    const low = form.elements[label + " from" + suffix];
    const high = form.elements[label + " to" + suffix];
    if (low) low.oninput = () => (high.min = Math.max(+low.min, +low.value));
  }
  form.onsubmit = async (event) => {
    event.preventDefault();
    const paid = form.elements.Service.value !== "Contact";
    const status = form.querySelector("[role=status]");
    if (
      !endpoint.startsWith("https://") ||
      (paid && !payment.startsWith("https://"))
    ) {
      status.textContent =
        "This form is not connected yet. Nothing was sent or charged.";
      return;
    }
    const button = form.querySelector("button");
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
  const sound = document.getElementById("sound");
  function updateSound() {
    const audible = !film.muted && film.volume > 0;
    sound.classList.toggle("playing-sound", audible);
    sound.querySelector("b").textContent = audible ? "Sound off" : "Sound on";
  }
  sound.hidden = false;
  updateSound();
  film.addEventListener("volumechange", updateSound);
  sound.addEventListener("click", () => {
    const enable = film.muted || film.volume === 0;
    if (enable && film.volume === 0) film.volume = 1;
    film.muted = !enable;
    if (enable && film.paused)
      film.play().catch(() => {
        film.muted = true;
      });
  });
}

// Keep the review local. Changing any search detail requires a fresh review.
const review = document.getElementById("review");
if (review) {
  const confirmation = document.getElementById("confirm");
  const submit = form.querySelector("button:not(#review)");
  function editRequest() {
    review.hidden = false;
    confirmation.hidden = submit.hidden = true;
    for (const box of confirmation.querySelectorAll("input")) {
      box.disabled = true;
      box.checked = false;
    }
  }
  editRequest();
  form.addEventListener("input", (event) => {
    if (!confirmation.contains(event.target)) editRequest();
  });
  review.onclick = () => {
    if (!form.reportValidity()) return;
    const list = confirmation.querySelector("dl");
    list.replaceChildren();
    for (const field of form.querySelectorAll(
      ".fields input, select, textarea",
    )) {
      if (!field.value.trim()) continue;
      const term = document.createElement("dt");
      const description = document.createElement("dd");
      term.textContent = field.name;
      description.textContent = field.value;
      list.append(term, description);
    }
    review.hidden = true;
    confirmation.hidden = submit.hidden = false;
    for (const box of confirmation.querySelectorAll("input"))
      box.disabled = false;
    confirmation.querySelector("h2").focus();
  };
}
