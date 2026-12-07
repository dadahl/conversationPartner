# Conversa — European Portuguese Partner

A Python/Flask and vanilla JavaScript conversation practice application.

## Run

```bash
python -m pip install -r requirements.txt
OPENAI_API_KEY=your_key python app.py
```

Open http://127.0.0.1:5001

Without an API key, the app starts in demo mode. Model selection is available in the interface and sent to the Flask `/api/chat` endpoint.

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
- Portuguese text-to-speech
- Configurable grammar and pronunciation strictness
- Optional or partner-chosen conversation topic
