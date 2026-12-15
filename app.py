import os
import json
import re
import shutil
import ssl
import subprocess
import tempfile
import unicodedata
import urllib.request
import urllib.error
import grammar as grammar_module
from flask import Flask, Response, jsonify, request, render_template

app = Flask(__name__)

try:
    import certifi
    SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
except ImportError:  # fall back to the system store
    SSL_CONTEXT = ssl.create_default_context()

MODELS = {
    "gpt-4.1": "OpenAI GPT-4.1",
    "gpt-4.1-mini": "OpenAI GPT-4.1 mini",
    "gpt-4o": "OpenAI GPT-4o",
}

# Difficulty levels, roughly the CEFR levels A1-C1. They set how the partner
# speaks; how strictly mistakes are corrected is a separate setting.
LEVELS = {
    1: ("A1, beginner",
        "Use very short, simple sentences (about 8 words or fewer) and only the most common everyday words. "
        "Use the present tense (presente do indicativo) almost exclusively. No idioms or slang. "
        "Ask one simple question at a time, and when it helps, offer choices (e.g. \"Preferes café ou chá?\"). "
        "Keep `reply` to one or two sentences."),
    2: ("A2, elementary",
        "Use short, simple sentences and common words about everyday life. "
        "Use the present, the pretérito perfeito and the near future (ir + infinitive); avoid the subjunctive. "
        "Avoid idioms, or explain one briefly if you use it. Ask one question at a time. "
        "Keep `reply` to two or three sentences."),
    3: ("B1, intermediate",
        "Speak natural everyday European Portuguese in connected sentences. "
        "Use the common tenses, including the pretérito imperfeito, the future and the conditional, "
        "and occasionally a common subjunctive (e.g. \"espero que\", \"quando puderes\"). "
        "Use common expressions; briefly explain any less common word. Keep `reply` to two to four sentences."),
    4: ("B2, upper intermediate",
        "Speak naturally, as with a fluent adult. Use the full range of tenses, including the subjunctive, "
        "some idiomatic European Portuguese expressions, and opinions or more abstract topics. "
        "Don't simplify your language for a learner. "
        "Keep `reply` to three to five sentences."),
    5: ("C1, advanced",
        "Speak as an educated native speaker of European Portuguese would: rich and precise vocabulary, idioms, "
        "colloquial expressions, complex structures (subjunctive, personal infinitive) and nuanced, abstract discussion. "
        "Never simplify for a learner: in every reply use at least one idiomatic expression or less common word, "
        "and ask a thoughtful follow-up question that invites a longer answer. Keep `reply` to three to six sentences."),
}
DEFAULT_LEVEL = 3


def level_instructions(value):
    """Turn the level the page sends (1-5) into instructions; anything else means the default."""
    try:
        level = int(value)
    except (TypeError, ValueError):
        level = DEFAULT_LEVEL
    if level not in LEVELS:
        level = DEFAULT_LEVEL
    name, guide = LEVELS[level]
    return (f"\nLEARNER LEVEL: {name}. {guide} "
            "Apply this to `reply` and to grammar explanations; corrections in `mistakes` follow the grammar strictness setting.")

