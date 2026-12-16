"""Run the conversation partner with short commands: on an iPad (a-Shell), Android (Termux) or a computer.

    python start.py          start the app at http://127.0.0.1:5001
    python start.py key      save your OpenAI key (paste it when asked)
    python start.py check    test your OpenAI key with one tiny request

The key is kept in ~/Documents/openai_key.txt, outside this folder, so it
never ends up in the repository.
"""
import json
import os
import ssl
import sys
import urllib.error
import urllib.request

KEY_FILE = os.path.expanduser(os.path.join("~", "Documents", "openai_key.txt"))


def read_key():
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if key:
        return key
    try:
        with open(KEY_FILE, encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return ""


def save_key():
    key = input("Paste your OpenAI key and press Return: ").strip().strip('"').strip("'")
    if not key.startswith("sk-"):
        print("That doesn't look like an OpenAI key (it should start with sk-). Nothing saved.")
        return
    os.makedirs(os.path.dirname(KEY_FILE), exist_ok=True)
    with open(KEY_FILE, "w", encoding="utf-8") as f:
        f.write(key + "\n")
    print(f"Saved ({len(key)} characters, starts with {key[:8]}). Now run: python start.py check")


def check_key():
    key = read_key()
    if not key:
        print("No key found. Run: python start.py key")
        return
    print(f"Testing the key that starts with {key[:8]} ({len(key)} characters)...")
    try:
        import certifi
        context = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        context = ssl.create_default_context()
    payload = {"model": "gpt-4.1-mini", "max_tokens": 5,
               "messages": [{"role": "user", "content": "Olá"}]}
    request = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30, context=context):
            pass
        print("The key works with GPT-4.1 mini. Start the app with: python start.py")
    except urllib.error.HTTPError as exc:
        try:
            message = json.loads(exc.read().decode("utf-8"))["error"]["message"]
        except Exception:
            message = ""
        print(f"OpenAI refused the request ({exc.code}): {message}")
        hints = {
            401: "The key is wrong or incomplete. Save it again with: python start.py key",
            403: "The key isn't allowed to do this. Set Chat completions to Request "
                 "and allow gpt-4.1-mini in the project.",
            429: "Usually no credit left, or the project's spending limit was reached.",
        }
        if exc.code in hints:
            print(hints[exc.code])
    except Exception as exc:
        print(f"Could not reach OpenAI: {exc}")
        print("Check the internet connection. If it mentions SSL, run: pip install certifi")


def start():
    key = read_key()
    if not key:
        print("No OpenAI key found. Run: python start.py key")
        return
    os.environ["OPENAI_API_KEY"] = key
    from app import app
    print("Open http://127.0.0.1:5001 in your browser. On an iPad, keep a-Shell on screen next to Safari.")
    app.run(host="127.0.0.1", port=5001, debug=False)


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "start"
    action = {"key": save_key, "check": check_key, "start": start}.get(command)
    if action:
        action()
    else:
        print(__doc__)
