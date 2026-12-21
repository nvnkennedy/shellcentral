/* Shell Central site: motion, and the sketches each page lets you try.
   Loaded after site.js on every page; each part runs only where its elements exist.
   The sketches behave like the program but are drawn for the site. Command output in the
   CLI terminal, the install replay and the PowerShell tab was recorded from Shell Central
   1.7.0 on Windows, with a new state folder and no serial port plugged in. The saved
   sessions in it are examples made for the recording. Log and console lines in the other
   sketches are samples and are marked as such where they show.                          */
(function () {
  "use strict";

  var REC = "1.7.0";                 /* the version the recorded output is from */
  var calm = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var el = function (tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  };
  function two(n) { return (n < 10 ? "0" : "") + n; }
  function wait(ms) { return new Promise(function (ok) { setTimeout(ok, calm ? 0 : ms); }); }
  function copy(text, then) {
    try { navigator.clipboard.writeText(text).then(then || function () {}, function () {}); } catch (e) {}
  }
  var toastEl = null, toastTimer = null;
  function toast(text) {
    if (!toastEl) { toastEl = el("div", "toast"); toastEl.setAttribute("role", "status"); document.body.appendChild(toastEl); }
    toastEl.textContent = text;
    toastEl.classList.add("on");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove("on"); }, 1800);
  }
  /* type text into a node, a character at a time; `alive` says whether this run still counts */
  function typeInto(node, text, alive, speed) {
    if (calm) { node.textContent = text; return Promise.resolve(); }
    node.classList.add("caret");
    var i = 0;
    return new Promise(function (ok) {
      (function step() {
        if (!alive()) { node.classList.remove("caret"); return ok(); }
        node.textContent = text.slice(0, i);
        if (i++ >= text.length) { node.classList.remove("caret"); return ok(); }
        setTimeout(step, speed || 22);
      })();
    });
  }
  function onSeen(node, fn, part) {
    if (!node) return;
    if (!("IntersectionObserver" in window)) return fn();
    new IntersectionObserver(function (en, ob) {
      if (en[0].isIntersecting) { ob.disconnect(); fn(); }
    }, { threshold: part || 0.4 }).observe(node);
  }

  /* the three front-ends have an icon each: a window, a prompt, a pair of braces */
  var ICON = {
    gui: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18"/><path d="M10 12.5l5.5 2-2.4 1-1 2.4z"/>',
    cli: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 10l3 2.5L7 15"/><path d="M12.5 15H17"/>',
    py: '<path d="M8 4c-2 0-3 1-3 3v2c0 1.5-1 2.5-2 3 1 .5 2 1.5 2 3v2c0 2 1 3 3 3"/><path d="M16 4c2 0 3 1 3 3v2c0 1.5 1 2.5 2 3-1 .5-2 1.5-2 3v2c0 2-1 3-3 3"/>'
  };
  function icon(kind) {
    var s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("class", "ic ic-" + kind); s.setAttribute("aria-hidden", "true");
    s.innerHTML = ICON[kind];
    return s;
  }

  /* GUI, CLI and Python: a card each, with its icon. The GUI steps are numbered, and the
     names of buttons and menus look like buttons. CLI and Python sit side by side when
     their lines are short enough. */
  $$(".mode").forEach(function (m) {
    var t = $(".tag", m); if (!t) return;
    var kind = t.classList.contains("gui") ? "gui" : t.classList.contains("cli") ? "cli" : t.classList.contains("py") ? "py" : "";
    m.setAttribute("data-kind", kind);
    if (!kind) return;
    m.classList.add("card");
    t.insertBefore(icon(kind), t.firstChild);
    var pre = $("pre", m);
    if (pre && Math.max.apply(null, pre.textContent.split("\n").map(function (l) { return l.length; })) > 56) m.classList.add("long");
    /* a path written as "A › B › C" becomes three button names */
    var step = kind === "gui" && $(".step", m);
    if (step && !$("b", step) && step.textContent.indexOf("›") >= 0) {
      var parts = step.textContent.split("›"); step.textContent = "";
      parts.forEach(function (p, i) {
        if (i) step.appendChild(el("s", "", "›"));
        step.appendChild(el("b", "", p.trim()));
      });
    }
  });
  $$(".mode.card").forEach(function (m) {
    if (m.parentNode.classList.contains("ways3")) return;
    var box = el("div", "ways3"), n = m, codes = 0, long = false;
    m.parentNode.insertBefore(box, m);
    while (n && n.classList && n.classList.contains("mode")) {
      var next = n.nextElementSibling;
      if (n.getAttribute("data-kind") !== "gui") { codes++; if (n.classList.contains("long")) long = true; }
      box.appendChild(n); n = next;
    }
    if (long || codes !== 2) box.classList.add("stack");
  });
  [["gui", ".dot-gui"], ["cli", ".dot-cli"], ["py", ".dot-py"]].forEach(function (p) {
    $$(p[1]).forEach(function (d) { d.parentNode.replaceChild(icon(p[0]), d); });
  });
  $$(".pad-out div[data-kind]").forEach(function (d) {
    var dot = $("i", d); if (dot) dot.parentNode.replaceChild(icon(d.getAttribute("data-kind")), dot);
  });

  /* ══ on every page ═════════════════════════════════════════════════ */

  /* sections come in as you reach them; what is on screen at the start is left alone */
  var reveal = function () {};
  if (!calm && "IntersectionObserver" in window) {
    var spy = new IntersectionObserver(function (seen) {
      seen.forEach(function (s) { if (s.isIntersecting) { s.target.classList.add("rv-in"); spy.unobserve(s.target); } });
    }, { rootMargin: "0px 0px -8% 0px" });
    reveal = function (nodes) {
      nodes.forEach(function (n) {
        if (n.classList.contains("rv") || n.getBoundingClientRect().top < innerHeight * 0.92) return;
        n.classList.add("rv"); spy.observe(n);
      });
    };
    reveal($$(".feature, .pair, .ways-grid, .install-grid > div, .release-grid > *, .band.closing"));
  }

  /* how far down a long page you are, and a way back up */
  if (document.documentElement.scrollHeight > innerHeight * 2.2) {
    var bar = el("div", "progress"); document.body.appendChild(bar);
    var up = el("button", "totop", "Top"); up.type = "button"; up.setAttribute("aria-label", "Back to the top");
    up.addEventListener("click", function () { scrollTo({ top: 0, behavior: calm ? "auto" : "smooth" }); });
    document.body.appendChild(up);
    var tick = false;
    addEventListener("scroll", function () {
      if (tick) return; tick = true;
      requestAnimationFrame(function () {
        tick = false;
        var max = document.documentElement.scrollHeight - innerHeight;
        bar.style.width = (max > 0 ? scrollY / max * 100 : 0) + "%";
        up.classList.toggle("on", scrollY > innerHeight);
      });
    }, { passive: true });
  }

  /* every block of commands gets a Copy button */
  $$(".code").forEach(function (box) {
    if ($(".copy", box) || !$("pre", box)) return;
    var b = el("button", "copy", "Copy"); b.type = "button";
    b.addEventListener("click", function () {
      copy($("pre", box).textContent, function () {
        b.textContent = "Copied"; b.classList.add("ok");
        setTimeout(function () { b.textContent = "Copy"; b.classList.remove("ok"); }, 1400);
      });
    });
    /* in a GUI / CLI / Python card the button sits in the card's header */
    var card = box.closest(".mode.card"), head = card && $(".tag", card);
    if (head) head.appendChild(b); else box.insertBefore(b, box.firstChild);
  });

  /* the top bar's height, for what sticks under it */
  var nav = $(".nav");
  function navHeight() { if (nav) document.documentElement.style.setProperty("--navh", nav.offsetHeight + "px"); }
  navHeight(); addEventListener("resize", navHeight);

  /* ══ the sketches ══════════════════════════════════════════════════ */

  /* session tabs and the terminal. Each tab opens with the three-line intro the program
     writes into a new terminal (its texts and colours are the program's own). */
  if ($("#termwin")) (function () {
    /* the words the terminal colours in plain output, as the program has them */
    var WORDS = [
      [/\b(error|errors|fail|failed|failure|fatal|denied|refused|unable|exception|panic|critical|segfault|traceback|timeout|timed out)\b/gi, "hl-red"],
      [/\b(warning|warn|deprecated|caution)\b/gi, "hl-amber"],
      [/\b(success|successful|succeeded|passed|connected|enabled|completed|online|active|listening|started|running|ready)\b/gi, "hl-green"]
    ];
    var SESS = {
      ssh: { chips: [["SSH session", "green", 1], ["lab-qnx", "purple", 1], ["root@192.168.1.50:22", "grey", 0], ["QNX", "teal", 0]],
        prompt: "# ", types: true, state: "SSH session, connected",
        note: "a sketch: keys are echoed, no target answers" },
      serial: { chips: [["Serial session", "amber", 1], ["debug-board", "purple", 1], ["COM5 \u00b7 115200", "grey", 0]],
        state: "Serial session, COM5 open", note: "sample lines, coloured as the terminal colours them",
        lines: ["[  OK  ] Started OpenSSH server daemon.", "[  OK  ] Reached target Multi-User System.",
          "br0: link ready, 1000 Mbps full duplex", "nvme0: I/O error, dev nvme0n1, sector 0",
          "kernel: warning: CPU3 thermal throttle", "sshd: authentication failure for root",
          "app: self-test passed, system ready"] },
      local: { chips: [["PowerShell", "blue", 1], ["this PC", "grey", 0], ["C:\\Users\\you", "teal", 0]],
        prompt: "PS C:\\Users\\you> ", state: "Local terminal", note: "output recorded from Shell Central " + REC,
        replay: [["shellcentral --version", "shellcentral 1.7.0"],
          ["shellcentral sessions", "lab-qnx                  ssh     root@192.168.1.50:22\ntarget-ecu               ssh     root@192.168.1.60:22  via 192.168.1.20\ndebug-board              serial  COM5"]] }
    };
    var out = $("#tw-out"), quick = $("#tw-quick"), state = $("#tw-state"), note = $("#tw-note");
    var run = 0, now = "ssh", line = null, opened = {};

    function bottom() { out.scrollTop = out.scrollHeight; }
    function intro(s) {
      var box = el("div", "intro");
      box.appendChild(el("span", "intro-t", "\u2022 Shell Central " + REC + " \u2022"));
      s.chips.forEach(function (c) { box.appendChild(el(c[2] ? "b" : "span", (c[2] ? "" : "c ") + "c-" + c[1], c[0])); });
      box.appendChild(el("span", "intro-b", "SSH / serial / SFTP toolkit"));
      out.appendChild(box); out.appendChild(document.createTextNode("\n"));
    }
    function words(into, text) {
      var marks = [], at = 0;
      WORDS.forEach(function (w) { var m; w[0].lastIndex = 0; while ((m = w[0].exec(text))) marks.push([m.index, m.index + m[0].length, w[1]]); });
      marks.sort(function (a, b) { return a[0] - b[0]; });
      marks.forEach(function (k) {
        if (k[0] < at) return;
        into.appendChild(document.createTextNode(text.slice(at, k[0])));
        into.appendChild(el("span", k[2], text.slice(k[0], k[1]))); at = k[1];
      });
      into.appendChild(document.createTextNode(text.slice(at)));
    }
    function prompt() {
      out.appendChild(el("span", "t-p", SESS[now].prompt));
      line = el("span", "t-c"); out.appendChild(line);
      var caret = el("span", "caret"); caret.id = "tw-caret"; out.appendChild(caret);
      bottom();
    }
    function endLine(mark) {
      var caret = $("#tw-caret"); if (caret) caret.parentNode.removeChild(caret);
      if (mark) out.appendChild(document.createTextNode(mark));
      out.appendChild(document.createTextNode("\n")); line = null;
    }
    function open(key) {
      var s = SESS[key], mine = ++run, dot = $('[data-sess="' + key + '"] .st');
      now = key; line = null;
      $$("[data-sess]").forEach(function (b) { b.setAttribute("aria-selected", String(b.getAttribute("data-sess") === key)); });
      $$("button[data-q]", quick).forEach(function (b) { b.disabled = !s.types; });
      out.textContent = ""; note.textContent = s.note;
      var first = !opened[key]; opened[key] = true;
      if (first) { dot.className = "st busy"; state.textContent = "Connecting\u2026"; }
      wait(first ? 650 : 0).then(function () {
        if (mine !== run) return;
        dot.className = "st up"; state.textContent = s.state;
        intro(s);
        if (s.types) return prompt();
        if (s.lines) {
          var n = 0;
          return (function next() {
            if (mine !== run || n >= s.lines.length) return;
            var text = s.lines[n++], row = el("span");
            if (text.indexOf("[  OK  ]") === 0) {
              row.appendChild(el("span", "hl-dim", "[")); row.appendChild(el("span", "hl-green", "  OK  "));
              row.appendChild(el("span", "hl-dim", "]")); text = text.slice(8);
            }
            words(row, text + "\n"); out.appendChild(row); bottom();
            setTimeout(next, calm ? 0 : 380);
          })();
        }
        var k = 0;
        (function play() {
          if (mine !== run) return;
          out.appendChild(el("span", "t-p", s.prompt));
          var c = el("span", "t-c"); out.appendChild(c);
          if (k >= s.replay.length) { c.className = "caret"; return bottom(); }
          var r = s.replay[k++];
          typeInto(c, r[0], function () { return mine === run; }, 26).then(function () {
            if (mine !== run) return;
            out.appendChild(document.createTextNode("\n"));
            out.appendChild(el("span", "t-o", r[1] + "\n")); bottom();
            setTimeout(play, calm ? 0 : 500);
          });
        })();
      });
    }
    function send(text) {            /* a Quick button types its command and presses Enter */
      if (!line) return;
      line.textContent = text; endLine(); prompt();
    }
    $$("[data-sess]").forEach(function (b) { b.addEventListener("click", function () { open(b.getAttribute("data-sess")); }); });
    $$("button[data-q]", quick).forEach(function (b) { b.addEventListener("click", function () { send(b.getAttribute("data-q")); }); });
    $("#tw-ctrlc").addEventListener("click", function () { if (line) { endLine("^C"); prompt(); } });
    $("#tw-clear").addEventListener("click", function () {
      if (!SESS[now].types) return open(now);
      out.textContent = ""; prompt();
    });
    out.addEventListener("keydown", function (e) {
      if (!line) return;
      if (e.ctrlKey && (e.key === "c" || e.key === "C")) { e.preventDefault(); endLine("^C"); return prompt(); }
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === "Enter") { e.preventDefault(); endLine(); return prompt(); }
      if (e.key === "Backspace") { e.preventDefault(); line.textContent = line.textContent.slice(0, -1); return; }
      if (e.key.length === 1) { e.preventDefault(); line.textContent += e.key; bottom(); }
    });
    $$("[data-sess] .st").forEach(function (d) { d.className = "st up"; });
    onSeen(out, function () { open("ssh"); }, 0.3);
  })();

  /* a session's Logs page: a preset, a regex filter, and lines in the colour of their level */
  if ($("#lg-out")) (function () {
    var LINES = [
      ["systemd[1]", "Started OpenSSH server daemon."],
      ["systemd[1]", "Reached target Multi-User System."],
      ["kernel", "br0: link ready, 1000 Mbps full duplex"],
      ["sshd[412]", "Server listening on 0.0.0.0 port 22."],
      ["kernel", "usb 1-1: new high-speed USB device number 4 using xhci_hcd"],
      ["app[512]", "debug: cache warm, 128 entries"],
      ["kernel", "nvme0: I/O error, dev nvme0n1, sector 0"],
      ["systemd[1]", "Starting Network Time Synchronization..."],
      ["kernel", "warning: CPU3 thermal throttle"],
      ["sshd[431]", "authentication failure for root"],
      ["app[512]", "self-test passed, system ready"],
      ["kernel", "eth0: link down"],
      ["app[512]", "connection refused by 192.168.1.60:5000, retrying in 2 s"],
      ["kernel", "eth0: link up, 100 Mbps full duplex"]
    ];
    /* the first rule that matches a line decides its colour, as in the program */
    var LEVELS = [
      [/\b(fatal|panic|critical|emerg|alert|error|err|fail(ed|ure)?|exception|traceback|denied|refused|segfault)\b/i, "red"],
      [/\b(warn(ing)?|deprecated|timeout|timed out|retry(ing)?)\b/i, "amber"],
      [/\b(debug|trace|verbose)\b/i, "dim"],
      [/\b(success(ful)?|passed|started|connected|ready|ok)\b/i, "green"]
    ];
    var MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    var out = $("#lg-out"), cmd = $("#lg-cmd"), filter = $("#lg-filter"), start = $("#lg-start"), pause = $("#lg-pause"),
      latest = $("#lg-latest"), count = $("#lg-count");
    var re = null, n = 0, total = 0, missed = 0, running = false, paused = false, timer = null, pin = true, seen = false, t0 = Date.now();

    function text() {
      var d = new Date(), kernel = cmd.selectedIndex === 1, raw;
      do { raw = LINES[n++ % LINES.length]; } while (kernel && raw[0] !== "kernel");
      if (kernel) return "[" + ("     " + ((Date.now() - t0) / 1000 + 412).toFixed(6)).slice(-12) + "] " + raw[1];
      return MONTHS[d.getMonth()] + " " + two(d.getDate()) + " " + two(d.getHours()) + ":" + two(d.getMinutes()) + ":" + two(d.getSeconds()) +
        " target " + raw[0] + ": " + raw[1];
    }
    function follow() { pin = true; missed = 0; latest.disabled = true; latest.textContent = "\u2193 Latest"; out.scrollTop = out.scrollHeight; }
    function add() {
      var t = text(), level = "";
      LEVELS.some(function (l) { if (l[0].test(t)) { level = l[1]; return true; } return false; });
      var row = el("span", "ln " + level, t);
      row.hidden = !!re && !re.test(t);
      out.appendChild(row);
      while (out.children.length > 400) out.removeChild(out.firstChild);
      total++; count.textContent = total + " lines";
      if (pin) out.scrollTop = out.scrollHeight;
      else if (!row.hidden) { missed++; latest.disabled = false; latest.textContent = "\u2193 Latest (+" + missed + ")"; }
    }
    function loop() { timer = null; if (!running || !seen) return; if (!paused) add(); timer = setTimeout(loop, 260 + (n * 97) % 520); }
    function go(on) {
      running = on; start.textContent = on ? "Stop" : "Start"; start.classList.toggle("solid", !on);
      clearTimeout(timer); timer = null;
      if (on) loop();
    }
    out.addEventListener("scroll", function () {
      if (out.scrollHeight - out.scrollTop - out.clientHeight < 12) { if (!pin) follow(); } else pin = false;
    });
    latest.addEventListener("click", follow);
    start.addEventListener("click", function () { go(!running); });
    pause.addEventListener("click", function () {
      paused = !paused; pause.setAttribute("aria-pressed", String(paused)); pause.textContent = paused ? "Resume" : "Pause";
    });
    $("#lg-clear").addEventListener("click", function () { out.textContent = ""; total = 0; count.textContent = "0 lines"; follow(); });
    cmd.addEventListener("change", function () { out.textContent = ""; total = 0; count.textContent = "0 lines"; follow(); });
    filter.addEventListener("input", function () {
      try { re = filter.value.trim() ? new RegExp(filter.value.trim(), "i") : null; filter.removeAttribute("aria-invalid"); }
      catch (e) { re = null; filter.setAttribute("aria-invalid", "true"); }
      $$(".ln", out).forEach(function (r) { r.hidden = !!re && !re.test(r.textContent); });
      follow();
    });
    for (var k = 0; k < 9; k++) add();
    /* it starts by itself once it is on screen, and streams only while it is there */
    if (calm || !("IntersectionObserver" in window)) return;
    var started = false;
    new IntersectionObserver(function (en) {
      seen = en[0].isIntersecting;
      if (seen && !started) { started = true; go(true); }
      else if (seen && running && !timer) loop();
    }, { threshold: 0.2 }).observe(out);
  })();

  /* file transfer: two panes, Push and Pull, and the Transfers list under them */
  if ($("#xfer")) (function () {
    var files = {
      pc: [{ n: "app.bin", s: 4.2e6 }, { n: "settings.json", s: 2100 }, { n: "update.tar.gz", s: 48.3e6 }],
      dev: [{ n: "boot.log", s: 12400 }, { n: "messages", s: 310e3 }, { n: "shot.png", s: 5.0e6 }]
    };
    var WHERE = { pc: "this PC", dev: "lab-qnx" };
    var sel = null, fresh = null;
    var push = $("#xfer-push"), pull = $("#xfer-pull"), msg = $("#xfer-msg"), log = $("#xfer-log");
    function size(b) { return b >= 1e6 ? (b / 1e6).toFixed(1) + " MB" : b >= 1e3 ? (b / 1e3).toFixed(1) + " KB" : b + " B"; }
    function draw() {
      ["pc", "dev"].forEach(function (side) {
        var ul = $('.pane[data-side="' + side + '"] ul'); ul.textContent = "";
        files[side].forEach(function (f) {
          var li = el("li", fresh === side + f.n ? "new" : ""), b = el("button"); b.type = "button";
          b.appendChild(document.createTextNode(f.n)); b.appendChild(el("small", "", size(f.s)));
          b.setAttribute("aria-pressed", String(!!sel && sel.side === side && sel.f === f));
          b.addEventListener("click", function () {
            sel = { side: side, f: f }; fresh = null;
            msg.textContent = f.n + " on " + WHERE[side];
            draw();
          });
          li.appendChild(b); ul.appendChild(li);
        });
      });
      push.disabled = !sel || sel.side !== "pc";
      pull.disabled = !sel || sel.side !== "dev";
    }
    function send(f, to) {
      var row = el("li"), bar = el("i"), stat = el("span", "ts"), btn = el("button", "", "Cancel"), holder = el("span", "tb");
      var ms = calm ? 0 : Math.min(5200, 1100 + f.s / 1e6 * 90), t0 = 0, state = "";
      btn.type = "button";
      row.appendChild(el("span", "tn", f.n + (to === "dev" ? " \u2192 /tmp" : " \u2192 Downloads")));
      holder.appendChild(bar); row.appendChild(holder); row.appendChild(stat); row.appendChild(btn);
      log.hidden = false; log.insertBefore(row, log.firstChild);
      while (log.children.length > 4) log.removeChild(log.lastChild);
      function speed() { return size(ms ? f.s / (ms / 1000) : f.s) + "/s"; }
      function begin() {
        state = "run"; t0 = Date.now(); row.className = ""; btn.textContent = "Cancel"; btn.hidden = false;
        (function step() {
          if (state !== "run") return;
          var p = ms ? Math.min(1, (Date.now() - t0) / ms) : 1;
          bar.style.width = p * 100 + "%";
          if (p < 1) {
            stat.textContent = Math.round(p * 100) + " %  " + speed() + "  " + Math.ceil(ms * (1 - p) / 1000) + " s left";
            return requestAnimationFrame(step);
          }
          state = "done"; btn.hidden = true; stat.textContent = "done  " + speed();
          var there = files[to].filter(function (x) { return x.n === f.n; })[0];
          if (there) there.s = f.s; else files[to].push({ n: f.n, s: f.s });
          fresh = to + f.n; msg.textContent = f.n + " is on " + WHERE[to] + ".";
          draw();
        })();
      }
      btn.addEventListener("click", function () {
        if (state === "run") {
          state = "stop"; row.className = "stop"; btn.textContent = "Retry"; stat.textContent = "cancelled";
          msg.textContent = "Cancelled. The file on " + WHERE[to] + " is as it was.";
        } else if (state === "stop") begin();
      });
      begin();
    }
    push.addEventListener("click", function () { var f = sel.f; sel = null; draw(); send(f, "dev"); });
    pull.addEventListener("click", function () { var f = sel.f; sel = null; draw(); send(f, "pc"); });
    draw();
  })();

  /* the serial part of the New connection dialog, and what the same choice is on the CLI and in Python */
  if ($("#ser")) (function () {
    var PORTS = ["COM1", "COM3", "COM5", "COM6", "/dev/ser1", "/dev/ttyUSB0"];
    var BAUDS = ["9600", "19200", "38400", "57600", "115200", "230400", "460800", "921600"];
    var dev = $("#ser-dev"), baud = $("#ser-baud"), rdp = $("#ser-rdp"), scan = $("#ser-scan"), status = $("#ser-status"),
      cli = $("#ser-cli"), py = $("#ser-py"), run = 0;
    function fill(box, list, pick) {
      box.textContent = "";
      list.forEach(function (v) { var o = el("option", "", v); o.value = v; box.appendChild(o); });
      box.value = pick;
    }
    function show(animate) {
      var d = dev.value, b = baud.value, c, p, mine = ++run;
      if (rdp.checked) {
        c = 'shellcentral serial-ssh --host 10.0.0.20 --user "CORP\\\\myuser" \\\n  --device ' + d + " --baud " + b;
        p = 'ssh.serial_stream("' + d + '", baudrate=' + b + ", on_line=print)";
      } else {
        c = "shellcentral serial-monitor --port " + d + " --baud " + b;
        p = 'with SerialHandler("' + d + '", baudrate=' + b + ") as ser:\n    ser.stream(on_line=print)";
      }
      if (!animate) { cli.textContent = c; py.textContent = p; return; }
      py.textContent = "";
      typeInto(cli, c, function () { return mine === run; }, 10)
        .then(function () { if (mine === run) return typeInto(py, p, function () { return mine === run; }, 10); });
    }
    dev.addEventListener("change", function () { show(true); });
    baud.addEventListener("change", function () { show(true); });
    rdp.addEventListener("change", function () {
      scan.textContent = rdp.checked ? "Scan remote" : "Scan ports";
      fill(dev, rdp.checked ? ["COM4", "COM5", "/dev/ser1"] : PORTS, rdp.checked ? "COM4" : "COM5");
      status.textContent = rdp.checked ? "The port is reached over SSH. Scan remote lists the COM ports of that machine." : "";
      show(true);
    });
    scan.addEventListener("click", function () {
      status.textContent = rdp.checked
        ? "In the program this lists the RDP machine's ports with their names, as shellcentral scan-ports does."
        : "In the program this lists the ports this PC has, as shellcentral list-serial does.";
    });
    fill(dev, PORTS, "COM5"); fill(baud, BAUDS, "115200");
    show(false);
  })();

  /* port forwarding: three values, and the command and the call they make */
  if ($("#fwd")) (function () {
    var lp = $("#fwd-local"), th = $("#fwd-host"), tp = $("#fwd-port"), cli = $("#fwd-cli"), py = $("#fwd-py"), then = $("#fwd-then");
    function show() {
      var l = lp.value.replace(/\D/g, "") || "8080", p = tp.value.replace(/\D/g, "") || "80",
        h = th.value.replace(/[^\w.\-]/g, "") || "10.0.0.9";
      cli.textContent = "shellcentral forward --host H --user U \\\n  --local-port " + l + " --to-host " + h + " --to-port " + p;
      py.textContent = 'fwd = ssh.forward_local("' + h + '", ' + p + ", local_port=" + l + ")";
      then.textContent = "Runs until Ctrl+C. Meanwhile localhost:" + l + " leads to " + h + ":" + p + ", as seen from the SSH server.";
    }
    [lp, th, tp].forEach(function (i) { i.addEventListener("input", show); });
    show();
  })();

  /* pinned sessions side by side */
  $$("#tiles [data-n]").forEach(function (b) {
    b.addEventListener("click", function () {
      var box = $("#tiles"); box.setAttribute("data-n", b.getAttribute("data-n"));
      $$("button[data-n]", box).forEach(function (o) { o.setAttribute("aria-pressed", String(o === b)); });
      $$(".tile", box).forEach(function (t) { t.style.animation = "none"; void t.offsetWidth; t.style.animation = ""; });
    });
  });

  /* ══ install ═══════════════════════════════════════════════════════ */

  /* your system: picked from the browser, and yours to change */
  if ($("#ospick")) (function () {
    var p = ((navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || "").toLowerCase();
    var guess = /win/.test(p) ? "windows" : /mac|iphone|ipad/.test(p) ? "macos" : "linux";
    var note = $("#os-note");
    function set(os, mine) {
      document.documentElement.setAttribute("data-os-now", os);
      $$("[data-os-set]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-os-set") === os)); });
      $$("tr[data-os-row]").forEach(function (r) { r.classList.toggle("mine", r.getAttribute("data-os-row") === os); });
      if (note) note.textContent = mine ? "" : "picked from your browser";
    }
    $$("[data-os-set]").forEach(function (b) { b.addEventListener("click", function () { set(b.getAttribute("data-os-set"), true); }); });
    set(guess, false);
  })();

  /* download, unzip, double-click: the line fills as you reach it */
  $$(".stepline").forEach(function (s) { onSeen(s, function () { s.classList.add("run"); }, 0.6); });

  /* the first run of the Windows app, as a sketch */
  if ($("#firstrun")) (function () {
    var box = $("#firstrun"), play = $("#fr-play"), steps = $$(".fr-steps li", box), start = $(".fr-start", box), run = 0;
    function go() {
      var mine = ++run;
      box.classList.remove("done"); start.classList.remove("on");
      steps.forEach(function (s) { s.className = ""; });
      play.textContent = "Running\u2026"; play.disabled = true;
      var chain = wait(300);
      steps.forEach(function (s) {
        chain = chain.then(function () { if (mine === run) s.className = "busy"; return wait(900); })
          .then(function () { if (mine === run) s.className = "ok"; return wait(220); });
      });
      chain.then(function () {
        if (mine !== run) return;
        box.classList.add("done"); start.classList.add("on");
        play.textContent = "Play it again"; play.disabled = false;
      });
    }
    play.addEventListener("click", go);
    onSeen(box, go, 0.5);
  })();

  /* a first session, replayed from a real one ("e" is what the command wrote to standard error) */
  if ($("#replay-out")) (function () {
    var SESSION = [
      ["c", "shellcentral --version"], ["o", "shellcentral 1.7.0"],
      ["c", "shellcentral sessions"], ["e", "No saved sessions. Create one in the GUI (shellcentral gui)."],
      ["c", "shellcentral list-serial --json"], ["o", "[]"],
      ["c", "shellcentral run uname -a"], ["e", "ERROR: no target: give --host (or --session NAME)."],
      ["c", "shellcentral settings get term_font_size"], ["o", "11"],
      ["c", "shellcentral-gui"]
    ];
    var out = $("#replay-out"), again = $("#replay-again"), run = 0;
    function play() {
      var mine = ++run, n = 0;
      out.textContent = "";
      (function next() {
        if (mine !== run || n >= SESSION.length) return;
        var kind = SESSION[n][0], text = SESSION[n][1]; n++;
        if (kind !== "c") { out.appendChild(el("span", kind === "e" ? "t-o hl-amber" : "t-o", text + "\n")); return setTimeout(next, calm ? 0 : 500); }
        out.appendChild(el("span", "t-p", "PS> "));
        var s = el("span", "t-c"); out.appendChild(s);
        typeInto(s, text, function () { return mine === run; }, 28).then(function () {
          out.appendChild(document.createTextNode("\n")); setTimeout(next, calm ? 0 : 350);
        });
      })();
    }
    again.addEventListener("click", play);
    onSeen(out, play, 0.4);
  })();

  /* ══ guide ═════════════════════════════════════════════════════════ */

  /* how do you reach the target? the choices of the New connection dialog, and what each is on the CLI and in Python */
  if ($("#how-connected")) (function () {
    var WAYS = {
      direct: { name: "Direct", gui: ["New session", "New SSH session\u2026", "Host, User, Password", "OK"],
        cli: "shellcentral run --host 10.0.0.5 --user root --password uname -a",
        py: 'cfg = SSHConfig(host="10.0.0.5", username="root", password="\u2026")' },
      jump: { name: "Through a jump host", gui: ["New SSH session\u2026", "Connect through a jump host (RDP machine)", "OK"],
        cli: "shellcentral run --host target-ecu --user root \\\n  --jump-host 10.0.0.20 --jump-user myuser uname -a",
        py: 'jump = SSHConfig(host="10.0.0.20", username="CORP\\\\myuser",\n                 password="\u2026")\ncfg = SSHConfig(host="target-ecu", username="root",\n                 jump_host=jump)' },
      nopw: { name: "No password", gui: ["New SSH session\u2026", "Host, User", "Password left blank", "OK"],
        cli: "shellcentral run --host 10.0.0.9 --user root uname -a",
        py: 'ssh = SSHHandler(SSHConfig(host="10.0.0.9", username="root"))\nssh.connect()\nssh.auth_method                  # "none"' },
      legacy: { name: "Old gear", gui: ["New SSH session\u2026", "Enable legacy algorithms (old ECUs)", "OK"],
        cli: "shellcentral run --host 10.0.0.9 --user root --legacy uname -a",
        py: 'cfg = SSHConfig(host="10.0.0.9", username="root", enable_legacy_algorithms=True)' }
    };
    var box = el("div", "con picker try"), barEl = el("div", "con-bar");
    barEl.appendChild(el("label", "", "How do you reach the target?"));
    var rows = el("div", "pad-out picker-out"), run = 0, outs = {};
    [["gui", "GUI"], ["cli", "CLI"], ["py", "Python"]].forEach(function (r) {
      var row = el("div"), label = el("span");
      label.appendChild(icon(r[0])); label.appendChild(document.createTextNode(r[1]));
      outs[r[0]] = el("code"); row.appendChild(label); row.appendChild(outs[r[0]]); rows.appendChild(row);
    });
    function pick(key, animate) {
      var w = WAYS[key], mine = ++run;
      $$("button", barEl).forEach(function (b) { b.setAttribute("aria-pressed", String(b._key === key)); });
      outs.gui.textContent = w.gui.join(" \u203a ");
      if (!animate) { outs.cli.textContent = w.cli; outs.py.textContent = w.py; return; }
      outs.py.textContent = "";
      typeInto(outs.cli, w.cli, function () { return mine === run; }, 12)
        .then(function () { if (mine === run) return typeInto(outs.py, w.py, function () { return mine === run; }, 12); });
    }
    Object.keys(WAYS).forEach(function (k) {
      var b = el("button", "", WAYS[k].name); b.type = "button"; b._key = k;
      b.addEventListener("click", function () { pick(k, true); });
      barEl.appendChild(b);
    });
    box.appendChild(barEl); box.appendChild(rows);
    var slot = $("#how-connected");
    slot.appendChild(box);
    slot.appendChild(el("p", "try-note", "Pick one. In the program these are fields and boxes of the New connection dialog."));
    pick("direct", false);
  })();

  /* show one front-end only: on the guide and the features page */
  if ($(".mode .tag.cli") && $(".mode .tag.py") && $(".guide-hero") && !$("#ospick")) (function () {
    var strip = el("div", "filterbar"), wrap = el("div", "wrap"), seg = el("div", "seg");
    wrap.appendChild(el("span", "", "Show"));
    var saved = "all";
    try { saved = localStorage.getItem("shc-show") || "all"; } catch (e) {}
    function set(v) {
      if (v === "all") document.body.removeAttribute("data-show"); else document.body.setAttribute("data-show", v);
      $$("button", seg).forEach(function (b) { b.setAttribute("aria-pressed", String(b._v === v)); });
      try { localStorage.setItem("shc-show", v); } catch (e) {}
    }
    [["all", "All three"], ["gui", "GUI"], ["cli", "CLI"], ["py", "Python"]].forEach(function (o) {
      var b = el("button"); b.type = "button"; b._v = o[0];
      if (ICON[o[0]]) b.appendChild(icon(o[0]));
      b.appendChild(document.createTextNode(o[1]));
      b.addEventListener("click", function () { set(o[0]); });
      seg.appendChild(b);
    });
    wrap.appendChild(seg); strip.appendChild(wrap);
    var hero = $(".guide-hero");
    hero.parentNode.insertBefore(strip, hero.nextSibling);
    document.body.classList.add("has-filter");
    set(saved);
  })();

  /* ══ CLI: a terminal that runs what you click ══════════════════════ */
  if ($("#cli-search")) (function () {
    /* each entry: the line that was run, what it printed (standard output, then standard error), its exit code */
    var RUNS = {
      "version": ["shellcentral version", "shellcentral 1.7.0", 0],
      "help": ["shellcentral list-serial --help",
        "usage: shellcentral list-serial [-h] [--json]\n\noptions:\n  -h, --help  show this help message and exit\n  --json      emit machine-readable JSON", 0],
      "list-serial": ["shellcentral list-serial --json", "[]", 0],
      "sessions": ["shellcentral sessions",
        "lab-qnx                  ssh     root@192.168.1.50:22\ntarget-ecu               ssh     root@192.168.1.60:22  via 192.168.1.20\ndebug-board              serial  COM5", 0],
      "settings": ["shellcentral settings",
        "theme                      dark\ncompact_ribbon             false\nsessions_layout            auto\nsessions_shown             true\nterm_font                  Cascadia Mono\nterm_font_size             11\nterm_scrollback            10000\nhighlight_keywords         true\ndefault_baud               115200\nconfirm_multiline_paste    true\nsave_format                html\nduplicate_session_action   new\nls_colors                  true\ntab_completion             auto\njump_host                  \njump_user                  \njump_domain                \njump_password              (not set)\nmachines                   []\nopen_docs_first_run        true\nmake_shortcut_first_run    true", 0],
      "settings-get": ["shellcentral settings get term_font_size", "11", 0],
      "settings-bad": ["shellcentral settings set term_font_size huge", "ERROR: term_font_size must be a number, not 'huge'.", 2],
      "settings-secret": ["shellcentral settings set jump_password secret",
        "ERROR: a password is not taken from the command line, where other programs can read it: leave the value out, or use --password-stdin.", 2],
      "no-target": ["shellcentral run uname -a", "ERROR: no target: give --host (or --session NAME).", 2],
      "no-session": ["shellcentral run -s nosuch uname -a", "ERROR: No saved session named 'nosuch'. `shellcentral sessions` lists them.", 2]
    };
    var input = $("#cli-search"), rows = $$("[data-cmd]");

    /* the drawer at the bottom of the window */
    var dock = el("div", "dock"), head = el("div", "dock-head"), title = el("b", "", "Terminal"),
      hint = el("span", "", "recorded from Shell Central " + REC + " on Windows"), shut = el("button", "", "Hide"), body = el("pre", "dock-out");
    shut.type = "button";
    head.appendChild(title); head.appendChild(hint); head.appendChild(shut);
    dock.appendChild(head); dock.appendChild(body); document.body.appendChild(dock);
    var run = 0;
    function open(yes) { dock.classList.toggle("on", yes); shut.textContent = yes ? "Hide" : "Show"; }
    shut.addEventListener("click", function () { open(!dock.classList.contains("on")); });
    function exec(key) {
      var r = RUNS[key], mine = ++run;
      open(true);
      body.appendChild(el("span", "t-p", "PS> "));
      var s = el("span", "t-c"); body.appendChild(s);
      body.scrollTop = body.scrollHeight;
      typeInto(s, r[0], function () { return mine === run; }, 16).then(function () {
        s.textContent = r[0];
        body.appendChild(document.createTextNode("\n"));
        return wait(260);
      }).then(function () {
        body.appendChild(el("span", "t-o", r[1] + "\n"));
        body.appendChild(el("span", "t-x", "exit code " + r[2] + "\n"));
        body.scrollTop = body.scrollHeight;
      });
    }
    function runButton(key, label) {
      var b = el("button", "runbtn", label || "Run"); b.type = "button";
      b.setAttribute("aria-label", "Run " + RUNS[key][0] + " in the terminal below");
      b.addEventListener("click", function () { exec(key); });
      return b;
    }
    var withRun = 0;
    rows.forEach(function (row) {
      var cmd = row.getAttribute("data-cmd"), name = $("h4 code", row);
      if (name) {
        name.title = "Click to copy";
        name.addEventListener("click", function () {
          copy("shellcentral " + cmd, function () { toast("Copied: shellcentral " + cmd); });
        });
      }
      if (!RUNS[cmd] || !name) return;
      withRun++;
      name.parentNode.appendChild(runButton(cmd));
    });
    /* other places on the page that name a line which was recorded */
    $$("[data-run]").forEach(function (slot) {
      var key = slot.getAttribute("data-run");
      if (!RUNS[key]) return;
      withRun++;
      slot.appendChild(runButton(key, slot.getAttribute("data-run-label")));
    });
    var note = el("p", "cli-hint");
    note.appendChild(el("kbd", "", "/"));
    note.appendChild(document.createTextNode(" goes to the search. A click on a command's name copies it. " + withRun +
      " lines have a Run button: it plays a recorded run in the terminal at the bottom. Commands that need a target have none."));
    var count = $("#cli-count");
    count.parentNode.insertBefore(note, count.nextSibling);
    addEventListener("keydown", function (e) {
      if (e.key === "/" && !/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) { e.preventDefault(); input.focus(); input.select(); }
    });

    /* what the search found is marked in the blocks */
    function unmark(row) {
      $$("mark.hit", row).forEach(function (m) { m.parentNode.replaceChild(document.createTextNode(m.textContent), m); });
      row.normalize();
    }
    function mark(row, q) {
      var walk = document.createTreeWalker(row, NodeFilter.SHOW_TEXT, null), nodes = [], n;
      while ((n = walk.nextNode())) if (n.parentNode.tagName !== "BUTTON") nodes.push(n);
      nodes.forEach(function (t) {
        var at = t.nodeValue.toLowerCase().indexOf(q);
        if (at < 0) return;
        var hit = t.splitText(at); hit.splitText(q.length);
        var m = el("mark", "hit", hit.nodeValue); hit.parentNode.replaceChild(m, hit);
      });
    }
    input.addEventListener("input", function () {
      var q = input.value.trim().toLowerCase();
      rows.forEach(function (row) { unmark(row); if (q.length > 1) mark(row, q); });
    });
    /* it shows itself once, so the terminal is not a secret */
    setTimeout(function () { exec("version"); }, calm ? 0 : 1200);
  })();

  /* ══ releases ══════════════════════════════════════════════════════ */
  function releasesReady(list) {
    var all = $("#rel-all");
    if (!all || !list || !list.length) return;
    function ver(r) { return r.tag_name.replace(/^v/, ""); }
    function idOf(r) { return "v" + ver(r).replace(/\./g, "-"); }
    function jump(r) {
      var d = document.getElementById(idOf(r)); if (!d) return;
      d.hidden = false; d.open = true; d.classList.remove("flash"); void d.offsetWidth; d.classList.add("flash");
      d.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
    }

    /* how many things each release added, changed and fixed */
    list.forEach(function (r) {
      var d = document.getElementById(idOf(r)); if (!d || $(".counts", d)) return;
      var counts = { Added: 0, Changed: 0, Fixed: 0 }, at = null;
      String(r.body || "").split("\n").forEach(function (line) {
        var h = /^#{1,6}\s+(\w+)/.exec(line);
        if (h) { at = counts.hasOwnProperty(h[1]) ? h[1] : null; return; }
        if (at && /^[-*]\s+/.test(line)) counts[at]++;
      });
      var box = el("span", "counts");
      Object.keys(counts).forEach(function (k) {
        if (counts[k]) box.appendChild(el("i", "c-" + k.toLowerCase(), counts[k] + " " + k.toLowerCase()));
      });
      $("summary", d).appendChild(box);
    });
    reveal($$(".rel", all));

    /* all of them on one line of time */
    var line = $("#rel-time");
    if (line) {
      line.textContent = "";
      var times = list.map(function (r) { return new Date(r.published_at).getTime(); });
      var lo = Math.min.apply(null, times), hi = Math.max.apply(null, times), span = Math.max(1, hi - lo);
      var dayOf = function (t) { var d = new Date(t); return d.getFullYear() + "-" + d.getMonth() + "-" + d.getDate(); };
      var x = function (t) { var d = new Date(t); d.setHours(12, 0, 0, 0); return 2 + 96 * Math.min(1, Math.max(0, (d.getTime() - lo) / span)); };
      line.appendChild(el("div", "axis"));
      var stack = {}, lastTick = -99, width = line.clientWidth || 900;
      list.slice().reverse().forEach(function (r, i) {
        var t = new Date(r.published_at).getTime(), key = dayOf(t), k = stack[key] = (stack[key] || 0) + 1, left = x(t);
        if (k === 1 && (left - lastTick) / 100 * width > 58) {
          var tk = el("span", "tick", new Date(t).toLocaleDateString("en-GB", { day: "numeric", month: "short" }));
          tk.style.left = left + "%"; line.appendChild(tk); lastTick = left;
        }
        var b = el("button", /\.0$/.test(ver(r)) ? "big" : ""); b.type = "button";
        if (r === list[0]) b.classList.add("newest");
        b.style.left = left + "%"; b.style.bottom = (20 + (k - 1) * 24) + "px";
        b.style.animationDelay = (calm ? 0 : 0.5 + i * 0.07) + "s";
        b.setAttribute("aria-label", "Release " + ver(r));
        b.appendChild(el("span", "tip", ver(r)));
        b.addEventListener("click", function () { jump(r); });
        line.appendChild(b);
      });
    }

    /* a search through all the notes */
    var find = $("#rel-find input"), found = $("#rel-find span");
    if (find && !find._on) {
      find._on = true;
      find.addEventListener("input", function () {
        var q = find.value.trim().toLowerCase(), n = 0, items = $$(".rel", all);
        items.forEach(function (d) {
          var hit = !q || d.textContent.toLowerCase().indexOf(q) >= 0;
          d.hidden = !hit; d.classList.add("rv-in");
          if (hit) n++;
        });
        found.textContent = q ? n + " of " + items.length + " releases mention it" : "";
      });
    }

    /* the program's own way to a new version: Help > Check for updates, with the texts of its dialogs */
    var check = $("#upd-check");
    if (check && !check._on) {
      check._on = true;
      var newest = ver(list[0]), have = list[1] ? ver(list[1]) : newest;
      var shown = $("#upd-ver"), msg = $("#upd-msg"), fill = $("#upd-fill"), chip = $("#upd-chip"), dlg = $("#upd-dlg"),
        title = $("#upd-title"), text = $("#upd-text"), info = $("#upd-info"), now = $("#upd-now"), later = $("#upd-later");
      shown.textContent = have;
      function close() { dlg.hidden = true; check.disabled = false; msg.textContent = ""; }
      check.addEventListener("click", function () {
        check.disabled = true; dlg.hidden = true;
        msg.textContent = "Checking for updates\u2026";
        wait(900).then(function () {
          msg.textContent = "";
          dlg.hidden = false;
          if (have === newest) {
            title.textContent = "Check for updates";
            text.textContent = "You're on the latest version of Shell Central (" + newest + ").";
            info.textContent = ""; info.hidden = true; now.hidden = true; later.textContent = "OK";
          } else {
            title.textContent = "Shell Central update available";
            text.textContent = "A new version of Shell Central is available.\n\n    Installed:  " + have + "\n    Latest:     " + newest;
            info.textContent = "Update now? Shell Central will close, update, and reopen."; info.hidden = false;
            now.hidden = false; later.textContent = "Later";
          }
        });
      });
      later.addEventListener("click", close);
      now.addEventListener("click", function () {
        dlg.hidden = true; fill.style.width = "0";
        msg.textContent = "Shell Central closes and updates\u2026";
        wait(60).then(function () { fill.style.width = "70%"; return wait(1100); })
          .then(function () { msg.textContent = "Shell Central reopens\u2026"; fill.style.width = "100%"; return wait(800); })
          .then(function () {
            have = newest; shown.textContent = newest; chip.classList.add("fresh"); fill.style.width = "0";
            msg.textContent = ""; check.disabled = false;
          });
      });
    }
  }
  if (window.shcReleases) releasesReady(window.shcReleases);
  document.addEventListener("shc:releases", function (e) { releasesReady(e.detail); });
})();