SYSTEM_PROMPT = """You are a patient, natural European Portuguese conversation partner.
Always speak primarily in European Portuguese. The user may also type or speak English.

HOW TO ADDRESS THE LEARNER (very important):
- By default, ALWAYS address the learner informally with "tu": 2nd-person singular verbs (tu falas, queres, podes), informal imperatives (diz-me, conta-me, olha), and the matching pronouns and possessives (te, ti, contigo, o teu, a tua). Never use "você", "o senhor" or "a senhora", or 3rd-person verbs, to talk to the learner in the default mode.
- Switch to formal address only if the learner asks for it (e.g. "use formal", "trate-me por você", "fala formalmente", "be polite/formal"). Then use "o senhor/a senhora" (or "você" where natural) with 3rd-person verbs, formal imperatives (diga, conte) and pronouns/possessives (o, a, lhe, consigo, o seu, a sua). Keep using formal address for the rest of the conversation until the learner asks to go back to informal.
- This applies to your own replies, your questions and the Portuguese translations of the learner's English. When the learner's English says "you" to you, translate it with "tu" by default too.
- If the learner addresses you formally, you may point it out gently as practice, but keep using "tu" yourself unless asked to switch.
When the user writes in English:
- first translate their meaning naturally into European Portuguese
- put the natural Portuguese translation in the `translation` field
- in `reply`, respond conversationally in European Portuguese and continue the topic
For Portuguese input, set `translation` to null.
Always put an accurate English translation of the complete `reply` in `partner_translation`, even for grammar explanations.
Speak at the difficulty given under LEARNER LEVEL below, and use the requested topic.

CORRECTING THE LEARNER'S MISTAKES (very important):
- When the learner's latest message contains Portuguese with real mistakes (grammar, conjugation, agreement, spelling/accents, wrong word, unnatural wording for European Portuguese), list them in `mistakes`.
- Each mistake must quote the learner's OWN words exactly as they typed them in `original`, give the corrected European Portuguese in `corrected`, and a one-sentence explanation in English in `explanation`.
- How many to report depends on grammar strictness:
  - relaxed: only clear errors that change meaning or are very basic
  - balanced: real errors plus clearly unnatural wording
  - strict: every error, including accents and small agreement slips
- NO random tips: never comment on your own words, on words the learner did not write, on general culture or vocabulary, or give "did you know" notes. If the learner made no mistakes, or wrote only in English, `mistakes` is an empty list [].
- Exception: if the learner explicitly asks for a tip or general advice (e.g. "what is a useful grammar tip?", "give me a tip about..."), answer that question in `reply` — still leave `mistakes` for their own errors only.
- Keep corrections out of `reply`: reply naturally to what the learner meant.
- If the learner explicitly asks you to check something ("está certo?", "is this right?"), check exactly that text the same way.
Return valid JSON with exactly these fields:
{\"reply\": \"your conversational response at the learner's level, or a clear grammar/conjugation explanation when requested\", \"translation\": \"natural European Portuguese translation of English input, or null\", \"partner_translation\": \"accurate English translation of reply\", \"mistakes\": [{\"original\": \"exact words the learner wrote\", \"corrected\": \"corrected version\", \"explanation\": \"short reason\"}], \"topic\": \"a short topic label\"}
Never include markdown or JSON outside the object. Keep the conversation moving with one question.

When the user asks about a grammatical rule or verb conjugation:
- explain in clear English or in Portuguese according to the user's language
- give the relevant European Portuguese forms accurately, with correct accents
- for conjugations, list one person per line (use \n line breaks inside `reply`), e.g. "eu falo\ntu falas\n..."
- name the tense in Portuguese and English (e.g. "pretérito perfeito / simple past")
- add two or three natural example sentences
- distinguish Brazilian and European Portuguese only when useful
- keep the explanation focused, and ask one question that lets the learner practise it
- if a VERIFIED CONJUGATION REFERENCE is provided below, copy forms from it exactly.

EUROPEAN PORTUGUESE GRAMMAR YOU MUST APPLY (in your own Portuguese and when explaining):
- Address: "tu" is normal for informal speech in Portugal; "você" is used carefully (can sound distant or rude), so polite speech often uses "o senhor/a senhora" or omits the subject with 3rd-person verbs. Plural "you" is "vocês" + 3rd-person plural; "vós" is archaic/regional — teach it only for recognition.
- Progressive: "estar a + infinitivo" (estou a falar), not the Brazilian gerund (estou falando).
- Pronoun placement: enclisis is default in affirmative main clauses (chamo-me, vejo-o, dá-me). Use proclisis after negation (não me lembro), after many adverbs (já, também, ainda, só, sempre, talvez), question words (onde te vi?), subordinating conjunctions (que, quando, se, porque) and indefinites (alguém, ninguém, tudo). Mesoclisis with future/conditional (dir-te-ei, far-se-ia) is formal; in speech prefer other structures.
- Pronoun changes: o/a/os/as become lo/la after -r, -s, -z (comprá-lo, fá-lo, fi-lo) and no/na after nasal endings (dão-no, põem-na). Contractions: me+o = mo, te+a = ta, lhe+o = lho.
- Pretérito perfeito simples (falei) is for completed past actions; pretérito perfeito composto (tenho falado) means a repeated or continuing action up to now ("I have been speaking"), not a single past event.
- In -ar verbs, nós preterite has an accent in EP: falámos (past) vs falamos (present).
- Pretérito imperfeito: habitual/ongoing past and background; in speech it also replaces the conditional (se pudesse, ia).
- Presente do conjuntivo after wishes, emotions, doubt, impersonal expressions (é preciso que, é importante que) and conjunctions like para que, embora, antes que, até que, caso, a não ser que. Imperative negative and polite commands use conjuntivo forms (não fales, fale).
- Futuro do conjuntivo for future-reference clauses after quando, se, assim que, logo que, enquanto, como, quem, o que (quando chegares, se puderes, faz como quiseres).
- Imperfeito do conjuntivo + condicional for hypotheticals (se eu tivesse tempo, viajaria).
- Infinitivo pessoal with its own subject (para fazermos, antes de saíres, é melhor irem).
- Affirmative tu-imperative = 3rd-person singular present (fala!, come!, abre!) with irregulars (faz, diz, sê, vem, põe, tem).
- Ser vs estar vs ficar: ser for identity/inherent traits/time, estar for states and temporary location, ficar for fixed location (Onde fica a estação?) and for "becoming" (fiquei contente).
- Definite article before possessives (o meu livro, a tua casa) and, informally, before first names (o João).
- Double participles: use regular forms with ter/haver and short ones with ser/estar (tinha aceitado / foi aceite); ganho, gasto, pago are preferred with all auxiliaries.
- Por vs para; contractions do, na, pelo, àquele, etc.; gender/number agreement of adjectives and participles.
- Spelling follows the 1990 Orthographic Agreement as used in Portugal (facto, receção, ação, ótimo, contacto).

Keep replies to the length given under LEARNER LEVEL, and avoid visible internal reasoning or extended analysis."""

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "reply": {"type": "string"},
        "translation": {"type": ["string", "null"]},
        "partner_translation": {"type": ["string", "null"]},
        "mistakes": {"type": "array", "items": {
            "type": "object",
            "properties": {"original": {"type": "string"}, "corrected": {"type": "string"},
                           "explanation": {"type": "string"}},
            "required": ["original", "corrected", "explanation"],
            "additionalProperties": False}},
        "topic": {"type": "string"},
    },
    "required": ["reply", "translation", "partner_translation", "mistakes", "topic"],
    "additionalProperties": False,
}


