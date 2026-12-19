const copy = {
  zh: {
    title: "汉字练习", loading: "正在载入字表和词库…", loadError: "字表载入失败，请刷新页面重试。",
    practice: "练习", characters: "认字", words: "认词", from: "起始位置", to: "结束位置",
    wordFrom: "起始字", wordTo: "结束字", meanings: "显示英文释义", interval: "换字间隔（秒）",
    card: "练习卡", prompt: "点击「开始」或「下一张」", play: "开始", pause: "暂停",
    next: "下一张", pronounce: "朗读", playing: "自动练习中", paused: "已暂停",
    invalid: "请输入有效的起止位置。", characterCount: (n) => `当前范围共 ${n} 个字。`,
    wordCount: (from, to, n) => `第 ${from}–${to} 字，共 ${n} 个词。`,
    position: (n) => `第 ${n} 字`, list: (n) => `查看词语池（${n} 词）`,
    findWord: "搜索词语", download: "下载 CSV", word: "词语", meaning: "英文释义",
    previousPage: "上一页", nextPage: "下一页", page: (n, total) => `第 ${n} / ${total} 页`,
    noMatches: "找不到符合条件的词。", reference: "查字和组词", findCharacter: "输入一个汉字",
    positions: (positions) => `字表位置 ${positions}`, noCharacter: "字表中没有这个字。",
    exampleWords: "词语示例", chart: "完整字表", help: "使用说明",
    howRange: "认字可自选起止位置。认词按每 100 字分档，可选一个档或连续多档。每个词里的字都必须在所选范围内。",
    howPlay: "点击「开始」按设定间隔随机练习，点击「下一张」可立即换一项。",
    howSpeech: "点击「朗读」或按空格键听普通话发音。", credit: "英文释义参考",
    speechPreparing: "准备朗读…", speechPlaying: "正在朗读…", speechDone: "朗读完成",
    speechFailed: "无法播放朗读，请重试。", speechUnavailable: "当前浏览器不支持朗读。",
  },
  en: {
    title: "Chinese Reading Practice", loading: "Loading the character and word lists…",
    loadError: "Could not load practice data. Refresh to retry.",
    practice: "Practice", characters: "Characters", words: "Words", from: "First position", to: "Last position",
    wordFrom: "First character", wordTo: "Last character", meanings: "Show English meanings", interval: "Display interval (seconds)",
    card: "Practice card", prompt: "Select Start or Next to begin", play: "Start", pause: "Pause",
    next: "Next", pronounce: "Pronounce", playing: "Autoplay on", paused: "Paused",
    invalid: "Enter a valid first and last position.", characterCount: (n) => `${n} characters in this range.`,
    wordCount: (from, to, n) => `Characters ${from}–${to} · ${n} words.`,
    position: (n) => String(n), list: (n) => `View word list (${n})`,
    findWord: "Search words", download: "Download CSV", word: "Word", meaning: "English meaning",
    previousPage: "Previous", nextPage: "Next page", page: (n, total) => `Page ${n} of ${total}`,
    noMatches: "No matching words.", reference: "Find a character", findCharacter: "Enter a Chinese character",
    positions: (positions) => `Chart positions ${positions}`, noCharacter: "This character is not in the chart.",
    exampleWords: "Example words", chart: "Full character chart", help: "How to practise",
    howRange: "Choose a start and end for characters. For words, choose one 100-character block or several in a row. Each word uses only characters from the selected range.",
    howPlay: "Start draws random cards at the chosen interval. Next draws one immediately.",
    howSpeech: "Select Pronounce or press Space to hear the Mandarin pronunciation.", credit: "English glosses adapted from",
    speechPreparing: "Preparing audio…", speechPlaying: "Speaking…", speechDone: "Pronunciation complete",
    speechFailed: "Playback failed. Try again.", speechUnavailable: "Speech is unavailable in this browser.",
  },
};

const byId = (id) => document.getElementById(id);
const elements = Object.fromEntries([
  "practice", "load-status", "character-controls", "word-controls", "from", "to", "word-from", "word-to", "meanings",
  "interval", "seconds", "range-note", "card-prompt", "practice-text", "definition", "speech-status",
  "play", "pause", "next", "pronounce", "playback-status", "word-list", "word-list-title",
  "find-word", "download", "word-rows", "meaning-heading", "previous-page", "next-page", "list-page",
  "find-character", "character-result", "chart", "chart-list",
].map((id) => [id, byId(id)]));

let language = "zh";
let mode = "characters";
let characters = [];
let definitions = new Map();
let tiers = [];
let pool = [];
let current = "";
let timer;
let running = false;
let speechState = "";
let utterance;
let page = 0;
let loadStatus = "loading";

const locale = () => copy[language];
const isWordMode = () => mode === "words";
const showMeanings = () => isWordMode() && elements.meanings.checked;
const format = (number) => number.toLocaleString(language === "zh" ? "zh-CN" : "en-AU");

