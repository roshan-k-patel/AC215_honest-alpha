const share = document.querySelector("#share");
const label = share.querySelector("span");
const url = document.querySelector('link[rel="canonical"]').href;
let resetLabel;

share.hidden = false;
share.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(url);
    label.textContent = "Copied!";
    clearTimeout(resetLabel);
    resetLabel = setTimeout(() => { label.textContent = "Copy link"; }, 2400);
  } catch {
    window.prompt("Copy this link to share the film", url);
  }
});
