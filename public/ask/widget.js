// The question block in the corner and the chat panel it opens. One file, no build step.
// <script src="/ask/widget.js" defer></script>                      the block, bottom right
// Every texture is drawn here in code. The font is modified from Monocraft (OFL, see blockfont-LICENSE.txt).
(() => {
  const DOWN = "The assistant is unavailable right now. You can write to Joud at jbitar@trincoll.edu.";
  const EXAMPLES = ["Why would a startup hire Joud?", "What does Joud do other than write code all day?", "What is TrayPal and who uses it?", "/help"];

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

  // No shadow root: from outside, a shadow root hides that the visitor is typing in an input, so page-wide
  // shortcuts fire on plain letters (the Vercel toolbar opened on "c"). Nesting under #joudbot keeps the styles apart.
  const font = new FontFace("Blockfont", `url("/ask/blockfont.woff2") format("woff2")`, { display: "swap" });
  document.fonts.add(font);

  const CSS = `
    @keyframes joudbot-rise { from { transform: translateY(16px); opacity: 0; } }
    @keyframes joudbot-arrive { from { opacity: 0; transform: translateY(10px); } }
    #joudbot { all: initial;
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
    .panel[hidden] { display: none; }
    .corner .panel:not([hidden]) { animation: joudbot-rise .16s steps(4); }
    .head { display: flex; align-items: center; justify-content: space-between; margin: 0 2px 8px; }
    h2 { font: inherit; color: #3f3f3f; }
    .log { flex: 1; min-height: 0; overflow-y: auto; overscroll-behavior: contain; padding: 10px; background-size: 64px 64px; image-rendering: pixelated; border: 2px solid; border-color: #373737 #fff #fff #373737; text-shadow: 2px 2px 0 #101010; scrollbar-color: #c0c0c0 #000; }
    .log p { overflow-wrap: anywhere; margin-bottom: 10px; animation: joudbot-arrive .18s cubic-bezier(.2,.8,.3,1); }
    .log a { color: #8080ff; text-decoration: underline 2px; text-underline-offset: 3px; }
    .log .row { margin-bottom: 3px; } .row + :not(.row) { margin-top: 10px; }
    .sys { color: #aaa; } .whisper { font-style: italic; } .acts { display: flex; gap: 8px; margin: 8px 0 2px; font-style: normal; color: #fff; } .sys.ok { color: #55ff55; } .sys.bad { color: #ff5555; } .sys b { font-weight: 400; color: #ffaa00; }
    .xp { position: relative; height: 10px; margin: 12px 0 0; background: #1c2a10; border: 2px solid #000; }
    .xp i { display: block; height: 100%; width: 0; background: #80ff20; box-shadow: inset 0 -2px 0 #4f9e14; transition: width .3s ease-out; }
    .xp.working i { transition: width 6s cubic-bezier(.1,.7,.3,1); }
    .xp::after { content: ""; position: absolute; inset: 0; background: repeating-linear-gradient(90deg, transparent 0 calc(5% - 2px), #000 calc(5% - 2px) 5%); }
    .xp b { position: absolute; left: 50%; top: -15px; transform: translateX(-50%); z-index: 1; font-weight: 400; color: #80ff20; text-shadow: 2px 0 #000, -2px 0 #000, 0 2px #000, 0 -2px #000; }
    .entry { position: relative; }
    .hints { position: absolute; left: 0; bottom: calc(100% + 4px); z-index: 2; list-style: none; background: #0a0a0af5; padding: 4px 0; min-width: 60%; max-width: 100%; }
    .hints[hidden] { display: none; }
    .hints li { padding: 1px 8px; color: #8a8a8a; cursor: pointer; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .hints .name { color: #fff; margin-right: 8px; }
    .hints li[aria-selected=true] .name { color: #ffff55; }
    .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
    .note { font-size: 12px; line-height: 14px; color: #3f3f3f; margin: 8px 2px 0; }
    .clip { text-decoration: underline; cursor: pointer; } .clip:focus-within { color: #000; }
    #mic[aria-pressed=true] { background-color: #c33; background-blend-mode: multiply; }
    .you { color: #fff; } .who { color: #ffff55; } .you .who { color: #55ffff; }
    .a { white-space: pre-line; }
    /* the game's chat colors; its shadow is the same color at a quarter of the brightness */
    .c6 { color: #ffaa00; text-shadow: 2px 2px 0 #2a2a00; } .ca { color: #55ff55; text-shadow: 2px 2px 0 #153f15; }
    .cb { color: #55ffff; text-shadow: 2px 2px 0 #153f3f; } .cc { color: #ff5555; text-shadow: 2px 2px 0 #3f1515; }
    .cd { color: #ff55ff; text-shadow: 2px 2px 0 #3f153f; } .ce { color: #ffff55; text-shadow: 2px 2px 0 #3f3f15; }
    .a[data-state=error] .words { color: #ff5555; }
    .stone { background-size: 32px 32px; image-rendering: pixelated; border: 2px solid #000; box-shadow: inset 2px 2px 0 #ffffff66, inset -2px -4px 0 #00000066; padding: 6px 12px 9px; text-shadow: 2px 2px 0 #3f3f3f; }
    .stone:hover:not(:disabled) { background-color: #7c8ccc; background-blend-mode: screen; color: #ffffa0; }
    .stone:active:not(:disabled) { box-shadow: inset 2px 4px 0 #00000066, inset -2px -2px 0 #ffffff44; padding: 8px 12px 7px; }
    .stone:disabled { filter: brightness(.6); cursor: default; }
    .stone:focus-visible { border-color: #fff; outline: 0; }
    .examples { display: grid; gap: 6px; }
    .examples .stone { width: 100%; }
    form { display: flex; gap: 6px; margin-top: 6px; }
    input { flex: 1; min-width: 0; background: #000; border: 2px solid #a0a0a0; padding: 7px 8px; outline: 0; caret-color: #fff; }
    input:focus { border-color: #fff; }
    input::placeholder { color: #8a8a8a; opacity: 1; }
    .close { padding: 2px 9px 5px; }
    @media (max-width: 480px) {
      .hints { min-width: 100%; }
      .corner { right: 12px; bottom: 12px; left: 12px; pointer-events: none; }
      .corner > * { pointer-events: auto; }
      .corner .panel { width: 100%; height: min(540px, calc(100dvh - 120px)); }
    }
    @media (prefers-reduced-motion: reduce) { .cube, .corner .panel:not([hidden]), .log p, .xp i { transition: none; animation: none; } }
    }
  `;

  const host = document.createElement("div");
  host.id = "joudbot";
  host.innerHTML = `
    <style>${CSS}</style>
    <div class="root corner">
      <section class="panel" id="panel" aria-label="Ask about Joud" role="dialog" hidden>
        <div class="head"><h2>Ask about Joud</h2><button class="stone close" type="button" aria-label="Close">x</button></div>
        <div class="log" tabindex="-1">
          <div class="examples">${EXAMPLES.map((e) => `<button class="stone" type="button">${e}</button>`).join("")}</div>
        </div>
        <p class="sr" role="status"></p>
        <div class="xp" aria-hidden="true"><i></i><b></b></div>
        <div class="entry"><ul class="hints" id="hints" role="listbox" aria-label="Commands" hidden></ul>
        <form><input id="q" maxlength="500" autocomplete="off" autocapitalize="off" spellcheck="false" required role="combobox" aria-expanded="false" aria-controls="hints" aria-autocomplete="list" aria-label="Your question" placeholder="Ask, or / for commands" /><button class="stone" id="mic" type="button" aria-pressed="false">Speak</button><button class="stone" id="ask" type="submit">Ask</button></form></div>
        <p class="note">AI. Answers from Joud's profile, resume and GitHub. <label class="clip">Send a recording<input class="sr" id="clip" type="file" accept="audio/*" /></label></p>
      </section>
      <button class="block" type="button" aria-label="Ask about Joud" aria-expanded="false" aria-controls="panel"><span class="cube"><i></i><i></i><i></i><i></i><i></i></span><span class="tip" aria-hidden="true">Ask about Joud</span></button>
    </div>`;
  const $ = (s) => host.querySelector(s);
  const root = $(".root"), panel = $(".panel"), log = $(".log"), q = $("#q"), ask = $("#ask"), block = $(".block"), examples = $(".examples");
  host.querySelectorAll(".cube i").forEach((face) => (face.style.backgroundImage = BLOCK));
  host.querySelectorAll(".stone").forEach((b) => (b.style.backgroundImage = STONE));
  log.style.backgroundImage = DIRT;

  const status = $("[role=status]"), hints = $(".hints"), xp = $(".xp");
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const down = () => (log.scrollTop = log.scrollHeight);

  // add a line to the chat; parts are strings and nodes
  function line(kind, ...parts) {
    const p = document.createElement("p");
    p.className = kind; p.dir = "auto";
    p.append(...parts);
    log.append(p);
    down();
    return p;
  }
  function span(name, words) {
    const e = document.createElement(name === "gold" ? "b" : "span");
    if (name !== "gold") e.className = name;
    e.textContent = words;
    return e;
  }
  function link(href, words) {
    const e = document.createElement("a");
    e.href = href; e.textContent = words;
    if (/^https?:/.test(href)) { e.target = "_blank"; e.rel = "noopener"; }
    return e;
  }
  const say = (words) => { line("sys", words); status.textContent = words; };
  const good = (words) => { line("sys ok", words); status.textContent = words; };
  const bad = (words) => { play("bass"); line("sys bad", words); status.textContent = words; };

  // while the answer is on its way, the line cycles random letters like the game's scrambled text
  function scramble(el) {
    if (still.matches) { el.textContent = "..."; return () => {}; }
    const letters = "ABCDEFGHJKLMNOPQRSTUVWXYZ0123456789#%&?";
    const tick = () => (el.textContent = Array.from({ length: 12 }, () => letters[Math.floor(Math.random() * letters.length)]).join(""));
    tick();
    const t = setInterval(tick, 50);
    return () => clearInterval(t);
  }
  // "§6TrayPal§r is" -> [["6", "TrayPal"], ["r", " is"]]
  const paint = (words) => ("§r" + words).split("§").slice(1).map((s) => [s[0], s.slice(1)]).filter(([, t]) => t);
  // type the answer out, about 120 characters a second, never longer than 2.5 seconds
  function type(el, words) {
    const runs = paint(words).map(([code, t]) => { const e = span(`c${code}`, ""); return { e, chars: [...t] }; });
    const total = runs.reduce((n, r) => n + r.chars.length, 0);
    const show = (n) => { for (const { e, chars } of runs) { const t = chars.slice(0, Math.max(0, n)).join(""); if (e.textContent !== t) e.textContent = t; n -= chars.length; } down(); };
    el.replaceChildren(...runs.map((r) => r.e));
    if (still.matches || document.hidden) { show(total); return Promise.resolve(); }
    const speed = Math.max(0.12, total / 2500), start = performance.now();
    return new Promise((done) => {
      const finish = () => { show(total); done(); };
      const hidden = setTimeout(finish, 4000);                 // a background tab stops animation frames
      requestAnimationFrame(function step(now) {
        const n = Math.max(1, Math.floor((now - start) * speed));
        if (n >= total) { clearTimeout(hidden); return finish(); }
        show(n);
        requestAnimationFrame(step);
      });
    });
  }

  // ---- sounds, all generated here: the game's own sound files belong to Mojang
  let audio, master, rainfall, noiseBuffer, muted = false;
  try { muted = localStorage.getItem("ask-sound") === "off"; } catch { /* storage blocked: the choice lasts until the page closes */ }
  function ready() {                                             // browsers allow sound only after a click or a key
    if (muted) return false;
    const Audio = window.AudioContext || window.webkitAudioContext;
    if (!Audio) return false;
    if (!audio) {
      audio = new Audio();
      master = audio.createGain(); master.gain.value = 0.35; master.connect(audio.destination);
      noiseBuffer = audio.createBuffer(1, audio.sampleRate * 2, audio.sampleRate);
      const d = noiseBuffer.getChannelData(0);
      for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    }
    if (audio.state === "suspended") audio.resume().catch(() => {});
    return true;
  }
  function tone(type, from, to, length, volume, wait = 0) {
    const t = audio.currentTime + wait, o = audio.createOscillator(), g = audio.createGain();
    o.type = type;
    o.frequency.setValueAtTime(from, t);
    o.frequency.exponentialRampToValueAtTime(to, t + length);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(volume, t + 0.005);
    g.gain.exponentialRampToValueAtTime(0.0001, t + length);
    o.connect(g).connect(master);
    o.start(t); o.stop(t + length + 0.02);
  }
  function hiss(frequency, length, volume) {
    const t = audio.currentTime, n = audio.createBufferSource(), f = audio.createBiquadFilter(), g = audio.createGain();
    n.buffer = noiseBuffer; f.type = "bandpass"; f.frequency.value = frequency;
    g.gain.setValueAtTime(volume, t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + length);
    n.connect(f).connect(g).connect(master);
    n.start(t, Math.random()); n.stop(t + length);
  }
  const bell = (pitch, wait = 0) => { tone("sine", pitch, pitch, 0.35, 0.4, wait); tone("sine", pitch * 2.76, pitch * 2.76, 0.12, 0.14, wait); };
  const SOUNDS = {
    click: () => { hiss(1900, 0.03, 0.9); tone("triangle", 620, 420, 0.045, 0.5); },
    pop: () => tone("sine", 320 + Math.random() * 80, 860, 0.08, 0.6),
    ding: () => bell(1100 + Math.random() * 350),
    level: () => [784, 988, 1175, 1568].forEach((f, i) => bell(f, i * 0.09)),
    bass: () => { tone("triangle", 98, 92, 0.28, 0.9); tone("square", 98, 92, 0.1, 0.12); },
    warp: () => { tone("sawtooth", 180, 1300, 0.4, 0.12); tone("sine", 900, 240, 0.4, 0.35); },
  };
  const play = (name) => { try { if (ready()) SOUNDS[name](); } catch { /* sound is never worth an error */ } };
  function rainSound(on) {
    rainfall?.stop(); rainfall = null;
    if (!on || !ready()) return;
    const f = audio.createBiquadFilter(), g = audio.createGain();
    f.type = "lowpass"; f.frequency.value = 1500; g.gain.value = 0.11;
    rainfall = audio.createBufferSource();
    rainfall.buffer = noiseBuffer; rainfall.loop = true;
    rainfall.connect(f).connect(g).connect(master);
    rainfall.start();
  }
  document.addEventListener("visibilitychange", () => { if (audio) document.hidden ? audio.suspend() : audio.resume().catch(() => {}); });

  let level = 0;
  function experience(working) {
    xp.classList.toggle("working", working);
    if (working) { xp.firstElementChild.style.width = "85%"; return; }
    xp.firstElementChild.style.width = "100%";
    xp.lastElementChild.textContent = ++level;
    play(level % 5 ? "ding" : "level");
    setTimeout(() => { if (!busy) xp.firstElementChild.style.width = "0"; }, 450);
  }

  // ---- commands: run here or saved by the route, never sent to the model
  let fetched;
  const record = () => (fetched ??= fetch("/api/chat").then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).catch((e) => { fetched = null; throw e; }));
  const list = (title, rows) => { line("sys", span("gold", title)); rows.forEach((parts) => line("sys row", "- ", ...parts)); status.textContent = `${title} ${rows.length} listed.`; };
  const PLACES = { home: "/", projects: "/projects", traypal: "/projects/traypal", tradepulse: "/projects/tradepulse", doctors: "/projects/doctor-sites", blog: "/blog" };
  const COMMANDS = {
    help: { does: "list the commands", run: () => list("Commands", Object.entries(COMMANDS).map(([n, c]) => [span("gold", `/${n}${c.args ? ` ${c.args.join("|")}` : c.text ? ` ${c.text}` : ""}`), ` ${c.does}`])) },
    projects: { does: "what Joud has shipped", run: async () => list("Shipped projects", (await record()).projects.map((p) => [p.url ? link(p.url, p.name) : p.name])) },
    project: { does: "the four questions for one project", text: "<name>", run: async (name) => {
      const x = (await record()).projects.find((p) => p.name.toLowerCase() === name.toLowerCase());
      if (!x) return bad(`No shipped project called ${name}. Type /projects for the list.`);
      const asked = [["What is this?", "what_is_this"], ["Why this choice?", "why_this_choice"], ["What breaks?", "what_breaks"], ["What did I learn?", "what_did_i_learn"]];
      list(x.name, asked.map(([label, key]) => [span("gold", label), ` ${x[key] || "Not written yet."}`]));
    } },
    skills: { does: "skills, with the project behind each", run: async () => list("Skills", (await record()).skills.map((x) => [`${x.name} (${x.evidence})`])) },
    notyet: { does: "what he has skipped, and why", run: async () => list("Not yet", (await record()).not_yet.map((x) => [`${x.name}. ${x.why}`])) },
    tp: { does: "go to a page", args: Object.keys(PLACES), run: (to) => { play("warp"); good(`Teleported you to ${to}`); setTimeout(() => location.assign(PLACES[to]), 500); } },
    give: { does: "get his CV", args: ["cv"], run: () => { play("pop"); const p = line("sys ok", "Gave 1 ", link("/cv.pdf", "[Joud's CV]"), " to you"); p.querySelector("a").target = "_blank"; status.textContent = "Gave 1 CV to you"; } },
    msg: { does: "leave Joud a message", text: "<message>", run: async (words) => {
      const p = line("sys whisper", `You whisper to Joud: ${words}`);
      if (!await deliver(words)) p.remove();
    } },
    sound: { does: "turn the sounds on or off", args: ["on", "off"], run: (to) => {
      muted = to === "off";
      try { localStorage.setItem("ask-sound", to); } catch { /* storage blocked */ }
      if (to === "off") { rainSound(false); audio?.suspend(); } else { play("ding"); rainSound(raining); }
      good(`Turned the sounds ${to}`);
    } },
    weather: { does: "change the weather here", args: ["rain", "snow", "clear"], run: (kind) => weather(kind) },
    clear: { does: "clear the chat", run: () => { log.replaceChildren(); status.textContent = "Chat cleared"; } },
  };
  async function deliver(words) {
    const res = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message: words }) });
    const said = (await res.json()).answer;
    if (res.ok) { play("pop"); good(said); } else bad(said);
    return res.ok;
  }
  // the chatbot can only write a draft; the visitor's press on Send is what sends it
  function offer(draft) {
    const yes = document.createElement("button"), no = document.createElement("button");
    yes.type = no.type = "button"; yes.className = no.className = "stone"; yes.style.backgroundImage = no.style.backgroundImage = STONE;
    yes.textContent = "Send"; no.textContent = "Cancel";
    const acts = document.createElement("span");
    acts.className = "acts"; acts.append(yes, no);
    const p = line("sys whisper", `To Joud: ${draft}`, acts);
    yes.addEventListener("click", async () => {
      yes.disabled = no.disabled = true;
      let sent = false;
      try { sent = await deliver(draft); } catch { bad("That did not reach the server, so nothing was sent. Try again."); }
      if (sent) { acts.remove(); q.focus({ preventScroll: true }); } else yes.disabled = no.disabled = false;
    });
    no.addEventListener("click", () => { p.remove(); say("Message cancelled"); q.focus({ preventScroll: true }); });
  }
  async function command(text) {
    const [, typed, rest] = text.match(/^\/(\S*)\s*([^]*)$/), name = typed.toLowerCase(), arg = rest.trim().toLowerCase();
    const c = Object.hasOwn(COMMANDS, name) ? COMMANDS[name] : null;
    if (!c) return bad(`Unknown command: /${name}. Type /help for the list.`);
    if (c.args && !c.args.includes(arg)) return bad(`Usage: /${name} ${c.args.join("|")}`);
    if (c.text && !arg) return bad(`Usage: /${name} ${c.text}`);
    try { await c.run(c.text ? rest.trim() : arg); } catch { bad("That did not reach the server, so nothing was saved or loaded. Try again."); }
  }

  let sky, frame, raining = false;
  function weather(kind) {
    cancelAnimationFrame(frame); sky?.remove(); sky = null;
    raining = kind === "rain" && !still.matches;
    rainSound(raining);
    if (kind === "clear") return good("Set the weather to clear");
    if (still.matches) return say("Your device asks for less motion, so the weather stays clear.");
    sky = document.createElement("canvas");
    Object.assign(sky.style, { position: "fixed", inset: "0", width: "100vw", height: "100vh", pointerEvents: "none", zIndex: "2147482000", imageRendering: "pixelated" });
    document.body.append(sky);
    const g = sky.getContext("2d"), rain = kind === "rain", size = 3;
    const fit = () => { sky.width = Math.ceil(innerWidth / size); sky.height = Math.ceil(innerHeight / size); };
    fit();
    const drops = Array.from({ length: rain ? 150 : 110 }, () => ({ x: Math.random(), y: Math.random(), v: (rain ? 1.1 : 0.12) * (0.7 + Math.random() * 0.6), s: Math.random() * 6 }));
    let last = performance.now();
    frame = requestAnimationFrame(function fall(now) {
      if (!sky) return;
      if (sky.width !== Math.ceil(innerWidth / size) || sky.height !== Math.ceil(innerHeight / size)) fit();
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      g.clearRect(0, 0, sky.width, sky.height);
      g.fillStyle = rain ? "rgba(96,132,220,.55)" : "rgba(255,255,255,.85)";
      for (const d of drops) {
        d.y += d.v * dt;
        if (d.y > 1) { d.y = -0.05; d.x = Math.random(); }
        const x = Math.floor((d.x + (rain ? 0 : Math.sin(now / 900 + d.s) * 0.008)) * sky.width), y = Math.floor(d.y * sky.height);
        g.fillRect(x, y, rain ? 1 : 2, rain ? 6 : 2);
      }
      frame = requestAnimationFrame(fall);
    });
    good(`Set the weather to ${kind}`);
  }

  // ---- the list that opens on "/", and the up arrow for earlier messages
  let options = [], chosen = 0;
  function suggest() {
    const text = q.value.toLowerCase(), [, name, arg] = text.match(/^\/(\S*)(?:\s+(.*))?$/) || [];
    options = [];
    if (name !== undefined) {
      const c = Object.hasOwn(COMMANDS, name) ? COMMANDS[name] : null;
      if (/\s/.test(text)) options = (c?.args || []).filter((x) => x.startsWith(arg || "") && x !== arg).map((x) => [`/${name} ${x}`, ""]);
      else options = Object.entries(COMMANDS).filter(([n, x]) => n.startsWith(name) && (n !== name || x.args || x.text)).map(([n, x]) => [`/${n}${x.args || x.text ? " " : ""}`, x.does]);
    }
    chosen = 0;
    draw();
  }
  function draw() {
    hints.hidden = !options.length;
    q.setAttribute("aria-expanded", !!options.length);
    hints.replaceChildren(...options.map(([value, does], i) => {
      const li = document.createElement("li");
      li.id = `hint-${i}`; li.role = "option"; li.ariaSelected = i === chosen;
      li.append(span("name", value.trim()), does ? ` ${does}` : "");
      li.addEventListener("pointerdown", (e) => { e.preventDefault(); chosen = i; complete(); });
      return li;
    }));
    if (options.length) q.setAttribute("aria-activedescendant", `hint-${chosen}`); else q.removeAttribute("aria-activedescendant");
  }
  function complete() { q.value = options[chosen][0]; q.focus({ preventScroll: true }); suggest(); }

  const sent = [];
  let back = 0;
  q.addEventListener("input", suggest);
  q.addEventListener("blur", () => { options = []; draw(); });
  q.addEventListener("keydown", (e) => {
    const up = e.key === "ArrowUp", dn = e.key === "ArrowDown";
    if (options.length) {
      if (up || dn) { e.preventDefault(); chosen = (chosen + (up ? -1 : 1) + options.length) % options.length; draw(); }
      else if (e.key === "Tab" && !e.shiftKey) { e.preventDefault(); complete(); }
      else if (e.key === "Escape") { e.stopPropagation(); options = []; draw(); }
    } else if ((up || dn) && sent.length) {
      e.preventDefault();
      back = Math.min(sent.length, Math.max(0, back + (up ? 1 : -1)));
      q.value = back ? sent[sent.length - back] : "";
    }
  });

  let busy = false;
  async function send(question) {
    question = question.trim();
    if (!question || busy) return;
    sent.push(question); back = 0;
    play("click");
    examples.remove();
    q.value = ""; options = []; draw();
    if (question.startsWith("/")) { line("sys", question); return command(question); }
    busy = ask.disabled = true;
    line("you", span("who", "<You> "), span("words", question));
    const text = span("words", ""), reply = line("a", span("who", "<Joudbot> "), text);
    reply.dataset.state = "waiting";
    status.textContent = "Waiting for an answer";
    const stop = scramble(text);
    experience(true);
    let words = DOWN, ok = false, draft;
    try {
      const res = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question, colors: true }) });
      ({ answer: words = DOWN, draft } = await res.json());
      ok = res.ok;
    } catch { /* the visitor sees DOWN */ }
    stop();
    play(ok ? "pop" : "bass");
    status.textContent = paint(words).map(([, t]) => t).join("");
    reply.dataset.state = ok ? "typing" : "error";
    await type(text, words);
    reply.dataset.state = ok ? "done" : "error";
    if (ok && draft) offer(draft);
    busy = ask.disabled = false;
    experience(false);
  }

  // ---- speaking: the page sends only the recording and gets back text and sound
  const mic = $("#mic"), clip = $("#clip"), RECORD_MS = 30_000;
  let recorder, player;
  async function speakUp(recording, kind) {
    if (busy) return;
    if (recording.size > 4 * 1024 * 1024) return bad("That recording is too big. Please keep it under 30 seconds.");
    examples.remove();
    busy = ask.disabled = mic.disabled = true;
    const asked = span("words", "..."), text = span("words", "");
    line("you", span("who", "<You> "), asked);
    const reply = line("a", span("who", "<Joudbot> "), text);
    reply.dataset.state = "waiting";
    status.textContent = "Listening to your recording";
    const stop = scramble(text);
    experience(true);
    let r = {}, ok = false;
    try {
      const res = await fetch("/api/voice", { method: "POST", headers: { "Content-Type": kind }, body: recording });
      r = await res.json();
      ok = res.ok;
    } catch { /* the visitor sees DOWN */ }
    stop();
    play(ok ? "pop" : "bass");
    asked.textContent = r.transcript || "(nothing heard)";
    const words = r.answer || DOWN;
    status.textContent = `You asked: ${r.transcript || "nothing heard"}. ` + paint(words).map(([, t]) => t).join("");
    reply.dataset.state = ok ? "typing" : "error";
    if (r.audio_b64 && !muted) {
      player?.pause();
      player = new Audio(`data:audio/mpeg;base64,${r.audio_b64}`);
      player.play().catch(() => {});                              // a browser may block sound; the words are on the page
    }
    await type(text, words);
    reply.dataset.state = ok ? "done" : "error";
    if (r.tts_error) say(r.tts_error);
    if (ok && r.draft) offer(r.draft);
    busy = ask.disabled = mic.disabled = false;
    experience(false);
  }
  async function record30() {
    if (recorder?.state === "recording") return recorder.stop();
    if (busy) return;
    player?.pause();
    let stream;
    try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); } catch { return bad("I can't use the microphone here. Send a recording below, or type your question."); }
    const parts = [];
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = (e) => parts.push(e.data);
    const limit = setTimeout(() => recorder.stop(), RECORD_MS);
    recorder.onstop = () => {
      clearTimeout(limit);
      stream.getTracks().forEach((t) => t.stop());
      mic.textContent = "Speak"; mic.setAttribute("aria-pressed", false);
      const kind = recorder.mimeType || "audio/webm";
      speakUp(new Blob(parts, { type: kind }), kind);
    };
    recorder.start();
    mic.textContent = "Stop"; mic.setAttribute("aria-pressed", true);
    status.textContent = "Recording. Press Stop when you are done.";
  }
  mic.addEventListener("click", record30);
  clip.addEventListener("change", () => { const f = clip.files[0]; clip.value = ""; if (f) speakUp(f, f.type || "audio/mpeg"); });

  function toggle(open) {
    play(open ? "pop" : "click");
    panel.hidden = !open;
    root.classList.toggle("open", open);
    block.setAttribute("aria-expanded", open);
    (open ? q : block).focus({ preventScroll: true });
  }

  $("form").addEventListener("submit", (e) => { e.preventDefault(); send(q.value); });
  examples.addEventListener("click", (e) => { if (e.target.matches("button")) { send(e.target.textContent); q.focus({ preventScroll: true }); } });
  block.addEventListener("click", () => toggle(panel.hidden));
  $(".close").addEventListener("click", () => toggle(false));
  host.addEventListener("keydown", (e) => { if (e.key === "Escape" && !panel.hidden) toggle(false); });
  document.body.append(host);
})();
