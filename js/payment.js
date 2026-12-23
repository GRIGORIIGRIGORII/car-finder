const get = id => document.getElementById(id);
const inputs = [...document.querySelectorAll("#fields input")];
const request = new URL("request-car.html", location.href);
if (document.referrer.split("?")[0] === request.href) {
  get("return").onclick = event => {
    event.preventDefault();
    history.back();
  };
}

// Accept only prefixes of the published examples, never arbitrary card details.
for (const input of inputs) {
  const sample = input.placeholder;
  const numeric = input.inputMode === "numeric";
  input.maxLength = sample.length;
  input.oninput = () => {
    const typed = input.value;
    const normalize = s => numeric ? s.replace(/[ /]/g, "") : s.toLowerCase();
    const value = normalize(typed);
    if (!normalize(sample).startsWith(value)) {
      input.value = "";
      get("error").textContent = "Only the sample details are allowed. Use Fill in sample details.";
      return;
    }
    let length = 0;
    while (normalize(sample.slice(0, length)).length < value.length) length++;
    input.value = sample.slice(0, length);
    get("error").textContent = "";
  };
}
get("fill").onclick = () => {
  for (const input of inputs) input.value = input.placeholder;
  get("error").textContent = "";
};
get("simulate").onclick = () => {
  const missing = inputs.find(input => input.value !== input.placeholder);
  if (missing) {
    get("error").textContent = "Complete all fields with the sample details.";
    missing.focus();
    return;
  }
  get("fields").hidden = true;
  get("done").hidden = false;
  get("done").querySelector("h3").focus();
};
function resetDemo() {
  for (const input of inputs) input.value = "";
  get("error").textContent = "";
  get("done").hidden = true;
  get("fields").hidden = false;
}
get("reset").onclick = () => {
  resetDemo();
  get("fill").focus();
};
window.addEventListener("pagehide", resetDemo);
