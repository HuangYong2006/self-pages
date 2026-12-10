/* 证书数据：新增证书只需在此数组中追加一条记录 */
const CERTS = [
  {
    title: "蓝桥杯全国总决赛 · 软件赛 Python B 组二等奖",
    en: "Lanqiao Cup national finals · Software, Python Group B, 2nd prize",
    cat: "竞赛", level: "国家级", date: "2026-06",
    thumb: "assets/certs/2026_lanqiao_national_2nd.webp",
    full: "assets/certs/full/2026_lanqiao_national_2nd.webp"
  },
  {
    title: "蓝桥杯四川赛区 · 软件赛 Python B 组一等奖",
    en: "Lanqiao Cup Sichuan division · Software, Python Group B, 1st prize",
    cat: "竞赛", level: "省级", date: "2026-05",
    thumb: "assets/certs/2026_lanqiao_prov_1st.webp",
    full: "assets/certs/full/2026_lanqiao_prov_1st.webp"
  },
  {
    title: "码蹄杯程序设计大赛 · 四川赛区银奖",
    en: "Matiji Cup programming contest · Sichuan silver award",
    cat: "竞赛", level: "省级", date: "2026-06",
    thumb: "assets/certs/2026_matiti_prov_silver.webp",
    full: "assets/certs/full/2026_matiti_prov_silver.webp"
  },
  {
    title: "码蹄杯程序设计大赛 · 全国赛优秀奖",
    en: "Matiji Cup programming contest · national merit award",
    cat: "竞赛", level: "国家级", date: "2026-08",
    thumb: "assets/certs/2026_matiti_national_excellence.webp",
    full: "assets/certs/full/2026_matiti_national_excellence.webp"
  },
  {
    title: "全国大学生物理实验竞赛（创新）· 二等奖",
    en: "National Undergraduate Physics Experiment Contest (Innovation) · 2nd prize",
    cat: "竞赛", level: "国家级", date: "2025-12",
    thumb: "assets/certs/2025_phys_exp_national_2nd.webp",
    full: "assets/certs/full/2025_phys_exp_national_2nd.webp"
  },
  {
    title: "西南地区大学生物理实验竞赛（创新）· 一等奖",
    en: "Southwest China Undergraduate Physics Experiment Contest (Innovation) · 1st prize",
    cat: "竞赛", level: "省级", date: "2025-08",
    thumb: "assets/certs/2025_phys_exp_southwest_1st.webp",
    full: "assets/certs/full/2025_phys_exp_southwest_1st.webp"
  },
  {
    title: "全国大学生数学竞赛（非数学 A 类）· 三等奖",
    en: "National Undergraduate Mathematics Competition (non-math A) · 3rd prize",
    cat: "竞赛", level: "省级", date: "2025-12",
    thumb: "assets/certs/2025_math_prov_3rd.webp",
    full: "assets/certs/full/2025_math_prov_3rd.webp"
  },
  {
    title: "全国部分地区大学生物理竞赛 · 二等奖",
    en: "National Regional Undergraduate Physics Competition · 2nd prize",
    cat: "竞赛", level: "省级", date: "2025-12",
    thumb: "assets/certs/2025_phys_prov_2nd.webp",
    full: "assets/certs/full/2025_phys_prov_2nd.webp"
  },
  {
    title: "2024 年新生演讲比赛 · 优秀奖",
    en: "2024 freshman speech contest · merit award",
    cat: "竞赛", level: "院级", date: "2024-09",
    thumb: "assets/certs/2024_yanjiang_youxiujiang.webp",
    full: "assets/certs/full/2024_yanjiang_youxiujiang.webp"
  },
  {
    title: "优秀共青团员",
    en: "Outstanding Communist Youth League member",
    cat: "荣誉", level: "校级", date: "2026-05",
    thumb: "assets/certs/2026_youxiu_gongqingtuanyuan.webp",
    full: "assets/certs/full/2026_youxiu_gongqingtuanyuan.webp"
  },
  {
    title: "2024—2025 学年 · 优秀学生",
    en: "2024–2025 academic year · Outstanding Student",
    cat: "荣誉", level: "校级", date: "2025-12",
    thumb: "assets/certs/2025_youxiu_xuesheng.webp",
    full: "assets/certs/full/2025_youxiu_xuesheng.webp"
  },
  {
    title: "地热资源产教融合综合利用项目 · 优秀个人",
    en: "Geothermal industry–education integration project · Outstanding Individual",
    cat: "荣誉", level: "校级", date: "2025-10",
    thumb: "assets/certs/2025_dire_youxiu_geren.webp",
    full: "assets/certs/full/2025_dire_youxiu_geren.webp"
  },
  {
    title: "第 74 期党校入党积极分子培训班 · 副班长聘书",
    en: "74th Party-school activist training class · deputy monitor appointment",
    cat: "学生工作", level: "院级", date: "2025-04",
    thumb: "assets/certs/2025_dangxiao_fubanzhang.webp",
    full: "assets/certs/full/2025_dangxiao_fubanzhang.webp"
  },
  {
    title: "“逐光工程”暨入团积极分子培训班 · 组长聘书",
    en: "\"Chasing Light\" League-activist training class · group leader appointment",
    cat: "学生工作", level: "院级", date: "2025-04",
    thumb: "assets/certs/2025_zhuguang_zuzhang.webp",
    full: "assets/certs/full/2025_zhuguang_zuzhang.webp"
  },
  {
    title: "2024 年新生骨干训练营 · 结业证书",
    en: "2024 freshman backbone training camp · completion certificate",
    cat: "学生工作", level: "校级", date: "2024-11",
    thumb: "assets/certs/2024_gugan_xunlian_jieye.webp",
    full: "assets/certs/full/2024_gugan_xunlian_jieye.webp"
  },
  {
    title: "志愿四川 · 志愿服务证明（168.5 小时）",
    en: "Volunteer Sichuan · service certificate (168.5 hours)",
    cat: "实践", level: "省级", date: "2026-09",
    thumb: "assets/certs/2026_zhiyuan_sichuan.webp",
    full: "assets/certs/full/2026_zhiyuan_sichuan.webp"
  },
  {
    title: "成理优秀学子“母校行” · 志愿者证书",
    en: "CDUT outstanding students \"back to alma mater\" · volunteer certificate",
    cat: "实践", level: "校级", date: "2025-05",
    thumb: "assets/certs/2025_muxiaoxing_zhiyuanzhe.webp",
    full: "assets/certs/full/2025_muxiaoxing_zhiyuanzhe.webp"
  },
  {
    title: "大学生课外科技项目 · 立项",
    en: "Undergraduate Extracurricular S&T Project · funded",
    cat: "科研", level: "校级", date: "2026-05",
    thumb: "assets/certs/2026_keji_lixiang.webp",
    full: "assets/certs/full/2026_keji_lixiang.webp"
  },
  {
    title: "大学生创新训练计划项目 · 省级立项",
    en: "Undergraduate Innovation Training Program · provincial grant",
    cat: "科研", level: "省级", date: "2026",
    thumb: "assets/certs/2026_dachuang_prov.webp",
    full: "assets/certs/full/2026_dachuang_prov.webp"
  },
  {
    title: "全国计算机等级考试 · Python 语言程序设计二级",
    en: "NCRE · Python programming, Level 2",
    cat: "技能", level: "国家级", date: "2026-03",
    thumb: "assets/certs/2026_ncre_python2.webp",
    full: "assets/certs/full/2026_ncre_python2.webp"
  }
];

