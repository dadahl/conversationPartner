# Conversa — European Portuguese Partner

Conversa is a web app for practising European Portuguese, the Portuguese spoken in Portugal, by chatting with an AI partner. You type in Portuguese or English, or speak in Portuguese. The partner answers in Portuguese, keeps the conversation going and corrects your mistakes.

It runs on your own computer, with either a local model through [Ollama](https://ollama.com) or an OpenAI model.

## What it does

- **Conversation:** choose a topic, suggest your own, or let the partner decide. It calls you "tu" unless you ask for formal address.
- **Starter phrases:** open the list under the first message for 34 phrases with English translations. Click one to put it in the message box, then edit or send it.
- **Corrections:** each one shows what you wrote, the corrected version and a short reason in English. You can make corrections light, balanced or strict.
- **Help from English:** write in English and the partner shows how to say it in Portuguese, then replies. Replies also come with an English translation you can show or hide.
- **Grammar questions:** ask about a rule or a verb, for example "How do I conjugate fazer?"
- **Speech:** hear the replies aloud, and speak Portuguese instead of typing if your browser supports speech recognition.
- **Accent keyboard:** the **áç** button (Alt + K) inserts letters such as ã, ç and é.

The buttons and menus are in Portuguese.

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
python ipad.py key
python ipad.py check
```

`python ipad.py key` asks you to paste your OpenAI key and saves it in `~/Documents/openai_key.txt`, outside the repository. `python ipad.py check` sends one tiny request to test it.

To start the app, run `python ipad.py` in the `conversationPartner` folder and open http://127.0.0.1:5001 in Safari. Keep a-Shell on screen next to Safari: iPadOS pauses apps in the background, and the app stops answering. To get updates, run `lg2 pull`.

Only the OpenAI models work on the iPad, since Ollama doesn't run there. Replies are spoken with Safari's own Portuguese voice.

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

1. The browser sends your message, the conversation so far and your settings to a small Flask server (`/api/chat`).
2. The server adds instructions for the model: use European rather than Brazilian Portuguese, how to address you, and how strictly to correct you. It sends these to the model with the last 20 messages.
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
