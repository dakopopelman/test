import { LANGUAGES, LEVELS, TOPICS, bankItems } from './content.js';
import { canRecognize, canSpeak, listen, speak, speakSequence, stopSpeaking, voicesFor, onVoicesChanged, hasVoiceFor } from './speech.js';
import { compare, localFeedback } from './scoring.js';
import { generateExercises, evaluateReading, conversationSystem, conversationTurn } from './ai.js';

// ---------- Persistent state ----------

const DEFAULT_SETTINGS = {
  apiKey: '',
  model: 'claude-opus-5-5',
  strictness: 'normal',
  feedbackLang: 'he',
  spokenLang: 'he',
  speakFeedback: true,
  autoTranslate: false,
  autoPlay: true,
  enLocale: 'en-US',
  esLocale: 'es-ES',
  enVoice: '',
  esVoice: '',
  heVoice: '',
  rate: 0.95,
};
const DEFAULT_CHOICE = { lang: 'en', level: 1, topic: 'greetings', customTopic: '', mode: 'read' };

const load = (key, def) => {
  try { return { ...def, ...JSON.parse(localStorage.getItem(key) || '{}') }; } catch { return { ...def }; }
};
const save = (key, val) => localStorage.setItem(key, JSON.stringify(val));

let settings = load('speak.settings', DEFAULT_SETTINGS);
let choice = load('speak.choice', DEFAULT_CHOICE);
let stats = load('speak.stats', { attempts: 0, total: 0, en: { attempts: 0, total: 0 }, es: { attempts: 0, total: 0 } });

// ---------- Helpers ----------

const $ = (id) => document.getElementById(id);

function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const c of children.flat()) if (c != null && c !== false) el.append(c);
  return el;
}

// replaceChildren that skips null/false children
const fill = (el, ...kids) => el.replaceChildren(...kids.flat().filter((k) => k != null && k !== false));

let toastTimer;
function toast(msg, ms = 4500) {
  const t = $('toast');
  t.textContent = msg;
  t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { t.hidden = true; }, ms);
}

const level = () => LEVELS.find((l) => l.id === choice.level);
const topic = () => TOPICS.find((t) => t.id === choice.topic);
const topicLabelEn = () => (choice.topic === 'custom' ? choice.customTopic || 'everyday life' : topic().en);
const topicLabelHe = () => (choice.topic === 'custom' ? choice.customTopic || 'נושא חופשי' : topic().name);
const targetLocale = () => (choice.lang === 'en' ? settings.enLocale : settings.esLocale);
const targetVoice = () => (choice.lang === 'en' ? settings.enVoice : settings.esVoice);
const hasAI = () => Boolean(settings.apiKey.trim());

function sayTarget(text, rate = settings.rate) {
  return speak(text, targetLocale(), { voiceURI: targetVoice(), rate });
}

let warnedNoHebrewVoice = false;
function spokenParts(heText, targetText) {
  let lang = settings.spokenLang;
  if (lang === 'he' && !hasVoiceFor('he-IL')) {
    if (!warnedNoHebrewVoice) {
      toast('לא נמצא במכשיר קול בעברית – המשוב יושמע בשפת התרגול. ניתן להתקין קול עברי בהגדרות מערכת ההפעלה.');
      warnedNoHebrewVoice = true;
    }
    lang = 'target';
  }
  return lang === 'he'
    ? { text: heText, locale: 'he-IL', voiceURI: settings.heVoice }
    : { text: targetText, locale: targetLocale(), voiceURI: targetVoice() };
}

function showView(id) {
  for (const v of document.querySelectorAll('.view')) v.hidden = v.id !== id;
  window.scrollTo({ top: 0 });
}

function updateBanners() {
  $('aiBanner').hidden = hasAI();
  $('micBanner').hidden = canRecognize;
}

function updateStats() {
  $('statsPill').textContent = stats.attempts ? `⭐ ${Math.round(stats.total / stats.attempts)} · ${stats.attempts} ניסיונות` : '⭐ —';
  const part = (l) => (stats[l].attempts ? `${LANGUAGES[l].name}: ${stats[l].attempts} ניסיונות, ממוצע ${Math.round(stats[l].total / stats[l].attempts)}` : `${LANGUAGES[l].name}: עדיין אין ניסיונות`);
  $('statsDetail').textContent = `${part('en')} · ${part('es')}`;
}