const CATEGORY_ORDER = ["竞赛", "科研", "荣誉", "学生工作", "实践", "技能"];

const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function pad2(n) { return String(n).padStart(2, "0"); }

/* ---------- 入场与滚动渐显 ---------- */
function initReveal() {
  const els = Array.prototype.slice.call(document.querySelectorAll("[data-reveal]"));
  if (!els.length) return;

  els.forEach(function (el) {
    if (el.dataset.delay) el.style.setProperty("--d", el.dataset.delay + "ms");
  });

  if (reducedMotion || !("IntersectionObserver" in window)) {
    els.forEach(function (el) { el.classList.add("is-in"); });
    return;
  }

  const io = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      entry.target.classList.add("is-in");
      io.unobserve(entry.target);
    });
  }, { rootMargin: "0px 0px -2% 0px", threshold: 0.01 });

  function revealInView() {
    const vh = window.innerHeight || document.documentElement.clientHeight;
    els.forEach(function (el) {
      if (el.classList.contains("is-in")) return;
      const rect = el.getBoundingClientRect();
      if (rect.top < vh * 0.98 && rect.bottom > 0) {
        el.style.setProperty("--d", "0ms");
        el.classList.add("is-in", "is-now");
        io.unobserve(el);
      }
    });
  }

  els.forEach(function (el) { io.observe(el); });
  revealInView();
  window.addEventListener("load", revealInView);
  window.addEventListener("pageshow", revealInView);

  document.addEventListener("hy:lang", function () {
    Array.prototype.forEach.call(document.querySelectorAll("[data-reveal]"), function (el) {
      el.classList.add("is-in");
    });
  });
}