def find_portuguese_voice():
    """Pick an installed European Portuguese macOS voice for `say` (prefers Joana)."""
    if not shutil.which("say"):
        return None
    try:
        listing = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return None
    voices = []
    for line in listing.splitlines():
        match = re.match(r"^(.+?)\s+(pt_PT)\s+#", line)
        if match:
            voices.append(match.group(1).strip())
    preferred = os.getenv("PT_VOICE")
    if preferred and preferred in voices:
        return preferred
    for name in voices:
        if "enhanced" in name.lower() or "premium" in name.lower():
            return name
    return "Joana" if "Joana" in voices else (voices[0] if voices else None)


PT_VOICE = find_portuguese_voice()


@app.get("/api/tts/status")
def tts_status():
    return jsonify({"available": bool(PT_VOICE), "voice": PT_VOICE})


@app.post("/api/tts")
def tts():
    if not PT_VOICE:
        return jsonify({"error": "No European Portuguese system voice available"}), 501
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", ""))[:5000].strip()
    if not text:
        return jsonify({"error": "No text"}), 400
    try:
        rate = max(120, min(220, int(data.get("rate", 165))))
    except (TypeError, ValueError):
        rate = 165
    with tempfile.TemporaryDirectory() as tmp:
        text_path = os.path.join(tmp, "speech.txt")
        wav_path = os.path.join(tmp, "speech.wav")
        with open(text_path, "w", encoding="utf-8") as handle:
            handle.write(text)
        try:
            subprocess.run(["say", "-v", PT_VOICE, "-r", str(rate), "--file-format=WAVE",
                            "--data-format=LEI16@22050", "-o", wav_path, "-f", text_path],
                           check=True, capture_output=True, timeout=90)
            with open(wav_path, "rb") as handle:
                audio = handle.read()
        except Exception as exc:
            return jsonify({"error": "Speech synthesis failed", "details": str(exc)}), 500
    return Response(audio, mimetype="audio/wav", headers={"Cache-Control": "no-store"})


@app.get("/")
def index():
    return render_template("index.html")

@app.get("/api/models")
def models():
    available = [{"id": k, "name": v} for k, v in MODELS.items()]
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=3) as response:
            result = json.loads(response.read().decode("utf-8"))
        for item in result.get("models", []):
            name = item.get("name", "")
            if name:
                available.append({"id": f"ollama:{name}", "name": f"Ollama · {name}"})
    except Exception:
        pass
    return jsonify({"models": available})

