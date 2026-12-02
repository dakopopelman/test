// Local word-by-word comparison between the target text and what was recognized.
// Gives instant highlighting (and a basic score when no API key is configured).

export function normalizeWord(w) {
  return w
    .toLowerCase()
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '') // drop accents (recognizers are inconsistent with them)
    .replace(/[^\p{L}\p{N}']/gu, '')
    .replace(/'/g, '');
}

export function tokenize(text) {
  return text.split(/\s+/).filter(Boolean);
}

// Small edit distance, used to treat near-misses as "close" rather than wrong.
function lev(a, b) {
  const dp = Array.from({ length: a.length + 1 }, (_, i) => [i, ...Array(b.length).fill(0)]);
  for (let j = 1; j <= b.length; j++) dp[0][j] = j;
  for (let i = 1; i <= a.length; i++) {
    for (let j = 1; j <= b.length; j++) {
      dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    }
  }
  return dp[a.length][b.length];
}

/**
 * Aligns target words to heard words.
 * Returns { words: [{ text, status: 'ok'|'close'|'wrong'|'missing', heard }], score }
 */
export function compare(target, heard) {
  const t = tokenize(target);
  const h = tokenize(heard || '');
  const tn = t.map(normalizeWord);
  const hn = h.map(normalizeWord);

  // LCS-style alignment (match = 2, near-match = 1)
  const n = t.length, m = h.length;
  const sim = (i, j) => {
    if (!tn[i] || !hn[j]) return tn[i] === hn[j] ? 2 : 0;
    if (tn[i] === hn[j]) return 2;
    const d = lev(tn[i], hn[j]);
    return d <= Math.max(1, Math.floor(tn[i].length / 4)) ? 1 : 0;
  };
  const dp = Array.from({ length: n + 1 }, () => Array(m + 1).fill(0));
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      const s = sim(i, j);
      dp[i][j] = Math.max(dp[i + 1][j], dp[i][j + 1], s ? s + dp[i + 1][j + 1] : 0);
    }
  }

  const words = [];
  let i = 0, j = 0;
  const unmatchedHeard = [];
  while (i < n) {
    const s = j < m ? sim(i, j) : 0;
    if (j < m && s && dp[i][j] === s + dp[i + 1][j + 1]) {
      words.push({ text: t[i], status: s === 2 ? 'ok' : 'close', heard: h[j] });
      i++; j++;
    } else if (j < m && dp[i][j + 1] >= dp[i + 1][j]) {
      unmatchedHeard.push(h[j]); j++;
    } else {
      words.push({ text: t[i], status: 'missing', heard: '' });
      i++;
    }
  }
  // A "missing" target word with a substituted heard word next to it is shown as "wrong".
  let k = 0;
  for (const w of words) {
    if (w.status === 'missing' && k < unmatchedHeard.length) { w.status = 'wrong'; w.heard = unmatchedHeard[k++]; }
  }

  const points = words.reduce((acc, w) => acc + (w.status === 'ok' ? 1 : w.status === 'close' ? 0.6 : 0), 0);
  const extraPenalty = Math.max(0, m - n) * 0.25;
  const score = n ? Math.max(0, Math.round(((points - extraPenalty) / n) * 100)) : 0;
  return { words, score };
}

/** Simple Hebrew feedback used when there is no AI. */
export function localFeedback(result) {
  const bad = result.words.filter((w) => w.status !== 'ok');
  if (result.score >= 95) return 'מצוין! קראת את הכול בצורה ברורה ומדויקת.';
  if (!bad.length) return 'כל הכבוד! הקריאה הייתה טובה.';
  const list = bad.slice(0, 4).map((w) => w.text.replace(/[.,!?¿¡]/g, '')).join(', ');
  if (result.score >= 70) return `יפה מאוד! כדאי לחזור שוב על: ${list}.`;
  if (result.score >= 40) return `התחלה טובה. נסו להאזין שוב ולשים לב במיוחד ל: ${list}.`;
  return 'לא הצלחתי לזהות את רוב המילים. האזינו לדוגמה, דברו לאט וברור ונסו שוב.';
}
