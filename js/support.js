const copyEmail = document.querySelector("#copy-email");
const address = document.querySelector('#email-support a[href^="mailto:"]');
const result = document.querySelector("#copy-result");

copyEmail.hidden = false;
copyEmail.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(address.textContent.trim());
    result.textContent = "Address copied.";
  } catch {
    const selection = window.getSelection();
    selection.selectAllChildren(address);
    result.textContent = "Select Copy to copy the address.";
  }
});
