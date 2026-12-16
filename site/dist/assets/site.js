(() => {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const root = document.documentElement;

  function $(selector, scope) {
    return (scope || document).querySelector(selector);
  }

  function $all(selector, scope) {
    return Array.from((scope || document).querySelectorAll(selector));
  }

  function svgEl(name, attrs) {
    const el = document.createElementNS(SVG_NS, name);
    for (const [key, value] of Object.entries(attrs || {})) {
      if (value !== null && value !== undefined && value !== "") {
        el.setAttribute(key, String(value));
      }
    }
    return el;
  }

  function parseColor(value, fallback) {
    if (!value) return fallback || "none";
    const v = String(value).trim();
    if (v.startsWith("#")) {
      const hex = v.slice(1);
      if (hex.length === 8) {
        const r = parseInt(hex.slice(0, 2), 16);
        const g = parseInt(hex.slice(2, 4), 16);
        const b = parseInt(hex.slice(4, 6), 16);
        const a = parseInt(hex.slice(6, 8), 16) / 255;
        return `rgba(${r}, ${g}, ${b}, ${a.toFixed(3)})`;
      }
      if (hex.length === 6) return v;
    }
    return v;
  }

  /* Theme */

  function initTheme() {
    const toggle = $("#theme-toggle");
    const stored = (() => {
      try {
        return localStorage.getItem("scubadive-theme");
      } catch {
        return null;
      }
    })();
    const prefersNight =
      window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    let theme = stored === "night" || stored === "light" ? stored : prefersNight ? "night" : "light";

    function apply(next, persist) {
      theme = next;
      if (theme === "night") {
        root.setAttribute("data-theme", "night");
      } else {
        root.removeAttribute("data-theme");
      }
      if (persist) {
        try {
          localStorage.setItem("scubadive-theme", theme);
        } catch {
          /* Storage can be unavailable on file:// or private mode. */
        }
      }
      if (toggle) {
        toggle.setAttribute("aria-pressed", theme === "night" ? "true" : "false");
        toggle.textContent = theme === "night" ? "Paper mode" : "Night mode";
      }
    }

    apply(theme, false);
    if (toggle) {
      toggle.addEventListener("click", () => apply(theme === "night" ? "light" : "night", true));
    }
  }

  /* Tabs */

  function wireTabs(listSelector, panelSelector, onChange) {
    const list = $(listSelector);
    if (!list) return;
    const tabs = $all('[role="tab"]', list);
    const panels = $all(panelSelector);

    function select(tab, focus) {
      tabs.forEach((t) => {
        const selected = t === tab;
        t.setAttribute("aria-selected", selected ? "true" : "false");
        t.tabIndex = selected ? 0 : -1;
      });
      panels.forEach((p) => {
        p.hidden = p.id !== tab.getAttribute("aria-controls");
        if (!p.hidden) p.setAttribute("aria-labelledby", tab.id);
      });
      if (focus) tab.focus();
      if (onChange) onChange(tab);
    }

    tabs.forEach((tab, index) => {
      tab.addEventListener("click", () => select(tab, false));
      tab.addEventListener("keydown", (event) => {
        let nextIndex = null;
        if (event.key === "ArrowRight") nextIndex = (index + 1) % tabs.length;
        if (event.key === "ArrowLeft") nextIndex = (index - 1 + tabs.length) % tabs.length;
        if (event.key === "Home") nextIndex = 0;
        if (event.key === "End") nextIndex = tabs.length - 1;
        if (nextIndex !== null) {
          event.preventDefault();
          select(tabs[nextIndex], true);
        }
      });
    });

    const initiallySelected = tabs.find((t) => t.getAttribute("aria-selected") === "true") || tabs[0];
    if (initiallySelected) select(initiallySelected, false);
  }

  /* Copy buttons */

  function initCopyButtons() {
    $all(".copy-btn").forEach((btn) => {
      const target = document.getElementById(btn.getAttribute("data-copy"));
      if (!target) return;
      const original = btn.textContent;
      let timer = null;

      async function copy(text) {
        if (navigator.clipboard && window.isSecureContext) {
          await navigator.clipboard.writeText(text);
          return;
        }
        const area = document.createElement("textarea");
        area.value = text;
        area.setAttribute("readonly", "");
        area.style.position = "fixed";
        area.style.opacity = "0";
        document.body.appendChild(area);
        area.select();
        document.execCommand("copy");
        document.body.removeChild(area);
      }

      btn.addEventListener("click", async () => {
        try {
          await copy(target.textContent);
          btn.textContent = "Copied";
          btn.classList.add("is-copied");
        } catch {
          btn.textContent = "Press Ctrl+C";
        }
        window.clearTimeout(timer);
        timer = window.setTimeout(() => {
          btn.textContent = original;
          btn.classList.remove("is-copied");
        }, 1600);
      });
    });
  }

  /* Command bench */

  const LABEL_SIZES = {
    largetitle: 44,
    title1: 38,
    title2: 32,
    title3: 28,
    headline: 26,
    body: 22,
    callout: 20,
    subheadline: 19,
    footnote: 17,
    caption1: 16,
    caption2: 15,
  };

  function initBench() {
    const dataEl = $("#bench-data");
    const scene = $("#scene");
    const cursor = $("#cursor");
    const viewport = $("#demo-viewport");
    const statusEl = $("#bench-result");
    const readoutEl = $("#bench-readout");
    const counterEl = $("#bench-counter");
    const tapeEl = $("#bench-tape");
    const playBtn = $("#bench-play");
    const stepBtn = $("#bench-step");
    const resetBtn = $("#bench-reset");
    if (!dataEl || !scene || !cursor || !viewport) return;

    const data = JSON.parse(dataEl.textContent);
    const scenarios = data.scenarios || [];
    if (!scenarios.length) return;

    const reducedMotion =
      window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    let scenario = scenarios[0];
    let index = -1;
    let playing = false;
    let timer = null;

    function renderScene(state) {
      scene.replaceChildren();
      if (!state) {
        cursor.classList.remove("is-visible");
        return;
      }
      const nodes = state.nodes || [];
      const strokes = state.strokes || [];

      for (const node of nodes) {
        const kind = node.kind;
        if (kind === "platter") {
          const [a, b] = node.points;
          const x = Math.min(a[0], b[0]);
          const y = Math.min(a[1], b[1]);
          const w = Math.abs(b[0] - a[0]);
          const h = Math.abs(b[1] - a[1]);
          scene.appendChild(
            svgEl("rect", {
              x,
              y,
              width: w,
              height: h,
              rx: node.radius || 0,
              fill: parseColor(node.tint, "rgba(255,255,255,0.16)"),
              stroke: "rgba(255,255,255,0.72)",
              "stroke-width": 2,
            })
          );
        } else if (kind === "rect") {
          const [a, b] = node.points;
          scene.appendChild(
            svgEl("rect", {
              x: Math.min(a[0], b[0]),
              y: Math.min(a[1], b[1]),
              width: Math.abs(b[0] - a[0]),
              height: Math.abs(b[1] - a[1]),
              fill: parseColor(node.fill || node.color, "none"),
              stroke: parseColor(node.stroke || node.color, "none"),
              "stroke-width": node.width || 2,
            })
          );
        } else if (kind === "line") {
          const [a, b] = node.points;
          scene.appendChild(
            svgEl("line", {
              x1: a[0],
              y1: a[1],
              x2: b[0],
              y2: b[1],
              stroke: parseColor(node.stroke || node.color, "#ffffff"),
              "stroke-width": node.width || 3,
              "stroke-linecap": "round",
            })
          );
        } else if (kind === "polyline") {
          const points = node.points.map((p) => `${p[0]},${p[1]}`).join(" ");
          scene.appendChild(
            svgEl("polyline", {
              points,
              fill: "none",
              stroke: parseColor(node.stroke || node.color, "#ffffff"),
              "stroke-width": node.width || 3,
              "stroke-linecap": "round",
              "stroke-linejoin": "round",
            })
          );
        } else if (kind === "circle") {
          scene.appendChild(
            svgEl("circle", {
              cx: node.cx,
              cy: node.cy,
              r: node.radius,
              fill: parseColor(node.fill || node.color, "none"),
              stroke: parseColor(node.stroke || node.color, "#ffffff"),
              "stroke-width": node.width || 4,
            })
          );
        } else if (kind === "arc") {
          const r = node.radius || 0;
          const a0 = ((node.start_angle || 0) * Math.PI) / 180;
          const a1 = ((node.start_angle || 0) + (node.sweep || 0)) * Math.PI / 180;
          const x0 = node.cx + r * Math.cos(a0);
          const y0 = node.cy + r * Math.sin(a0);
          const x1 = node.cx + r * Math.cos(a1);
          const y1 = node.cy + r * Math.sin(a1);
          const large = Math.abs(node.sweep || 0) > 180 ? 1 : 0;
          const sweep = (node.sweep || 0) >= 0 ? 1 : 0;
          const d = `M ${x0} ${y0} A ${r} ${r} 0 ${large} ${sweep} ${x1} ${y1}`;
          scene.appendChild(
            svgEl("path", {
              d,
              fill: "none",
              stroke: parseColor(node.stroke || node.color, "#ffffff"),
              "stroke-width": node.width || 3,
              "stroke-linecap": "round",
            })
          );
        } else if (kind === "label") {
          const point = (node.points && node.points[0]) || [0, 0];
          const size = node.font_size || LABEL_SIZES[node.text_style] || 22;
          const text = svgEl("text", {
            x: point[0],
            y: point[1] + size * 0.82,
            "font-size": size,
            "font-weight": node.emphasized ? 700 : 600,
            fill: parseColor(node.color, "#ffffff"),
          });
          text.setAttribute("class", "node-label");
          text.textContent = node.text;
          scene.appendChild(text);
        }
      }

      for (const stroke of strokes) {
        const points = stroke.points || [];
        if (!points.length) continue;
        if (stroke.background && points.length >= 2) {
          const [a, b] = points;
          scene.appendChild(
            svgEl("rect", {
              x: Math.min(a[0], b[0]),
              y: Math.min(a[1], b[1]),
              width: Math.abs(b[0] - a[0]),
              height: Math.abs(b[1] - a[1]),
              rx: 4,
              fill: parseColor(stroke.color, "rgba(255,255,255,0.2)"),
            })
          );
        } else if (stroke.tool === "text1") {
          const p = points[0];
          const text = svgEl("text", {
            x: p[0],
            y: p[1] + 22,
            "font-size": stroke.size || 24,
            fill: parseColor(stroke.color, "#ffffff"),
          });
          text.setAttribute("class", "ink-label");
          text.textContent = stroke.text || "";
          scene.appendChild(text);
        } else {
          const list = points.map((p) => `${p[0]},${p[1]}`).join(" ");
          scene.appendChild(
            svgEl("polyline", {
              points: list,
              fill: "none",
              stroke: parseColor(stroke.color, "#ffffff"),
              "stroke-width": stroke.size || 5,
              "stroke-linecap": "round",
              "stroke-linejoin": "round",
            })
          );
        }
      }

      const ptr = state.pointer || [0, 0];
      if (state.pointer_moved) {
        cursor.classList.add("is-visible");
        cursor.setAttribute("transform", `translate(${ptr[0]} ${ptr[1]})`);
      } else {
        cursor.classList.remove("is-visible");
      }
    }

    function renderTape() {
      if (!tapeEl) return;
      tapeEl.replaceChildren();
      scenario.steps.forEach((step, i) => {
        const li = document.createElement("li");
        if (i === index) {
          li.dataset.state = "active";
        } else if (i < index) {
          li.dataset.state = step.ok ? "done" : "error";
        }
        const btn = document.createElement("button");
        btn.type = "button";
        btn.setAttribute("aria-label", `Step ${i + 1}: ${step.command}`);
        const num = document.createElement("span");
        num.className = "num";
        num.textContent = String(i + 1);
        const cmd = document.createElement("span");
        cmd.className = "cmd";
        cmd.textContent = step.command;
        btn.append(num, cmd);
        if (i <= index && !step.ok && step.error) {
          const err = document.createElement("span");
          err.className = "tape-error";
          err.textContent = step.error;
          cmd.appendChild(err);
        }
        btn.addEventListener("click", () => {
          stop();
          show(i);
        });
        li.appendChild(btn);
        tapeEl.appendChild(li);
      });
    }

    function show(nextIndex) {
      index = nextIndex;
      const state = index < 0 ? scenario.initial : scenario.steps[index].state;
      renderScene(state);
      renderTape();

      if (counterEl) {
        counterEl.textContent = `Step ${Math.max(index + 1, 0)} of ${scenario.steps.length}`;
      }
      if (readoutEl) {
        const ptr = state.pointer || [0, 0];
        const held = state.held && state.held.length ? state.held.join(" ") : "none";
        readoutEl.textContent =
          `pointer ${Math.round(ptr[0])},${Math.round(ptr[1])}` +
          ` / drawings ${state.nodes ? state.nodes.length : 0}` +
          ` / strokes ${state.strokes ? state.strokes.length : 0}` +
          ` / held ${held}`;
      }
      if (statusEl) {
        statusEl.classList.remove("is-ok", "is-error");
        if (index < 0) {
          statusEl.textContent = scenario.blurb || "";
        } else {
          const step = scenario.steps[index];
          statusEl.textContent = step.message;
          statusEl.classList.add(step.ok ? "is-ok" : "is-error");
        }
      }
      if (playBtn) {
        playBtn.textContent = playing ? "Pause" : "Play";
        playBtn.setAttribute("aria-pressed", playing ? "true" : "false");
      }
      if (stepBtn) stepBtn.disabled = index >= scenario.steps.length - 1;
    }

    function stop() {
      playing = false;
      window.clearInterval(timer);
      timer = null;
      if (playBtn) {
        playBtn.textContent = "Play";
        playBtn.setAttribute("aria-pressed", "false");
      }
    }

    function play() {
      if (index >= scenario.steps.length - 1) show(-1);
      playing = true;
      if (playBtn) {
        playBtn.textContent = "Pause";
        playBtn.setAttribute("aria-pressed", "true");
      }
      timer = window.setInterval(() => {
        if (index >= scenario.steps.length - 1) {
          stop();
          return;
        }
        show(index + 1);
      }, 1250);
    }

    function setScenario(next) {
      stop();
      scenario = next;
      show(-1);
      if (!reducedMotion && !playedOnce) {
        playedOnce = true;
        play();
      }
    }

    let playedOnce = false;

    if (playBtn) {
      playBtn.addEventListener("click", () => {
        if (playing) {
          stop();
        } else {
          play();
        }
      });
    }
    if (stepBtn) {
      stepBtn.addEventListener("click", () => {
        stop();
        if (index < scenario.steps.length - 1) show(index + 1);
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        stop();
        show(-1);
      });
    }

    wireTabs(".scenario-tabs", ".scenario-panel", (tab) => {
      const id = tab.getAttribute("data-scenario");
      const next = scenarios.find((s) => s.id === id);
      if (next && next !== scenario) {
        setScenario(next);
      } else {
        stop();
      }
    });

    show(-1);
    if (!reducedMotion) {
      playedOnce = true;
      play();
    }
  }

  function init() {
    initTheme();
    initCopyButtons();
    initBench();
    wireTabs(".grammar-tabs", ".grammar-panel");
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