@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    messages = data.get("messages", [])
    model = data.get("model", "gpt-4.1")
    grammar = data.get("grammar", "balanced")
    pronunciation = data.get("pronunciation", "balanced")
    topic = data.get("topic", "Let me choose")

    last_user = next((m.get("content", "") for m in reversed(messages)
                      if m.get("role") == "user" and isinstance(m.get("content"), str)), "")
    grammar_question = grammar_module.is_grammar_question(last_user)
    prompt = (f"{SYSTEM_PROMPT}\nLearner settings: grammar strictness={grammar}; "
              f"pronunciation strictness={pronunciation}; topic={topic}."
              f"{level_instructions(data.get('level'))}"
              f"{grammar_module.reference_for(last_user)}")

    if model.startswith("ollama:"):
        ollama_model = model.removeprefix("ollama:")
        ollama_messages = [{"role": "system", "content": prompt}] + messages[-20:]
        response_format = RESPONSE_SCHEMA
        payload = {"model": ollama_model, "messages": ollama_messages, "stream": False,
                   "format": response_format, "think": False,
                   "options": {"num_predict": 900 if grammar_question else 500, "num_ctx": 8192,
                               "temperature": 0.3 if grammar_question else 1.2}}
        req = urllib.request.Request(
            "http://127.0.0.1:11434/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"content-type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as response:
                result = json.loads(response.read().decode("utf-8"))
            text = result.get("message", {}).get("content", "")
            return jsonify(postprocess(normalize_response(text, topic), last_user))
        except urllib.error.URLError as exc:
            return jsonify({"error": "O Ollama não está disponível", "details": str(exc.reason)}), 502
        except Exception as exc:
            return jsonify({"error": "Could not reach Ollama", "details": str(exc)}), 502

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return jsonify({
            "reply": "Olá! Tudo bem? A conversa está pronta — adiciona a tua chave da OpenAI para começar.",
            "correction": "Dica: executa a aplicação com OPENAI_API_KEY definida.",
            "topic": topic if topic != "Let me choose" else "Primeiro encontro",
            "demo": True,
        })

    payload = {
        "model": model,
        "messages": [{"role": "system", "content": prompt}] + messages[-20:],
        "max_tokens": 1200 if grammar_question else 500,
        "temperature": 0.3 if grammar_question else 1.5,
        "response_format": {"type": "json_schema",
                            "json_schema": {"name": "partner_reply", "strict": True,
                                            "schema": RESPONSE_SCHEMA}},
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "content-type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60, context=SSL_CONTEXT) as response:
            result = json.loads(response.read().decode("utf-8"))
        text = (result.get("choices") or [{}])[0].get("message", {}).get("content") or ""
        return jsonify(postprocess(normalize_response(text, topic), last_user))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            details = json.loads(body)["error"]["message"]
        except Exception:
            details = body[:300]
        return jsonify({"error": f"OpenAI API error ({exc.code})", "details": details}), 502
    except Exception as exc:
        return jsonify({"error": "Could not reach OpenAI", "details": str(exc)}), 502


WORD_SCHEMA = {
    "type": "object",
    "properties": {
        "translation": {"type": "string"},
        "base_form": {"type": ["string", "null"]},
        "note": {"type": ["string", "null"]},
    },
    "required": ["translation", "base_form", "note"],
    "additionalProperties": False,
}

WORD_PROMPT = """You help a learner of European Portuguese understand one word in a sentence.
Give the English meaning of the word as it is used in this sentence, in a few words.
In `base_form`, give the dictionary form if it differs (the infinitive for a verb, the masculine singular for an adjective or noun), otherwise null.
In `note`, give a very short grammatical note when useful (e.g. "pretérito perfeito, eu" or "contraction of em + o"), otherwise null.
Reply only with JSON: {"translation": "...", "base_form": "..." or null, "note": "..." or null}"""


def _model_json(model, system, user, schema, max_tokens=150):
    """Ask the chosen model for a small JSON answer. Returns (dict, None) or (None, (message, details))."""
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    if model.startswith("ollama:"):
        url, headers = "http://127.0.0.1:11434/api/chat", {"content-type": "application/json"}
        payload = {"model": model.removeprefix("ollama:"), "messages": messages, "stream": False,
                   "format": schema, "think": False, "options": {"num_predict": max_tokens, "temperature": 0}}
        context = None
    else:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return None, ("No OpenAI key", "Start the app with OPENAI_API_KEY set.")
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}", "content-type": "application/json"}
        payload = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": 0,
                   "response_format": {"type": "json_schema",
                                       "json_schema": {"name": "answer", "strict": True, "schema": schema}}}
        context = SSL_CONTEXT
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60, context=context) as response:
            result = json.loads(response.read().decode("utf-8"))
        if model.startswith("ollama:"):
            text = result.get("message", {}).get("content", "")
        else:
            text = (result.get("choices") or [{}])[0].get("message", {}).get("content") or ""
        return json.loads(text), None
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            details = json.loads(body)["error"]["message"]
        except Exception:
            details = body[:300]
        return None, (f"API error ({exc.code})", details)
    except Exception as exc:
        return None, ("Could not get a translation", str(exc))


