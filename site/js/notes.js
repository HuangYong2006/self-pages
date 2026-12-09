/* 随笔 feed：按日期倒序的消息流 + 中英切换 */
(function () {
  const LANG_KEY = "hy-lang";
  const UI = {
    zh: {
      docTitle: "随笔 · 黄永",
      kicker: "Notes · 随笔",
      h1: "随笔",
      lead: "科研与生活的即时记录，按日期倒序推送。每篇均提供中英双语，点击右上角切换。",
      count: function (n, updated) { return "共 " + n + " 篇 · 更新至 " + updated; },
      dayCount: function (n) { return n + " 条"; },
      empty: "还没有随笔。去管理页写下第一篇吧。",
      loading: "正在加载随笔…",
      error: "随笔加载失败，请检查网络后重试。",
      retry: "重试",
      figs: function (n) { return n + " 张图"; },
      admin: "管理入口",
      langName: "中文",
      weekday: ["周日", "周一", "周二", "周三", "周四", "周五", "周六"]
    },
    en: {
      docTitle: "Notes · Huang Yong",
      kicker: "Notes · Journal",
      h1: "Notes",
      lead: "Running notes on research and life, pushed newest-first. Every entry is bilingual; switch with the toggle in the header.",
      count: function (n, updated) { return n + " entries · updated " + updated; },
      dayCount: function (n) { return n + (n > 1 ? " entries" : " entry"); },
      empty: "No notes yet. Write the first one from the admin page.",
      loading: "Loading notes…",
      error: "Could not load notes. Check your connection and retry.",
      retry: "Retry",
      figs: function (n) { return n + (n > 1 ? " figures" : " figure"); },
      admin: "Admin",
      langName: "EN",
      weekday: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    }
  };

  function esc(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function inline(s) {
    return esc(s).replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  }

  function formatBody(text) {
    const blocks = String(text || "").split(/\n{2,}/);
    const out = [];
    blocks.forEach(function (block) {
      const lines = block.split("\n").filter(function (l) { return l.trim() !== ""; });
      if (!lines.length) return;
      if (lines.every(function (l) { return /^-\s+/.test(l); })) {
        out.push("<ul>" + lines.map(function (l) { return "<li>" + inline(l.replace(/^-\s+/, "")) + "</li>"; }).join("") + "</ul>");
      } else if (lines.every(function (l) { return /^>\s?/.test(l); })) {
        out.push("<blockquote>" + lines.map(function (l) { return inline(l.replace(/^>\s?/, "")); }).join("<br>") + "</blockquote>");
      } else {
        out.push("<p>" + lines.map(inline).join("<br>") + "</p>");
      }
    });
    return out.join("");
  }

  function fmtDate(iso, lang) {
    const d = new Date(iso + "T00:00:00");
    if (isNaN(d)) return iso;
    const wd = UI[lang].weekday[d.getDay()];
    if (lang === "zh") return d.getFullYear() + " 年 " + (d.getMonth() + 1) + " 月 " + d.getDate() + " 日 · " + wd;
    return d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }) + " · " + wd;
  }

  window.hyNotes = { esc: esc, inline: inline, formatBody: formatBody, fmtDate: fmtDate, UI: UI, LANG_KEY: LANG_KEY };

  const feed = document.getElementById("feed");
  if (!feed) return;

  let lang = window.hyI18n.lang;
  let data = null;

  const countEl = document.getElementById("notes-count");

  function applyChrome() {
    const t = UI[lang];
    document.getElementById("notes-kicker").textContent = t.kicker;
    document.getElementById("notes-h1").textContent = t.h1;
    document.getElementById("notes-lead").textContent = t.lead;
    const adminLink = document.getElementById("notes-admin");
    if (adminLink) adminLink.textContent = t.admin;
  }

  function noteCard(note, i) {
    const t = UI[lang];
    const el = document.createElement("article");
    el.className = "note-card";
    el.id = "note-" + note.id;
    el.style.setProperty("--i", i);
    let html = '<h2 class="note-title">' + esc(note.title[lang] || note.title.zh) + "</h2>";
    html += '<div class="note-body">' + formatBody(note.body[lang] || note.body.zh) + "</div>";
    const imgs = note.images || [];
    if (imgs.length) {
      html += '<div class="note-figs">' + imgs.map(function (im) {
        const cap = (im.alt && (im.alt[lang] || im.alt.zh)) || "";
        return '<button class="fig note-fig" type="button" data-lightbox data-group="notes" data-full="' + esc(im.src) +
          '" data-caption="' + esc(cap) + '" aria-label="' + esc(cap) + '">' +
          '<img src="' + esc(im.src) + '" alt="' + esc(cap) + '" loading="lazy" decoding="async">' +
          '<span class="fig-cap">' + esc(cap) + "</span></button>";
      }).join("") + "</div>";
    }
    const tags = (note.tags && (note.tags[lang] || note.tags.zh)) || [];
    if (tags.length) {
      html += '<div class="note-tags">' + tags.map(function (tag) { return '<span class="tag">' + esc(tag) + "</span>"; }).join("") + "</div>";
    }
    el.innerHTML = html;
    return el;
  }

  function render() {
    applyChrome();
    feed.innerHTML = "";
    if (!data) return;
    const notes = (data.notes || []).slice().sort(function (a, b) { return a.date < b.date ? 1 : a.date > b.date ? -1 : 0; });
    countEl.textContent = UI[lang].count(notes.length, data.updated || "");
    if (!notes.length) {
      feed.innerHTML = '<div class="feed-state">' + esc(UI[lang].empty) + "</div>";
      return;
    }
    let i = 0;
    let lastDate = null;
    notes.forEach(function (note) {
      if (note.date !== lastDate) {
        lastDate = note.date;
        const same = notes.filter(function (n) { return n.date === note.date; }).length;
        const day = document.createElement("div");
        day.className = "note-day";
        day.style.setProperty("--i", i++);
        day.innerHTML = '<time class="day-label" datetime="' + esc(note.date) + '">' + esc(fmtDate(note.date, lang)) +
          '</time><span class="day-count">' + esc(UI[lang].dayCount(same)) + "</span>";
        feed.appendChild(day);
      }
      feed.appendChild(noteCard(note, i++));
    });
  }

  function skeleton() {
    feed.innerHTML = '<div class="feed-state">' + esc(UI[lang].loading) + "</div>" +
      '<div class="skel-card"></div><div class="skel-card"></div><div class="skel-card"></div>';
  }

  function load() {
    skeleton();
    fetch("data/notes.json?v=" + Date.now(), { cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(function (json) { data = json; render(); })
      .catch(function () {
        feed.innerHTML = '<div class="feed-state"><p>' + esc(UI[lang].error) + '</p><button class="pill-link solid" type="button" id="notes-retry">' + esc(UI[lang].retry) + "</button></div>";
        document.getElementById("notes-retry").addEventListener("click", load);
      });
  }

  document.addEventListener("hy:lang", function (e) {
    lang = e.detail.lang;
    render();
  });

  applyChrome();
  load();
})();