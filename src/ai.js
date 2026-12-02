// Claude integration: exercise generation, pronunciation feedback and conversation practice.
// Calls the Claude API straight from the browser with the key the user enters in Settings.

const SDK_URL = 'https://esm.sh/@anthropic-ai/sdk';
let sdkPromise = null;
let cached = { key: null, client: null };

async function getClient(apiKey) {
  if (!apiKey) throw new Error('כדי להשתמש במשוב AI יש להזין מפתח API בחלון ההגדרות.');
  sdkPromise ??= import(SDK_URL).catch((e) => {
    sdkPromise = null;
    throw new Error('לא ניתן לטעון את ספריית Claude. בדקו את החיבור לאינטרנט.', { cause: e });
  });
  const { default: Anthropic } = await sdkPromise;
  if (cached.key !== apiKey) {
    cached = { key: apiKey, client: new Anthropic({ apiKey, dangerouslyAllowBrowser: true }), Anthropic };
  }
  return cached;
}

// Models whose refusals can fall back server-side to another model.
const SERVER_FALLBACK_MODELS = new Set(['claude-opus-5-5', 'claude-sonnet-5-5']);

async function askJSON(settings, { system, messages, schema, effort = 'low' }) {
  const { client, Anthropic } = await getClient(settings.apiKey);
  const params = {
    model: settings.model,
    max_tokens: 16000,
    system,
    messages,
    output_config: { effort, format: { type: 'json_schema', schema } },
  };
  if (SERVER_FALLBACK_MODELS.has(settings.model)) {
    params.betas = ['server-side-fallback-2026-07-01'];
    params.fallbacks = 'default';
  }

  let response;
  try {
    response = await client.beta.messages.create(params);
  } catch (err) {
    throw new Error(apiErrorMessage(err, Anthropic), { cause: err });
  }

  if (response.stop_reason === 'refusal') {
    throw new Error('הבקשה נדחתה על ידי מערכת הבטיחות של Claude. נסו ניסוח או נושא אחר.');
  }
  if (response.stop_reason === 'max_tokens') {
    throw new Error('התשובה נקטעה. נסו שוב.');
  }
  const text = response.content.filter((b) => b.type === 'text').map((b) => b.text).join('');
  return { data: JSON.parse(text), assistantContent: response.content };
}

function apiErrorMessage(err, Anthropic) {
  if (err instanceof Anthropic.AuthenticationError) return 'מפתח ה-API אינו תקין. בדקו אותו בחלון ההגדרות.';
  if (err instanceof Anthropic.PermissionDeniedError) return 'למפתח ה-API אין הרשאה למודל שנבחר.';
  if (err instanceof Anthropic.NotFoundError) return 'המודל שנבחר לא נמצא. בחרו מודל אחר בהגדרות.';
  if (err instanceof Anthropic.RateLimitError) return 'יותר מדי בקשות. המתינו רגע ונסו שוב.';
  if (err instanceof Anthropic.BadRequestError) return `בקשה לא תקינה: ${err.message}`;
  if (err instanceof Anthropic.APIConnectionError) return 'אין חיבור לשרת של Claude. בדקו את החיבור לאינטרנט.';
  if (err instanceof Anthropic.APIError) return `שגיאת שרת (${err.status}). נסו שוב בעוד רגע.`;
  return err?.message || 'שגיאה לא ידועה.';
}

const LANG_NAME = { en: 'English', es: 'Spanish' };

// ---------- Exercise generation ----------

const EXERCISES_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  required: ['items'],
  properties: {
    items: {
      type: 'array',
      items: {
        type: 'object',
        additionalProperties: false,
        required: ['text', 'translation_he', 'tip_he'],
        properties: {
          text: { type: 'string' },
          translation_he: { type: 'string' },
          tip_he: { type: 'string' },
        },
      },
    },
  },
};

export async function generateExercises(settings, { lang, level, topic, count = 8, avoid = [] }) {
  const system = `You create reading-aloud pronunciation exercises for Hebrew-speaking learners of ${LANG_NAME[lang]}.
Write natural, useful ${LANG_NAME[lang]} that a native speaker would actually say.
Level: ${level.en}. Stay strictly at this level.
For each item give: "text" (the ${LANG_NAME[lang]} text to read aloud), "translation_he" (natural Hebrew translation), and "tip_he" (one short Hebrew pronunciation tip about the hardest sound or stress in the item, written for a native Hebrew speaker; may include a Hebrew-letter transliteration of the tricky part).`;
  const user = `Topic: ${topic}. Create ${count} varied items.${avoid.length ? `\nDo not repeat these: ${avoid.slice(-30).join(' | ')}` : ''}`;
  const { data } = await askJSON(settings, {
    system,
    messages: [{ role: 'user', content: user }],
    schema: EXERCISES_SCHEMA,
  });
  return data.items.filter((i) => i.text?.trim());
}

// ---------- Pronunciation feedback ----------