/* ---------- 站内链接预取（加速切页） ---------- */
function initPrefetch() {
  if (navigator.connection && navigator.connection.saveData) return;

  const seen = Object.create(null);

  function handle(e) {
    const link = e.target.closest ? e.target.closest("a[href]") : null;
    if (!link) return;
    if (link.target === "_blank" || link.hasAttribute("download")) return;

    const url = new URL(link.href, location.href);
    if (url.origin !== location.origin) return;
    if (url.pathname === location.pathname) return;

    const href = url.origin + url.pathname;
    if (seen[href]) return;
    seen[href] = true;

    const tag = document.createElement("link");
    tag.rel = "prefetch";
    tag.as = "document";
    tag.href = href;
    document.head.appendChild(tag);
  }

  document.addEventListener("pointerover", handle, { passive: true });
  document.addEventListener("focusin", handle);
  document.addEventListener("touchstart", handle, { passive: true });
}

/* ---------- 移动端导航 ---------- */
function initNav() {
  const toggle = document.querySelector(".nav-toggle");
  const links = document.getElementById("nav-links");
  if (!toggle || !links) return;

  function setOpen(open) {
    links.classList.toggle("is-open", open);
    toggle.setAttribute("aria-expanded", String(open));
    const t = window.hyI18n.UI[window.hyI18n.lang];
    toggle.setAttribute("aria-label", open ? t.navClose : t.navOpen);
  }

  document.addEventListener("hy:lang", function () {
    setOpen(links.classList.contains("is-open"));
  });
  setOpen(false);

  toggle.addEventListener("click", function () {
    setOpen(!links.classList.contains("is-open"));
  });
  links.addEventListener("click", function (e) {
    if (e.target.closest("a")) setOpen(false);
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && links.classList.contains("is-open")) {
      setOpen(false);
      toggle.focus();
    }
  });
  document.addEventListener("click", function (e) {
    if (!links.classList.contains("is-open")) return;
    if (e.target.closest(".nav")) return;
    setOpen(false);
  });
}

/* ---------- 阅读进度与吸顶状态 ---------- */
function initScrollState() {
  const bar = document.getElementById("progress");
  const header = document.getElementById("site-header");
  let ticking = false;

  function update() {
    ticking = false;
    const y = window.scrollY || document.documentElement.scrollTop;
    if (header) header.classList.toggle("is-stuck", y > 4);
    if (bar) {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      bar.style.transform = "scaleX(" + (max > 0 ? Math.min(y / max, 1) : 0) + ")";
    }
  }

  window.addEventListener("scroll", function () {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(update);
  }, { passive: true });
  window.addEventListener("resize", update);
  update();
}

/* ---------- 回到顶部 ---------- */
function initToTop() {
  const btn = document.getElementById("to-top");
  if (!btn) return;
  btn.addEventListener("click", function () {
    window.scrollTo({ top: 0, behavior: reducedMotion ? "auto" : "smooth" });
  });
}

