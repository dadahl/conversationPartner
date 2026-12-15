const chatScroll = document.getElementById('chatScroll');
const form = document.getElementById('chatForm');
const input = document.getElementById('messageInput');
const modelSelect = document.getElementById('model');
const micButton = document.getElementById('micButton');
const speechStatus = document.getElementById('speechStatus');
const topicPill = document.getElementById('topicPill');

let grammar = 'balanced';
let pronunciation = 'balanced';
let level = localStorage.getItem('level') || '3';
let topic = 'Let me choose';
let soundEnabled = true;
let messages = [];

async function loadModels() {
  try {
    const response = await fetch('/api/models');
    const data = await response.json();
    modelSelect.innerHTML = data.models.map(m => `<option value="${m.id}">${m.name}</option>`).join('');
    const ids = data.models.map(m => m.id);
    const saved = localStorage.getItem('model');
    const defaultOllama = ids.find(id => id.startsWith('ollama:'));
    modelSelect.value = ids.includes(saved) ? saved : (defaultOllama || 'gpt-4.1-mini');
  } catch (_) {}
}

modelSelect.addEventListener('change', () => localStorage.setItem('model', modelSelect.value));

function escapeHtml(value) {
  const div = document.createElement('div');
  div.textContent = value;
  return div.innerHTML;
}

function addMessage(role, text, correction, translation, partnerTranslation) {
  const row = document.createElement('div');
  row.className = `message-row ${role === 'user' ? 'user-message' : 'partner-message'}`;
  if (role === 'assistant') row.innerHTML = '<div class="avatar small">CP</div>';
  const content = document.createElement('div');
  content.className = 'message-content';
  content.innerHTML = `<div class="bubble">${escapeHtml(text)}</div>`;
  if (role === 'assistant') {
    const listen = document.createElement('button');
    listen.className = 'listen-button';
    listen.textContent = '◖ Ouvir';
    listen.dataset.text = text;
    content.appendChild(listen);
  }
  if (correction) {
    const note = document.createElement('div');
    note.className = 'correction';
    note.textContent = correction;
    content.appendChild(note);
  }
  if (translation) {
    const translationDiv = document.createElement('div');
    translationDiv.className = 'translation';
    translationDiv.innerHTML = `<strong>Tradução</strong><span>${escapeHtml(translation)}</span>`;
    content.appendChild(translationDiv);
  }
  if (partnerTranslation) {
    const translatePrompt = document.createElement('button');
    translatePrompt.className = 'listen-button prompt-translation-button';
    translatePrompt.textContent = 'EN Translate prompt';
    const translationCard = document.createElement('div');
    translationCard.className = 'translation partner-prompt-translation';
    translationCard.hidden = true;
    translationCard.innerHTML = `<strong>English translation</strong><span>${escapeHtml(partnerTranslation)}</span>`;
    translatePrompt.addEventListener('click', () => {
      translationCard.hidden = !translationCard.hidden;
      translatePrompt.textContent = translationCard.hidden ? 'EN Translate prompt' : 'EN Hide translation';
    });
    content.appendChild(translatePrompt);
    content.appendChild(translationCard);
  }
  row.appendChild(content);
  chatScroll.appendChild(row);
  chatScroll.scrollTop = chatScroll.scrollHeight;
}

// Collapsible list of starter phrases (from phrases.js), under the opening message.
function addStarterPhrases() {
  const card = document.createElement('details');
  card.className = 'starter-phrases';
  card.innerHTML = '<summary>Frases para começar · Starter phrases</summary>';
  STARTER_PHRASES.forEach(({title, phrases}) => {
    const heading = document.createElement('strong');
    heading.textContent = title;
    const list = document.createElement('div');
    list.className = 'starter-list';
    phrases.forEach(([portuguese, english]) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.innerHTML = `<span lang="pt-PT">${escapeHtml(portuguese)}</span><small lang="en">${escapeHtml(english)}</small>`;
      button.addEventListener('click', () => {
        input.value = portuguese;
        input.dispatchEvent(new Event('input', { bubbles: true }));
        input.focus();
      });
      list.appendChild(button);
    });
    card.append(heading, list);
  });
  chatScroll.appendChild(card);
}