function recordScore(score) {
  stats.attempts++; stats.total += score;
  stats[choice.lang].attempts++; stats[choice.lang].total += score;
  save('speak.stats', stats);
  updateStats();
}

// ---------- Setup screen ----------

function renderSetup() {
  for (const b of $('langSeg').children) b.classList.toggle('active', b.dataset.lang === choice.lang);
  for (const b of $('modeSeg').children) b.classList.toggle('active', b.dataset.mode === choice.mode);

  fill($('levelSeg'), ...LEVELS.map((l) => h('button', {
    class: l.id === choice.level ? 'active' : '',
    onclick: () => { choice.level = l.id; save('speak.choice', choice); renderSetup(); },
  }, h('strong', {}, l.name), h('small', {}, l.desc))));

  fill($('topicGrid'), ...TOPICS.map((t) => h('button', {
    class: `topic${t.id === choice.topic ? ' active' : ''}`,
    onclick: () => { choice.topic = t.id; save('speak.choice', choice); renderSetup(); },
  }, h('span', { class: 'ti' }, t.icon), h('span', {}, t.name), t.aiOnly && !hasAI() ? h('span', { class: 'badge' }, 'AI') : null)));

  $('customTopic').hidden = choice.topic !== 'custom';
  $('customTopic').value = choice.customTopic;

  $('modeHint').textContent = choice.mode === 'read'
    ? 'מופיעה מילה או משפט – מקשיבים, קוראים בקול ומקבלים ציון, תיקון הגייה ומשוב בכתב ובקול.'
    : 'שיחה קולית עם Claude על הנושא שבחרתם. כל טעות מתוקנת ומוסברת, ותמיד יש הצעה לתשובה. (דורש מפתח API)';
}

$('langSeg').addEventListener('click', (e) => {
  const b = e.target.closest('button'); if (!b) return;
  choice.lang = b.dataset.lang; save('speak.choice', choice); renderSetup();
});
$('modeSeg').addEventListener('click', (e) => {
  const b = e.target.closest('button'); if (!b) return;
  choice.mode = b.dataset.mode; save('speak.choice', choice); renderSetup();
});
$('customTopic').addEventListener('input', (e) => { choice.customTopic = e.target.value; save('speak.choice', choice); });

$('startBtn').addEventListener('click', async () => {
  if (choice.topic === 'custom' && !choice.customTopic.trim()) { toast('כתבו את הנושא שתרצו לתרגל.'); $('customTopic').focus(); return; }
  if ((choice.mode === 'chat' || topic().aiOnly) && !hasAI()) {
    toast(choice.mode === 'chat' ? 'שיחה חופשית דורשת מפתח API של Claude – הזינו אותו בהגדרות.' : 'הנושא הזה נוצר על ידי AI – הזינו מפתח API בהגדרות או בחרו נושא אחר.');
    openSettings();
    return;
  }
  if (choice.mode === 'read') startReading(); else startChat();
});

document.querySelectorAll('[data-back]').forEach((b) => b.addEventListener('click', goHome));
$('homeBtn').addEventListener('click', goHome);
function goHome() {
  stopSpeaking();
  activeRecording?.stop();
  renderSetup();
  showView('setupView');
}

// ---------- Reading practice ----------

const read = { items: [], index: 0, lastFeedbackSpeech: null };
let activeRecording = null;

function crumbs() {
  return `${LANGUAGES[choice.lang].flag} ${LANGUAGES[choice.lang].name} · ${level().name} · ${topicLabelHe()}`;
}

async function startReading() {
  $('readCrumbs').textContent = crumbs();
  showView('readView');
  read.items = [];
  read.index = 0;
  await loadMoreItems(true);
}

async function loadMoreItems(initial = false) {
  fill($('targetText'), h('span', { class: 'loading' }, hasAI() ? '✨ Claude מכין תרגילים…' : 'טוען…'));
  $('feedbackCard').hidden = true;
  let items = [];
  if (hasAI()) {
    try {
      items = await generateExercises(settings, {
        lang: choice.lang, level: level(), topic: topicLabelEn(),
        avoid: read.items.map((i) => i.text),
      });
    } catch (e) {
      toast(`${e.message} מוצגים תרגילים מובנים.`);
    }
  }
  if (!items.length) {
    items = shuffle(bankItems(choice.topic, choice.level, choice.lang));
    if (!items.length) {
      fill($('targetText'), h('span', { class: 'loading' }, 'אין תרגילים מובנים לנושא הזה. הזינו מפתח API כדי ש-Claude ייצור תרגילים.'));
      return;
    }
    if (!initial && !hasAI()) toast('אלה כל התרגילים המובנים לנושא – הם מוצגים שוב בסדר חדש. עם מפתח API, Claude ייצור תרגילים חדשים בלי הגבלה.');
  }
  const start = read.items.length;
  read.items.push(...items);
  read.index = initial ? 0 : start;
  renderItem();
}

