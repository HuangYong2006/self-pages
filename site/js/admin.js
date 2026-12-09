/* 随笔管理：GitHub 仓库即内容后端（Git Data API 原子提交，触发自动部署） */
(function () {
  const OWNER = "HuangYong2006";
  const REPO = "self-pages";
  const BRANCH = "main";
  const API = "https://api.github.com";
  const TOKEN_KEY = "hy-gh-token";
  const NOTES_PATH = "site/data/notes.json";
  const H = window.hyNotes;

  const $ = function (id) { return document.getElementById(id); };
  const loginView = $("login-view"), workView = $("work-view");
  const tokenInput = $("token-input"), loginBtn = $("login-btn"), loginMsg = $("login-msg");
  const noteListEl = $("note-list"), listCount = $("list-count");
  const editPane = $("edit-pane"), previewPane = $("preview-pane"), previewContent = $("preview-content");
  const dropzone = $("dropzone"), fileInput = $("file-input"), imgListEl = $("img-list");
  const overlay = $("publish-overlay"), pubNote = $("pub-note"), pubSteps = $("pub-steps");
  const modalEl = $("modal");

  let token = null;
  let data = null;
  let editingId = null;
  let images = [];
  let dirty = false;
  let previewLang = "zh";
  let mode = "edit";
  let busy = false;

  /* ---------- 基础工具 ---------- */
  function gh(path, opts) {
    opts = opts || {};
    return fetch(API + path, {
      method: opts.method || "GET",
      headers: {
        Authorization: "Bearer " + token,
        Accept: "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
      },
      body: opts.body ? JSON.stringify(opts.body) : undefined
    }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (json) {
        if (!r.ok) {
          const err = new Error(json.message || ("HTTP " + r.status));
          err.status = r.status;
          throw err;
        }
        return json;
      });
    });
  }

  function toast(msg, kind) {
    const el = document.createElement("div");
    el.className = "toast" + (kind ? " " + kind : "");
    el.textContent = msg;
    $("toast-stack").appendChild(el);
    setTimeout(function () { el.classList.add("out"); }, kind === "error" ? 6000 : 4000);
    setTimeout(function () { el.remove(); }, kind === "error" ? 6500 : 4500);
  }

  let modalResolve = null;
  function ask(title, body, okLabel) {
    $("modal-title").textContent = title;
    $("modal-body").textContent = body;
    $("modal-ok").textContent = okLabel || "确认";
    modalEl.hidden = false;
    $("modal-ok").focus();
    return new Promise(function (res) { modalResolve = res; });
  }
  function closeModal(val) {
    if (modalEl.hidden) return;
    modalEl.hidden = true;
    if (modalResolve) { modalResolve(val); modalResolve = null; }
  }
  $("modal-ok").addEventListener("click", function () { closeModal(true); });
  $("modal-cancel").addEventListener("click", function () { closeModal(false); });
  modalEl.addEventListener("click", function (e) { if (e.target === modalEl) closeModal(false); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && !modalEl.hidden) closeModal(false);
  });

  function blobToB64(blob) {
    return new Promise(function (res, rej) {
      const fr = new FileReader();
      fr.onload = function () { res(String(fr.result).split(",")[1]); };
      fr.onerror = function () { rej(new Error("读取图片失败")); };
      fr.readAsDataURL(blob);
    });
  }

  function decodeB64(b64) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new TextDecoder("utf-8").decode(bytes);
  }

  function todayISO() {
    const d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }

  function compress(file) {
    return new Promise(function (res, rej) {
      const url = URL.createObjectURL(file);
      const im = new Image();
      im.onload = function () {
        const scale = Math.min(1, 1600 / Math.max(im.naturalWidth, im.naturalHeight));
        const canvas = document.createElement("canvas");
        canvas.width = Math.max(1, Math.round(im.naturalWidth * scale));
        canvas.height = Math.max(1, Math.round(im.naturalHeight * scale));
        canvas.getContext("2d").drawImage(im, 0, 0, canvas.width, canvas.height);
        canvas.toBlob(function (b) {
          URL.revokeObjectURL(url);
          if (b) res(b); else rej(new Error("图片压缩失败"));
        }, "image/webp", 0.84);
      };
      im.onerror = function () { URL.revokeObjectURL(url); rej(new Error("无法读取图片：" + file.name)); };
      im.src = url;
    });
  }

  /* ---------- 数据加载 ---------- */
  function loadData() {
    return gh("/repos/" + OWNER + "/" + REPO + "/contents/" + NOTES_PATH + "?ref=" + BRANCH)
      .then(function (json) {
        data = JSON.parse(decodeB64(json.content));
        if (!Array.isArray(data.notes)) data.notes = [];
        renderList();
      });
  }

  function sortedNotes() {
    return ((data && data.notes) || []).slice().sort(function (a, b) { return a.date < b.date ? 1 : a.date > b.date ? -1 : 0; });
  }

  function renderList() {
    const notes = sortedNotes();
    listCount.textContent = notes.length + " 篇";
    noteListEl.innerHTML = "";
    if (!notes.length) {
      noteListEl.innerHTML = '<li class="list-empty">还没有随笔，点击「＋ 新随笔」开始。</li>';
      return;
    }
    notes.forEach(function (n) {
      const li = document.createElement("li");
      li.className = "note-list-item" + (n.id === editingId ? " is-editing" : "");
      const info = document.createElement("div");
      info.className = "nli-info";
      info.innerHTML = '<span class="nli-date">' + H.esc(H.fmtDate(n.date, "zh")) + "</span>" +
        '<span class="nli-title">' + H.esc(n.title.zh) + "</span>" +
        '<span class="nli-meta">' + ((n.images || []).length ? (n.images.length + " 图 · ") : "") + H.esc(n.id) + "</span>";
      const acts = document.createElement("div");
      acts.className = "nli-actions";
      const editBtn = document.createElement("button");
      editBtn.type = "button";
      editBtn.className = "mini-btn";
      editBtn.textContent = "编辑";
      editBtn.addEventListener("click", function () { startEdit(n.id); });
      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "mini-btn danger";
      delBtn.textContent = "删除";
      delBtn.addEventListener("click", function () { deleteNote(n.id); });
      acts.appendChild(editBtn);
      acts.appendChild(delBtn);
      li.appendChild(info);
      li.appendChild(acts);
      noteListEl.appendChild(li);
    });
  }

  /* ---------- 编辑器 ---------- */
  function markDirty() { dirty = true; if (mode === "preview") renderPreview(); }
  editPane.addEventListener("input", markDirty);

  async function guardDirty() {
    if (!dirty) return true;
    return ask("放弃未发布的修改？", "当前编辑内容尚未发布，切换后将丢失。", "放弃修改");
  }

  function clearObjectUrls() {
    images.forEach(function (im) { if (im.isNew && im.url) URL.revokeObjectURL(im.url); });
  }

  function resetEditor() {
    clearObjectUrls();
    editingId = null;
    images = [];
    $("ed-date").value = todayISO();
    ["ed-title-zh", "ed-title-en", "ed-body-zh", "ed-body-en", "ed-tags-zh", "ed-tags-en"].forEach(function (id) { $(id).value = ""; });
    $("editor-title").textContent = "新随笔";
    $("btn-publish").textContent = "发布到网站";
    dirty = false;
    renderImgList();
    renderList();
    renderPreview();
  }

  async function startEdit(id) {
    if (editingId === id) return;
    if (!(await guardDirty())) return;
    const n = data.notes.find(function (x) { return x.id === id; });
    if (!n) return;
    clearObjectUrls();
    editingId = id;
    $("ed-date").value = n.date;
    $("ed-title-zh").value = n.title.zh || "";
    $("ed-title-en").value = n.title.en || "";
    $("ed-body-zh").value = n.body.zh || "";
    $("ed-body-en").value = n.body.en || "";
    $("ed-tags-zh").value = (n.tags && n.tags.zh || []).join(", ");
    $("ed-tags-en").value = (n.tags && n.tags.en || []).join(", ");
    images = (n.images || []).map(function (im) {
      return { src: im.src, alt: { zh: (im.alt && im.alt.zh) || "", en: (im.alt && im.alt.en) || "" }, isNew: false, blob: null, url: im.src };
    });
    $("editor-title").textContent = "编辑随笔";
    $("btn-publish").textContent = "保存修改并发布";
    dirty = false;
    renderImgList();
    renderList();
    renderPreview();
    $("editor-title").scrollIntoView({ block: "nearest", behavior: "smooth" });
  }

  function splitTags(s) {
    return s.split(/[,，]/).map(function (t) { return t.trim(); }).filter(Boolean);
  }

  function collect() {
    return {
      date: $("ed-date").value,
      title: { zh: $("ed-title-zh").value.trim(), en: $("ed-title-en").value.trim() },
      body: { zh: $("ed-body-zh").value.trim(), en: $("ed-body-en").value.trim() },
      tags: { zh: splitTags($("ed-tags-zh").value), en: splitTags($("ed-tags-en").value) },
      images: images
    };
  }

  function validate(n) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(n.date)) return ["请选择日期", "ed-date"];
    if (!n.title.zh) return ["中文标题不能为空", "ed-title-zh"];
    if (!n.title.en) return ["英文标题不能为空（双语必填）", "ed-title-en"];
    if (!n.body.zh) return ["中文正文不能为空", "ed-body-zh"];
    if (!n.body.en) return ["英文正文不能为空（双语必填）", "ed-body-en"];
    return null;
  }

  /* ---------- 图片 ---------- */
  function renderImgList() {
    imgListEl.innerHTML = "";
    images.forEach(function (im, idx) {
      const li = document.createElement("li");
      li.className = "img-row";
      const thumb = document.createElement("img");
      thumb.className = "img-thumb";
      thumb.src = im.url;
      thumb.alt = "";
      const fields = document.createElement("div");
      fields.className = "img-fields";
      ["zh", "en"].forEach(function (l) {
        const input = document.createElement("input");
        input.type = "text";
        input.placeholder = l === "zh" ? "图注 · 中文" : "Caption · English";
        input.value = im.alt[l];
        input.setAttribute("aria-label", (im.isNew ? "新图片" : im.src) + (l === "zh" ? " 中文图注" : " 英文图注"));
        input.addEventListener("input", function () { im.alt[l] = input.value; markDirty(); });
        fields.appendChild(input);
      });
      const meta = document.createElement("div");
      meta.className = "img-meta";
      meta.textContent = im.isNew
        ? "新上传 · " + Math.round(im.blob.size / 1024) + " KB WebP"
        : im.src;
      const del = document.createElement("button");
      del.type = "button";
      del.className = "mini-btn danger";
      del.textContent = "移除";
      del.addEventListener("click", function () {
        if (im.isNew && im.url) URL.revokeObjectURL(im.url);
        images.splice(idx, 1);
        markDirty();
        renderImgList();
        renderPreview();
      });
      li.appendChild(thumb);
      li.appendChild(fields);
      li.appendChild(meta);
      li.appendChild(del);
      imgListEl.appendChild(li);
    });
  }

  function addFiles(files) {
    const list = Array.prototype.slice.call(files).filter(function (f) { return /^image\/(jpeg|png|webp)$/.test(f.type); });
    if (!list.length) { toast("请选择 JPG / PNG / WebP 图片", "error"); return; }
    list.forEach(function (f) {
      compress(f).then(function (blob) {
        images.push({ src: null, alt: { zh: "", en: "" }, isNew: true, blob: blob, url: URL.createObjectURL(blob) });
        markDirty();
        renderImgList();
        renderPreview();
        toast("已添加并压缩：" + f.name);
      }).catch(function (err) { toast(err.message, "error"); });
    });
  }

  dropzone.addEventListener("click", function () { fileInput.click(); });
  dropzone.addEventListener("keydown", function (e) {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fileInput.click(); }
  });
  fileInput.addEventListener("change", function () { addFiles(fileInput.files); fileInput.value = ""; });
  ["dragenter", "dragover"].forEach(function (ev) {
    dropzone.addEventListener(ev, function (e) { e.preventDefault(); dropzone.classList.add("is-over"); });
  });
  ["dragleave", "drop"].forEach(function (ev) {
    dropzone.addEventListener(ev, function (e) { e.preventDefault(); dropzone.classList.remove("is-over"); });
  });
  dropzone.addEventListener("drop", function (e) { if (e.dataTransfer && e.dataTransfer.files) addFiles(e.dataTransfer.files); });

  /* ---------- 预览 ---------- */
  function renderPreview() {
    const n = collect();
    const lang = previewLang;
    let html = '<p class="preview-date">' + H.esc(H.fmtDate(n.date || todayISO(), lang)) + "</p>";
    html += '<h2 class="note-title">' + H.esc(n.title[lang] || n.title.zh || (lang === "zh" ? "（未填写标题）" : "(untitled)")) + "</h2>";
    html += '<div class="note-body">' + (n.body[lang] ? H.formatBody(n.body[lang]) : '<p class="muted">' + (lang === "zh" ? "（正文为空）" : "(empty body)") + "</p>") + "</div>";
    if (images.length) {
      html += '<div class="note-figs">' + images.map(function (im) {
        const cap = im.alt[lang] || im.alt.zh || "";
        return '<figure class="fig note-fig static"><img src="' + H.esc(im.url) + '" alt="' + H.esc(cap) + '">' +
          (cap ? '<span class="fig-cap">' + H.esc(cap) + "</span>" : "") + "</figure>";
      }).join("") + "</div>";
    }
    const tags = n.tags[lang].length ? n.tags[lang] : n.tags.zh;
    if (tags.length) html += '<div class="note-tags">' + tags.map(function (t) { return '<span class="tag">' + H.esc(t) + "</span>"; }).join("") + "</div>";
    previewContent.innerHTML = html;
  }

  document.querySelector(".editor-mode").addEventListener("click", function (e) {
    const b = e.target.closest("button[data-mode]");
    if (!b || b.dataset.mode === mode) return;
    mode = b.dataset.mode;
    document.querySelectorAll(".editor-mode button").forEach(function (x) {
      const on = x.dataset.mode === mode;
      x.classList.toggle("is-on", on);
      x.setAttribute("aria-pressed", on ? "true" : "false");
    });
    editPane.hidden = mode !== "edit";
    previewPane.hidden = mode !== "preview";
    if (mode === "preview") renderPreview();
  });

  $("preview-lang").addEventListener("click", function (e) {
    const b = e.target.closest("button[data-lang]");
    if (!b || b.dataset.lang === previewLang) return;
    previewLang = b.dataset.lang;
    $("preview-lang").querySelectorAll("button").forEach(function (x) {
      const on = x.dataset.lang === previewLang;
      x.classList.toggle("is-on", on);
      x.setAttribute("aria-pressed", on ? "true" : "false");
    });
    renderPreview();
  });

  /* ---------- Git 提交 ---------- */
  function setStep(name, state) {
    const li = pubSteps.querySelector('[data-step="' + name + '"]');
    if (li) li.className = state;
  }

  function showOverlay() {
    ["ref", "blobs", "tree", "push"].forEach(function (s) { setStep(s, ""); });
    pubNote.textContent = "请勿关闭页面。";
    const old = $("pub-close");
    if (old) old.remove();
    overlay.hidden = false;
  }

  function overlayError(msg) {
    pubNote.textContent = "发布失败：" + msg;
    pubNote.classList.add("is-error");
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "pill-link";
    btn.id = "pub-close";
    btn.textContent = "关闭";
    btn.addEventListener("click", function () {
      overlay.hidden = true;
      pubNote.classList.remove("is-error");
      busy = false;
    });
    pubNote.appendChild(document.createElement("br"));
    pubNote.appendChild(btn);
  }

  /* newImages: [{path, blob}]；removedPaths: 仓库内路径数组 */
  function commitChanges(newData, newImages, removedPaths, message) {
    let headSha, baseTree;
    showOverlay();
    setStep("ref", "active");
    return gh("/repos/" + OWNER + "/" + REPO + "/git/ref/heads/" + BRANCH)
      .then(function (ref) {
        headSha = ref.object.sha;
        setStep("ref", "done");
        setStep("blobs", "active");
        return Promise.all(newImages.map(function (im) {
          return blobToB64(im.blob).then(function (b64) {
            return gh("/repos/" + OWNER + "/" + REPO + "/git/blobs", { method: "POST", body: { content: b64, encoding: "base64" } })
              .then(function (r) { return { path: im.path, sha: r.sha }; });
          });
        }));
      })
      .then(function (imgEntries) {
        return gh("/repos/" + OWNER + "/" + REPO + "/git/blobs", {
          method: "POST",
          body: { content: JSON.stringify(newData, null, 2) + "\n", encoding: "utf-8" }
        }).then(function (r) {
          setStep("blobs", "done");
          setStep("tree", "active");
          return gh("/repos/" + OWNER + "/" + REPO + "/git/commits/" + headSha).then(function (c) {
            baseTree = c.tree.sha;
            const tree = [{ path: NOTES_PATH, mode: "100644", type: "blob", sha: r.sha }]
              .concat(imgEntries.map(function (e) { return { path: e.path, mode: "100644", type: "blob", sha: e.sha }; }))
              .concat(removedPaths.map(function (p) { return { path: p, mode: "100644", type: "blob", sha: null }; }));
            return gh("/repos/" + OWNER + "/" + REPO + "/git/trees", { method: "POST", body: { base_tree: baseTree, tree: tree } });
          });
        });
      })
      .then(function (tree) {
        setStep("tree", "done");
        setStep("push", "active");
        return gh("/repos/" + OWNER + "/" + REPO + "/git/commits", {
          method: "POST",
          body: { message: message, tree: tree.sha, parents: [headSha] }
        });
      })
      .then(function (commit) {
        return gh("/repos/" + OWNER + "/" + REPO + "/git/refs/heads/" + BRANCH, { method: "PATCH", body: { sha: commit.sha } });
      })
      .then(function () {
        setStep("push", "done");
        data = newData;
        overlay.hidden = true;
        busy = false;
        resetEditor();
        toast("已发布，约 1 分钟后自动上线 ✔");
      })
      .catch(function (err) {
        ["ref", "blobs", "tree", "push"].forEach(function (s) {
          const li = pubSteps.querySelector('[data-step="' + s + '"]');
          if (li && li.className === "active") li.className = "fail";
        });
        overlayError(err.status === 409 || /fast.forward|update/i.test(err.message)
          ? "远端有新提交，请点「刷新」后重试。"
          : err.message);
      });
  }

  function noteImagePaths(note) {
    return (note.images || []).map(function (im) { return im.src; })
      .filter(function (s) { return s && s.indexOf("assets/notes/") === 0; })
      .map(function (s) { return "site/" + s; });
  }

  function removedFor(newNotes, oldNote) {
    if (!oldNote) return [];
    const keep = {};
    newNotes.forEach(function (n) {
      (n.images || []).forEach(function (im) { keep["site/" + im.src] = true; });
    });
    return noteImagePaths(oldNote).filter(function (p) { return !keep[p]; });
  }

  async function publish() {
    if (busy) return;
    const n = collect();
    const bad = validate(n);
    if (bad) {
      toast(bad[0], "error");
      if (mode !== "edit") document.querySelector('.editor-mode [data-mode="edit"]').click();
      $(bad[1]).focus();
      return;
    }
    busy = true;
    const id = editingId || (n.date + "-" + Date.now().toString(36));
    let seq = 0;
    const newImages = [];
    const finalImages = images.map(function (im) {
      if (!im.isNew) return { src: im.src, alt: { zh: im.alt.zh, en: im.alt.en } };
      seq++;
      const path = "assets/notes/" + id + "-img" + seq + "-" + Math.random().toString(36).slice(2, 6) + ".webp";
      newImages.push({ path: "site/" + path, blob: im.blob });
      return { src: path, alt: { zh: im.alt.zh || n.title.zh, en: im.alt.en || n.title.en } };
    });
    const note = { id: id, date: n.date, title: n.title, body: n.body, tags: n.tags, images: finalImages };
    const oldNote = editingId ? data.notes.find(function (x) { return x.id === editingId; }) : null;
    const notes = data.notes.filter(function (x) { return x.id !== id; }).concat([note])
      .sort(function (a, b) { return a.date < b.date ? 1 : a.date > b.date ? -1 : 0; });
    const newData = { updated: todayISO(), notes: notes };
    const removed = removedFor(notes, oldNote);
    await commitChanges(newData, newImages, removed, "notes: " + (editingId ? "update " : "add ") + id);
  }

  async function deleteNote(id) {
    if (busy) return;
    const n = data.notes.find(function (x) { return x.id === id; });
    if (!n) return;
    if (dirty && editingId !== id) {
      if (!(await guardDirty())) return;
      dirty = false;
    }
    const ok = await ask("删除这篇随笔？", "「" + n.title.zh + "」（" + n.date + "）将从网站移除，其独占的上传图片一并删除。此操作会生成一次提交，可通过 Git 历史找回。", "删除并发布");
    if (!ok) return;
    busy = true;
    const notes = data.notes.filter(function (x) { return x.id !== id; });
    const newData = { updated: todayISO(), notes: notes };
    const removed = removedFor(notes, n);
    if (editingId === id) { clearObjectUrls(); editingId = null; dirty = false; }
    await commitChanges(newData, [], removed, "notes: delete " + id);
  }

  /* ---------- 顶栏动作 ---------- */
  $("btn-publish").addEventListener("click", publish);
  $("btn-cancel").addEventListener("click", async function () {
    if (await guardDirty()) resetEditor();
  });
  $("btn-new").addEventListener("click", async function () {
    if (await guardDirty()) resetEditor();
  });
  $("btn-refresh").addEventListener("click", async function () {
    if (busy) return;
    if (!(await guardDirty())) return;
    dirty = false;
    loadData().then(function () { resetEditor(); toast("已刷新"); })
      .catch(function (err) { toast("刷新失败：" + err.message, "error"); });
  });
  $("btn-logout").addEventListener("click", function () {
    localStorage.removeItem(TOKEN_KEY);
    token = null;
    data = null;
    clearObjectUrls();
    images = [];
    workView.hidden = true;
    loginView.hidden = false;
    tokenInput.value = "";
    loginMsg.textContent = "已退出，令牌已从本机清除。";
  });

  /* ---------- 登录 ---------- */
  function enterWork() {
    loginView.hidden = true;
    workView.hidden = false;
    resetEditor();
    loadData().catch(function (err) {
      toast("读取随笔数据失败：" + err.message, "error");
    });
  }

  function tryLogin(t, silent) {
    token = t;
    if (!silent) { loginBtn.disabled = true; loginMsg.textContent = "正在验证令牌…"; loginMsg.className = "login-msg"; }
    return gh("/repos/" + OWNER + "/" + REPO).then(function () {
      localStorage.setItem(TOKEN_KEY, t);
      loginBtn.disabled = false;
      enterWork();
    }).catch(function (err) {
      token = null;
      loginBtn.disabled = false;
      if (!silent) {
        loginMsg.className = "login-msg is-error";
        loginMsg.textContent = err.status === 401 ? "令牌无效或已过期，请重新生成。"
          : err.status === 404 ? "令牌无权访问 self-pages，请检查仓库授权。"
          : "验证失败：" + err.message;
      } else {
        localStorage.removeItem(TOKEN_KEY);
      }
    });
  }

  loginBtn.addEventListener("click", function () {
    const t = tokenInput.value.trim();
    if (!t) { loginMsg.className = "login-msg is-error"; loginMsg.textContent = "请粘贴令牌。"; return; }
    tryLogin(t, false);
  });
  tokenInput.addEventListener("keydown", function (e) { if (e.key === "Enter") loginBtn.click(); });

  const saved = localStorage.getItem(TOKEN_KEY);
  if (saved) tryLogin(saved, true);

  const yearEl = document.getElementById("year");
  if (yearEl) yearEl.textContent = String(new Date().getFullYear());
})();