function addTyping() {
  const row = document.createElement('div');
  row.className = 'message-row partner-message';
  row.id = 'typing';
  row.innerHTML = '<div class="avatar small">CP</div><div class="bubble typing"><i></i><i></i><i></i></div>';
  chatScroll.appendChild(row);
  chatScroll.scrollTop = chatScroll.scrollHeight;
}

async function sendMessage(text) {
  const clean = text.trim();
  if (!clean) return;
  addMessage('user', clean);
  messages.push({role: 'user', content: clean});
  input.value = '';
  input.style.height = '42px';
  addTyping();

  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({messages, model: modelSelect.value, grammar, pronunciation, level, topic})
    });
    const data = await response.json();
    document.getElementById('typing')?.remove();
    if (data.error) throw new Error(data.details ? `${data.error}: ${data.details}` : data.error);
    const reply = data.reply || 'Não percebi bem. Podes repetir?';
    addMessage('assistant', reply, data.correction, data.translation, data.partner_translation);
    messages.push({role: 'assistant', content: reply});
    if (data.topic) topicPill.textContent = `Tema: ${data.topic}`;
    if (soundEnabled) speak(reply);
  } catch (error) {
    document.getElementById('typing')?.remove();
    addMessage('assistant', `Não consegui ligar ao parceiro de conversa. Verifica a configuração da API. (${error.message})`, null);
  }
}

form.addEventListener('submit', event => {
  event.preventEvent?.();
  event.preventDefault();
  sendMessage(input.value);
});

input.addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});
input.addEventListener('input', () => {
  input.style.height = '42px';
  input.style.height = `${Math.min(input.scrollHeight, 90)}px`;
});

document.querySelectorAll('.segmented').forEach(group => {
  group.addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    group.querySelectorAll('button').forEach(b => b.classList.remove('active'));
    button.classList.add('active');
    if (group.id === 'grammar') grammar = button.dataset.value;
    else if (group.id === 'level') setLevel(button.dataset.value);
    else pronunciation = button.dataset.value;
  });
});

function setLevel(value) {
  const button = document.querySelector(`#level button[data-value="${value}"]`);
  if (!button) return;
  level = value;
  localStorage.setItem('level', value);
  document.querySelectorAll('#level button').forEach(b => b.classList.toggle('active', b === button));
  document.getElementById('levelName').textContent = button.title;
}
setLevel(level);

document.querySelectorAll('.topic-choice').forEach(button => {
  button.addEventListener('click', () => {
    document.querySelectorAll('.topic-choice').forEach(b => b.classList.remove('active'));
    button.classList.add('active');
    topic = button.dataset.topic;
    topicPill.textContent = topic === 'Let me choose' ? 'Tema: à escolha do parceiro' : `Tema: ${topic}`;
  });
});

document.getElementById('customTopic').addEventListener('click', () => {
  const value = prompt('Qual tema gostarias de conversar?');
  if (!value?.trim()) return;
  topic = value.trim();
  document.querySelectorAll('.topic-choice').forEach(b => b.classList.remove('active'));
  topicPill.textContent = `Tema: ${topic}`;
});

document.getElementById('newChat').addEventListener('click', () => {
  messages = [];
  chatScroll.innerHTML = '<div class="topic-pill" id="topicPill">Tema: à escolha do parceiro</div>';
  addMessage('assistant', 'Olá! Vamos começar uma nova conversa em português europeu. Como estás hoje?');
  addStarterPhrases();
});

document.getElementById('soundToggle').addEventListener('change', event => {
  soundEnabled = event.currentTarget.checked;
  if (!soundEnabled) stopSpeaking();
});

// ---- Text-to-speech -------------------------------------------------------
let ttsVoice = null;
let ttsQueue = [];
let ttsKeepAlive = null;
let ttsUnlocked = false;

