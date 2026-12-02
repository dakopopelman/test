// Speech recognition (microphone → text) and speech synthesis (text → voice), using the browser's Web Speech API.

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
export const canRecognize = Boolean(Recognition);
export const canSpeak = 'speechSynthesis' in window;

/**
 * Records one utterance. Returns { stop, done } where `done` resolves to
 * { transcript, confidence, alternatives } once recognition ends.
 */
export function listen(locale, { onInterim } = {}) {
  const rec = new Recognition();
  rec.lang = locale;
  rec.continuous = true;
  rec.interimResults = true;
  rec.maxAlternatives = 3;

  const finals = [];
  let lastAlternatives = [];
  let stopped = false;

  const done = new Promise((resolve, reject) => {
    rec.onresult = (e) => {
      let interim = '';
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const r = e.results[i];
        if (r.isFinal) {
          finals.push({ text: r[0].transcript.trim(), confidence: r[0].confidence });
          lastAlternatives = Array.from(r).map((a) => a.transcript.trim());
        } else {
          interim += r[0].transcript;
        }
      }
      onInterim?.([...finals.map((f) => f.text), interim].join(' ').trim());
    };
    rec.onerror = (e) => {
      if (e.error === 'no-speech' || e.error === 'aborted') return; // handled in onend
      reject(new Error(speechErrorMessage(e.error)));
    };
    rec.onend = () => {
      const transcript = finals.map((f) => f.text).join(' ').trim();
      const confs = finals.map((f) => f.confidence).filter((c) => c > 0);
      const confidence = confs.length ? confs.reduce((a, b) => a + b, 0) / confs.length : null;
      resolve({ transcript, confidence, alternatives: lastAlternatives });
    };
  });

  rec.start();
  return {
    stop() {
      if (!stopped) { stopped = true; rec.stop(); }
    },
    done,
  };
}

function speechErrorMessage(code) {
  switch (code) {
    case 'not-allowed':
    case 'service-not-allowed':
      return 'אין הרשאה למיקרופון. אשרו גישה למיקרופון בדפדפן ונסו שוב.';
    case 'audio-capture':
      return 'לא נמצא מיקרופון במכשיר.';
    case 'network':
      return 'זיהוי הדיבור דורש חיבור לאינטרנט.';
    default:
      return `שגיאה בזיהוי הדיבור (${code}).`;
  }
}

// ---------- Speech synthesis ----------

let voicesCache = [];
export function getVoices() {
  if (!canSpeak) return [];
  const v = speechSynthesis.getVoices();
  if (v.length) voicesCache = v;
  return voicesCache;
}
export function onVoicesChanged(cb) {
  if (canSpeak) speechSynthesis.addEventListener('voiceschanged', () => { getVoices(); cb(); });
}

export function voicesFor(langPrefix) {
  return getVoices().filter((v) => v.lang.toLowerCase().replace('_', '-').startsWith(langPrefix));
}

function pickVoice(locale, preferredURI) {
  const voices = getVoices();
  if (preferredURI) {
    const v = voices.find((x) => x.voiceURI === preferredURI);
    if (v) return v;
  }
  const norm = (s) => s.toLowerCase().replace('_', '-');
  return voices.find((v) => norm(v.lang) === norm(locale))
    || voices.find((v) => norm(v.lang).startsWith(norm(locale).slice(0, 2)))
    || null;
}

export function hasVoiceFor(locale) {
  return Boolean(pickVoice(locale));
}

/** Speak one piece of text. Resolves when finished (or immediately if speech is unavailable). */
export function speak(text, locale, { voiceURI, rate = 1 } = {}) {
  return new Promise((resolve) => {
    if (!canSpeak || !text) return resolve();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = locale;
    const v = pickVoice(locale, voiceURI);
    if (v) u.voice = v;
    u.rate = rate;
    u.onend = resolve;
    u.onerror = resolve;
    speechSynthesis.speak(u);
  });
}

/** Speak a list of { text, locale, voiceURI } parts one after another (mixed languages). */
let generation = 0;
export async function speakSequence(parts, rate) {
  stopSpeaking();
  const my = generation;
  for (const p of parts) {
    if (my !== generation) break;
    await speak(p.text, p.locale, { voiceURI: p.voiceURI, rate: p.rate ?? rate });
  }
}

export function stopSpeaking() {
  generation++;
  if (canSpeak) speechSynthesis.cancel();
}
