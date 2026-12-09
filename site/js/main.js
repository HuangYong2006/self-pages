/* 证书数据：新增证书只需在此数组中追加一条记录 */
const CERTS = [
  {
    title: "蓝桥杯全国总决赛 · 软件赛 Python B 组二等奖",
    cat: "竞赛", level: "国家级", date: "2026-06",
    thumb: "assets/certs/2026_lanqiao_national_2nd.webp",
    full: "assets/certs/full/2026_lanqiao_national_2nd.webp"
  },
  {
    title: "蓝桥杯四川赛区 · 软件赛 Python B 组一等奖",
    cat: "竞赛", level: "省级", date: "2026-05",
    thumb: "assets/certs/2026_lanqiao_prov_1st.webp",
    full: "assets/certs/full/2026_lanqiao_prov_1st.webp"
  },
  {
    title: "码蹄杯程序设计大赛 · 四川赛区银奖",
    cat: "竞赛", level: "省级", date: "2026-06",
    thumb: "assets/certs/2026_matiti_prov_silver.webp",
    full: "assets/certs/full/2026_matiti_prov_silver.webp"
  },
  {
    title: "码蹄杯程序设计大赛 · 全国赛优秀奖",
    cat: "竞赛", level: "国家级", date: "2026-08",
    thumb: "assets/certs/2026_matiti_national_excellence.webp",
    full: "assets/certs/full/2026_matiti_national_excellence.webp"
  },
  {
    title: "全国大学生物理实验竞赛（创新）· 二等奖",
    cat: "竞赛", level: "国家级", date: "2025-12",
    thumb: "assets/certs/2025_phys_exp_national_2nd.webp",
    full: "assets/certs/full/2025_phys_exp_national_2nd.webp"
  },
  {
    title: "西南地区大学生物理实验竞赛（创新）· 一等奖",
    cat: "竞赛", level: "省级", date: "2025-08",
    thumb: "assets/certs/2025_phys_exp_southwest_1st.webp",
    full: "assets/certs/full/2025_phys_exp_southwest_1st.webp"
  },
  {
    title: "全国大学生数学竞赛（非数学 A 类）· 三等奖",
    cat: "竞赛", level: "省级", date: "2025-12",
    thumb: "assets/certs/2025_math_prov_3rd.webp",
    full: "assets/certs/full/2025_math_prov_3rd.webp"
  },
  {
    title: "全国部分地区大学生物理竞赛 · 二等奖",
    cat: "竞赛", level: "省级", date: "2025-12",
    thumb: "assets/certs/2025_phys_prov_2nd.webp",
    full: "assets/certs/full/2025_phys_prov_2nd.webp"
  },
  {
    title: "优秀共青团员",
    cat: "荣誉", level: "校级", date: "2026-05",
    thumb: "assets/certs/2026_youxiu_gongqingtuanyuan.webp",
    full: "assets/certs/full/2026_youxiu_gongqingtuanyuan.webp"
  },
  {
    title: "地热资源产教融合综合利用项目 · 优秀个人",
    cat: "荣誉", level: "校级", date: "2025-10",
    thumb: "assets/certs/2025_dire_youxiu_geren.webp",
    full: "assets/certs/full/2025_dire_youxiu_geren.webp"
  },
  {
    title: "志愿四川 · 志愿服务证明（168.5 小时）",
    cat: "实践", level: "省级", date: "2026-09",
    thumb: "assets/certs/2026_zhiyuan_sichuan.webp",
    full: "assets/certs/full/2026_zhiyuan_sichuan.webp"
  },
  {
    title: "大学生课外科技项目 · 立项",
    cat: "科研", level: "校级", date: "2026-05",
    thumb: "assets/certs/2026_keji_lixiang.webp",
    full: "assets/certs/full/2026_keji_lixiang.webp"
  },
  {
    title: "大学生创新训练计划项目 · 省级立项",
    cat: "科研", level: "省级", date: "2026",
    thumb: "assets/certs/2026_dachuang_prov.webp",
    full: "assets/certs/full/2026_dachuang_prov.webp"
  },
  {
    title: "全国计算机等级考试 · Python 语言程序设计二级",
    cat: "技能", level: "国家级", date: "2026-03",
    thumb: "assets/certs/2026_ncre_python2.webp",
    full: "assets/certs/full/2026_ncre_python2.webp"
  }
];

const CATEGORY_ORDER = ["竞赛", "科研", "荣誉", "实践", "技能"];

/* ---------- 入场与滚动渐显 ---------- */
function initReveal() {
  const els = Array.prototype.slice.call(document.querySelectorAll("[data-reveal]"));
  if (!els.length) return;

  els.forEach(function (el) {
    if (el.dataset.delay) el.style.setProperty("--d", el.dataset.delay + "ms");
  });

  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduce || !("IntersectionObserver" in window)) {
    els.forEach(function (el) { el.classList.add("is-in"); });
    return;
  }

  const io = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      entry.target.classList.add("is-in");
      io.unobserve(entry.target);
    });
  }, { rootMargin: "0px 0px -6% 0px", threshold: 0.06 });

  els.forEach(function (el) { io.observe(el); });
}

