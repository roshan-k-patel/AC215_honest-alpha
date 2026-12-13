const film = document.querySelector("#film");
const play = document.querySelector("#play");
const chapters = [...document.querySelectorAll(".chapters a")];
const starts = chapters.map(link => Number(link.hash.slice(3)));
const warning = document.querySelector("#error");

// Native controls and direct media links also work when JavaScript is disabled.
film.controls = false;
play.hidden = false;

function markChapter() {
  const current = starts.findLastIndex(start => start <= film.currentTime);
  chapters.forEach((link, i) => {
    if (i === current) link.setAttribute("aria-current", "time");
    else link.removeAttribute("aria-current");
  });
}

function watch(start) {
  play.hidden = true;
  film.controls = true;
  if (film.error) film.load();
  film.currentTime = start;
  film.focus({preventScroll: true});
  film.play().catch(error => {
    if (error.name !== "AbortError") warning.hidden = false;
  });
}

play.addEventListener("click", () => watch(0));
chapters.forEach((link, i) => {
  link.addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
    event.preventDefault();
    watch(starts[i]);
    film.scrollIntoView({block: "nearest"});
  });
});
film.addEventListener("timeupdate", markChapter);
film.addEventListener("playing", () => { warning.hidden = true; });
film.addEventListener("error", () => { warning.hidden = false; });
markChapter();