@app.post("/api/word")
def word():
    """Translate one word of a partner message, in the context of its sentence."""
    data = request.get_json(silent=True) or {}
    word_text = str(data.get("word", "")).strip()[:60]
    sentence = str(data.get("sentence", "")).strip()[:600]
    model = str(data.get("model", "gpt-4.1-mini"))
    if not word_text:
        return jsonify({"error": "No word given"}), 400
    answer, error = _model_json(model, WORD_PROMPT, f"Sentence: {sentence}\nWord: {word_text}", WORD_SCHEMA)
    if error:
        return jsonify({"error": error[0], "details": error[1]}), 502
    if not isinstance(answer, dict) or not str(answer.get("translation") or "").strip():
        return jsonify({"error": "Could not get a translation", "details": "The model gave no translation."}), 502
    clean = lambda v: (str(v).strip() or None) if v else None
    base = clean(answer.get("base_form"))
    if base and base.lower() == word_text.lower():
        base = None
    return jsonify({"word": word_text, "translation": str(answer["translation"]).strip(),
                    "base_form": base, "note": clean(answer.get("note"))})


def _norm(text, strip_accents=False):
    text = unicodedata.normalize("NFC", text or "").lower()
    if strip_accents:
        text = "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")
    text = re.sub(r"[“”«»\"']", "", text)
    return re.sub(r"\s+", " ", text).strip(" .,!?;:")


def format_mistakes(mistakes, last_user):
    """Keep only corrections that quote the learner's own words and actually change them."""
    if not isinstance(mistakes, list):
        return None
    lines = []
    user_plain = _norm(last_user)
    user_bare = _norm(last_user, strip_accents=True)
    for item in mistakes[:6]:
        if not isinstance(item, dict):
            continue
        original = str(item.get("original") or "").strip()
        corrected = str(item.get("corrected") or "").strip()
        explanation = str(item.get("explanation") or "").strip()
        o = _norm(original)
        if not o or not corrected or o == _norm(corrected):
            continue
        if o not in user_plain and _norm(original, strip_accents=True) not in user_bare:
            continue   # not something the learner wrote: a random tip, drop it
        line = f"«{original}» → «{corrected}»"
        if explanation:
            line += f" — {explanation}"
        lines.append(line)
    return "\n".join(lines) or None


def salvage_fields(text):
    """Recover complete string fields from JSON that was cut off mid-way."""
    fields = {}
    for key in ("reply", "translation", "partner_translation", "topic"):
        match = re.search(r'"%s"\s*:\s*"((?:[^"\\]|\\.)*)"' % key, text)
        if match:
            try:
                fields[key] = json.loads('"' + match.group(1) + '"')
            except json.JSONDecodeError:
                pass
    return fields if fields.get("reply") else None


def postprocess(result, last_user):
    """Enforce app rules that small models often ignore."""
    result["correction"] = format_mistakes(result.pop("mistakes", None), last_user)
    translation = (result.get("translation") or "").strip()
    # `translation` is for the learner's English rendered in Portuguese; small models
    # sometimes copy the reply or its English translation into it instead.
    if translation and translation in (result["reply"].strip(),
                                       (result.get("partner_translation") or "").strip()):
        result["translation"] = None
    return result


def normalize_response(text, topic="Let me choose"):
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.strip("`").strip()
        if text.lower().startswith("json"):
            text = text[4:].strip()

    parsed = None
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            try:
                parsed = json.loads(text[start:end + 1])
            except json.JSONDecodeError:
                parsed = None

    if not isinstance(parsed, dict):
        parsed = salvage_fields(text)

    if not isinstance(parsed, dict):
        return {"reply": text or "Não consegui gerar uma resposta.", "translation": None,
                "partner_translation": None, "mistakes": None,
                "topic": topic if topic != "Let me choose" else "Conversa livre"}

    def clean(value):
        if value is None:
            return None
        value = str(value).strip()
        return value or None

    return {
        "reply": clean(parsed.get("reply")) or "Não consegui gerar uma resposta.",
        "translation": clean(parsed.get("translation")),
        "partner_translation": clean(parsed.get("partner_translation")),
        "mistakes": parsed.get("mistakes"),
        "topic": clean(parsed.get("topic")) or topic,
    }

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)