function updateLabels() {
  document.documentElement.lang = language === "zh" ? "zh-Hans" : "en";
  document.title = locale().title;
  for (const node of document.querySelectorAll("[data-text]")) {
    node.textContent = locale()[node.dataset.text];
  }
  for (const node of document.querySelectorAll("[data-aria]")) {
    node.setAttribute("aria-label", locale()[node.dataset.aria]);
  }
  for (const button of document.querySelectorAll("[data-language]")) {
    button.setAttribute("aria-pressed", String(button.dataset.language === language));
  }
  elements["load-status"].textContent = locale()[loadStatus];
  for (const select of [elements["word-from"], elements["word-to"]]) {
    for (const option of select.options) option.textContent = locale().position(Number(option.value));
  }
}

function renderCard() {
  const definition = showMeanings() && current ? definitions.get(current) : "";
  const text = elements["practice-text"];
  const length = [...current].length || 1;
  text.textContent = current;
  text.style.setProperty("--length", length);
  text.style.setProperty("--size", `${9 / Math.sqrt(length)}rem`);
  text.hidden = !current;
  elements.definition.textContent = definition || "";
  elements.definition.hidden = !definition;
  elements["card-prompt"].hidden = Boolean(current);
  elements["speech-status"].textContent = speechState ? locale()[speechState] : "";
  elements.pronounce.disabled = !current;
}

function renderControls() {
  elements.play.disabled = running || !pool.length;
  elements.pause.disabled = !running;
  elements.next.disabled = !pool.length;
  elements["playback-status"].textContent = running ? locale().playing : locale().paused;
}

function stopSpeech() {
  if (utterance) {
    utterance = undefined;
    window.speechSynthesis.cancel();
  }
  speechState = "";
}

function nextCard() {
  if (!pool.length) return;
  stopSpeech();
  current = pool[Math.floor(Math.random() * pool.length)];
  renderCard();
}

function schedule() {
  clearTimeout(timer);
  if (!running) return;
  timer = setTimeout(() => {
    nextCard();
    schedule();
  }, Number(elements.interval.value) * 1_000);
}

function pronounce() {
  if (!current) return;
  if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) {
    speechState = "speechUnavailable";
    renderCard();
    return;
  }
  stopSpeech();
  const request = new SpeechSynthesisUtterance(current);
  request.lang = "zh-CN";
  request.rate = 0.5;
  utterance = request;
  speechState = "speechPreparing";
  renderCard();

  const update = (state) => {
    if (utterance !== request) return;
    speechState = state;
    if (state !== "speechPlaying") utterance = undefined;
    renderCard();
  };
  request.onstart = () => update("speechPlaying");
  request.onend = () => update("speechDone");
  request.onerror = () => update("speechFailed");
  window.speechSynthesis.speak(request);
  schedule();
}

function updateWordEnds() {
  const first = Number(elements["word-from"].value);
  const last = Number(elements["word-to"].value);
  const ends = tiers.filter((end) => end >= first);
  const options = ends.map((end) => new Option(locale().position(end), end));
  elements["word-to"].replaceChildren(...options);
  elements["word-to"].value = ends.includes(last) ? last : ends[0];
}

function rangeNote() {
  const note = elements["range-note"];
  note.dataset.error = String(!pool.length && !isWordMode());
  note.textContent = isWordMode()
    ? locale().wordCount(elements["word-from"].value, elements["word-to"].value, format(pool.length))
    : (pool.length ? locale().characterCount(format(pool.length)) : locale().invalid);
  elements["word-list-title"].textContent = locale().list(format(pool.length));
}

function updatePool() {
  const from = elements.from.valueAsNumber;
  const to = elements.to.valueAsNumber;
  if (isWordMode()) {
    const first = Number(elements["word-from"].value);
    const last = Number(elements["word-to"].value);
    const allowed = new Set(characters.slice(first - 1, last));
    pool = [...definitions.keys()].filter((word) => [...word].every((character) => allowed.has(character)));
  } else {
    pool = Number.isInteger(from) && Number.isInteger(to) && from >= 1 && from <= to && to <= characters.length
      ? characters.slice(from - 1, to) : [];
  }
  if (!pool.includes(current)) {
    stopSpeech();
    current = "";
  }
  if (!pool.length) running = false;
  elements["word-list"].hidden = !isWordMode() || !pool.length;
  page = 0;
  rangeNote();
  renderControls();
  renderCard();
  renderList();
  schedule();
}

const pageSize = 80;

function renderList() {
  if (elements["word-list"].hidden || !elements["word-list"].open) return;
  const query = elements["find-word"].value.trim().toLowerCase();
  const withMeaning = showMeanings();
  const matches = pool.filter((word) => !query || word.includes(query) ||
    (withMeaning && definitions.get(word).toLowerCase().includes(query)));
  const total = Math.ceil(matches.length / pageSize);
  page = Math.min(page, Math.max(0, total - 1));
  const rows = document.createDocumentFragment();
  for (const word of matches.slice(page * pageSize, (page + 1) * pageSize)) {
    const row = document.createElement("tr");
    const hanzi = row.insertCell();
    hanzi.lang = "zh-Hans";
    hanzi.textContent = word;
    if (withMeaning) {
      const meaning = row.insertCell();
      meaning.lang = "en";
      meaning.textContent = definitions.get(word);
    }
    rows.append(row);
  }
  elements["meaning-heading"].hidden = !withMeaning;
  elements["word-rows"].replaceChildren(rows);
  elements["list-page"].textContent = total ? locale().page(page + 1, total) : locale().noMatches;
  elements["previous-page"].disabled = page === 0;
  elements["next-page"].disabled = page + 1 >= total;
}

