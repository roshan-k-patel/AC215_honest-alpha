// Docs pages: copy buttons, the Markdown copy of the page, and the heading marker in "On this page".
(() => {
  const copy = async (text, button, done) => {
    const label = button.textContent;
    try { await navigator.clipboard.writeText(text); button.textContent = done; } catch { button.textContent = 'Copy failed'; }
    setTimeout(() => { button.textContent = label; }, 1600);
  };

  for (const pre of document.querySelectorAll('.prose pre')) {
    const button = document.createElement('button');
    button.type = 'button'; button.className = 'copy'; button.textContent = 'Copy';
    button.addEventListener('click', () => copy(pre.querySelector('code').textContent, button, 'Copied'));
    pre.appendChild(button);
  }

  const page = document.getElementById('copy-md');
  const twin = document.querySelector('link[rel="alternate"][type="text/markdown"]');
  if (page && twin) page.addEventListener('click', async () => {
    try { copy(await (await fetch(twin.href)).text(), page, 'Copied'); } catch { page.textContent = 'Copy failed'; }
  });

  const links = [...document.querySelectorAll('.toc a')];
  const heads = links.map((a) => document.getElementById(decodeURIComponent(a.hash.slice(1)))).filter(Boolean);
  if (!heads.length) return;
  const mark = () => {
    let current = 0;
    heads.forEach((h, i) => { if (h.getBoundingClientRect().top < 120) current = i; });
    links.forEach((a, i) => a.classList.toggle('on', i === current));
  };
  addEventListener('scroll', mark, { passive: true });
  mark();
})();