/* ---------- 复制回退 ---------- */
function fallbackCopy(text) {
  const ta = document.createElement("textarea");
  ta.value = text;
  ta.setAttribute("readonly", "");
  ta.style.cssText = "position:fixed;top:0;left:-9999px;opacity:0";
  document.body.appendChild(ta);
  ta.select();
  let ok = false;
  try { ok = document.execCommand("copy"); } catch (err) { ok = false; }
  document.body.removeChild(ta);
  return ok;
}

/* ---------- 复制邮箱 ---------- */
function initCopy() {
  const btn = document.getElementById("copy-mail");
  const label = document.getElementById("copy-label");
  const status = document.getElementById("copy-status");
  if (!btn || !label || !status) return;

  const mail = btn.dataset.mail;
  let timer = null;
  let state = null;

  function refresh() {
    const t = window.hyI18n.UI[window.hyI18n.lang];
    btn.classList.toggle("is-done", state === true);
    status.classList.toggle("is-error", state === false);
    label.textContent = state === true ? t.copied : t.copy;
    status.textContent = state === true ? t.copyOk : state === false ? t.copyFail : "";
  }

  function done(ok) {
    if (timer) clearTimeout(timer);
    state = ok;
    refresh();
    timer = setTimeout(function () {
      state = null;
      refresh();
    }, 2600);
  }

  document.addEventListener("hy:lang", refresh);
  refresh();

  btn.addEventListener("click", function () {
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(mail).then(function () { done(true); }, function () {
        done(fallbackCopy(mail));
      });
    } else {
      done(fallbackCopy(mail));
    }
  });
}

/* ---------- 复制脚本源码 ---------- */
function initCopyCode() {
  const btn = document.getElementById("copy-code");
  const pre = document.getElementById("tecwiz-code");
  const label = document.getElementById("copy-code-label");
  if (!btn || !pre || !label) return;

  let timer = null;
  let copied = false;

  function refresh() {
    const t = window.hyI18n.UI[window.hyI18n.lang];
    btn.classList.toggle("is-done", copied);
    label.textContent = copied ? t.copied : t.copyCode;
  }

  function done(ok) {
    if (timer) clearTimeout(timer);
    copied = ok;
    refresh();
    timer = setTimeout(function () {
      copied = false;
      refresh();
    }, 2600);
  }

  document.addEventListener("hy:lang", refresh);
  refresh();

  btn.addEventListener("click", function () {
    const text = pre.textContent;
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(function () { done(true); }, function () {
        done(fallbackCopy(text));
      });
    } else {
      done(fallbackCopy(text));
    }
  });
}

/* ---------- 科研方向索引 ---------- */
function initResearchNav() {
  const nav = document.getElementById("research-nav");
  if (!nav || !("IntersectionObserver" in window)) return;

  const links = Array.prototype.slice.call(nav.querySelectorAll("a[href^='#']"));
  const groups = links
    .map(function (a) { return document.getElementById(a.getAttribute("href").slice(1)); })
    .filter(Boolean);
  if (!groups.length) return;

  function activate(id) {
    links.forEach(function (a) {
      a.classList.toggle("is-active", a.getAttribute("href") === "#" + id);
    });
  }

  const io = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) activate(entry.target.id);
    });
  }, { rootMargin: "-25% 0px -65% 0px", threshold: 0 });

  groups.forEach(function (g) { io.observe(g); });
  activate(groups[0].id);
}

/* ---------- 首页统计 ---------- */
function initStats() {
  const el = document.querySelector('[data-stat="certs"]');
  if (el) el.textContent = pad2(CERTS.length);
}

