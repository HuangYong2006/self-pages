/* 全站中英切换：静态文案字典替换 + 动态模块事件同步 */
(function () {
  const KEY = "hy-lang";
  let EN = window.HY_EN || null;
  let PAGES = window.HY_PAGES || {};
  let enLoading = null;

  function norm(s) { return String(s).replace(/\s+/g, " ").trim(); }

  const UI = {
    zh: {
      all: "全部",
      cats: { "竞赛": "竞赛", "科研": "科研", "荣誉": "荣誉", "学生工作": "学生工作", "实践": "实践", "技能": "技能" },
      levels: { "国家级": "国家级", "省级": "省级", "校级": "校级", "院级": "院级" },
      count: function (n, cat) { return "共 " + n + " 项" + (cat ? " · " + cat : ""); },
      certAria: function (title) { return title + "，点击查看大图"; },
      certCap: function (title, level, date) { return title + "（" + level + " · " + date + "）"; },
      copy: "复制", copied: "已复制", copyCode: "复制代码",
      copyOk: "邮箱地址已复制到剪贴板。",
      copyFail: "复制未成功，请手动选中上方邮箱地址。",
      navOpen: "展开导航", navClose: "收起导航"
    },
    en: {
      all: "All",
      cats: { "竞赛": "Competitions", "科研": "Research", "荣誉": "Honours", "学生工作": "Leadership", "实践": "Practice", "技能": "Skills" },
      levels: { "国家级": "National", "省级": "Provincial", "校级": "University", "院级": "School" },
      count: function (n, cat) { return n + (n === 1 ? " item" : " items") + (cat ? " · " + cat : ""); },
      certAria: function (title) { return title + ", click to enlarge"; },
      certCap: function (title, level, date) { return title + " (" + level + " · " + date + ")"; },
      copy: "Copy", copied: "Copied", copyCode: "Copy code",
      copyOk: "Email address copied to clipboard.",
      copyFail: "Copy failed — please select the address above manually.",
      navOpen: "Open navigation", navClose: "Close navigation"
    }
  };

  function stripKeys(html) {
    return html.replace(/\s*data-i18n(?:-(?:aria|alt|cap|ph))?="[^"]*"/g, "");
  }

  const nodes = Array.prototype.slice.call(document.querySelectorAll("[data-i18n]")).map(function (el) {
    return { el: el, zh: stripKeys(el.innerHTML) };
  });
  const ATTRS = [["data-i18n-aria", "aria-label"], ["data-i18n-alt", "alt"], ["data-i18n-cap", "data-caption"], ["data-i18n-ph", "placeholder"]];
  const attrs = [];
  ATTRS.forEach(function (pair) {
    Array.prototype.forEach.call(document.querySelectorAll("[" + pair[0] + "]"), function (el) {
      attrs.push({ el: el, a: pair[1], zh: el.getAttribute(pair[0]) ? el.getAttribute(pair[1]) : "" });
    });
  });

  const zhTitle = document.title;
  const metaDesc = document.querySelector('meta[name="description"]');
  const zhDesc = metaDesc ? metaDesc.getAttribute("content") : null;

  function pageInfo() {
    let base = location.pathname.split("/").pop() || "index.html";
    if (!/\.html?$/.test(base)) base = base + ".html";
    return PAGES[base] || null;
  }

  let lang = "zh";
  try { lang = localStorage.getItem(KEY) === "en" ? "en" : "zh"; } catch (e) { /* 隐私模式 */ }

  const switchWrap = document.getElementById("lang-switch");

  function syncSwitch() {
    if (!switchWrap) return;
    Array.prototype.forEach.call(switchWrap.querySelectorAll("button[data-lang]"), function (b) {
      const on = b.dataset.lang === lang;
      b.classList.toggle("is-on", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function loadEN() {
    if (EN) return Promise.resolve();
    if (enLoading) return enLoading;
    enLoading = new Promise(function (resolve, reject) {
      const script = document.createElement("script");
      script.src = "/js/i18n-en.js";
      script.onload = function () {
        EN = window.HY_EN || {};
        PAGES = window.HY_PAGES || {};
        resolve();
      };
      script.onerror = function () {
        enLoading = null;
        reject(new Error("Failed to load English dictionary"));
      };
      document.head.appendChild(script);
    });
    return enLoading;
  }

  function apply() {
    if (lang === "en") {
      if (!EN) return;
      nodes.forEach(function (n) {
        const t = EN[norm(n.zh)];
        if (t != null) n.el.innerHTML = t;
      });
      attrs.forEach(function (n) {
        const t = EN[norm(n.zh)];
        if (t != null) n.el.setAttribute(n.a, t);
      });
      document.documentElement.lang = "en";
      const pageEN = pageInfo();
      if (pageEN) {
        document.title = pageEN.title;
        if (metaDesc) metaDesc.setAttribute("content", pageEN.desc);
      }
    } else {
      nodes.forEach(function (n) { n.el.innerHTML = n.zh; });
      attrs.forEach(function (n) { if (n.zh != null) n.el.setAttribute(n.a, n.zh); });
      document.documentElement.lang = "zh-CN";
      document.title = zhTitle;
      if (metaDesc && zhDesc != null) metaDesc.setAttribute("content", zhDesc);
    }
    syncSwitch();
  }

  function notify() {
    document.dispatchEvent(new CustomEvent("hy:lang", { detail: { lang: lang } }));
  }

  function set(next) {
    next = next === "en" ? "en" : "zh";
    if (next === lang && (next !== "en" || EN)) return;
    lang = next;
    try { localStorage.setItem(KEY, lang); } catch (e) { /* 忽略 */ }
    syncSwitch();

    if (lang === "en" && !EN) {
      loadEN().then(function () {
        apply();
        notify();
      }).catch(function () {
        lang = "zh";
        try { localStorage.setItem(KEY, lang); } catch (e) { /* 忽略 */ }
        apply();
        notify();
      });
      return;
    }

    apply();
    notify();
  }

  if (switchWrap) {
    switchWrap.addEventListener("click", function (e) {
      const b = e.target.closest("button[data-lang]");
      if (b) set(b.dataset.lang);
    });
  }

  window.hyI18n = {
    get lang() { return lang; },
    set: set,
    UI: UI,
    t: function (zh) { return lang === "en" ? (EN[norm(zh)] || zh) : zh; }
  };

  if (lang === "en") {
    syncSwitch();
    loadEN().then(function () {
      apply();
      notify();
    }).catch(function () {
      lang = "zh";
      try { localStorage.setItem(KEY, lang); } catch (e) { /* 忽略 */ }
      apply();
      notify();
    });
  } else {
    apply();
  }
})();
