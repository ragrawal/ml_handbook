const el = (id) => document.getElementById(id);
const html = (value = "") => String(value).replace(/[&<>"']/g, (char) =>
  ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[char]);
const clock = (seconds = 0) => Math.floor(seconds / 60) + ":" + String(Math.floor(seconds % 60)).padStart(2, "0");
const stamp = (value) => value ? new Date(value).toLocaleTimeString([], {hour: "numeric", minute: "2-digit"}) : "";
let model = null;
let library = [];
let route = {};
let showing = "visual";
let currentBeat = "";
let pending = null;
let timer = 0;
let saving = null;
let failed = false;
let jobs = [];
let recording = null;
let startingRecording = false;
let fileHandler = null;
let polling = false;
let loaded = false;
let musicTab = "video";
let musicSaving = Promise.resolve();
let audition = "mix";
let exportMusicTarget = "";
let costs = null;
let railMarkup = "";

const musicFields = [
  ["track", "Background track"],
  ["volume", "Music volume", "%", 100, 0.1],
  ["fadeIn", "Fade in", "s", 10, 0.1],
  ["fadeOut", "Fade out", "s", 10, 0.1],
  ["duck", "Dip under narration", "dB", 30, 0.1]
];

function parseRoute() {
  const [, root, series, video, section, scene, tab] = location.pathname.split("/");
  return root === "v" && video ? {
    project: series + "/" + video, scene: section === "s" ? scene : "",
    tab: section === "export" ? "export" : section === "s" ? tab : "plan"
  } : {project: "", tab: "plan"};
}

function url(tab = "plan", scene = "", beat = "", project = model?.id || route.project) {
  if (!project) return "/";
  const base = "/v/" + project.split("/").map(encodeURIComponent).join("/");
  return base + (tab === "export" ? "/export" : scene ? "/s/" + encodeURIComponent(scene) + "/" + tab : "")
    + (beat ? "?beat=" + encodeURIComponent(beat) : "");
}

async function api(endpoint, fields, payload) {
  const query = payload ? "?" + new URLSearchParams(fields) : "";
  const response = await fetch("/api/" + endpoint + query, {
    ...(fields && !payload ? {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(fields)}
      : payload ? {method: "POST", body: payload} : {})
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || response.statusText);
  return data;
}

function notice(message = "", problem = false) {
  const box = el("notice");
  box.hidden = !message;
  box.textContent = message;
  box.classList.toggle("error", problem);
  let inside = el("dialog-content").querySelector(".dialog-error");
  if (!inside && problem && el("dialog").open) {
    inside = document.createElement("p");
    inside.className = "dialog-error";
    inside.setAttribute("role", "alert");
    el("dialog-content").prepend(inside);
  }
  if (inside) {
    inside.textContent = problem ? message : "";
    inside.hidden = !inside.textContent;
  }
}

function scene() { return model?.scenes.find((item) => item.id === route.scene); }
function activeJob() { return jobs.find((job) => job.project === model?.id && job.status === "running"); }
function ready() { return model?.scenes.filter((item) => !item.blockers.length).length || 0; }

async function goto(path, push = true) {
  if (recording || startingRecording) throw new Error("Stop the recording before switching views.");
  await musicSaving.catch(() => {});
  await flush();
  if (push) history.pushState(null, "", path);
  route = parseRoute();
  audition = "mix";
  if (model?.id !== route.project) {
    exportMusicTarget = "";
    costs = null;
  }
  if (route.project && model?.id !== route.project) {
    const entry = library.find((item) => item.id === route.project);
    if (!entry) throw new Error("That video project could not be found.");
    if (!entry.imported) {
      model = null;
      render();
      dialog('<h2>Import this video</h2><p>Use the new scene folders while keeping your existing project files.</p>' +
        '<div class="actions"><button data-action="close">Cancel</button><button class="primary" data-action="import">Import video</button></div>');
      return;
    }
    await load(false);
  } else if (!route.project) model = null;
  showing = route.tab === "voice" && scene()?.withVoice ? "voice" : "visual";
  currentBeat = new URLSearchParams(location.search).get("beat") || scene()?.beats[0]?.id || "";
  notice();
  render();
  if (route.tab === "script" && currentBeat && new URLSearchParams(location.search).has("beat")) {
    document.getElementById("beat-" + currentBeat)?.scrollIntoView({block: "nearest"});
  }
  window.scrollTo(0, 0);
}

async function load(redraw = true) {
  if (!route.project) return;
  const id = route.project;
  const state = await api("project?id=" + encodeURIComponent(id));
  if (route.project !== id) return;
  model = state;
  if (redraw) render();
}

function edit(kind, value) {
  pending = {kind, fields: {...value, id: model.id, ...(kind === "scene" ? {scene: route.scene} : {})}};
  failed = false;
  updateSave();
  clearTimeout(timer);
  timer = setTimeout(() => flush().catch((error) => notice(error.message, true)), 550);
}

function updateSave() {
  el("save-state").textContent = failed ? "Changes not saved" : pending || saving ? "Saving…" : model ? "All changes saved" : "";
  el("resolve-save").hidden = !failed || !pending;
}

async function flush() {
  clearTimeout(timer);
  if (saving) await saving;
  if (!pending) return;
  const job = pending;
  pending = null;
  saving = (async () => {
    try {
      const result = await api(job.kind, job.fields);
      failed = false;
      if (pending?.kind === job.kind && pending.fields.scene === job.fields.scene) pending.fields.revision = result.revision;
      await load(false);
      paintStatus();
    } catch (error) {
      failed = true;
      pending ||= job;
      throw error;
    } finally {
      saving = null;
      updateSave();
    }
  })();
  updateSave();
  await saving;
  if (pending && !failed) await flush();
}

function pills(item) {
  const flags = [item.beats.some((beat) => beat.say || beat.show) ? "current" : "missing",
    item.visualCurrent ? "current" : item.visual ? "stale" : "missing",
    item.voiceCurrent ? "current" : item.staleBeats.length ? "stale" : "missing"];
  const job = activeJob();
  if (job?.scene === item.id) {
    if (job.action === "visual") flags[1] = "running";
    if (["preview", "transcribe"].includes(job.action)) flags[2] = "running";
  }
  return '<span class="status-bars">' + flags.map((flag, index) =>
    '<i class="' + flag + '" title="' + ["Script", "Visuals", "Voice"][index] + ' · ' + flag + '"></i>').join("") + "</span>";
}

const tokenFormat = new Intl.NumberFormat();
const moneyFormat = new Intl.NumberFormat("en-US", {style: "currency", currency: "USD", maximumFractionDigits: 4});

function costAmount(total) {
  if (!total) return "—";
  if (!total.usd && (total.unpriced || total.untracked || total.pending)) {
    const tokens = (total.input_tokens || 0) + (total.output_tokens || 0);
    return tokens ? tokenFormat.format(tokens) + " tokens" : total.pending ? "Measuring…" : "—";
  }
  const amount = total.usd > 0 && total.usd < 0.0001 ? "< $0.0001" : moneyFormat.format(total.usd);
  return "≈ " + amount + (total.unpriced || total.untracked ? " +" : "");
}

function costDetails(scope) {
  const item = scene();
  const total = costs && (scope === "scene" ? costs.scenes[item?.id] || {usd: 0} : costs.video);
  const row = (title, value) => '<li><span>' + html(title) + '</span><strong>' + html(costAmount(value)) + '</strong></li>';
  const breakdown = scope === "video" && costs ? [
    ...(costs.planning.runs ? [row("Video planning", costs.planning)] : []),
    ...Object.entries(costs.scenes).map(([id, usage]) => {
      const scene = model.scenes.find((entry) => entry.id === id);
      const removed = model.removed.find((entry) => entry.id === id);
      return row(scene?.title || (removed ? removed.title + " (removed)" : id), usage);
    })
  ] : [];
  return '<p class="cost-total">' + html(costAmount(total)) + ' <small>USD estimate</small></p>' +
    (total ? '<p>' + tokenFormat.format(total.input_tokens || 0) + ' input tokens (' +
      tokenFormat.format(total.cached_input_tokens || 0) + ' cached) · ' +
      tokenFormat.format(total.output_tokens || 0) + ' output tokens</p>' : '<p>Waiting for usage totals…</p>') +
    (total?.pending ? '<p>Updating as Codex reports usage.</p>' : "") +
    (total?.untracked ? '<p>Usage is unavailable for ' + total.untracked + (total.untracked === 1 ? ' run.' : ' runs.') + '</p>' : "") +
    (total?.unpriced ? '<p>Some recorded tokens have no available rate.</p>' : "") +
    (breakdown.length ? '<ul class="cost-breakdown">' + breakdown.join("") + '</ul>' : "") +
    '<p>Estimates use standard API token rates. ChatGPT plan allowances and credits are billed separately. ' +
    'Local rendering, voice sync, mixing, and export add no LLM cost. ' +
    '<a href="https://developers.openai.com/api/docs/pricing" target="_blank" rel="noopener">API pricing</a></p>';
}

function paintCosts() {
  for (const [scope, total] of [["video", costs?.video], ["scene", costs && (costs.scenes[scene()?.id] || {usd: 0})]]) {
    const button = el(scope + "-cost");
    if (!button) continue;
    button.hidden = !model;
    const label = (scope === "video" ? "Video" : "Scene") + " LLM";
    const amount = costAmount(total);
    const badge = button.querySelector("strong");
    if (badge.textContent !== amount) badge.textContent = amount;
    button.setAttribute("aria-label", label + " cost " + amount + (total?.pending ? ", updating" : ""));
    button.classList.toggle("cost-live", Boolean(total?.pending));
  }
  const details = el("cost-details");
  if (el("dialog").open && details) {
    const content = costDetails(details.dataset.scope);
    if (details.dataset.rendered !== content) {
      details.innerHTML = content;
      details.dataset.rendered = content;
    }
  }
}

function paintStatus() {
  updateSave();
  paintCosts();
  const rail = el("rail");
  rail.hidden = !model;
  el("play-draft").hidden = !model?.draft;
  el("settings-button").hidden = !model;
  const active = activeJob();
  el("activity-button").hidden = !active && !model?.history.length;
  el("activity-button").textContent = active ? "◌ Working…" : "Activity";
  if (!model) return;
  const link = (href, title, selected, rest = "") =>
    '<a class="rail-link' + (selected ? " selected" : "") + '" href="' + html(href) + '"' +
    (selected ? ' aria-current="page"' : "") + '>' + title + rest + '</a>';
  const nextRail = link(url(), "Plan", route.tab === "plan", '<small>Idea & outline</small>') +
    '<div class="rail-title">Scenes <span>' + model.scenes.length + '</span></div>' +
    model.scenes.map((item, index) => '<div class="rail-scene-row">' +
      link(url("script", item.id), '<span class="scene-number">' + String(index + 1).padStart(2, "0") +
        '</span><span class="rail-scene">' + html(item.title) + '</span>', item.id === route.scene, pills(item)) +
      '<button type="button" class="quiet rail-remove" data-action="remove" data-value="' + html(item.id) +
      '" aria-label="' + html("Remove " + item.title) + '" title="Remove scene">' +
      '<span class="trash-icon" aria-hidden="true"></span></button></div>').join("") +
    '<button data-action="add-scene" class="quiet rail-add">+ Add scene</button>' +
    '<div class="rail-legend"><i class="current"></i> Ready <i class="missing"></i> In progress <i class="stale"></i> Out of date</div>' +
    '<div class="rail-footer">' + link(url("export"), "Assemble & export", route.tab === "export",
      '<small>' + ready() + ' of ' + model.scenes.length + ' scenes ready</small>') + '</div>';
  if (nextRail !== railMarkup) {
    rail.innerHTML = nextRail;
    railMarkup = nextRail;
  }
  paintPreviewBuild(active);
  for (const button of document.querySelectorAll('[data-start-job], [data-action="select-take"], [data-action="delete-take"]')) {
    button.disabled = Boolean(active);
  }
  const build = el("build-visuals");
  if (build) {
    const item = scene();
    build.disabled = Boolean(active) || Boolean(item?.visualCurrent);
    build.title = item?.visualCurrent ? "The visual preview is up to date."
      : item?.visualNeedsGeneration ? "Update the Manim code from the saved cues and render a preview."
        : "Render a preview from the current Manim code.";
  }
  for (const button of document.querySelectorAll("[data-mix-job]")) {
    button.disabled = Boolean(active) || button.dataset.ready !== "true";
    button.textContent = active?.action === button.dataset.value && active.scene === route.scene
      ? "Preparing audio…" : button.dataset.label;
  }
  const exporter = el("export-button");
  if (exporter) exporter.disabled = Boolean(active) || !model.scenes.length || ready() !== model.scenes.length;
  const beats = el("stale-alert");
  if (beats) beats.innerHTML = staleMessage(scene());
}

function render() {
  el("projects").innerHTML = '<option value="">Choose a video</option>' +
    library.map((item) => '<option value="' + html(item.id) + '"' + (item.id === route.project ? " selected" : "") + ">" + html(item.id) + "</option>").join("");
  el("screen").innerHTML = !model ? '<div class="welcome"><h1>Video Studio</h1><p>Choose a video or start a new project.</p><button data-action="new" class="primary">Create a video</button></div>'
    : route.tab === "export" ? exportView()
      : route.tab === "plan" ? planView()
      : !scene() ? '<h1>Scene unavailable</h1><p>Open the plan to add or restore a scene.</p><a href="' + url() + '">Open plan</a>'
      : route.tab === "voice" ? voiceView(scene()) : route.tab === "mix" ? mixView(scene()) : scriptView(scene());
  paintStatus();
  const preview = el("scene-player");
  if (preview && route.tab === "voice") {
    preview.addEventListener("timeupdate", () => {
      if (!recording) return;
      const item = scene();
      const meta = showing === "voice" ? item.voiceMeta : item.visualMeta;
      const index = (meta.starts || []).findLastIndex((value) => value <= preview.currentTime);
      setBeat(meta.beatIds?.[index], false);
    });
  }
}

function planView() {
  return '<div class="page-head"><div><p class="eyebrow">Plan</p><h1>Start with the idea</h1><p>Decide what the viewer should understand, then shape the explanation into scenes.</p></div>' +
    (model.scenes.length ? '<a class="button primary" href="' + url("script", model.scenes[0].id) + '">Open scene 1 →</a>' : "") +
    '</div><div class="plan-layout"><section class="card"><form id="plan-form">' +
    '<label>Video title<input class="video-title" name="title" value="' + html(model.title) + '"></label>' +
    '<label>Goal<textarea name="goal" rows="5" placeholder="What should viewers understand by the end?">' + html(model.goal) + '</textarea></label>' +
    '<div class="pair"><label>Audience<input name="audience" value="' + html(model.audience) + '"></label><label>Target length<input name="target_length" placeholder="About 4 minutes" value="' + html(model.targetLength) + '"></label></div>' +
    '<label>Notes & references<textarea name="notes" rows="4" placeholder="Links, examples, or ideas to revisit">' + html(model.notes) + '</textarea></label></form>' +
    '<div class="actions"><button data-action="references">Idea recordings & transcripts</button><button data-action="full-script">Open full script</button></div></section>' +
    '<section class="card"><div class="section-head"><div><h2>Scene outline</h2><p>Arrange the video without moving its scene files.</p></div><button data-action="propose-outline">Draft outline</button></div>' +
    '<ol class="outline-list">' + model.scenes.map((item, index) => '<li draggable="true" data-drag-scene="' + item.id + '">' +
    '<span class="scene-number">' + String(index + 1).padStart(2, "0") + '</span><a href="' + url("script", item.id) + '">' + html(item.title) +
    '</a><small>' + clock(item.estimated) + '</small><details class="scene-menu"><summary aria-label="Scene options">⋯</summary><div>' +
    (index > 0 ? control("move-up", item.id, "Move up") : "") +
    (index < model.scenes.length - 1 ? control("move-down", item.id, "Move down") : "") +
    control("duplicate", item.id, "Duplicate") + control("remove", item.id, "Remove scene") + '</div></details></li>').join("") + '</ol>' +
    '<button data-action="add-scene" class="quiet">+ Add scene</button>' +
    (model.removed.length ? '<details class="removed"><summary>Removed scenes · ' + model.removed.length + '</summary>' +
      model.removed.map((item) => '<div>' + html(item.title) + control("restore", item.id, "Restore") + '</div>').join("") + '</details>' : "") +
    '</section></div>';
}

function control(action, value, label, classes = "") {
  return '<button type="button" data-action="' + action + '" data-value="' + html(value) + '" class="' + classes + '">' + label + '</button>';
}

function sceneHead(item) {
  const index = model.scenes.indexOf(item);
  return '<div class="page-head"><div><p class="eyebrow">Scene ' + (index + 1) + ' of ' + model.scenes.length +
    '</p><h1>' + html(item.title) + '</h1></div><div class="actions">' +
    (route.tab === "script" ? '<button data-action="rename" class="quiet">Rename scene</button>' : "") +
    (index ? '<a class="button" href="' + url(route.tab, model.scenes[index - 1].id) + '">← Previous scene</a>' : "") +
    (index + 1 < model.scenes.length ? '<a class="button" href="' + url(route.tab, model.scenes[index + 1].id) + '">Next scene →</a>' : "") +
    '</div></div><div class="scene-tabs"><nav class="tabs" aria-label="Scene workspace"><a href="' + url("script", item.id) + '"' +
    (route.tab === "script" ? ' aria-current="page"' : "") + '>Script & visuals</a><a href="' + url("voice", item.id) + '"' +
    (route.tab === "voice" ? ' aria-current="page"' : "") + '>Voice & sync</a><a href="' + url("mix", item.id) + '"' +
    (route.tab === "mix" ? ' aria-current="page"' : "") + '>Music & mix</a></nav>' +
    '<button type="button" id="scene-cost" class="cost-chip" data-action="cost" data-value="scene">' +
    'Scene LLM <strong>—</strong></button></div>';
}

function staleMessage(item) {
  if (!item?.staleBeats.length) return "";
  const affected = item.staleBeats.map((id) => item.beats.findIndex((beat) => beat.id === id) + 1).filter(Boolean);
  if (!affected.length) return "";
  const label = affected.length === 1 ? "Beat " + affected[0] : "Beats " + affected.join(", ");
  return '<div class="amber"><div><strong>' + label + ' narration changed after recording.</strong>' +
    '<p>Update the voice take and the narrated preview.' + (item.visualCurrent ? ' Visuals are still current.' : '') + '</p></div>' +
    '<a href="' + url("voice", item.id, item.staleBeats[0]) + '">' +
    (item.repairBeat ? "Re-record beat " + affected[0] : "Update the voice take") + ' →</a></div>';
}

function scriptView(item) {
  return sceneHead(item) + '<div id="stale-alert">' + staleMessage(item) + '</div><div class="scene-layout">' +
    '<section class="card"><div class="section-head"><div><h2>Beats</h2><p>What you say and what viewers see.</p></div><button data-action="raw">Edit as Markdown</button></div>' +
    '<form id="scene-form"><label class="sr-only" for="scene-title-input">Scene title</label><input hidden name="title" id="scene-title-input" value="' + html(item.title) + '">' +
    item.beats.map((beat, index) => {
      const mark = item.visualMeta.starts?.[item.visualMeta.beatIds?.indexOf(beat.id)];
      return '<article class="beat" data-beat="' + beat.id + '" id="beat-' + beat.id + '"><div class="beat-head">' +
        (Number.isFinite(mark) ? control("seek", beat.id, clock(mark), "timecode") : '<span class="timecode">Beat ' + (index + 1) + '</span>') +
        '<input aria-label="Beat title" name="title" value="' + html(beat.title) + '" placeholder="Beat ' + (index + 1) + '">' +
        '<button type="button" class="beat-remove" data-action="beat-remove" data-value="' + html(beat.id) + '" aria-label="Remove beat ' + (index + 1) +
        '" title="' + (item.beats.length > 1 ? "Remove beat" : "Keep at least one beat in this scene") + '"' +
        (item.beats.length === 1 ? " disabled" : "") + '><span class="trash-icon" aria-hidden="true"></span></button>' +
        (item.beats.length > 1 ? '<details class="scene-menu"><summary aria-label="Beat options">⋯</summary><div>' +
        (index ? control("beat-up", beat.id, "Move up") : "") +
        (index + 1 < item.beats.length ? control("beat-down", beat.id, "Move down") : "") +
        '</div></details>' : "") + '</div>' +
        '<label>Narration<textarea name="say" rows="3">' + html(beat.say) + '</textarea></label>' +
        '<label>Visual · Manim instructions<textarea class="cue-input" name="show" rows="3">' + html(beat.show) + '</textarea></label>' +
        '<details><summary>Notes</summary><textarea aria-label="Beat notes" name="notes" rows="2">' + html(beat.notes) + '</textarea></details></article>';
    }).join("") + '</form><button data-action="add-beat" class="quiet">+ Add beat</button></section>' +
    '<div class="preview-stack">' + previewView(item, true) +
    '<details class="card"><summary>Build history</summary>' + historyView(item.id) + '</details></div></div>';
}

function paintPreviewBuild(job) {
  const progress = el("preview-build-progress");
  if (!progress) return;
  const building = ["visual", "preview"].includes(job?.action) && job.scene === route.scene;
  const content = el("preview-content");
  if (building && !content.hidden) el("scene-player")?.pause();
  content.hidden = building;
  progress.hidden = !building;
  const label = building ? job.action === "preview" ? (job.phase === "aligning" ? "Matching the voice take to beats…"
    : "Rendering with the selected voice take…")
    : job.generate ? "Updating Manim code and building visuals…" : "Rendering visuals…" : "";
  const status = el("preview-build-status");
  if (status.textContent !== label) status.textContent = label;
  if (!building) el("preview-note").innerHTML = previewNote(scene());
}

function previewNote(item) {
  if (!item) return "";
  const current = showing === "voice" ? item.combinedCurrent : item.visualCurrent;
  const artifact = showing === "voice" ? item.withVoice : item.visual;
  const meta = showing === "voice" ? item.voiceMeta : item.visualMeta;
  const reason = showing === "voice"
    ? item.staleBeats.length ? "The narration changed after recording." : "The visuals, take, or sync settings changed."
    : "The visual instructions, Manim code, or hold timing changed.";
  const timing = showing === "voice" && meta.timing === "beats" ? " Voice matched to beat timings."
    : showing === "voice" && meta.timing === "scene" ? " Voice timed to the full scene." : "";
  return !artifact ? "A rendered preview will appear here." : current
    ? '<strong>Current preview.</strong> ' + (meta.time ? "Rendered at " + stamp(meta.time) + "." : "") + timing
    : '<strong>Out of date.</strong> ' + (meta.version ? reason : "Imported preview with no recorded input revision.") +
      (showing === "voice" && item.staleBeats.length && item.editedAt ? " Edited at " + stamp(item.editedAt) + "." : "") +
      ' The previous version stays playable.' + (meta.time ? " Built at " + stamp(meta.time) + "." : "");
}

function previewView(item, script) {
  const path = showing === "voice" ? item.withVoice : item.visual;
  const meta = showing === "voice" ? item.voiceMeta : item.visualMeta;
  const markers = (meta.beatIds || []).map((id, index) => {
    const value = meta.starts?.[index];
    const position = meta.duration ? Math.min(99, value / meta.duration * 100) : 0;
    return Number.isFinite(value) ? '<button data-action="seek" data-value="' + html(id) + '" style="left:' + position +
      '%" aria-label="Jump to beat ' + (index + 1) + ' at ' + clock(value) + '" title="Beat ' + (index + 1) + ' · ' + clock(value) + '"></button>' : "";
  }).join("");
  return '<section class="card preview-card"><div class="section-head"><h2>Preview</h2><div class="segmented">' +
    control("watch", "visual", "Visuals only", showing === "visual" ? "selected" : "") +
    (item.withVoice ? control("watch", "voice", "With voice", showing === "voice" ? "selected" : "") : "") +
    '</div></div><div id="preview-build-progress" class="video-empty preview-build" role="status" hidden>' +
    '<span class="preview-build-icon" aria-hidden="true"></span><span id="preview-build-status"></span></div>' +
    '<div id="preview-content">' + (path ? '<video id="scene-player" controls playsinline preload="metadata" src="' + html(path) +
      (showing === "visual" && item.poster ? '" poster="' + html(item.poster) : "") + '"></video>' :
      '<div class="video-empty">Preview appears after your first build</div>') +
    (markers ? '<div class="beat-timeline" aria-label="Beat markers">' + markers + '</div>' : "") +
    '<p class="preview-note" id="preview-note">' + previewNote(item) + '</p></div>' +
    (script ? '<div class="actions"><button class="primary" id="build-visuals" data-action="build">Build Visuals</button>' +
      '<button data-action="code" class="quiet">Open Manim code</button></div>' :
      '<div class="actions"><button data-action="preview" data-start-job>Render synced preview</button></div>') + '</section>';
}

function voiceView(item) {
  const activeTake = item.takes.find((take) => take.selected);
  const repairIndex = item.beats.findIndex((beat) => beat.id === item.repairBeat);
  return sceneHead(item) + '<div class="scene-layout"><section class="card"><div class="section-head"><div><h2>Read along</h2><p>Record the whole scene while the visual preview plays muted.</p></div></div>' +
    '<div class="teleprompter">' + item.beats.map((beat, index) => '<article id="beat-' + beat.id + '" class="read-beat' +
      (beat.id === currentBeat ? ' active' : '') + '"><button data-action="seek" data-value="' + beat.id + '" class="timecode">' +
      (Number.isFinite(item.sync[index]) ? clock(item.sync[index]) : "Beat " + (index + 1)) + '</button><strong>' +
      html(beat.title || "Beat " + (index + 1)) + '</strong>' + (item.staleBeats.includes(beat.id) ? '<small>Changed since selected take</small>' : "") +
      '<p>' + html(beat.say) + '</p>' + (beat.show ? '<details><summary>On screen</summary><p>' + html(beat.show) + '</p></details>' : "") + '</article>').join("") + '</div>' +
    (repairIndex >= 0 ? '<div class="amber"><div><strong>Only beat ' + (repairIndex + 1) +
      ' needs a new recording.</strong><p>Listen to the splice before selecting it.</p></div>' +
      control("record-beat", item.repairBeat, "Re-record beat " + (repairIndex + 1)) + '</div>' : "") +
    '<div class="actions"><button class="primary record-button" data-action="record">● Record scene</button>' +
    '<button data-action="voice-import">Import audio</button></div></section><div class="preview-stack">' +
    previewView(item, false) + '<section class="card"><h2>Takes</h2>' +
    (item.takes.length ? item.takes.map((take) => '<div class="take"><div><strong>' + html(take.note || take.name) +
      '</strong><small>' + (take.seconds ? clock(take.seconds) : "") + '</small></div>' +
      '<div class="take-actions"><button data-action="listen" data-value="' + html(take.name) + '">Listen</button>' +
      (take.selected ? '<span class="ready-label">✓ Using</span>' : control("select-take", take.name, "Use")) +
      '<button type="button" class="take-remove" data-action="delete-take" data-value="' + html(take.name) +
      '" aria-label="Delete narration take ' + html(take.name) + '" title="Delete narration take">' +
      '<span class="trash-icon" aria-hidden="true"></span></button></div></div>').join("")
      : '<p>Record or import the first take.</p>') +
    (activeTake?.transcript ? '<div class="actions">' + control("read-transcript", activeTake.transcript, "Read transcript") + '</div>' : "") +
    '<label class="check"><input id="review" type="checkbox"' + (item.reviewed ? ' checked' : '') +
    (item.combinedCurrent ? '' : ' disabled') + '> I watched the synced scene and it looks right</label></section></div></div>';
}

function sceneLength(item) {
  return item.voiceMeta.duration || item.visualMeta.duration || item.estimated;
}

function exportMusicView() {
  const item = model.scenes.find((entry) => entry.id === exportMusicTarget);
  const video = exportMusicTarget === "/video";
  return '<div class="timeline-row music-timeline"><strong>Music</strong><div>' +
    model.scenes.map((entry) => {
      const summary = musicSummary(entry);
      const changed = Object.values(entry.music).some((row) => row.changed);
      const title = entry.title + " · " + summary;
      return '<button type="button" class="timeline-piece ' + (changed ? "current" : "missing") +
        '" data-action="export-music" data-value="' + html(entry.id) + '" aria-expanded="' + (item === entry) +
        '" aria-controls="export-music-editor" aria-label="' + html("Edit music for " + title) +
        '" style="flex-grow:' + Math.round(sceneLength(entry)) + '" title="' + html(title) + '"><span>' + html(summary) + '</span></button>';
    }).join("") + '</div></div><div class="timeline-duration"><span>0:00</span><span>~' +
    clock(model.scenes.reduce((sum, entry) => sum + sceneLength(entry), 0)) + '</span></div>' +
    '<div class="export-music-actions"><button type="button" data-action="export-music" data-value="/video" aria-expanded="' +
    video + '" aria-controls="export-music-editor">Video music</button></div>' +
    '<section id="export-music-editor" aria-labelledby="export-music-title"' + (video || item ? "" : " hidden") + '>' +
    (video || item ? '<div class="section-head"><h2 id="export-music-title">' + (video ? "Video music" : html(item.title)) +
      '</h2></div>' + musicRows(video ? "video" : "scene", video ? model.music.video : item.music, item?.id) +
      '<div class="actions">' + control("music-import", video ? "video" : "scene/" + item.id, "Upload a track") +
      (item ? '<a href="' + url("mix", item.id) + '">Open mix preview</a>' : "") + '</div>' : "") + '</section>';
}

function paintExportMusic() {
  const area = el("export-music");
  if (!area) return;
  const active = area.contains(document.activeElement) ? document.activeElement.dataset : {};
  const open = Array.from(area.querySelectorAll("details[data-exceptions][open]"), (entry) => entry.dataset.exceptions);
  area.innerHTML = exportMusicView();
  for (const entry of area.querySelectorAll("details[data-exceptions]")) {
    entry.open = open.includes(entry.dataset.exceptions);
  }
  if (Object.keys(active).length) {
    Array.from(area.querySelectorAll("button, select, input")).find((entry) =>
      Object.entries(active).every(([key, value]) => entry.dataset[key] === value))?.focus({preventScroll: true});
  }
  const status = el("export-draft-status");
  if (status) status.textContent = draftStatus();
}

function draftStatus() {
  return model.draftCurrent ? "Draft uses current inputs." : "Earlier draft. Rebuild to see the latest changes.";
}

function exportView() {
  const timeline = (tab, current) => model.scenes.map((item, index) =>
    '<a class="timeline-piece ' + (current(item) ? "current" : "missing") + '" style="flex-grow:' +
    Math.round(sceneLength(item)) + '" href="' + url(tab, item.id) +
    '" title="' + html(item.title) + '">' + (index + 1) + '</a>').join("");
  return '<div class="page-head"><div><p class="eyebrow">Assemble</p><h1>Assemble & export</h1><p>Review each scene and build the finished video.</p></div></div>' +
    '<section class="card export-timeline"><div class="timeline-row"><strong>Visuals</strong><div>' + timeline("script", (item) => item.visualCurrent) +
    '</div></div><div class="timeline-row"><strong>Voice</strong><div>' + timeline("voice", (item) => item.reviewed) +
    '</div></div><div id="export-music">' + exportMusicView() + '</div></section>' +
    '<div class="plan-layout"><section class="card"><div class="section-head"><h2>Before you export</h2><span>' +
    ready() + ' of ' + model.scenes.length + ' scenes ready</span></div>' +
    model.scenes.flatMap((item) => item.blockers.map((block) => '<div class="checklist-row"><div><strong>' + html(item.title) +
      '</strong><p>' + html(block.message) + '</p></div><a class="button" href="' + url(block.tab, item.id, block.beat) +
      '">Fix · ' + (block.tab === "script" ? "Script & visuals" : "Voice & sync") + (block.beat ? " · Beat " +
      (item.beats.findIndex((beat) => beat.id === block.beat) + 1) : "") + ' →</a></div>')).join("") +
    (model.scenes.length && ready() === model.scenes.length ? '<p class="ready-label">All scenes are ready.</p>' : '') +
    '</section><section class="card"><h2>Draft & delivery</h2>' +
    (model.draft ? '<video controls preload="metadata" src="' + html(model.draft) + '"></video><p id="export-draft-status">' +
      draftStatus() + '</p>'
      : '<div class="video-empty">Your draft appears here</div>') +
    '<label class="check"><input type="checkbox" id="placeholders" checked> Use labeled placeholders for unfinished scenes</label>' +
    '<button data-action="draft" data-start-job>Render 480p draft</button>' +
    '<label>Resolution<select id="quality"><option value="h"' + (model.settings.quality === "h" ? " selected" : "") +
    '>1080p</option><option value="m"' + (model.settings.quality === "m" ? " selected" : "") + '>720p</option></select></label>' +
    '<div class="actions"><button id="export-button" class="primary" data-action="export">Export MP4</button><button data-action="settings">Video settings</button></div>' +
    (model.final ? '<p><a href="' + html(model.final) + '" download>Download last export</a></p>' : "") + '</section></div>';
}

function historyView(sceneId = "") {
  const all = [...model.history, ...jobs.filter((job) => job.project === model.id && job.status === "running")];
  const subset = all.filter((job) => !sceneId || job.scene === sceneId).reverse();
  return subset.length ? subset.map((job) => '<details class="history"><summary>' + stamp(job.finished || job.started) +
    ' · ' + html(job.action) + ' · ' + html(job.status) + '</summary><pre>' + html(job.log || "Waiting for output…") + '</pre></details>').join("")
    : '<p>No builds yet.</p>';
}

function dialog(content) {
  el("dialog-content").innerHTML = content;
  if (!el("dialog").open) el("dialog").showModal();
}
function closeDialog() {
  const box = el("dialog");
  if (box.open) {
    box.querySelector("audio, video")?.pause();
    box.close();
  }
}

function editSceneFromForm() {
  const item = scene();
  const form = el("scene-form");
  if (!item || !form) return;
  item.beats = [...form.querySelectorAll("[data-beat]")].map((row) => ({
    id: row.dataset.beat, ...Object.fromEntries([...row.querySelectorAll("[name]")].map((input) => [input.name, input.value]))
  }));
  edit("scene", {title: item.title, beats: item.beats, revision: item.revision});
}

function setBeat(id, seek = true) {
  if (!id) return;
  currentBeat = id;
  document.querySelectorAll(".read-beat").forEach((row) => row.classList.toggle("active", row.id === "beat-" + id));
  const item = scene();
  const meta = showing === "voice" ? item?.voiceMeta : item?.visualMeta;
  const at = meta?.starts?.[meta.beatIds?.indexOf(id)];
  if (seek && el("scene-player") && Number.isFinite(at)) el("scene-player").currentTime = at;
}

async function organize(action, fields = {}) {
  await flush();
  const result = await api("organize", {id: model.id, scene: route.scene, action, ...fields});
  await load(false);
  return result;
}
async function moveScene(id, delta) {
  const order = model.scenes.map((item) => item.id);
  const index = order.indexOf(id);
  const target = index + delta;
  if (index < 0 || target < 0 || target >= order.length) return;
  [order[index], order[target]] = [order[target], order[index]];
  await organize("order", {order});
  render();
}

async function startJob(action, fields = {}) {
  await musicSaving;
  await flush();
  const job = await api("job", {id: model.id, scene: route.scene, action, ...fields});
  if (job.status === "current") {
    await load(false);
    paintStatus();
    notice("The visual preview is already up to date.");
    return;
  }
  watchJob(job);
}

function watchJob(job) {
  jobs.push(job);
  paintStatus();
  notice(job.action === "visual" ? (job.generate ? "Updating Manim code and rendering the preview…" : "Rendering the visual preview…")
    : job.action === "preview" ? "Rendering the narrated preview…" : "Job started. Watch its progress in Activity.");
  poll();
}

async function poll() {
  if (polling) return;
  polling = true;
  try {
    const project = model?.id;
    const [current, report] = await Promise.all([
      api("jobs"),
      project ? api("cost?id=" + encodeURIComponent(project)).catch(() => null) : null
    ]);
    if (report && model?.id === project) costs = report;
    const finished = current.find((job) => job.project === model?.id && job.status !== "running"
      && jobs.some((previous) => previous.id === job.id && previous.status === "running"));
    jobs = current;
    if (finished) {
      if (finished.status === "done" && !pending && !saving && !recording) {
        if (finished.action === "preview" && route.scene === finished.scene) showing = "voice";
        await load();
        if (route.tab === "mix" && route.scene === finished.scene && ["mix", "transition"].includes(finished.action) &&
            scene()?.[finished.action].current) playMix(finished.action);
      }
      notice(finished.status === "done" ? "Job complete." : "Job failed. Open Activity for the error.", finished.status !== "done");
    }
    if (loaded) paintStatus();
  } catch (error) {
    if (loaded && activeJob()) notice(error.message, true);
  } finally {
    polling = false;
  }
}

function selectFile(accept, handler) {
  const input = el("file");
  input.accept = accept;
  input.value = "";
  fileHandler = handler;
  input.click();
}

async function sendTake(blob, filename, sceneId = "", revision = "", beatId = "") {
  await api("take", {id: model.id, scene: sceneId, filename, revision, beat: beatId}, blob);
  await load();
  notice("Take saved. Listen to it before selecting Use.");
}

async function record(beatId = "", idea = false) {
  if (startingRecording) return;
  if (recording) {
    if (recording.recorder.state !== "inactive") recording.recorder.stop();
    return;
  }
  await flush();
  const item = scene();
  startingRecording = true;
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({audio: true, video: idea});
    const recorder = new MediaRecorder(stream);
    const parts = [];
    recorder.ondataavailable = (event) => { if (event.data.size) parts.push(event.data); };
    recorder.onstop = async () => {
      stream.getTracks().forEach((track) => track.stop());
      const preview = el("scene-player");
      if (preview) { preview.pause(); preview.muted = false; }
      const type = recorder.mimeType.split(";")[0];
      try {
        await sendTake(new Blob(parts, {type}), "recording." + (type.includes("mp4") ? "mp4" : "webm"),
          idea ? "" : item.id, idea ? "" : item.revision, beatId);
        if (idea) references();
      } catch (error) { notice(error.message, true); }
      finally { recording = null; document.querySelector(".record-button")?.classList.remove("recording"); }
    };
    recorder.start();
    recording = {recorder};
    const button = document.querySelector(idea ? "[data-action=idea-record]" : ".record-button");
    if (button) { button.textContent = "■ Stop recording"; button.classList.add("recording"); }
    if (beatId) setBeat(beatId);
    else if (item && !idea) setBeat(item.beats[0]?.id);
    const preview = el("scene-player");
    if (preview && !idea) { preview.muted = true; preview.play().catch(() => {}); }
    notice("Recording…");
  } catch (error) { stream?.getTracks().forEach((track) => track.stop()); throw error; }
  finally { startingRecording = false; }
}

function references() {
  dialog('<h2>Idea recordings & transcripts</h2><p>Record an idea, import a recording, or paste text to develop into an outline.</p>' +
    '<div class="actions"><button class="primary" data-action="idea-record">Record idea video</button><button data-action="idea-import">Import recording</button></div>' +
    model.ideas.map((idea) => '<div class="take"><a href="' + html(idea.url) + '" target="_blank" rel="noopener">' + html(idea.name) + '</a>' +
      (idea.transcript ? control("read-transcript", idea.transcript, "Open transcript") : control("idea-transcribe", idea.name, "Transcribe")) +
      '</div>').join("") +
    '<label>Transcript text<textarea id="idea-text" rows="6">' + html(sessionStorage.getItem("studio-idea:" + model.id) || "") +
    '</textarea></label><div class="actions"><button data-action="outline-from-text">Draft outline from text</button><button data-action="close">Close</button></div>');
}

function musicText(key, value) {
  if (key === "track") {
    if (value === "channel") return "Channel soundtrack";
    if (value === "off") return "No music";
    return model.music.tracks.find((track) => track.value === value)?.name || value.split(":").at(-1);
  }
  const unit = musicFields.find(([field]) => field === key)[2];
  return Number(Number(value).toFixed(1)) + (unit === "%" ? "%" : " " + unit);
}

function musicSummary(item) {
  const {track, volume} = item.music;
  return track.value === "off" || volume.value === 0 ? "No music" : musicText("volume", volume.value);
}

function musicRows(scope, values, sceneId = "") {
  const source = {
    "Built-in default": "Built-in default", "Changed for the studio": "Changed for the studio",
    Studio: "From studio defaults", Video: scope === "video" ? "Changed for this video" : "From video", Scene: "Changed here"
  };
  const roles = scope === "scene" ? {...source, Studio: "From studio"} : source;
  return musicFields.map(([key, label, unit, max, step]) => {
    const row = values[key];
    const trackOptions = ["off", "channel", ...model.music.tracks.filter((track) =>
      scope !== "studio" || track.scope === "studio").map((track) => track.value)];
    if (key === "track" && !trackOptions.includes(row.value)) trackOptions.push(row.value);
    const attrs = ' data-music-scope="' + scope + '" data-music-key="' + key + '" aria-label="' + label + '"' +
      (sceneId ? ' data-music-scene="' + html(sceneId) + '"' : "");
    const field = key === "track"
      ? '<select' + attrs + '>' + trackOptions.map((value) => '<option value="' + html(value) + '"' +
        (value === row.value ? " selected" : "") + '>' + html(musicText(key, value)) + '</option>').join("") + '</select>'
      : '<div class="mix-number"><input type="number"' + attrs + ' min="0" max="' + max + '" step="' + step +
        '" required value="' + Number(Number(row.value).toFixed(1)) + '"><span>' + unit + '</span></div>';
    const resets = scope === "studio" ? "Default" : scope === "video" ? "Studio uses" : "Video uses";
    const exceptions = scope === "video" ? model.scenes.filter((item) => item.music[key].changed) : [];
    return '<section class="music-setting"><div class="music-setting-line"><div><strong>' + label +
      '</strong><div class="setting-origin' + (row.changed ? " overridden" : "") + '">' + roles[row.source] +
      (row.changed ? ' <span>· ' + resets + ' ' + html(musicText(key, row.parent)) + '</span>' : "") + '</div></div>' +
      '<div class="music-control">' + field + (row.changed ? control("music-reset", scope + "/" + key + (sceneId ? "/" + sceneId : ""), "Reset", "quiet") : "") +
      '</div></div>' +
      (exceptions.length ? '<details class="music-exceptions" data-exceptions="' + key + '"><summary>Changed in ' + exceptions.length +
        (exceptions.length === 1 ? ' scene' : ' scenes') + '</summary>' + exceptions.map((item) =>
          '<div class="exception-row"><span>' + html(item.title) + '</span><strong>' + html(musicText(key, item.music[key].value)) +
          '</strong><a href="' + url("mix", item.id) + '" data-action="close">Open</a>' +
          control("music-reset", "scene/" + key + "/" + item.id, "Reset", "quiet") + '</div>').join("") +
        control("music-reset-scenes", key, "Make all scenes use " + html(musicText(key, row.value)), "quiet") + '</details>' : "") +
      '</section>';
  }).join("");
}

function mixChart(item) {
  const preview = item[audition];
  const chart = preview.chart;
  if (!chart.peaks?.length) return '<div class="mix-empty">Play a mix to see the narration waveform and music level.</div>';
  const sample = (series, count, aggregate) => Array.from({length: count}, (_, i) => {
    const start = Math.floor(i * series.length / count);
    const window = series.slice(start, Math.max(start + 1, Math.floor((i + 1) * series.length / count)));
    return aggregate(window);
  });
  const count = Math.min(110, chart.peaks.length);
  const peaks = sample(chart.peaks, count, (values) => Math.max(...values));
  const levels = sample(chart.levels, count, (values) => values.reduce((sum, value) => sum + value, 0) / values.length);
  const x = (i) => (4 + i * 592 / Math.max(1, count - 1)).toFixed(1);
  const voice = peaks.map((peak, i) => '<path d="M' + x(i) + ' ' + (30 - 25 * Math.sqrt(peak)).toFixed(1) + 'V' +
    (30 + 25 * Math.sqrt(peak)).toFixed(1) + '"/>').join("");
  const curve = levels.map((level, i) => x(i) + ',' + (67 - 60 * level).toFixed(1)).join(" ");
  return (preview.current ? "" : '<p class="mix-stale">Earlier mix. Play again to hear current settings.</p>') +
    '<div class="mix-chart"><span>Voice waveform</span><svg viewBox="0 0 600 60" preserveAspectRatio="none" aria-hidden="true">' +
    '<path class="chart-baseline" d="M0 30H600"/><g class="chart-voice">' + voice + '</g></svg><span>Music level</span>' +
    '<svg viewBox="0 0 600 70" preserveAspectRatio="none" aria-hidden="true"><path class="chart-baseline" d="M0 67H600"/>' +
    '<polygon class="chart-fill" points="4,67 ' + curve + ' 596,67"/><polyline class="chart-music" points="' + curve +
    '"/></svg><div class="mix-chart-time"><span>0:00</span><span>' + clock(chart.duration) + '</span></div></div>';
}

function mixView(item) {
  const play = (value, label) => '<button data-action="listen-mix" data-value="' + value +
    '" data-mix-job data-ready="' + Boolean(item[value + "Ready"]) + '" data-label="' + html(label) + '"' +
    (value === "mix" ? ' class="primary"' : "") + '>' + html(label) + '</button>';
  return sceneHead(item) + '<div class="mix-layout"><section class="card"><div class="section-head">' +
    '<h2>Scene music</h2>' + (Object.values(item.music).some((row) => row.changed) ?
      control("music-reset", "scene/all", "Reset all", "quiet") : "") + '</div>' +
    musicRows("scene", item.music) + '<button data-action="music-import" data-value="scene">Upload a track</button></section>' +
    '<section class="card"><h2>Mix preview</h2><div id="mix-chart">' + mixChart(item) + '</div><div class="actions">' +
    play("mix", "Play scene with music") + (model.scenes.indexOf(item) ? play("transition", "Hear from previous scene") : "") +
    '</div>' + (!item.mixReady ? '<p class="hint">Build a current visual or narrated preview to hear this mix.</p>' :
      model.scenes.indexOf(item) && !item.transitionReady ? '<p class="hint">Build a current preview for the previous scene to hear the transition.</p>' : "") +
    '<audio id="mix-player" controls preload="none"' + (item[audition].url ? ' src="' + html(item[audition].url) + '"' : "") +
    (item[audition].url ? "" : " hidden") + '></audio></section></div>';
}

function playMix(key) {
  const item = scene();
  const player = el("mix-player");
  if (!player || !item?.[key].url) return;
  audition = key;
  el("mix-chart").innerHTML = mixChart(item);
  if (player.getAttribute("src") !== item[key].url) player.src = item[key].url;
  player.hidden = false;
  player.play().catch(() => {});
}

function settingsDialog(tab = musicTab) {
  musicTab = tab;
  const settings = model.settings;
  const open = Array.from(el("dialog-content").querySelectorAll("details[data-exceptions][open]"), (entry) => entry.dataset.exceptions);
  const scroll = el("dialog").scrollTop;
  const changed = model.scenes.map((item) => Object.values(item.music).filter((row) => row.changed).length);
  const videoCount = Object.values(model.music.video).filter((row) => row.changed).length;
  const studioCount = Object.values(model.music.studio).filter((row) => row.changed).length;
  const tabButton = (key, title) => '<button type="button" data-action="music-tab" data-value="' + key + '"' +
    ' aria-pressed="' + (key === tab) + '">' + title + '</button>';
  const production = '<details class="music-production"><summary>Voice & timing settings</summary><form data-form="settings"><div class="pair">' +
    [["voice_db", "Voice gain (dB)"], ["lead", "Pause before voice"], ["tail", "Pause after voice"],
      ["hold_scale", "Fixed hold multiplier"]].map(([key, label]) => '<label>' + label + '<input type="number" step="any" name="' +
        key + '" value="' + html(settings[key]) + '" required></label>').join("") + '</div>' +
    '<label class="check"><input type="checkbox" name="fit_voice"' + (settings.fit_voice ? " checked" : "") +
    '> Fit holds to the narration</label><label class="check"><input type="checkbox" name="require_voice"' +
    (settings.require_voice ? " checked" : "") + '> Require a recorded voice for every scene</label>' +
    '<button class="primary">Save voice & timing</button></form></details>';
  dialog('<div class="section-head"><h2>Settings</h2>' + control("close", "", "Close", "quiet") + '</div>' +
    '<nav class="tabs music-tabs" aria-label="Music settings scope">' + tabButton("studio", "Studio defaults") +
    tabButton("video", "This video") + '</nav><div class="music-counts"><span>Studio defaults <strong>' + studioCount +
    ' changed</strong></span><span>This video <strong>' + videoCount +
    ' changed</strong></span><span>Scenes <strong>' + changed.reduce((a, b) => a + b, 0) + ' changes across ' +
    changed.filter(Boolean).length + ' scenes</strong></span></div>' +
    musicRows(tab, model.music[tab]) +
    '<button data-action="music-import" data-value="' + tab + '">Upload a track</button>' +
    (tab === "video" ? production : ""));
  for (const entry of el("dialog-content").querySelectorAll("details[data-exceptions]")) {
    entry.open = open.includes(entry.dataset.exceptions);
  }
  el("dialog").scrollTop = scroll;
}

async function changeMusic(scope, key, operation, value, id = route.scene) {
  const save = musicSaving.catch(() => {}).then(async () => {
    await flush();
    const item = model.scenes.find((entry) => entry.id === id);
    const revision = scope === "studio" ? model.music.revision : scope === "video" ? model.revision : item?.revision;
    await api("music-settings", {id: model.id, scope, key, action: operation, value, scene: id, revision});
    await load(route.tab !== "export");
    if (route.tab === "export") paintExportMusic();
    if (el("dialog").open && el("dialog-content").querySelector(".music-tabs")) settingsDialog();
    notice("Music settings saved.");
  });
  musicSaving = save;
  try {
    await save;
  } finally {
    if (musicSaving === save) musicSaving = Promise.resolve();
  }
}

function outlineDialog(supplied = "") {
  const instruction = "Return a scene outline as Markdown with one heading per scene, followed by a sentence about its teaching goal. Do not edit files.\n\nVideo goal: " +
    model.goal + "\nAudience: " + model.audience + "\n" + supplied;
  dialog('<form data-form="agent"><h2>Draft outline</h2><label>Instructions<textarea id="agent-text" name="prompt" rows="12">' +
    html(instruction) + '</textarea></label><p class="hint">Run uses your configured Codex CLI. You can also copy the instructions into your preferred agent.</p>' +
    '<div class="actions"><button type="button" data-action="copy-prompt">Copy prompt</button><button class="primary">Run in Codex</button></div></form>');
}

async function action(name, value) {
  const item = scene();
  switch (name) {
    case "new": dialog(el("new-template").innerHTML); break;
    case "close": if (recording) throw new Error("Stop recording before closing."); closeDialog(); break;
    case "resolve-save": {
      if (!pending) break;
      const latest = await api("project?id=" + encodeURIComponent(model.id));
      const edit = pending;
      const disk = edit.kind === "scene" ? latest.scenes.find((row) => row.id === edit.fields.scene) : latest;
      if (!disk) throw new Error("The scene is gone from the saved project. Copy your draft before continuing.");
      const display = (value) => JSON.stringify(edit.kind === "scene"
        ? {title: value.title, beats: value.beats}
        : {title: value.title, goal: value.goal, audience: value.audience, notes: value.notes}, null, 2);
      dialog('<h2>Review unsaved changes</h2><div class="pair"><div><h3>Your draft</h3><pre class="reading">' +
        html(display(edit.fields)) + '</pre></div><div><h3>Saved on disk</h3><pre class="reading">' +
        html(display(disk)) + '</pre></div></div><div class="actions">' +
        control("conflict-copy", "", "Copy my draft") + control("conflict-disk", "", "Use disk version") +
        control("conflict-draft", disk.revision, "Save my draft", "primary") + '</div>');
      break;
    }
    case "conflict-copy": await navigator.clipboard.writeText(JSON.stringify(pending.fields, null, 2)); break;
    case "conflict-disk": pending = null; failed = false; closeDialog(); await load(); notice("Loaded the saved version."); break;
    case "conflict-draft":
      if (!pending) break;
      pending.fields.revision = value;
      await flush(); closeDialog(); render(); notice("Saved your draft."); break;
    case "import":
      await api("import", {id: route.project});
      await loadLibrary();
      closeDialog();
      await goto(url("plan", "", "", route.project));
      break;
    case "add-scene": {
      const title = prompt("Scene title");
      if (!title?.trim()) break;
      const result = await organize("add", {title: title.trim()});
      await goto(url("script", result.scene));
      break;
    }
    case "remove": {
      const target = model.scenes.find((entry) => entry.id === value);
      if (!target) break;
      if (recording || startingRecording) throw new Error("Stop the recording before removing a scene.");
      if (!confirm('Remove “' + target.title + '” from the video? You can restore it from Plan.')) break;
      await organize("remove", {scene: value});
      if (route.scene === value) await goto(url());
      else render();
      notice("Scene removed. Restore it from Plan if needed.");
      break;
    }
    case "duplicate": await organize("duplicate", {scene: value}); render(); break;
    case "restore": await organize("restore", {scene: value}); render(); break;
    case "rename": {
      const title = prompt("Scene title", item.title);
      if (!title?.trim()) break;
      await flush();
      const latest = scene();
      await api("scene", {id: model.id, scene: latest.id, title: title.trim(), beats: latest.beats, revision: latest.revision});
      await load(); break;
    }
    case "move-up": await moveScene(value, -1); break;
    case "move-down": await moveScene(value, 1); break;
    case "full-script":
      dialog('<h2>Full script</h2><pre class="reading">' + html(model.scenes.map((scene) =>
        scene.title + "\n\n" + scene.beats.map((beat) => beat.say).join("\n\n")).join("\n\n")) +
        '</pre><button data-action="close">Close</button>');
      break;
    case "references": references(); break;
    case "idea-record": await record("", true); break;
    case "idea-import":
      selectFile("audio/*,video/*,.m4a,.wav", async (file) => { await sendTake(file, file.name); references(); });
      break;
    case "idea-transcribe": closeDialog(); await startJob("transcribe", {scene: "", take: value}); break;
    case "read-transcript": {
      const text = await (await fetch(value)).text();
      dialog('<h2>Recording transcript</h2><pre class="reading">' + html(text) +
        '</pre><div class="actions"><button data-action="transcript-to-outline" class="primary">Draft outline from this transcript</button><button data-action="close">Close</button></div>');
      break;
    }
    case "transcript-to-outline": outlineDialog(el("dialog-content").querySelector("pre").textContent); break;
    case "outline-from-text": {
      const text = el("idea-text").value;
      sessionStorage.setItem("studio-idea:" + model.id, text);
      outlineDialog(text);
      break;
    }
    case "propose-outline": {
      const {proposal} = await api("proposal?id=" + encodeURIComponent(model.id));
      if (proposal) dialog('<h2>Outline proposal</h2><pre class="reading">' + html(proposal) +
        '</pre><div class="actions"><button data-action="apply-proposal" class="primary">Apply scene titles</button><button data-action="new-proposal">Draft again</button></div>');
      else outlineDialog();
      break;
    }
    case "new-proposal": outlineDialog(); break;
    case "apply-proposal": {
      const proposal = el("dialog-content").querySelector("pre").textContent;
      const titles = [...proposal.matchAll(/^#{1,4}\s+([^\n]+)$/gm)].map((result) => result[1].replace(/^Scene\s+\d+\s*[:.·–-]\s*/i, ""));
      if (!titles.length) throw new Error("The proposal doesn’t contain scene headings.");
      for (const title of titles) await organize("add", {title});
      closeDialog(); render(); break;
    }
    case "add-beat":
    case "beat-up":
    case "beat-down":
    case "beat-remove": {
      const index = item.beats.findIndex((beat) => beat.id === value);
      if (name === "add-beat") item.beats.push({id: "beat-" + crypto.randomUUID().replaceAll("-", ""), title: "", say: "", show: "", notes: ""});
      else if (name === "beat-remove" && index >= 0 && item.beats.length > 1) {
        if (!confirm("Remove this beat from the script?")) break;
        item.beats.splice(index, 1);
      } else {
        const other = index + (name === "beat-up" ? -1 : 1);
        if (index < 0 || other < 0 || other >= item.beats.length) break;
        [item.beats[index], item.beats[other]] = [item.beats[other], item.beats[index]];
      }
      edit("scene", {title: item.title, beats: item.beats, revision: item.revision});
      render();
      if (name === "beat-remove") {
        el("beat-" + item.beats[Math.min(index, item.beats.length - 1)].id)?.querySelector("input")?.focus();
      }
      break;
    }
    case "raw":
    case "code": {
      await flush();
      const kind = name === "code" ? "code" : "markdown";
      const result = await api("source?id=" + encodeURIComponent(model.id) + "&scene=" + item.id + "&kind=" + kind);
      dialog('<form data-form="source"><h2>' + (kind === "code" ? "Manim code" : "Edit scene Markdown") +
        '</h2><input type="hidden" name="kind" value="' + kind + '"><input type="hidden" name="revision" value="' + html(result.revision) +
        '"><label>Source<textarea name="source" class="source" rows="16">' + html(result.source) +
        '</textarea></label><div class="actions"><button type="button" data-action="close">Cancel</button><button class="primary">Save changes</button></div></form>');
      break;
    }
    case "seek": setBeat(value); break;
    case "watch": showing = value; render(); break;
    case "build": await startJob("visual"); break;
    case "copy-prompt": await navigator.clipboard.writeText(el("agent-text").value); break;
    case "record": await record(); break;
    case "record-beat": await record(value); break;
    case "voice-import":
      await flush();
      selectFile("audio/*,.wav,.m4a,.flac", (file) => sendTake(file, file.name, scene().id, scene().revision));
      break;
    case "listen": {
      const take = item.takes.find((take) => take.name === value);
      dialog('<h2>' + html(take.note || take.name) + '</h2><audio controls autoplay src="' + html(take.url) + '"></audio>' +
        '<div class="actions"><button data-action="close">Close</button>' +
        (take.selected ? "" : control("select-take", take.name, "Use take", "primary")) + '</div>');
      break;
    }
    case "select-take": {
      await flush();
      const {job} = await api("voice", {id: model.id, scene: item.id, action: "select", take: value});
      closeDialog();
      if (job) watchJob(job);
      await load();
      if (!job) notice("Take selected. Build the scene visuals before rendering its narrated preview.");
      break;
    }
    case "delete-take": {
      const take = item.takes.find((entry) => entry.name === value);
      if (!take || !confirm('Delete the narration take "' + (take.note || take.name) +
        '" and its transcript?' + (take.selected ? " This will clear the selected voice for this scene." : ""))) break;
      await api("voice", {id: model.id, scene: item.id, action: "delete", take: value});
      if (take.selected) showing = "visual";
      await load();
      notice("Narration take deleted.");
      break;
    }
    case "preview": await startJob("preview"); break;
    case "draft": await startJob("draft", {placeholders: el("placeholders").checked}); break;
    case "export": await startJob("export"); break;
    case "play-draft":
      dialog('<h2>Full draft</h2><video controls autoplay src="' + html(model.draft) + '"></video><button data-action="close">Close</button>'); break;
    case "settings": await flush(); settingsDialog("video"); break;
    case "music-tab": settingsDialog(value); break;
    case "export-music":
      exportMusicTarget = exportMusicTarget === value ? "" : value;
      paintExportMusic();
      break;
    case "music-reset": {
      const [scope, key, id] = value.split("/");
      await changeMusic(scope, key, "reset", undefined, id);
      break;
    }
    case "music-reset-scenes": await changeMusic("video", value, "reset-scenes"); break;
    case "listen-mix": {
      if (item[value].current) playMix(value);
      else {
        const id = item.id;
        await flush();
        const job = await api("job", {id: model.id, scene: id, action: value});
        if (job.status === "current") {
          await load();
          if (route.tab === "mix" && route.scene === id) playMix(value);
        } else watchJob(job);
      }
      break;
    }
    case "music-import": {
      const project = model.id;
      const [scope, id = route.scene] = value.split("/");
      selectFile("audio/*,.m4a,.wav,.flac", async (file) => {
        const {value: track} = await api("music", {id: project, scope: scope === "studio" ? "studio" : "video", filename: file.name}, file);
        if (model?.id === project) await changeMusic(scope, "track", "set", track, id);
      });
      break;
    }
    case "cost":
      dialog('<div class="section-head"><h2>' + (value === "scene" ? 'Scene LLM cost' : 'Video LLM cost') +
        '</h2>' + control("close", "", "Close", "quiet") + '</div><div id="cost-details" data-scope="' + value +
        '">' + costDetails(value) + '</div>');
      break;
    case "activity":
      dialog('<h2>Activity</h2>' + historyView() + '<button data-action="close">Close</button>'); break;
  }
}

async function submit(form) {
  const fields = Object.fromEntries(new FormData(form));
  const item = scene();
  switch (form.dataset.form) {
    case "new": {
      const result = await api("create", fields);
      closeDialog(); await loadLibrary(); await goto(url("plan", "", "", result.id)); break;
    }
    case "source":
      if (fields.kind === "code") await api("code", {id: model.id, scene: item.id, revision: fields.revision, code: fields.source});
      else await api("scene", {id: model.id, scene: item.id, revision: fields.revision, raw: fields.source});
      closeDialog(); await load(); break;
    case "settings": {
      fields.fit_voice = form.elements.fit_voice.checked;
      fields.require_voice = form.elements.require_voice.checked;
      await api("plan", {id: model.id, revision: model.revision, settings: fields});
      closeDialog(); await load(); break;
    }
    case "agent":
      await startJob("outline", {prompt: fields.prompt, scene: ""});
      closeDialog(); break;
  }
}

async function loadLibrary() { library = await api("projects"); }

document.addEventListener("click", (event) => {
  const link = event.target.closest("a[href]");
  if (link && !link.hasAttribute("download") && link.target !== "_blank" && link.origin === location.origin &&
      (link.pathname === "/" || link.pathname.startsWith("/v/")) &&
      !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
    event.preventDefault();
    if (el("dialog").open) closeDialog();
    goto(link.pathname + link.search).catch((error) => notice(error.message, true)); return;
  }
  const button = event.target.closest("[data-action]");
  if (button) action(button.dataset.action, button.dataset.value).catch((error) => notice(error.message, true));
});
document.addEventListener("input", (event) => {
  const plan = event.target.closest("#plan-form");
  if (plan) edit("plan", {...Object.fromEntries(new FormData(plan)), revision: model.revision});
  if (event.target.closest("#scene-form")) editSceneFromForm();
});
document.addEventListener("submit", (event) => {
  if (!event.target.dataset.form) return;
  event.preventDefault(); submit(event.target).catch((error) => notice(error.message, true));
});
document.addEventListener("change", (event) => {
  const node = event.target;
  if (node.id === "projects" && node.value) goto(url("plan", "", "", node.value)).catch((error) => notice(error.message, true));
  if (node.id === "file" && node.files[0] && fileHandler) {
    const file = node.files[0]; node.value = "";
    Promise.resolve(fileHandler(file)).catch((error) => notice(error.message, true));
  }
  if (node.dataset.musicScope) {
    if (!node.reportValidity()) return;
    changeMusic(node.dataset.musicScope, node.dataset.musicKey, "set", node.value, node.dataset.musicScene)
      .catch((error) => notice(error.message, true));
  }
  if (node.id === "quality") api("plan", {id: model.id, revision: model.revision, settings: {quality: node.value}})
    .then(() => load()).catch((error) => notice(error.message, true));
  if (node.id === "review") api("voice", {id: model.id, scene: scene().id, action: "review",
    reviewed: node.checked, version: scene().reviewVersion}).then(() => load()).catch((error) => notice(error.message, true));
});
document.addEventListener("keydown", (event) => {
  if (event.target.closest("input, textarea, select, [contenteditable], dialog") || event.metaKey || event.ctrlKey) return;
  const item = scene();
  if (event.code === "Space" && route.tab === "voice" && event.target.tagName === "BODY") {
    event.preventDefault(); record().catch((error) => notice(error.message, true));
  }
  if (item && ["[", "]"].includes(event.key)) {
    const next = model.scenes[model.scenes.indexOf(item) + (event.key === "[" ? -1 : 1)];
    if (next) goto(url(route.tab, next.id)).catch((error) => notice(error.message, true));
  }
  const selected = event.target.closest("[data-drag-scene]")?.dataset.dragScene;
  if (event.altKey && selected && ["ArrowUp", "ArrowDown"].includes(event.key)) {
    event.preventDefault(); moveScene(selected, event.key === "ArrowUp" ? -1 : 1).catch((error) => notice(error.message, true));
  }
});
document.addEventListener("dragstart", (event) => {
  const row = event.target.closest("[data-drag-scene]");
  if (row) event.dataTransfer.setData("text/x-studio-scene", row.dataset.dragScene);
});
document.addEventListener("dragover", (event) => {
  if (event.target.closest("[data-drag-scene]")) event.preventDefault();
});
document.addEventListener("drop", (event) => {
  const row = event.target.closest("[data-drag-scene]");
  const from = event.dataTransfer.getData("text/x-studio-scene");
  if (!row || !from) return;
  event.preventDefault();
  const order = model.scenes.map((item) => item.id);
  const old = order.indexOf(from), next = order.indexOf(row.dataset.dragScene);
  if (old < 0 || next < 0 || old === next) return;
  order.splice(old, 1);
  order.splice(next, 0, from);
  organize("order", {order}).then(render).catch((error) => notice(error.message, true));
});
window.addEventListener("popstate", () => goto(location.pathname + location.search, false).catch((error) => notice(error.message, true)));
window.addEventListener("beforeunload", (event) => { if (pending || saving || recording) event.preventDefault(); });
(async () => {
  await loadLibrary();
  await goto(location.pathname + location.search, false);
  loaded = true;
  await poll();
  setInterval(poll, 1400);
})().catch((error) => notice(error.message, true));