const FEEDBACK_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  required: ['score', 'verdict', 'feedback_he', 'feedback_target', 'corrections', 'tips_he', 'tips_target'],
  properties: {
    score: { type: 'integer' },
    verdict: { type: 'string', enum: ['excellent', 'good', 'needs_work', 'try_again'] },
    feedback_he: { type: 'string' },
    feedback_target: { type: 'string' },
    corrections: {
      type: 'array',
      items: {
        type: 'object',
        additionalProperties: false,
        required: ['expected', 'heard', 'explanation_he', 'explanation_target', 'sounds_like_he'],
        properties: {
          expected: { type: 'string' },
          heard: { type: 'string' },
          explanation_he: { type: 'string' },
          explanation_target: { type: 'string' },
          sounds_like_he: { type: 'string' },
        },
      },
    },
    tips_he: { type: 'array', items: { type: 'string' } },
    tips_target: { type: 'string' },
  },
};

const STRICTNESS = {
  lenient: 'Be encouraging and lenient: ignore small slips that do not hurt understanding.',
  normal: 'Be balanced: point out real mistakes, but stay encouraging.',
  strict: 'Be strict and precise: point out every mispronounced, missing, added or wrong word.',
};

export async function evaluateReading(settings, { lang, level, target, heard, confidence, alternatives }) {
  const system = `You are a warm, expert ${LANG_NAME[lang]} pronunciation coach for native Hebrew speakers.
The learner (level: ${level.en}) read a text aloud. You receive the target text and what a browser speech recognizer transcribed.
Speech recognizers silently "auto-correct" toward real words, so a wrong or missing word in the transcript usually means that word was mispronounced, skipped, or unclear. Low recognizer confidence also hints at unclear pronunciation. Ignore differences in punctuation, capitalization and accent marks that the recognizer may drop.
${STRICTNESS[settings.strictness] || STRICTNESS.normal}

Return:
- score: 0-100 for how accurately and clearly the text was read.
- verdict: excellent (90+), good (75-89), needs_work (50-74), try_again (<50).
- feedback_he: 1-3 short spoken-style sentences in Hebrew summarizing the attempt (it will be read aloud by a voice, so no lists, symbols or emojis).
- feedback_target: the same feedback in simple ${LANG_NAME[lang]} suited to the learner's level.
- corrections: one entry per problem word or phrase (empty if none). "expected" = the correct ${LANG_NAME[lang]} word(s), "heard" = what was recognized (or "" if skipped), "explanation_he" = short Hebrew explanation of how to fix the pronunciation (mouth position, stress, sound), "explanation_target" = same in ${LANG_NAME[lang]}, "sounds_like_he" = Hebrew-letter transliteration of the correct pronunciation, with the stressed syllable inside [square brackets] (e.g. "[וֶ]גֶ'טַבְּל").
- tips_he: 0-3 short general Hebrew tips for this learner.
- tips_target: one short tip in ${LANG_NAME[lang]} (or "" if none).`;
  const user = JSON.stringify({
    target_text: target,
    recognized_text: heard || '(nothing was recognized)',
    recognizer_confidence: confidence == null ? 'unknown' : Number(confidence.toFixed(2)),
    other_recognizer_guesses: alternatives?.slice(1) || [],
  });
  const { data } = await askJSON(settings, {
    system,
    messages: [{ role: 'user', content: user }],
    schema: FEEDBACK_SCHEMA,
  });
  data.score = Math.max(0, Math.min(100, Math.round(data.score)));
  return data;
}

// ---------- Conversation practice ----------

const CONVERSATION_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  required: ['had_errors', 'corrected', 'explanation_he', 'explanation_target', 'reply', 'reply_he', 'suggested_answer', 'suggested_answer_he'],
  properties: {
    had_errors: { type: 'boolean' },
    corrected: { type: 'string' },
    explanation_he: { type: 'string' },
    explanation_target: { type: 'string' },
    reply: { type: 'string' },
    reply_he: { type: 'string' },
    suggested_answer: { type: 'string' },
    suggested_answer_he: { type: 'string' },
  },
};

export function conversationSystem(lang, level, topic, strictness) {
  return `You are a friendly ${LANG_NAME[lang]} conversation partner and tutor for a native Hebrew speaker.
Level: ${level.en}. Topic: ${topic}. Keep your language at the learner's level.
The learner speaks through a speech recognizer, so their message is a transcript: ignore punctuation and capitalization, and treat odd or out-of-place words as likely mispronunciations.
${STRICTNESS[strictness] || STRICTNESS.normal}
Every turn, return:
- had_errors: whether the learner's last message had grammar, vocabulary or likely pronunciation errors (false on the opening turn).
- corrected: the learner's message rewritten correctly in ${LANG_NAME[lang]} ("" if no errors or opening turn).
- explanation_he: short spoken-style Hebrew explanation of the mistakes, without lists or emojis ("" if none).
- explanation_target: same explanation in simple ${LANG_NAME[lang]} ("" if none).
- reply: your short natural reply in ${LANG_NAME[lang]} (1-3 sentences) that keeps the conversation going and ends with a question on the topic.
- reply_he: Hebrew translation of reply.
- suggested_answer: an example answer the learner could say next, at their level.
- suggested_answer_he: its Hebrew translation.`;
}

/** history: Anthropic message params so far. Returns { data, history } with the new turn appended. */
export async function conversationTurn(settings, { system, history, userText }) {
  const messages = [...history, {
    role: 'user',
    content: userText == null ? 'Start the conversation with a greeting and a first question.' : `Learner said: "${userText}"`,
  }];
  const { data, assistantContent } = await askJSON(settings, {
    system,
    messages,
    schema: CONVERSATION_SCHEMA,
  });
  return { data, history: [...messages, { role: 'assistant', content: assistantContent }] };
}
