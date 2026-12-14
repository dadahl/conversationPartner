# Conversa — European Portuguese Partner

A Python/Flask and vanilla JavaScript conversation practice application.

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

## Local Ollama models

Start Ollama and install a model:

```bash
ollama serve
ollama pull qwen3:4b
```

The application discovers downloaded Ollama models at `/api/models` and adds them to the model selector. Ollama runs locally and does not require `OPENAI_API_KEY`.

## Browser features

- Typed chat
- Speech recognition with `pt-PT` locale where supported
- Portuguese text-to-speech (see below)
- Configurable grammar and pronunciation strictness
- Optional or partner-chosen conversation topic

## Portuguese voice

- **macOS:** the server uses an installed European Portuguese system voice, such as Joana. Set `PT_VOICE` to choose another one.
- **Windows, Linux, or a Mac without that voice:** the app uses a Portuguese voice from your browser. It prefers European Portuguese (`pt-PT`), but uses another Portuguese voice if that is all the browser has, and shows a notice when it does.

On Windows, Microsoft Edge is recommended because it usually includes European Portuguese voices. Chrome usually has only a Brazilian one.