/* ---------- 证书墙 ---------- */
function initCerts() {
  const grid = document.getElementById("cert-grid");
  const filtersEl = document.getElementById("cert-filters");
  const countEl = document.getElementById("cert-count");
  if (!grid || !filtersEl || !countEl) return;

  let activeCat = "全部";

  const categories = ["全部"].concat(
    CATEGORY_ORDER.filter(function (c) {
      return CERTS.some(function (cert) { return cert.cat === c; });
    })
  );

  function countOf(cat) {
    return cat === "全部" ? CERTS.length : CERTS.filter(function (c) { return c.cat === cat; }).length;
  }

  function makeCard(cert, order) {
    const lang = window.hyI18n.lang;
    const t = window.hyI18n.UI[lang];
    const certTitle = lang === "en" && cert.en ? cert.en : cert.title;
    const catLabel = t.cats[cert.cat] || cert.cat;
    const levelLabel = t.levels[cert.level] || cert.level;
    const li = document.createElement("li");
    li.className = "cert-card";
    li.style.setProperty("--i", String(order));
    li.tabIndex = 0;
    li.setAttribute("role", "button");
    li.setAttribute("data-lightbox", "");
    li.setAttribute("data-group", "certs");
    li.setAttribute("data-full", cert.full);
    li.setAttribute("data-caption", t.certCap(certTitle, levelLabel, cert.date));

    const wrap = document.createElement("div");
    wrap.className = "cert-thumb-wrap";

    const img = document.createElement("img");
    img.className = "cert-thumb";
    img.src = cert.thumb;
    img.alt = certTitle;
    img.width = 640;
    img.height = 480;
    img.loading = order < 6 ? "eager" : "lazy";
    if (order < 2) img.fetchPriority = "high";
    img.decoding = "async";
    wrap.appendChild(img);

    const body = document.createElement("div");
    body.className = "cert-body";

    const title = document.createElement("h3");
    title.className = "cert-title";
    title.id = "cert-title-" + order;
    title.textContent = certTitle;
    li.setAttribute("aria-labelledby", title.id);

    const meta = document.createElement("div");
    meta.className = "cert-meta";

    const cat = document.createElement("span");
    cat.textContent = catLabel;
    const level = document.createElement("span");
    level.className = "cert-level";
    level.dataset.level = cert.level;
    level.textContent = levelLabel;
    const date = document.createElement("span");
    date.textContent = cert.date;

    [cat, level, date].forEach(function (node, i) {
      if (i > 0) {
        const sep = document.createElement("span");
        sep.className = "sep";
        sep.setAttribute("aria-hidden", "true");
        meta.appendChild(sep);
      }
      meta.appendChild(node);
    });

    body.appendChild(title);
    body.appendChild(meta);
    li.appendChild(wrap);
    li.appendChild(body);
    return li;
  }

  function render() {
    const visible = CERTS.filter(function (cert) {
      return activeCat === "全部" || cert.cat === activeCat;
    });
    grid.textContent = "";
    visible.forEach(function (cert, i) { grid.appendChild(makeCard(cert, i)); });
    countEl.textContent = window.hyI18n.UI[window.hyI18n.lang].count(
      visible.length,
      activeCat === "全部" ? "" : (window.hyI18n.UI[window.hyI18n.lang].cats[activeCat] || activeCat)
    );
  }

  function renderFilters() {
    filtersEl.textContent = "";
    categories.forEach(function (cat) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "filter-btn";
      btn.setAttribute("aria-pressed", String(cat === activeCat));

      const name = document.createElement("span");
      name.textContent = cat === "全部" ? window.hyI18n.UI[window.hyI18n.lang].all : (window.hyI18n.UI[window.hyI18n.lang].cats[cat] || cat);
      const num = document.createElement("sup");
      num.textContent = pad2(countOf(cat));

      btn.appendChild(name);
      btn.appendChild(num);
      btn.addEventListener("click", function () {
        if (activeCat === cat) return;
        activeCat = cat;
        Array.prototype.forEach.call(filtersEl.children, function (b, i) {
          b.setAttribute("aria-pressed", String(categories[i] === activeCat));
        });
        render();
      });
      filtersEl.appendChild(btn);
    });
  }

  renderFilters();
  render();

  document.addEventListener("hy:lang", function () {
    renderFilters();
    render();
  });
}

