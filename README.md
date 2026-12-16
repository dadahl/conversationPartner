# Conversa — European Portuguese Partner

![Two traditional rabelo boats loaded with port barrels on the Douro, with the colourful houses of Porto's Ribeira behind them](docs/porto-ribeira-rabelo-boats.jpg)

<sub>Rabelo boats and the Ribeira, seen from Cais de Gaia, Porto. Photo by Jakub Hałun, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Rabelo_boats_and_Ribeira_seen_from_Cais_de_Gaia,_20250605_1623_9879.jpg); resized.</sub>

Conversa is a web app for practising European Portuguese, the Portuguese spoken in Portugal, by chatting with an AI partner. You type in Portuguese or English, or speak in Portuguese. The partner answers in Portuguese, keeps the conversation going and corrects your mistakes.

It runs on your own computer, with either a local model through [Ollama](https://ollama.com) or an OpenAI model. It can also run on an iPad or an Android phone or tablet with an OpenAI model; see [iPad (a-Shell)](#ipad-a-shell) and [Android (Termux)](#android-termux).

![The Conversa page: settings for model, level, corrections and topic on the left; a conversation about Porto on the right, with a card translating the word "cidade"](docs/screenshot.png)

<sub>Practising at level B1 with a local model (gemma3:12b). Long-pressing "cidade" in the partner's reply shows its meaning.</sub>

## What it does

- **Conversation:** choose a topic, suggest your own, or let the partner decide. It calls you "tu" unless you ask for formal address.
- **Difficulty levels:** five levels, from A1 (beginner) to C1 (advanced), set how simply or richly the partner speaks. See [Difficulty levels](#difficulty-levels).
- **Starter phrases:** open the list under the first message for 34 phrases with English translations. Click one to put it in the message box, then edit or send it.
- **Corrections:** each one shows what you wrote, the corrected version and a short reason in English. You can make corrections light, balanced or strict.
- **Help from English:** write in English and the partner shows how to say it in Portuguese, then replies. Replies also come with an English translation you can show or hide.
- **Word translation:** long-press a word in one of the partner's messages (double-click it on a computer) to see what it means in that sentence, with its base form and a short grammar note, for example *viram → saw · ver · pretérito perfeito, eles/elas*.
- **Grammar questions:** ask about a rule or a verb, for example "How do I conjugate fazer?"
- **Speech:** hear the replies aloud, and speak Portuguese instead of typing if your browser supports speech recognition. Listening stops after a short pause; tap the microphone again to stop it sooner.
- **Accent keyboard:** the **áç** button (Alt + K) inserts letters such as ã, ç and é.

The buttons and menus are in Portuguese.

## Difficulty levels

The **Nível** setting has five levels, named after the Common European Framework of Reference (CEFR) levels that language courses use. The level sets how the partner speaks: sentence length, tenses, vocabulary and how long its replies are. Grammar explanations also match the level.

| Button | Level | How the partner speaks | Reply length |
|---|---|---|---|
| A1 | Iniciante (beginner) | Very short, simple sentences in the present tense, with the most common words. Asks one simple question at a time, sometimes offering choices ("Preferes café ou chá?"). | 1–2 sentences |
| A2 | Elementar (elementary) | Short sentences about everyday life. Adds the pretérito perfeito and the near future (ir + infinitive). No subjunctive, and few idioms. | 2–3 sentences |
| B1 | Intermédio (intermediate) | Natural everyday Portuguese in connected sentences, with the imperfeito, the future, the conditional and the occasional common subjunctive. Explains less common words. | 2–4 sentences |
| B2 | Intermédio alto (upper intermediate) | Speaks as with a fluent adult: all tenses, some idioms, opinions and more abstract topics. | 3–5 sentences |
| C1 | Avançado (advanced) | Speaks as an educated native speaker would: rich vocabulary, idioms, colloquial expressions and complex structures, with follow-up questions that invite longer answers. | 3–6 sentences |

- **Default:** B1. The app remembers the level you chose, and you can change it during a conversation; the next reply uses the new level.
- **Corrections are separate:** the level doesn't change how strictly your mistakes are corrected. That's the **Correção gramatical** setting.
- **Smaller models** follow the levels less closely, so the difference between neighbouring levels may be small.

## Run

macOS or Linux:

```bash
python3 -m pip install -r requirements.txt
OPENAI_API_KEY=your_key python3 app.py
```

Windows (PowerShell):

```powershell
python -m pip install -r requirements.txt
$env:OPENAI_API_KEY = "your_key"
python app.py
```

The key is only needed for the OpenAI models; leave it out to use local Ollama models. The app reads it from the environment and does not load `.env` files.

Open http://127.0.0.1:5001

Without an API key, the OpenAI models return only a demo message. Model selection is available in the interface and sent to the Flask `/api/chat` endpoint.

### iPad (a-Shell)

Install [a-Shell](https://apps.apple.com/app/a-shell/id1473805438) from the App Store, then run these once:

```
cd ~/Documents
lg2 clone https://github.com/dadahl/conversationPartner
cd conversationPartner
pip install flask certifi
python start.py key
python start.py check
```

`python start.py key` asks you to paste your OpenAI key and saves it in `~/Documents/openai_key.txt`, outside the repository. `python start.py check` sends one tiny request to test it.

To start the app, run `python start.py` in the `conversationPartner` folder and open http://127.0.0.1:5001 in Safari. Keep a-Shell on screen next to Safari: iPadOS pauses apps in the background, and the app stops answering. To get updates, run `lg2 pull`.

Only the OpenAI models work on the iPad, since Ollama doesn't run there. Replies are spoken with Safari's own Portuguese voice.

`start.py` used to be called `ipad.py`; `python ipad.py` still works.

### Android (Termux)

Install [Termux](https://f-droid.org/packages/com.termux/) from F-Droid (the Google Play version has been out of date in the past), then run these once:

```
pkg install python git
git clone https://github.com/dadahl/conversationPartner
cd conversationPartner
pip install flask certifi
python start.py key
python start.py check
```

The key is saved in `~/Documents/openai_key.txt` in Termux's own storage, outside the repository.

To start the app:

```
cd conversationPartner
termux-wake-lock
python start.py
```

Then open http://127.0.0.1:5001 in Chrome. `termux-wake-lock` keeps Android from stopping Termux in the background, so you don't need split screen. If the app still stops answering, turn off battery optimization for Termux in Android's app settings. To get updates, run `git pull`.

- **Spoken replies** use Android's text-to-speech. For a European Portuguese voice, install the voice data for Português (Portugal) under Settings → Text-to-speech output; the menu names vary by phone maker.
- **Speech recognition** and the **word card** work in Chrome as on a computer.
- **Models:** use an OpenAI model. Termux can install Ollama, but the small models a phone can run give weak corrections.

These steps haven't been tested on an Android device yet.

**Why not on an iPhone?** The app needs two programs running at once: the server (a-Shell) and the browser. iOS pauses an app soon after it leaves the screen, and an iPhone has no Split View, so a-Shell is paused as soon as you switch to Safari and the app stops answering. On an iPad, Split View keeps both on screen; on Android, `termux-wake-lock` keeps Termux running. On an iPhone, run the app on a computer instead and open it from the phone, for example through [Tailscale](https://tailscale.com).

## Local Ollama models

Start Ollama and install a model:

```bash
ollama serve
ollama pull qwen3:4b
```

The application discovers downloaded Ollama models at `/api/models` and adds them to the model selector. Ollama runs locally and does not require `OPENAI_API_KEY`.

## Portuguese voice

- **macOS:** the server uses an installed European Portuguese system voice, such as Joana. Set `PT_VOICE` to choose another one.
- **Windows, Linux, or a Mac without that voice:** the app uses a Portuguese voice from your browser. It prefers European Portuguese (`pt-PT`), but uses another Portuguese voice if that is all the browser has, and shows a notice when it does.

On Windows, Microsoft Edge is recommended because it usually includes European Portuguese voices. Chrome usually has only a Brazilian one.

## How it works

![Diagram: the browser page sends JSON to the Flask server, which builds the model's instructions and calls OpenAI over the internet or Ollama on the same computer; the Mac voice is optional](docs/architecture.svg)

1. The browser sends your message, the conversation so far and your settings to a small Flask server (`/api/chat`).
2. The server adds instructions for the model: use European rather than Brazilian Portuguese, how to address you, how difficult to make its language, and how strictly to correct you. It sends these to the model with the last 20 messages.
3. If you ask about a verb, the server works out its forms with a rule-based conjugator and tells the model to copy them instead of guessing.
4. The model returns its reply, translations and corrections as separate fields.
5. The server drops any correction that doesn't quote something you wrote, or that doesn't change it. This removes many of the irrelevant tips that small models add.
6. The browser shows the result and reads the reply aloud.

| File | Purpose |
|---|---|
| `app.py` | Flask server, model instructions, calls to Ollama and OpenAI, Mac voice |
| `grammar.py` | Verb conjugator and grammar-question detection |
| `templates/index.html`, `static/` | The page, its styling and the browser code |

## Limitations

- The partner can make mistakes or miss yours, especially with smaller models. Don't treat it as a replacement for a teacher or a grammar book.
- It does not assess your pronunciation. Speech is turned into text before the model sees it, so the pronunciation setting has little effect.
- It is meant for use on your own computer. It runs Flask's development server in debug mode and has no login or usage limits, so don't put it on the internet as it is.

## Privacy

The app doesn't save your conversations, and reloading the page clears them. With an Ollama model running on your computer, your messages stay there; with an OpenAI model, they are sent to OpenAI. Some browsers also send audio or text to an online service for speech recognition and voices.

## License

MIT. See [LICENSE](LICENSE).

The photo of Porto at the top of this page is not covered by the MIT license: it is by Jakub Hałun and licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