function pickVoice() {
  if (!('speechSynthesis' in window)) return null;
  const voices = speechSynthesis.getVoices();
  const norm = v => (v.lang || '').toLowerCase().replace('_', '-');
  ttsVoice = voices.find(v => norm(v) === 'pt-pt' && /joana|catarina|helena|duarte|natural|premium|enhanced/i.test(v.name))
    || voices.find(v => norm(v) === 'pt-pt')
    || voices.find(v => norm(v).startsWith('pt'))
    || null;
  return ttsVoice;
}

function ttsStatus(message, duration = 6000) {
  speechStatus.textContent = message;
  if (message) setTimeout(() => { if (speechStatus.textContent === message) speechStatus.textContent = ''; }, duration);
}

// pickVoice() accepts any Portuguese voice when there is no pt-PT one. Tell the
// learner, once per voice, that the accent they hear is not European.
let ttsAccentNoticeFor = null;
function noticeIfNotEuropean() {
  const lang = (ttsVoice?.lang || '').toLowerCase().replace('_', '-');
  if (!ttsVoice || lang === 'pt-pt' || ttsAccentNoticeFor === ttsVoice.name) return;
  ttsAccentNoticeFor = ttsVoice.name;
  const accent = lang === 'pt-br' ? 'é brasileira' : 'não é de Portugal';
  ttsStatus(`Atenção: esta voz ${accent}. Para ouvires português europeu, experimenta o Microsoft Edge.`, 15000);
}