/* ---------- 通用图片灯箱（证书 / 科研图 / 截图 / 实践照片） ---------- */
function initLightbox() {
  const lightbox = document.getElementById("lightbox");
  if (!lightbox) return;

  const lbImg = document.getElementById("lightbox-img");
  const lbCaption = document.getElementById("lightbox-caption");
  const lbCounter = document.getElementById("lightbox-counter");
  const closeBtn = lightbox.querySelector(".lightbox-close");
  const prevBtn = lightbox.querySelector(".lightbox-prev");
  const nextBtn = lightbox.querySelector(".lightbox-next");

  let items = [];
  let current = -1;
  let lastFocus = null;

  function preload(index) {
    if (!items.length) return;
    [items[(index + 1) % items.length], items[(index - 1 + items.length) % items.length]]
      .forEach(function (el) {
        if (!el) return;
        const im = new Image();
        im.src = el.getAttribute("data-full");
      });
  }

  function show(index) {
    if (!items.length) return;
    if (index < 0) index = items.length - 1;
    if (index >= items.length) index = 0;
    current = index;
    const el = items[current];
    lbImg.src = el.getAttribute("data-full");
    lbImg.alt = el.getAttribute("data-caption") || "";
    lbCaption.textContent = el.getAttribute("data-caption") || "";
    lbCounter.textContent = pad2(current + 1) + " / " + pad2(items.length);
    preload(current);
  }

  function open(el) {
    const group = el.getAttribute("data-group") || "default";
    items = Array.prototype.slice.call(
      document.querySelectorAll('[data-lightbox][data-group="' + group + '"]')
    );
    const idx = items.indexOf(el);
    if (idx < 0) return;
    lastFocus = document.activeElement;
    show(idx);
    lightbox.hidden = false;
    document.body.style.overflow = "hidden";
    closeBtn.focus();
  }

  function close() {
    lightbox.hidden = true;
    lbImg.removeAttribute("src");
    document.body.style.overflow = "";
    current = -1;
    items = [];
    if (lastFocus && document.contains(lastFocus)) lastFocus.focus();
  }

  document.addEventListener("click", function (e) {
    const el = e.target.closest("[data-lightbox]");
    if (!el || lightbox.contains(el)) return;
    e.preventDefault();
    open(el);
  });

  document.addEventListener("keydown", function (e) {
    const el = e.target.closest ? e.target.closest("[data-lightbox]") : null;
    if (el && (e.key === "Enter" || e.key === " ")) {
      e.preventDefault();
      open(el);
      return;
    }
    if (lightbox.hidden) return;
  });

  lightbox.addEventListener("click", function (e) {
    if (e.target === lightbox) close();
  });
  closeBtn.addEventListener("click", close);
  prevBtn.addEventListener("click", function () { show(current - 1); });
  nextBtn.addEventListener("click", function () { show(current + 1); });

  document.addEventListener("keydown", function (e) {
    if (lightbox.hidden) return;
    if (e.key === "Escape") { close(); return; }
    if (e.key === "ArrowLeft") { show(current - 1); return; }
    if (e.key === "ArrowRight") { show(current + 1); return; }
    if (e.key !== "Tab") return;

    const focusables = [closeBtn, prevBtn, nextBtn].filter(function (b) {
      return b.offsetParent !== null;
    });
    if (!focusables.length) return;
    const first = focusables[0];
    const last = focusables[focusables.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    } else if (!lightbox.contains(document.activeElement)) {
      e.preventDefault();
      first.focus();
    }
  });

  let touchX = null;
  let touchY = null;
  lightbox.addEventListener("touchstart", function (e) {
    if (e.touches.length !== 1) { touchX = null; return; }
    touchX = e.touches[0].clientX;
    touchY = e.touches[0].clientY;
  }, { passive: true });
  lightbox.addEventListener("touchend", function (e) {
    if (touchX === null) return;
    const t = e.changedTouches[0];
    const dx = t.clientX - touchX;
    const dy = t.clientY - touchY;
    touchX = null;
    if (Math.abs(dx) < 45 || Math.abs(dx) < Math.abs(dy)) return;
    show(dx > 0 ? current - 1 : current + 1);
  }, { passive: true });
}

(function init() {
  initNav();
  initCerts();
  initLightbox();
  initStats();
  initCopy();
  initCopyCode();
  initResearchNav();
  initScrollState();
  initToTop();
  initReveal();
  initPrefetch();

  function setYear() {
    const y = document.getElementById("year");
    if (y) y.textContent = String(new Date().getFullYear());
  }
  setYear();
  document.addEventListener("hy:lang", setYear);
})();