function downloadList() {
  const withMeaning = showMeanings();
  const rows = [
    withMeaning ? [locale().word, locale().meaning] : [locale().word],
    ...pool.map((word) => withMeaning ? [word, definitions.get(word)] : [word]),
  ];
  const csv = rows.map((row) => row.map((cell) => `"${cell.replaceAll('"', '""')}"`).join(",")).join("\r\n");
  const file = URL.createObjectURL(new Blob(["\uFEFF", csv], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = file;
  link.download = `word-practice-${elements["word-from"].value}-${elements["word-to"].value}.csv`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(file), 1000);
}

function renderReference() {
  const query = elements["find-character"].value.trim();
  const result = elements["character-result"];
  result.replaceChildren();
  if (!query) return;
  const positions = characters.flatMap((character, index) => character === query ? [index + 1] : []);
  const message = document.createElement("p");
  message.textContent = positions.length ? locale().positions(positions.join(", ")) : locale().noCharacter;
  result.append(message);

  const examples = [...definitions.keys()].filter((word) => word.includes(query)).slice(0, 12);
  if (examples.length && positions.length) {
    const line = document.createElement("p");
    line.textContent = `${locale().exampleWords} — ${examples.join(language === "zh" ? "、" : ", ")}`;
    result.append(line);
  }
}

for (const button of document.querySelectorAll("[data-language]")) {
  button.addEventListener("click", () => {
    language = button.dataset.language;
    updateLabels();
    if (elements.practice.hidden) return;
    rangeNote();
    renderControls();
    renderCard();
    renderList();
    renderReference();
  });
}
for (const button of document.querySelectorAll("[data-mode]")) {
  button.addEventListener("click", () => {
    mode = button.dataset.mode;
    for (const option of document.querySelectorAll("[data-mode]")) {
      option.setAttribute("aria-pressed", String(option.dataset.mode === mode));
    }
    elements["character-controls"].hidden = isWordMode();
    elements["word-controls"].hidden = !isWordMode();
    updatePool();
  });
}
elements["word-from"].addEventListener("change", () => {
  updateWordEnds();
  updatePool();
});
for (const control of [elements.from, elements.to, elements["word-to"]]) {
  control.addEventListener("change", updatePool);
}
elements.meanings.addEventListener("change", () => { renderCard(); renderList(); });
elements.interval.addEventListener("input", () => { elements.seconds.value = elements.interval.value; schedule(); });
elements.play.addEventListener("click", () => { running = true; nextCard(); renderControls(); schedule(); });
elements.pause.addEventListener("click", () => { running = false; renderControls(); schedule(); });
elements.next.addEventListener("click", () => { nextCard(); schedule(); });
elements.pronounce.addEventListener("click", pronounce);
document.addEventListener("keydown", (event) => {
  if (event.code !== "Space" || event.repeat || event.altKey || event.ctrlKey || event.metaKey ||
    event.target.closest("input, textarea, button, select, a, summary, [contenteditable]") || !current) return;
  event.preventDefault();
  pronounce();
});
elements["word-list"].addEventListener("toggle", renderList);
elements["find-word"].addEventListener("input", () => { page = 0; renderList(); });
elements["previous-page"].addEventListener("click", () => { page -= 1; renderList(); });
elements["next-page"].addEventListener("click", () => { page += 1; renderList(); });
elements.download.addEventListener("click", downloadList);
elements["find-character"].addEventListener("input", renderReference);
elements.chart.addEventListener("toggle", () => {
  if (!elements.chart.open || elements["chart-list"].childElementCount) return;
  const cells = document.createDocumentFragment();
  for (const [index, character] of characters.entries()) {
    const cell = document.createElement("li");
    const number = document.createElement("small");
    number.textContent = index + 1;
    cell.append(character, number);
    cells.append(cell);
  }
  elements["chart-list"].append(cells);
});

try {
  const response = await fetch("./practice.json");
  if (!response.ok) throw new Error(`Practice data returned HTTP ${response.status}`);
  const data = await response.json();
  characters = data.characters;
  definitions = new Map(data.words);
  tiers = Array.from({ length: Math.floor((characters.length - 1) / 100) }, (_, i) => (i + 1) * 100);
  tiers.push(characters.length);
  for (const [index] of tiers.entries()) {
    const first = index * 100 + 1;
    elements["word-from"].append(new Option(locale().position(first), first));
  }
  updateWordEnds();
  elements.from.max = characters.length;
  elements.to.max = characters.length;
  elements.to.value = Math.min(100, characters.length);
  elements["load-status"].hidden = true;
  elements.practice.hidden = false;
  updateLabels();
  updatePool();
} catch (error) {
  console.error(error);
  loadStatus = "loadError";
  updateLabels();
}