/* ---------- 页面切换淡出 ---------- */
function initPageTransition() {
  const root = document.documentElement;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  document.addEventListener("click", function (e) {
    const link = e.target.closest("a[href]");
    if (!link) return;
    if (link.target === "_blank" || link.hasAttribute("download")) return;
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;

    const url = new URL(link.href, location.href);
    if (url.origin !== location.origin) return;
    if (url.pathname === location.pathname) return;

    e.preventDefault();
    root.classList.add("is-leaving");
    setTimeout(function () { location.href = link.href; }, 210);
  });

  window.addEventListener("pageshow", function () {
    root.classList.remove("is-leaving");
  });
}

/* ---------- 移动端导航 ---------- */
function initNav() {
  const toggle = document.querySelector(".nav-toggle");
  const links = document.getElementById("nav-links");
  if (!toggle || !links) return;

  toggle.addEventListener("click", function () {
    const open = links.classList.toggle("is-open");
    toggle.setAttribute("aria-expanded", String(open));
  });
  links.addEventListener("click", function (e) {
    if (e.target.tagName === "A") {
      links.classList.remove("is-open");
      toggle.setAttribute("aria-expanded", "false");
    }
  });
}

/* ---------- 证书墙 ---------- */
function initCerts() {
  const grid = document.getElementById("cert-grid");
  const filtersEl = document.getElementById("cert-filters");
  const countEl = document.getElementById("cert-count");
  const lightbox = document.getElementById("lightbox");
  if (!grid || !filtersEl || !countEl || !lightbox) return;

  const lbImg = document.getElementById("lightbox-img");
  const lbCaption = document.getElementById("lightbox-caption");

  let activeCat = "全部";
  let visible = [];
  let current = -1;
  let lastFocus = null;

  const categories = ["全部"].concat(
    CATEGORY_ORDER.filter(function (c) {
      return CERTS.some(function (cert) { return cert.cat === c; });
    })
  );

  function makeCard(cert, index, order) {
    const li = document.createElement("li");
    li.className = "cert-card";
    li.style.setProperty("--i", String(order));
    li.tabIndex = 0;
    li.setAttribute("role", "button");
    li.setAttribute("aria-label", cert.title + "，点击查看大图");

    const img = document.createElement("img");
    img.className = "cert-thumb";
    img.src = cert.thumb;
    img.alt = cert.title;
    img.loading = "lazy";
    img.decoding = "async";

    const body = document.createElement("div");
    body.className = "cert-body";

    const title = document.createElement("h3");
    title.className = "cert-title";
    title.textContent = cert.title;

    const meta = document.createElement("div");
    meta.className = "cert-meta";
    [cert.cat, cert.level, cert.date].forEach(function (text) {
      const span = document.createElement("span");
      span.className = "badge";
      span.textContent = text;
      meta.appendChild(span);
    });

    body.appendChild(title);
    body.appendChild(meta);
    li.appendChild(img);
    li.appendChild(body);

    li.addEventListener("click", function () { openLightbox(index); });
    li.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        openLightbox(index);
      }
    });
    return li;
  }

  function render() {
    visible = CERTS.filter(function (cert) {
      return activeCat === "全部" || cert.cat === activeCat;
    });
    grid.textContent = "";
    visible.forEach(function (cert, i) {
      grid.appendChild(makeCard(cert, i, i));
    });
    countEl.textContent = "共 " + visible.length + " 项" + (activeCat === "全部" ? "" : " · " + activeCat);
  }

  function renderFilters() {
    filtersEl.textContent = "";
    categories.forEach(function (cat) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "filter-btn";
      btn.textContent = cat;
      btn.setAttribute("aria-pressed", String(cat === activeCat));
      btn.addEventListener("click", function () {
        activeCat = cat;
        Array.prototype.forEach.call(filtersEl.children, function (b) {
          b.setAttribute("aria-pressed", String(b.textContent === activeCat));
        });
        render();
      });
      filtersEl.appendChild(btn);
    });
  }

  function show(index) {
    if (index < 0) index = visible.length - 1;
    if (index >= visible.length) index = 0;
    current = index;
    const cert = visible[current];
    lbImg.src = cert.full;
    lbImg.alt = cert.title;
    lbCaption.textContent = cert.title + "（" + cert.level + " · " + cert.date + "）";
  }

  function openLightbox(index) {
    lastFocus = document.activeElement;
    show(index);
    lightbox.hidden = false;
    document.body.style.overflow = "hidden";
    lightbox.querySelector(".lightbox-close").focus();
  }

  function closeLightbox() {
    lightbox.hidden = true;
    lbImg.removeAttribute("src");
    document.body.style.overflow = "";
    current = -1;
    if (lastFocus) lastFocus.focus();
  }

  lightbox.addEventListener("click", function (e) {
    if (e.target === lightbox) closeLightbox();
  });
  lightbox.querySelector(".lightbox-close").addEventListener("click", closeLightbox);
  lightbox.querySelector(".lightbox-prev").addEventListener("click", function () { show(current - 1); });
  lightbox.querySelector(".lightbox-next").addEventListener("click", function () { show(current + 1); });

  document.addEventListener("keydown", function (e) {
    if (lightbox.hidden) return;
    if (e.key === "Escape") closeLightbox();
    else if (e.key === "ArrowLeft") show(current - 1);
    else if (e.key === "ArrowRight") show(current + 1);
  });

  renderFilters();
  render();
}

(function init() {
  initNav();
  initCerts();
  initReveal();
  initPageTransition();

  const yearEl = document.getElementById("year");
  if (yearEl) yearEl.textContent = String(new Date().getFullYear());
})();
