/* explain-with-html kit v1.1.0; managed by explain-with-html */
(() => {
  "use strict";

  const VERSION = "1.1.0";
  const controllers = new Map();
  const mountedControllers = new WeakSet();
  const all = (selector, root = document) => [...root.querySelectorAll(selector)];
  const resolve = (target) => typeof target === "string" ? document.querySelector(target) : target;

  function setText(root, selector, value) {
    const node = root.querySelector(selector);
    if (node) node.textContent = value == null ? "" : String(value);
    return node;
  }

  function installChrome() {
    const body = document.body;
    if (!body?.classList.contains("explain-page")) return;

    if (!document.querySelector("[data-explainer-progress]")) {
      const progress = document.createElement("div");
      progress.dataset.explainerProgress = "";
      progress.setAttribute("aria-hidden", "true");
      body.prepend(progress);
    }

    if (!document.querySelector("[data-explainer-topbar]")) {
      const topbar = document.createElement("header");
      topbar.dataset.explainerTopbar = "";
      const brand = document.createElement("a");
      brand.dataset.explainerBrand = "";
      brand.href = "#top";
      brand.textContent = body.dataset.explainBrand || document.title || "Explainer";
      const meta = document.createElement("span");
      meta.dataset.explainerMeta = "";
      meta.textContent = body.dataset.explainMeta || "interactive field guide";
      topbar.append(brand, meta);
      body.insertBefore(topbar, body.children[1] || null);
    }

    const sections = all(".explain-section[id]");
    if (body.dataset.explainNav !== "false" && sections.length > 1 && !document.querySelector("[data-explainer-nav]")) {
      const nav = document.createElement("nav");
      nav.dataset.explainerNav = "";
      nav.setAttribute("aria-label", "Chapter navigation");
      sections.forEach((section, index) => {
        const heading = section.querySelector("h2, h3");
        if (!heading) return;
        const link = document.createElement("a");
        link.href = `#${section.id}`;
        link.dataset.index = String(index + 1).padStart(2, "0");
        link.textContent = section.dataset.nav || heading.textContent.trim();
        nav.append(link);
      });
      body.append(nav);
    }

    const progress = document.querySelector("[data-explainer-progress]");
    const navLinks = all("[data-explainer-nav] a");
    const renderScroll = () => {
      const scrollable = document.documentElement.scrollHeight - window.innerHeight;
      const percent = scrollable > 0 ? window.scrollY / scrollable * 100 : 0;
      if (progress) progress.style.width = `${Math.min(100, Math.max(0, percent))}%`;
      let active = "";
      sections.forEach((section) => {
        if (section.getBoundingClientRect().top < window.innerHeight * 0.42) active = section.id;
      });
      navLinks.forEach((link) => {
        if (link.getAttribute("href") === `#${active}`) link.setAttribute("aria-current", "true");
        else link.removeAttribute("aria-current");
      });
    };
    window.addEventListener("scroll", renderScroll, { passive: true });
    window.addEventListener("resize", renderScroll);
    renderScroll();

    const revealNodes = all(".explain-reveal");
    if ("IntersectionObserver" in window && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        });
      }, { threshold: 0.12 });
      revealNodes.forEach((node) => observer.observe(node));
    } else {
      revealNodes.forEach((node) => node.classList.add("is-visible"));
    }
  }

  function setupStepper(target, options) {
    const root = resolve(target);
    if (!root) throw new Error("Explainer.stepper target was not found");
    if (!Array.isArray(options?.stages) || options.stages.length === 0) {
      throw new Error("Explainer.stepper requires a non-empty stages array");
    }

    const stages = options.stages;
    let index = Math.min(stages.length - 1, Math.max(0, Number(options.initial || 0)));
    const back = root.querySelector("[data-step-back]");
    const next = root.querySelector("[data-step-next]");
    const reset = root.querySelector("[data-step-reset]");

    const context = () => ({
      root,
      index,
      count: stages.length,
      text: (part, value) => setText(root, `[data-step-${part}]`, value),
      part: (part) => root.querySelector(`[data-step-${part}]`)
    });

    const render = () => {
      root.dataset.stepIndex = String(index);
      setText(root, "[data-step-count]", `Step ${index + 1} of ${stages.length}`);
      if (typeof options.render === "function") options.render(stages[index], context());
      if (back) back.disabled = index === 0;
      if (next) {
        next.disabled = index === stages.length - 1;
        next.textContent = index === stages.length - 1
          ? (next.dataset.completeLabel || "Complete ✓")
          : (next.dataset.nextLabel || "Next →");
      }
      root.dispatchEvent(new CustomEvent("explainer:step", { detail: { index, stage: stages[index] } }));
    };

    back?.addEventListener("click", () => { index = Math.max(0, index - 1); render(); });
    next?.addEventListener("click", () => { index = Math.min(stages.length - 1, index + 1); render(); });
    reset?.addEventListener("click", () => {
      index = Math.min(stages.length - 1, Math.max(0, Number(options.initial || 0)));
      render();
      (next || back || reset)?.focus();
    });
    render();

    return {
      get index() { return index; },
      get stage() { return stages[index]; },
      go(nextIndex) { index = Math.min(stages.length - 1, Math.max(0, Number(nextIndex))); render(); },
      reset() { index = Math.min(stages.length - 1, Math.max(0, Number(options.initial || 0))); render(); }
    };
  }

  function setupDeclarativeStepper(root) {
    if (root.dataset.explainerStepperReady === "true" || root.dataset.controller) return;
    const panels = all("[data-step]", root);
    if (panels.length === 0) return;
    root.dataset.explainerStepperReady = "true";

    let controls = root.querySelector("[data-step-controls]");
    if (!controls) {
      controls = document.createElement("div");
      controls.dataset.stepControls = "";
      controls.innerHTML = '<button class="secondary" type="button" data-step-back>← Back</button><button type="button" data-step-next>Next →</button><button class="secondary" type="button" data-step-reset>Reset</button>';
      root.append(controls);
    }
    const stages = panels.map((panel) => ({
      title: panel.dataset.title || "",
      panel
    }));
    setupStepper(root, {
      stages,
      render(current, api) {
        panels.forEach((panel) => { panel.hidden = panel !== current.panel; });
        api.text("title", current.title);
      }
    });
  }

  class ExplainStepper extends HTMLElement {
    connectedCallback() { setupDeclarativeStepper(this); }
  }

  class ExplainTabs extends HTMLElement {
    connectedCallback() {
      if (this.dataset.explainerTabsReady === "true") return;
      const panels = all("[data-tab]", this);
      if (panels.length < 2) return;
      this.dataset.explainerTabsReady = "true";
      const list = document.createElement("div");
      list.setAttribute("role", "tablist");
      list.setAttribute("aria-label", this.getAttribute("aria-label") || "Related views");
      const buttons = panels.map((panel, index) => {
        if (!panel.id) panel.id = `${this.id || "explain-tabs"}-panel-${index + 1}`;
        panel.setAttribute("role", "tabpanel");
        panel.tabIndex = 0;
        const button = document.createElement("button");
        button.type = "button";
        button.id = `${panel.id}-tab`;
        button.setAttribute("role", "tab");
        button.setAttribute("aria-controls", panel.id);
        button.textContent = panel.dataset.label || `View ${index + 1}`;
        panel.setAttribute("aria-labelledby", button.id);
        list.append(button);
        return button;
      });
      this.prepend(list);

      const select = (selected, focus = false) => {
        buttons.forEach((button, index) => {
          const active = index === selected;
          button.setAttribute("aria-selected", String(active));
          button.tabIndex = active ? 0 : -1;
          panels[index].hidden = !active;
        });
        if (focus) buttons[selected].focus();
      };
      buttons.forEach((button, index) => {
        button.addEventListener("click", () => select(index));
        button.addEventListener("keydown", (event) => {
          const keys = ["ArrowLeft", "ArrowRight", "Home", "End"];
          if (!keys.includes(event.key)) return;
          event.preventDefault();
          let next = index;
          if (event.key === "ArrowLeft") next = (index - 1 + buttons.length) % buttons.length;
          if (event.key === "ArrowRight") next = (index + 1) % buttons.length;
          if (event.key === "Home") next = 0;
          if (event.key === "End") next = buttons.length - 1;
          select(next, true);
        });
      });
      select(0);
    }
  }

  function readExplorerState(root) {
    return Object.fromEntries(all("input[name], select[name], textarea[name]", root).map((input) => {
      let value;
      if (input.type === "checkbox") value = input.checked;
      else if (input.type === "number" || input.type === "range") value = Number(input.value);
      else value = input.value;
      return [input.name, value];
    }));
  }

  function applyExplorerBindings(root, values) {
    Object.entries(values || {}).forEach(([key, value]) => {
      all(`[data-bind="${key}"]`, root).forEach((node) => {
        if (node instanceof HTMLOutputElement) node.value = value == null ? "" : String(value);
        else node.textContent = value == null ? "" : String(value);
      });
      all("[data-bind-style]", root).forEach((node) => {
        const [property, binding] = (node.dataset.bindStyle || "").split(":", 2);
        if (binding === key && property) node.style[property] = value == null ? "" : String(value);
      });
      all("[data-bind-attr]", root).forEach((node) => {
        const [attribute, binding] = (node.dataset.bindAttr || "").split(":", 2);
        if (binding === key && attribute) node.setAttribute(attribute, value == null ? "" : String(value));
      });
    });
  }

  function setupExplorer(target, options) {
    const root = resolve(target);
    if (!root) throw new Error("Explainer.explorer target was not found");
    if (typeof options?.derive !== "function") throw new Error("Explainer.explorer requires a derive(state) function");
    const inputs = all("input[name], select[name], textarea[name]", root);
    const initial = Object.fromEntries(inputs.map((input) => [input.name, input.type === "checkbox" ? input.checked : input.value]));

    const setState = (updates) => {
      Object.entries(updates || {}).forEach(([name, value]) => {
        const input = inputs.find((candidate) => candidate.name === name);
        if (!input) return;
        if (input.type === "checkbox") input.checked = Boolean(value);
        else input.value = String(value);
      });
    };
    const render = () => {
      const state = readExplorerState(root);
      const result = options.derive(state, { root, setState });
      applyExplorerBindings(root, result);
      if (typeof options.render === "function") options.render(result, { root, state, setState });
      root.dispatchEvent(new CustomEvent("explainer:change", { detail: { state, result } }));
      return result;
    };

    inputs.forEach((input) => {
      input.addEventListener("input", render);
      input.addEventListener("change", render);
    });
    all("[data-preset]", root).forEach((button) => {
      button.addEventListener("click", () => {
        let preset;
        try { preset = JSON.parse(button.dataset.preset || "{}"); }
        catch { throw new Error(`Invalid data-preset JSON: ${button.dataset.preset}`); }
        setState(preset);
        render();
        const firstName = Object.keys(preset)[0];
        inputs.find((input) => input.name === firstName)?.focus();
      });
    });
    root.querySelector("[data-explorer-reset]")?.addEventListener("click", () => {
      setState(initial);
      render();
      inputs[0]?.focus();
    });
    render();
    return { render, read: () => readExplorerState(root), set: (updates) => { setState(updates); return render(); } };
  }

  class ExplainExplorer extends HTMLElement {}

  function mountController(root) {
    if (mountedControllers.has(root)) return;
    const name = root.dataset.controller;
    const setup = controllers.get(name);
    if (!setup) return;
    mountedControllers.add(root);
    setup(root, { stepper: setupStepper, explorer: setupExplorer, setText });
  }

  function register(name, setup) {
    if (!name || typeof setup !== "function") throw new Error("Explainer.register requires a name and setup function");
    controllers.set(name, setup);
    all("[data-controller]").filter((root) => root.dataset.controller === name).forEach(mountController);
  }

  function initialize() {
    installChrome();
    all("[data-controller]").forEach(mountController);
  }

  if (!customElements.get("explain-stepper")) customElements.define("explain-stepper", ExplainStepper);
  if (!customElements.get("explain-tabs")) customElements.define("explain-tabs", ExplainTabs);
  if (!customElements.get("explain-explorer")) customElements.define("explain-explorer", ExplainExplorer);

  window.Explainer = Object.freeze({
    version: VERSION,
    register,
    stepper: setupStepper,
    explorer: setupExplorer,
    setText,
    initialize
  });

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initialize, { once: true });
  else initialize();
})();
