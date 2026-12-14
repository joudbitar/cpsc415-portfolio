// The question block in the corner and the chat panel it opens. One file, no build step.
// <script src="/ask/widget.js" defer></script>                      the block, bottom right
// <div id="ask-here"></div> anywhere on the page                    the panel drawn there, no block
// Every texture is drawn here in code. The font is modified from Monocraft (OFL, see blockfont-LICENSE.txt).
(() => {
  const DOWN = "The assistant is unavailable right now. You can write to Joud at jbitar@trincoll.edu.";
  const EXAMPLES = ["What is TrayPal and who uses it?", "Can Joud build us a web app with Postgres?", "What has he worked on lately?"];

  // ---- textures: 16 by 16 pixels, with the same noise on every load
  function texture(paint) {
    const c = document.createElement("canvas");
    c.width = c.height = 16;
    const g = c.getContext("2d");
    let seed = 7;
    const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { g.fillStyle = paint(x, y, random()); g.fillRect(x, y, 1, 1); }
    return `url(${c.toDataURL()})`;
  }
  const pick = (colors, r) => colors[Math.floor(r * colors.length)];
  const MARK = ["..####..", ".######.", ".##..##.", ".....##.", "....##..", "...##...", "...##...", "........", "...##...", "...##..."];
  const marked = (x, y) => MARK[y - 3]?.[x - 4] === "#";
  const BLOCK = texture((x, y, r) => {
    if (x === 0 || y === 0 || x === 15 || y === 15) return pick(["#7a4a12", "#6b3f0e", "#84521a"], r);
    if ((x === 2 || x === 13) && (y === 2 || y === 13)) return "#7a4a12";
    if (marked(x, y)) return pick(["#ffffff", "#fff6d8", "#fffaf0"], r);
    if (marked(x - 1, y - 1)) return "#8a5413";
    if (x === 1 || y === 1) return pick(["#ffd877", "#f9cc5f"], r);
    return pick(["#f0ab2e", "#e9a024", "#f5b63f", "#e2971c", "#f0ab2e"], r);
  });
  const DIRT = texture((x, y, r) => pick(["#3a2a1d", "#33251a", "#2c2016", "#40301f", "#33251a", "#262019"], r));
  const STONE = texture((x, y, r) => pick(["#6f6f6f", "#747474", "#6a6a6a", "#707070"], r));

  // A browser ignores @font-face inside a shadow root, so the font is registered on the document.
  const font = new FontFace("Blockfont", `url("/ask/blockfont.woff2") format("woff2")`, { display: "swap" });
  document.fonts.add(font);

  const CSS = `
    :host { all: initial; }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    .root { font: 18px/24px Blockfont, ui-monospace, Menlo, monospace; color: #fff; -webkit-font-smoothing: none; text-align: left; }
    button, input { font: inherit; color: inherit; border-radius: 0; -webkit-appearance: none; appearance: none; }
    button { cursor: pointer; }
    .corner { position: fixed; right: max(20px, env(safe-area-inset-right)); bottom: max(20px, env(safe-area-inset-bottom)); z-index: 2147483000; }

    .block { position: relative; display: grid; place-items: center; width: 72px; height: 76px; background: none; border: 0; margin-left: auto; }
    .block:focus-visible { outline: 2px solid #fff; }
    .cube { position: relative; width: 42px; height: 42px; transform-style: preserve-3d; transform: rotateX(-30deg) rotateY(45deg); transition: transform .5s cubic-bezier(.3,.9,.4,1); }
    .cube i { position: absolute; inset: 0; background-size: 100% 100%; image-rendering: pixelated; backface-visibility: hidden; }
    .cube i:nth-child(1) { transform: translateZ(21px); }
    .cube i:nth-child(2) { transform: rotateY(90deg) translateZ(21px); filter: brightness(.62); }
    .cube i:nth-child(3) { transform: rotateY(180deg) translateZ(21px); filter: brightness(.62); }
    .cube i:nth-child(4) { transform: rotateY(-90deg) translateZ(21px); filter: brightness(.82); }
    .cube i:nth-child(5) { transform: rotateX(90deg) translateZ(21px); filter: brightness(1.12); }
    .block:hover .cube { transform: translateY(-5px) rotateX(-30deg) rotateY(135deg); }
    .block:active .cube { transform: translateY(2px) rotateX(-30deg) rotateY(45deg); transition-duration: .08s; }
    .tip { position: absolute; right: 80px; top: 50%; transform: translateY(-50%); white-space: nowrap; padding: 6px 10px; background: #100010f0; border: 2px solid #2d0a63; outline: 2px solid #100010f0; text-shadow: 2px 2px 0 #3f3f3f; pointer-events: none; opacity: 0; }
    .block:hover .tip, .block:focus-visible .tip { opacity: 1; }
    .open .tip { display: none; }

    .panel { display: flex; flex-direction: column; background: #c6c6c6; border: 2px solid #000; padding: 12px; box-shadow: inset 4px 4px 0 #fff, inset -4px -4px 0 #555; }
    .corner .panel { width: 400px; height: min(560px, calc(100dvh - 130px)); margin-bottom: 10px; }
    .inline .panel { width: 100%; max-width: 720px; height: 560px; }
    .panel[hidden] { display: none; }
    .corner .panel:not([hidden]) { animation: rise .16s steps(4); }
    @keyframes rise { from { transform: translateY(16px); opacity: 0; } }
    .head { display: flex; align-items: center; justify-content: space-between; margin: 0 2px 8px; }
    h2 { font: inherit; color: #3f3f3f; }
    .log { flex: 1; min-height: 0; overflow-y: auto; overscroll-behavior: contain; padding: 10px; background-size: 64px 64px; image-rendering: pixelated; border: 2px solid; border-color: #373737 #fff #fff #373737; text-shadow: 2px 2px 0 #101010; scrollbar-color: #c0c0c0 #000; }
    .log p { overflow-wrap: anywhere; margin-bottom: 10px; }
    .note { font-size: 12px; line-height: 14px; color: #3f3f3f; margin: 8px 2px 0; }
    .you { color: #fff; } .who { color: #ffff55; } .you .who { color: #55ffff; }
    .a { white-space: pre-line; }
    .a[data-state=error] .words { color: #ff5555; }
    .a[data-state=waiting] .words::after { content: ""; display: inline-block; width: 10px; height: 2px; background: #fff; box-shadow: 2px 2px 0 #101010; animation: blink .8s steps(2, jump-none) infinite; }
    @keyframes blink { to { opacity: 0; } }
    .stone { background-size: 32px 32px; image-rendering: pixelated; border: 2px solid #000; box-shadow: inset 2px 2px 0 #ffffff66, inset -2px -4px 0 #00000066; padding: 6px 12px 9px; text-shadow: 2px 2px 0 #3f3f3f; }
    .stone:hover:not(:disabled) { background-color: #7c8ccc; background-blend-mode: screen; color: #ffffa0; }
    .stone:disabled { filter: brightness(.6); cursor: default; }
    .stone:focus-visible { border-color: #fff; outline: 0; }
    .examples { display: grid; gap: 6px; }
    .examples .stone { width: 100%; }
    form { display: flex; gap: 6px; margin-top: 10px; }
    input { flex: 1; min-width: 0; background: #000; border: 2px solid #a0a0a0; padding: 7px 8px; outline: 0; caret-color: #fff; }
    input:focus { border-color: #fff; }
    input::placeholder { color: #8a8a8a; opacity: 1; }
    .close { padding: 2px 9px 5px; }
    @media (max-width: 480px) {
      .corner { right: 12px; bottom: 12px; left: 12px; pointer-events: none; }
      .corner > * { pointer-events: auto; }
      .corner .panel { width: 100%; height: min(540px, calc(100dvh - 120px)); }
    }
    @media (prefers-reduced-motion: reduce) { .cube, .corner .panel:not([hidden]) { transition: none; animation: none; } }
  `;

  const here = document.getElementById("ask-here");
  const host = document.createElement("div");
  const shadow = host.attachShadow({ mode: "open" });
  shadow.innerHTML = `
    <style>${CSS}</style>
    <div class="root ${here ? "inline" : "corner"}">
      <section class="panel" id="panel" aria-label="Ask about Joud" ${here ? "" : "role=dialog hidden"}>
        <div class="head"><h2>Ask about Joud</h2>${here ? "" : `<button class="stone close" type="button" aria-label="Close">x</button>`}</div>
        <div class="log" aria-live="polite" tabindex="-1">
          <div class="examples">${EXAMPLES.map((e) => `<button class="stone" type="button">${e}</button>`).join("")}</div>
        </div>
        <form><input id="q" maxlength="500" autocomplete="off" required aria-label="Your question" placeholder="Ask a question" /><button class="stone" id="ask" type="submit">Ask</button></form>
        <p class="note">AI. Answers from Joud's profile, resume and GitHub.</p>
      </section>
      ${here ? "" : `<button class="block" type="button" aria-label="Ask about Joud" aria-expanded="false" aria-controls="panel"><span class="cube"><i></i><i></i><i></i><i></i><i></i></span><span class="tip" aria-hidden="true">Ask about Joud</span></button>`}
    </div>`;
  const $ = (s) => shadow.querySelector(s);
  const root = $(".root"), panel = $(".panel"), log = $(".log"), q = $("#q"), ask = $("#ask"), block = $(".block"), examples = $(".examples");
  shadow.querySelectorAll(".cube i").forEach((face) => (face.style.backgroundImage = BLOCK));
  shadow.querySelectorAll(".stone").forEach((b) => (b.style.backgroundImage = STONE));
  log.style.backgroundImage = DIRT;

  function line(kind, who, words) {
    const p = document.createElement("p"), name = document.createElement("span"), text = document.createElement("span");
    p.className = kind; p.dir = "auto";
    name.className = "who"; name.textContent = `<${who}> `;
    text.className = "words"; text.textContent = words;
    p.append(name, text);
    log.append(p);
    log.scrollTop = log.scrollHeight;
    return { p, text };
  }

  let busy = false;
  async function send(question) {
    question = question.trim();
    if (!question || busy) return;
    busy = ask.disabled = true;
    examples.remove();
    q.value = "";
    line("you", "You", question);
    const reply = line("a", "Joudbot", "");
    reply.p.dataset.state = "waiting";
    let words = DOWN, ok = false;
    try {
      const res = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question }) });
      words = (await res.json()).answer || DOWN;
      ok = res.ok;
    } catch { /* the visitor sees DOWN */ }
    reply.text.textContent = words;
    reply.p.dataset.state = ok ? "done" : "error";
    log.scrollTop = log.scrollHeight;
    busy = ask.disabled = false;
  }

  function toggle(open) {
    panel.hidden = !open;
    root.classList.toggle("open", open);
    block.setAttribute("aria-expanded", open);
    (open ? q : block).focus({ preventScroll: true });
  }

  $("form").addEventListener("submit", (e) => { e.preventDefault(); send(q.value); });
  examples.addEventListener("click", (e) => { if (e.target.matches("button")) { send(e.target.textContent); q.focus({ preventScroll: true }); } });
  if (block) {
    block.addEventListener("click", () => toggle(panel.hidden));
    $(".close").addEventListener("click", () => toggle(false));
    shadow.addEventListener("keydown", (e) => { if (e.key === "Escape" && !panel.hidden) toggle(false); });
  }
  (here || document.body).append(host);
})();