function shuffle(arr) {
  const a = [...arr];
  for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  return a;
}

function currentItem() { return read.items[read.index]; }

function renderItem() {
  stopSpeaking();
  const item = currentItem();
  if (!item) return;
  $('readCounter').textContent = `${read.index + 1} / ${read.items.length}`;
  renderTargetWords(item.text.split(/\s+/).map((w) => ({ text: w, status: '' })));
  $('translationText').textContent = item.translation_he || '';
  $('translationText').hidden = !settings.autoTranslate || !item.translation_he;
  $('tipText').textContent = item.tip_he ? `💡 ${item.tip_he}` : '';
  $('tipText').hidden = !item.tip_he;
  $('feedbackCard').hidden = true;
  $('heardText').hidden = true;
  $('micLabel').textContent = 'לחצו על המיקרופון וקראו בקול';
  $('prevBtn').disabled = read.index === 0;
  if (settings.autoPlay) setTimeout(() => sayTarget(item.text), 250);
}

function renderTargetWords(words) {
  fill($('targetText'), ...words.flatMap((w, i) => [
    h('span', {
      class: `w ${w.status}`,
      title: w.status === 'wrong' ? `נשמע: ${w.heard}` : w.status === 'missing' ? 'לא נשמע' : null,
      onclick: () => sayTarget(w.text.replace(/[.,!?¿¡;:"]/g, ''), settings.rate * 0.85),
    }, w.text),
    ' ',
  ]).slice(0, -1));
}

$('listenBtn').addEventListener('click', () => currentItem() && sayTarget(currentItem().text));
$('slowBtn').addEventListener('click', () => currentItem() && sayTarget(currentItem().text, Math.max(0.5, settings.rate * 0.65)));
$('translateBtn').addEventListener('click', () => {
  if (!currentItem()?.translation_he) return;
  $('translationText').hidden = !$('translationText').hidden;
});
$('prevBtn').addEventListener('click', () => { if (read.index > 0) { read.index--; renderItem(); } });
const goNext = () => { if (read.index < read.items.length - 1) { read.index++; renderItem(); } else loadMoreItems(); };
$('nextBtn').addEventListener('click', goNext);
$('nextBtn2').addEventListener('click', goNext);
$('moreBtn').addEventListener('click', () => loadMoreItems());
$('retryBtn').addEventListener('click', () => { $('feedbackCard').hidden = true; startRecording(); });
$('replayFbBtn').addEventListener('click', () => read.lastFeedbackSpeech && speakSequence(read.lastFeedbackSpeech, settings.rate));

$('micBtn').addEventListener('click', () => (activeRecording ? activeRecording.stop() : startRecording()));

async function record({ micBtn, label, heardEl }) {
  if (!canRecognize) { toast('הדפדפן לא תומך בזיהוי דיבור. נסו Chrome, Edge או Safari.'); return null; }
  stopSpeaking();
  heardEl.hidden = false;
  heardEl.textContent = '…';
  micBtn.classList.add('recording');
  label.textContent = '🔴 מקשיב… לחצו שוב לסיום';
  try {
    activeRecording = listen(targetLocale(), { onInterim: (t) => { heardEl.textContent = t || '…'; } });
    const res = await activeRecording.done;
    heardEl.textContent = res.transcript || '';
    if (!res.transcript) {
      heardEl.hidden = true;
      label.textContent = 'לא נשמע דיבור – נסו שוב, קרוב יותר למיקרופון.';
      return null;
    }
    return res;
  } catch (e) {
    toast(e.message);
    heardEl.hidden = true;
    return null;
  } finally {
    activeRecording = null;
    micBtn.classList.remove('recording');
    if (label.textContent.startsWith('🔴')) label.textContent = 'לחצו על המיקרופון כדי לנסות שוב';
  }
}

async function startRecording() {
  const item = currentItem();
  if (!item) return;
  const res = await record({ micBtn: $('micBtn'), label: $('micLabel'), heardEl: $('heardText') });
  if (!res) return;
  $('heardText').textContent = `שמעתי: ${res.transcript}`;

  // 1) Instant local analysis
  const local = compare(item.text, res.transcript);
  renderTargetWords(local.words);
  showFeedback({
    score: local.score,
    source: hasAI() ? '🤖 Claude מנתח את ההגייה…' : 'משוב בסיסי (ללא AI)',
    he: localFeedback(local),
    target: '',
    corrections: local.words.filter((w) => w.status === 'wrong' || w.status === 'missing').map((w) => ({
      expected: w.text, heard: w.heard, explanation_he: '', explanation_target: '', sounds_like_he: '',
    })),
    tipsHe: [],
    loading: hasAI(),
  });

  if (!hasAI()) {
    recordScore(local.score);
    const fb = localFeedback(local);
    const parts = [{ text: fb, locale: 'he-IL', voiceURI: settings.heVoice }];
    read.lastFeedbackSpeech = hasVoiceFor('he-IL') ? parts : [];
    if (settings.speakFeedback && read.lastFeedbackSpeech.length) speakSequence(parts, settings.rate);
    return;
  }

  // 2) AI analysis – text and voice are delivered together
  try {
    const fb = await evaluateReading(settings, {
      lang: choice.lang, level: level(), target: item.text,
      heard: res.transcript, confidence: res.confidence, alternatives: res.alternatives,
    });
    if (currentItem() !== item) return; // user moved on
    recordScore(fb.score);
    showFeedback({
      score: fb.score,
      verdict: fb.verdict,
      source: '🤖 משוב מ-Claude',
      he: fb.feedback_he,
      target: fb.feedback_target,
      corrections: fb.corrections,
      tipsHe: fb.tips_he,
      tipTarget: fb.tips_target,
    });
    const main = spokenParts(fb.feedback_he, fb.feedback_target);
    const parts = [main];
    for (const c of fb.corrections.slice(0, 3)) {
      parts.push({ text: c.expected, locale: targetLocale(), voiceURI: targetVoice(), rate: settings.rate * 0.8 });
    }
    read.lastFeedbackSpeech = parts;
    if (settings.speakFeedback) speakSequence(parts, settings.rate);
  } catch (e) {
    toast(e.message);
    recordScore(local.score);
    $('fbSource').textContent = 'משוב בסיסי (ה-AI לא זמין כרגע)';
    $('feedbackCard').classList.remove('is-loading');
  }
}

const VERDICTS = {
  excellent: '🌟 מצוין!',
  good: '👍 טוב מאוד',
  needs_work: '💪 כמעט – עוד קצת תרגול',
  try_again: '🔁 בואו ננסה שוב',
};
const verdictFor = (s) => (s >= 90 ? 'excellent' : s >= 75 ? 'good' : s >= 50 ? 'needs_work' : 'try_again');

function showFeedback({ score, verdict, source, he, target, corrections, tipsHe = [], tipTarget = '', loading = false }) {
  const card = $('feedbackCard');
  card.hidden = false;
  card.classList.toggle('is-loading', loading);
  const v = verdict || verdictFor(score);
  $('scoreNum').textContent = score;
  $('scoreRing').style.setProperty('--p', score);
  $('scoreRing').dataset.v = v;
  $('verdictText').textContent = VERDICTS[v];
  $('fbSource').textContent = source;

  const showHe = settings.feedbackLang !== 'target' || !target;
  const showTarget = settings.feedbackLang !== 'he' && target;
  fill($('fbText'),
    showTarget ? h('p', { dir: 'ltr', class: 'fb-target' }, target) : null,
    showHe ? h('p', {}, he) : null,
  );

  fill($('corrections'), ...corrections.map((c) => h('div', { class: 'correction' },
    h('div', { class: 'corr-words' },
      h('button', { class: 'say', dir: 'ltr', title: 'השמע הגייה נכונה', onclick: () => sayTarget(c.expected, settings.rate * 0.8) }, `🔊 ${c.expected}`),
      c.heard ? h('span', { class: 'heard-word', dir: 'ltr' }, c.heard) : h('span', { class: 'heard-word none' }, 'לא נשמע'),
      c.sounds_like_he ? h('span', { class: 'sounds' }, `נשמע כמו: ${c.sounds_like_he}`) : null,
    ),
    settings.feedbackLang !== 'target' && c.explanation_he ? h('p', {}, c.explanation_he) : null,
    settings.feedbackLang !== 'he' && c.explanation_target ? h('p', { dir: 'ltr' }, c.explanation_target) : null,
  )));

  const tips = [
    ...(settings.feedbackLang !== 'target' ? tipsHe : []),
  ];
  fill($('tipsList'),
    ...tips.map((t) => h('li', {}, `💡 ${t}`)),
    settings.feedbackLang !== 'he' && tipTarget ? h('li', { dir: 'ltr' }, `💡 ${tipTarget}`) : null,
  );
  card.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// ---------- Conversation practice ----------

const chat = { system: '', history: [], busy: false };

async function startChat() {
  $('chatCrumbs').textContent = crumbs();
  showView('chatView');
  fill($('chatLog'));
  chat.system = conversationSystem(choice.lang, level(), topicLabelEn(), settings.strictness);
  chat.history = [];
  await chatTurn(null);
}
$('restartChatBtn').addEventListener('click', () => { stopSpeaking(); startChat(); });

function addBubble(el) {
  $('chatLog').append(el);
  el.scrollIntoView({ behavior: 'smooth', block: 'end' });
  return el;
}

async function chatTurn(userText) {
  if (chat.busy) return;
  chat.busy = true;
  let userBubble = null;
  if (userText != null) userBubble = addBubble(h('div', { class: 'bubble user', dir: 'ltr' }, userText));
  const typing = addBubble(h('div', { class: 'bubble ai typing' }, h('span'), h('span'), h('span')));
  try {
    const { data, history } = await conversationTurn(settings, { system: chat.system, history: chat.history, userText });
    chat.history = history;
    typing.remove();

    const speech = [];
    if (userBubble && data.had_errors && data.corrected) {
      const showHe = settings.feedbackLang !== 'target';
      const showT = settings.feedbackLang !== 'he';
      userBubble.after(h('div', { class: 'chat-correction' },
        h('div', { class: 'corr-title' }, '✏️ תיקון'),
        h('button', { class: 'say', dir: 'ltr', onclick: () => sayTarget(data.corrected) }, `🔊 ${data.corrected}`),
        showHe && data.explanation_he ? h('p', {}, data.explanation_he) : null,
        showT && data.explanation_target ? h('p', { dir: 'ltr' }, data.explanation_target) : null,
      ));
      speech.push(spokenParts(data.explanation_he, data.explanation_target));
      speech.push({ text: data.corrected, locale: targetLocale(), voiceURI: targetVoice(), rate: settings.rate * 0.9 });
    } else if (userBubble) {
      userBubble.append(h('span', { class: 'ok-mark', title: 'ללא טעויות' }, ' ✓'));
    }

    const tr = h('div', { class: 'bubble-tr', hidden: !settings.autoTranslate }, data.reply_he);
    const sugg = h('div', { class: 'suggest', hidden: true },
      h('button', { class: 'say', dir: 'ltr', onclick: () => sayTarget(data.suggested_answer) }, `🔊 ${data.suggested_answer}`),
      h('div', { class: 'bubble-tr' }, data.suggested_answer_he));
    addBubble(h('div', { class: 'bubble ai' },
      h('div', { dir: 'ltr' }, data.reply),
      tr,
      h('div', { class: 'bubble-actions' },
        h('button', { class: 'mini', onclick: () => sayTarget(data.reply) }, '🔊'),
        h('button', { class: 'mini', onclick: () => { tr.hidden = !tr.hidden; } }, '🇮🇱 תרגום'),
        h('button', { class: 'mini', onclick: () => { sugg.hidden = !sugg.hidden; } }, '💡 רעיון לתשובה')),
      sugg));

    speech.push({ text: data.reply, locale: targetLocale(), voiceURI: targetVoice() });
    if (settings.speakFeedback) speakSequence(speech, settings.rate);
    else speakSequence(speech.slice(-1), settings.rate); // always voice the partner's reply
  } catch (e) {
    typing.remove();
    toast(e.message);
    addBubble(h('div', { class: 'bubble ai error' }, `⚠️ ${e.message}`)); // history is left unchanged, so the user can just answer again
  } finally {
    chat.busy = false;
  }
}

$('chatMicBtn').addEventListener('click', async () => {
  if (activeRecording) { activeRecording.stop(); return; }
  if (chat.busy) return;
  const res = await record({ micBtn: $('chatMicBtn'), label: $('chatMicLabel'), heardEl: $('chatHeard') });
  $('chatHeard').hidden = true;
  if (res) chatTurn(res.transcript);
});
$('typeForm').addEventListener('submit', (e) => {
  e.preventDefault();
  const v = $('typeInput').value.trim();
  if (!v || chat.busy) return;
  $('typeInput').value = '';
  chatTurn(v);
});

// ---------- Settings ----------

const FIELDS = {
  setApiKey: 'apiKey', setModel: 'model', setStrictness: 'strictness', setFeedbackLang: 'feedbackLang',
  setSpokenLang: 'spokenLang', setEnLocale: 'enLocale', setEsLocale: 'esLocale', setEnVoice: 'enVoice',
  setEsVoice: 'esVoice', setHeVoice: 'heVoice', setRate: 'rate',
};
const CHECKS = { setSpeakFeedback: 'speakFeedback', setAutoTranslate: 'autoTranslate', setAutoPlay: 'autoPlay' };

function fillVoiceSelect(sel, prefix, current) {
  const voices = voicesFor(prefix);
  fill(sel,
    h('option', { value: '' }, voices.length ? 'אוטומטי' : 'אין קולות מותקנים – אוטומטי'),
    ...voices.map((v) => h('option', { value: v.voiceURI }, `${v.name} (${v.lang})`)),
  );
  sel.value = voices.some((v) => v.voiceURI === current) ? current : '';
}

function fillVoices() {
  fillVoiceSelect($('setEnVoice'), 'en', settings.enVoice);
  fillVoiceSelect($('setEsVoice'), 'es', settings.esVoice);
  fillVoiceSelect($('setHeVoice'), 'he', settings.heVoice);
}

function openSettings() {
  fillVoices();
  for (const [id, key] of Object.entries(FIELDS)) if (!id.endsWith('Voice')) $(id).value = settings[key];
  for (const [id, key] of Object.entries(CHECKS)) $(id).checked = settings[key];
  $('rateOut').textContent = `${Number(settings.rate).toFixed(2)}x`;
  updateStats();
  $('settingsDialog').showModal();
}

function readSettingsForm() {
  const s = { ...settings };
  for (const [id, key] of Object.entries(FIELDS)) s[key] = $(id).value;
  for (const [id, key] of Object.entries(CHECKS)) s[key] = $(id).checked;
  s.apiKey = s.apiKey.trim();
  s.rate = Number(s.rate);
  return s;
}

$('settingsBtn').addEventListener('click', openSettings);
document.querySelectorAll('[data-close-settings]').forEach((b) => b.addEventListener('click', () => $('settingsDialog').close('cancel')));
document.querySelectorAll('[data-open-settings]').forEach((b) => b.addEventListener('click', openSettings));
$('setRate').addEventListener('input', (e) => { $('rateOut').textContent = `${Number(e.target.value).toFixed(2)}x`; });
$('testVoiceBtn').addEventListener('click', () => {
  const s = readSettingsForm();
  const sample = choice.lang === 'en' ? 'Hello! Let’s practice speaking together.' : '¡Hola! Vamos a practicar juntos.';
  speakSequence([
    { text: sample, locale: choice.lang === 'en' ? s.enLocale : s.esLocale, voiceURI: choice.lang === 'en' ? s.enVoice : s.esVoice },
    { text: 'כל הכבוד! ככה נשמע המשוב בעברית.', locale: 'he-IL', voiceURI: s.heVoice },
  ], s.rate);
});
$('resetStatsBtn').addEventListener('click', () => {
  if (!confirm('לאפס את כל נתוני ההתקדמות?')) return;
  stats = { attempts: 0, total: 0, en: { attempts: 0, total: 0 }, es: { attempts: 0, total: 0 } };
  save('speak.stats', stats);
  updateStats();
});
$('settingsDialog').addEventListener('close', () => {
  if ($('settingsDialog').returnValue !== 'save') return;
  settings = readSettingsForm();
  save('speak.settings', settings);
  updateBanners();
  renderSetup();
  toast('ההגדרות נשמרו ✓', 2000);
});

// ---------- Init ----------

if (canSpeak) onVoicesChanged(() => { if ($('settingsDialog').open) fillVoices(); });
updateBanners();
updateStats();
renderSetup();
showView('setupView');