// Split long text into sentence-sized chunks: Chrome silently stops long utterances.
function chunkText(text) {
  const clean = text.replace(/[*_#`>|→•]/g, ' ').replace(/[ \t]+/g, ' ').trim();
  const parts = clean.split(/(?<=[.!?;:…])\s+|\n+/).map(p => p.trim()).filter(Boolean);
  const chunks = [];
  parts.forEach(part => {
    while (part.length > 180) {
      let cut = part.lastIndexOf(',', 180);
      if (cut < 60) cut = part.lastIndexOf(' ', 180);
      if (cut < 1) cut = 180;
      chunks.push(part.slice(0, cut + 1).trim());
      part = part.slice(cut + 1).trim();
    }
    if (part) chunks.push(part);
  });
  return chunks;
}

// Server-side voice (macOS "say" with a European Portuguese voice such as Joana).
// Used first because browsers often expose no pt-PT voice and fall back to English.
let serverTts = null;          // null = unknown, false = unavailable, string = voice name
let ttsAudio = null;
let ttsRequest = 0;

async function checkServerTts() {
  try {
    const res = await fetch('/api/tts/status');
    const data = await res.json();
    serverTts = data.available ? data.voice : false;
  } catch {
    serverTts = false;
  }
}

async function speakWithServer(text) {
  const requestId = ++ttsRequest;
  const clean = text.replace(/[*_#`>|→•]/g, ' ').replace(/\s*\n+\s*/g, '. ').trim();
  const res = await fetch('/api/tts', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({text: clean})
  });
  if (!res.ok) throw new Error(`TTS ${res.status}`);
  const blob = await res.blob();
  if (requestId !== ttsRequest) return;          // a newer request superseded this one
  const url = URL.createObjectURL(blob);
  ttsAudio = new Audio(url);
  ttsAudio.addEventListener('ended', () => URL.revokeObjectURL(url));
  try {
    await ttsAudio.play();
  } catch (error) {
    if (error.name === 'NotAllowedError') ttsStatus('O navegador bloqueou o áudio — clica em “Ouvir” para ouvir.');
    else throw error;
  }
}

function stopSpeaking() {
  ttsRequest++;
  if (ttsAudio) { ttsAudio.pause(); ttsAudio = null; }
  ttsQueue = [];
  clearInterval(ttsKeepAlive);
  if ('speechSynthesis' in window) speechSynthesis.cancel();
}

async function speak(text) {
  if (!text) return;
  if (serverTts === null) await checkServerTts();
  if (serverTts) {
    stopSpeaking();
    try {
      await speakWithServer(text);
      return;
    } catch (error) {
      console.warn('Server TTS failed, falling back to browser voice', error);
    }
  }
  speakWithBrowser(text);
}

function speakWithBrowser(text) {
  if (!('speechSynthesis' in window)) {
    ttsStatus('Este navegador não suporta voz (text-to-speech).');
    return;
  }
  if (!text) return;
  const wasBusy = speechSynthesis.speaking || speechSynthesis.pending;
  stopSpeaking();
  if (!ttsVoice) pickVoice();
  if (!ttsVoice) {
    ttsStatus('Nenhuma voz portuguesa disponível no navegador. Reinicia o servidor (python app.py) para usar a voz do macOS.');
    return;
  }
  noticeIfNotEuropean();
  ttsQueue = chunkText(text);
  // Chrome drops an utterance queued in the same tick as cancel(); wait briefly.
  setTimeout(speakNext, wasBusy ? 150 : 0);
}

function speakNext() {
  if (!ttsQueue.length) { clearInterval(ttsKeepAlive); return; }
  const utterance = new SpeechSynthesisUtterance(ttsQueue.shift());
  utterance.lang = ttsVoice?.lang || 'pt-PT';
  if (ttsVoice) utterance.voice = ttsVoice;
  utterance.rate = 0.95;
  utterance.onend = speakNext;
  utterance.onerror = event => {
    if (event.error === 'interrupted' || event.error === 'canceled') return;
    ttsQueue = [];
    clearInterval(ttsKeepAlive);
    ttsStatus(event.error === 'not-allowed'
      ? 'O navegador bloqueou a voz — clica em “Ouvir” para ativar.'
      : `Erro de voz: ${event.error}`);
  };
  window._ttsUtterance = utterance; // keep a reference so it isn't garbage-collected mid-speech
  speechSynthesis.resume();          // Chrome sometimes starts in a paused state
  speechSynthesis.speak(utterance);
  clearInterval(ttsKeepAlive);
  ttsKeepAlive = setInterval(() => {
    if (!speechSynthesis.speaking) return clearInterval(ttsKeepAlive);
    speechSynthesis.pause(); speechSynthesis.resume();
  }, 10000);
}

// Safari/iOS only allow speech that was first started inside a user gesture.
function unlockSpeech() {
  if (ttsUnlocked || !('speechSynthesis' in window)) return;
  ttsUnlocked = true;
  const silent = new SpeechSynthesisUtterance(' ');
  silent.volume = 0;
  speechSynthesis.speak(silent);
}
['pointerdown', 'keydown'].forEach(type => document.addEventListener(type, unlockSpeech, { once: true }));

chatScroll.addEventListener('click', event => {
  const listenButton = event.target.closest('.listen-button');
  if (listenButton?.dataset.text) speak(listenButton.dataset.text);
});

checkServerTts();
if ('speechSynthesis' in window) {
  pickVoice();
  speechSynthesis.addEventListener?.('voiceschanged', pickVoice);
}

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
if (SpeechRecognition) {
  // Safari (especially on iPad) sometimes never sends "end", so every listening
  // session has timers that stop it, and tapping the button again stops it too.
  const SILENCE_MS = 2000;     // stop this long after the last words were heard
  const MAX_MS = 20000;        // never listen longer than this
  const END_GRACE_MS = 1500;   // after stop(), give up waiting for "end"
  let recognition = null;
  let starting = false;
  let timers = [];

  const clearTimers = () => { timers.forEach(clearTimeout); timers = []; };
  const later = (fn, ms) => timers.push(setTimeout(fn, ms));

  function finish(rec, submit, message = '') {
    if (recognition !== rec) return;           // an old session; ignore it
    recognition = null;
    clearTimers();
    micButton.classList.remove('recording');
    speechStatus.textContent = message;
    if (submit && rec.heard && input.value.trim()) form.requestSubmit();
  }

  function stopListening(rec) {
    if (recognition !== rec) return;
    clearTimers();
    try { rec.stop(); } catch (_) {}
    later(() => { try { rec.abort(); } catch (_) {} finish(rec, true); }, END_GRACE_MS);
  }

  function startListening() {
    const rec = new SpeechRecognition();
    rec.lang = 'pt-PT';
    rec.continuous = false;
    rec.interimResults = true;
    rec.onresult = event => {
      if (recognition !== rec) return;
      rec.heard = true;
      input.value = Array.from(event.results).map(result => result[0].transcript).join('');
      clearTimers();
      later(() => stopListening(rec), SILENCE_MS);
      later(() => stopListening(rec), MAX_MS);
    };
    rec.onend = () => finish(rec, true);
    rec.onerror = event => {
      const messages = {
        'no-speech': 'Não ouvi nada. Toca no microfone e tenta outra vez.',
        'not-allowed': 'Não foi possível aceder ao microfone.',
        'service-not-allowed': 'Não foi possível aceder ao microfone.',
        'audio-capture': 'Não foi possível aceder ao microfone.',
        'network': 'O reconhecimento de voz precisa de ligação à Internet.',
      };
      if (event.error === 'aborted') return finish(rec, true);
      finish(rec, true, messages[event.error] || `Erro de reconhecimento de voz: ${event.error}`);
    };
    recognition = rec;
    micButton.classList.add('recording');
    speechStatus.textContent = 'A ouvir… (toca outra vez para parar)';
    later(() => stopListening(rec), MAX_MS);
    try {
      rec.start();
    } catch (error) {
      finish(rec, false, 'Não foi possível começar a ouvir. Tenta outra vez.');
    }
  }

  micButton.addEventListener('click', () => {
    if (recognition) return stopListening(recognition);
    if (starting) return;
    starting = true;
    stopSpeaking();
    // Give Safari a moment to release the audio after the voice stops.
    setTimeout(() => { starting = false; startListening(); }, 300);
  });
} else {
  micButton.addEventListener('click', () => speechStatus.textContent = 'Reconhecimento de voz não disponível neste navegador.');
}

// Long-press a word in a partner message (or double-click it on a computer):
// the browser selects it, and a card below it shows what it means in that sentence.
const wordCard = document.createElement('div');
wordCard.className = 'word-card';
wordCard.hidden = true;
document.body.appendChild(wordCard);
const wordCache = new Map();
let wordTimer = null;
let wordRequest = 0;

function selectedPartnerWord() {
  const selection = window.getSelection();
  if (!selection || selection.rangeCount === 0 || selection.isCollapsed) return null;
  const word = selection.toString().trim();
  if (word.length > 40 || !/^[\p{L}\p{M}]+(?:[-'’][\p{L}\p{M}]+)*$/u.test(word)) return null;
  const range = selection.getRangeAt(0);
  const node = range.commonAncestorContainer;
  const element = node.nodeType === 1 ? node : node.parentElement;
  const bubble = element && element.closest('.partner-message .bubble');
  if (!bubble) return null;
  // The sentence the word is in, so the meaning fits the context.
  const before = document.createRange();
  before.selectNodeContents(bubble);
  before.setEnd(range.startContainer, range.startOffset);
  const text = bubble.textContent;
  const start = before.toString().length;
  const end = start + selection.toString().length;
  const from = Math.max(...['.', '!', '?', '…', '\n'].map(c => text.lastIndexOf(c, start - 1))) + 1;
  const stops = ['.', '!', '?', '…', '\n'].map(c => text.indexOf(c, end)).filter(i => i >= 0);
  const to = stops.length ? Math.min(...stops) + 1 : text.length;
  return {word, sentence: text.slice(from, to).trim(), rect: range.getBoundingClientRect()};
}

function placeWordCard(rect) {
  wordCard.hidden = false;
  const width = wordCard.offsetWidth;
  const left = Math.min(Math.max(8, rect.left + rect.width / 2 - width / 2), window.innerWidth - width - 8);
  let top = rect.bottom + 10;
  if (top + wordCard.offsetHeight > window.innerHeight - 8) top = Math.max(8, rect.top - wordCard.offsetHeight - 10);
  wordCard.style.left = `${left}px`;
  wordCard.style.top = `${top}px`;
}

function showWordCard(found, html) {
  wordCard.innerHTML = html;
  placeWordCard(found.rect);
}

async function translateSelectedWord() {
  const found = selectedPartnerWord();
  if (!found) { wordCard.hidden = true; return; }
  const key = `${modelSelect.value}|${found.word}|${found.sentence}`;
  const title = `<strong>${escapeHtml(found.word)}</strong>`;
  const request = ++wordRequest;
  let result = wordCache.get(key);
  if (!result) {
    showWordCard(found, `${title} <span class="word-meta">A traduzir…</span>`);
    try {
      const response = await fetch('/api/word', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({word: found.word, sentence: found.sentence, model: modelSelect.value})
      });
      result = await response.json();
      if (result.error) throw new Error(result.details ? `${result.error}: ${result.details}` : result.error);
      wordCache.set(key, result);
    } catch (error) {
      if (request === wordRequest) showWordCard(found, `${title}<div class="word-meta">Não foi possível traduzir. (${escapeHtml(error.message)})</div>`);
      return;
    }
  }
  if (request !== wordRequest) return;   // another word was selected meanwhile
  const meta = [result.base_form, result.note].filter(Boolean).map(escapeHtml).join(' · ');
  showWordCard(found, `${title} → ${escapeHtml(result.translation)}${meta ? `<div class="word-meta">${meta}</div>` : ''}`);
}

document.addEventListener('selectionchange', () => {
  clearTimeout(wordTimer);
  wordTimer = setTimeout(translateSelectedWord, 400);
});
chatScroll.addEventListener('scroll', () => { wordCard.hidden = true; wordRequest++; });
window.addEventListener('resize', () => { wordCard.hidden = true; wordRequest++; });

loadModels();
addStarterPhrases();

// Popup keyboard for Portuguese letters that are missing from English keyboards
const accentToggle = document.getElementById('accentToggle');
const accentKeyboard = document.getElementById('accentKeyboard');
const accentKeys = document.getElementById('accentKeys');
const accentShift = document.getElementById('accentShift');
const ACCENT_LETTERS = ['á', 'à', 'â', 'ã', 'ç', 'é', 'ê', 'í', 'ó', 'ô', 'õ', 'ú', 'ü'];
const ACCENT_SYMBOLS = ['«', '»', 'º', 'ª', '€'];
let accentUpper = false;

function renderAccentKeys() {
  accentKeys.innerHTML = '';
  [...ACCENT_LETTERS.map(l => accentUpper ? l.toUpperCase() : l), ...ACCENT_SYMBOLS].forEach(ch => {
    const key = document.createElement('button');
    key.type = 'button';
    key.textContent = ch;
    key.setAttribute('aria-label', `Inserir ${ch}`);
    // Keep the cursor in the message box while clicking keys
    key.addEventListener('mousedown', event => event.preventDefault());
    key.addEventListener('click', () => insertAtCursor(ch));
    accentKeys.appendChild(key);
  });
}

function insertAtCursor(text) {
  const start = input.selectionStart ?? input.value.length;
  const end = input.selectionEnd ?? input.value.length;
  input.setRangeText(text, start, end, 'end');
  input.focus();
  input.dispatchEvent(new Event('input', { bubbles: true }));
  if (accentUpper) setAccentUpper(false); // one-shot shift, like a phone keyboard
}

function setAccentUpper(value) {
  accentUpper = value;
  accentShift.setAttribute('aria-pressed', String(value));
  renderAccentKeys();
}

function setAccentKeyboard(open) {
  accentKeyboard.hidden = !open;
  accentToggle.setAttribute('aria-expanded', String(open));
  if (open) input.focus();
}

accentToggle.addEventListener('mousedown', event => event.preventDefault());
accentToggle.addEventListener('click', () => setAccentKeyboard(accentKeyboard.hidden));
accentShift.addEventListener('mousedown', event => event.preventDefault());
accentShift.addEventListener('click', () => setAccentUpper(!accentUpper));
document.getElementById('accentClose').addEventListener('click', () => setAccentKeyboard(false));
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && !accentKeyboard.hidden) setAccentKeyboard(false);
  if (event.altKey && event.code === 'KeyK') {
    event.preventDefault();
    setAccentKeyboard(accentKeyboard.hidden);
  }
});
document.addEventListener('click', event => {
  if (!accentKeyboard.hidden && !accentKeyboard.contains(event.target) &&
      event.target !== accentToggle && event.target !== input) setAccentKeyboard(false);
});
renderAccentKeys();
