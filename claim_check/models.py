"""Local model settings and text adapters."""
import json
import os
import subprocess
import tempfile
import threading
from contextlib import closing
from http.client import HTTPConnection, HTTPException
from select import select

from .sources import pause

model = "claude-cli:claude-sonnet-5-6"
stop = threading.Event()
LIMIT = 75  # seconds per answer
OPTIONS = " or use an Anthropic API key or Ollama on this computer."


def ask(prompt: str) -> str:
    pause(stop)
    backend, _, name = model.partition(":")
    if backend == "anthropic":
        try:
            import anthropic
        except ImportError:
            raise RuntimeError("The anthropic package is missing. The README shows how to install it.") from None
        if not os.getenv("ANTHROPIC_API_KEY", "").strip():
            raise RuntimeError("Set ANTHROPIC_API_KEY to your Anthropic API key.")
        for wait in (5, 10, 20, 40, 60, 60, 60, None):
            pause(stop)
            try:
                answer = anthropic.Anthropic(max_retries=0).messages.create(
                    model=name, max_tokens=8000, messages=[{"role": "user", "content": prompt}])
                return "".join(b.text for b in answer.content if b.type == "text")
            except Exception as exc:
                # A new account can only send so many words a minute. Waiting here keeps Stop working.
                busy = getattr(exc, "status_code", 0) in (429, 500, 502, 503, 529) or type(exc).__name__ == "APIConnectionError"
                if not busy or not wait:
                    raise RuntimeError(f"Anthropic could not answer ({type(exc).__name__}), so check your API key, the model name and your limits.") from None
            pause(stop, wait)
    try:
        if backend == "fake":
            from tests.replay import fake
            return fake(name, prompt)
        if backend == "claude-cli":
            cmd = ["claude", "-p", "--safe-mode", "--no-session-persistence", "--model", name,
                   "--output-format", "json", "--tools", ""]
            # A file avoids losing long prompts on a Python 3.11 pipe timeout.
            with tempfile.TemporaryFile() as sent:
                sent.write(prompt.encode())
                sent.seek(0)
                with subprocess.Popen(cmd, stdin=sent, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
                    for _ in range(LIMIT * 5):
                        if stop.is_set():
                            break
                        try:
                            out, _ = proc.communicate(timeout=.2)
                        except subprocess.TimeoutExpired:
                            continue
                        response = {"is_error": True} if proc.returncode else json.loads(out)
                        if response.get("is_error"):
                            raise RuntimeError("Claude failed, so check that Claude Code is up to date and signed in" + OPTIONS)
                        return response["result"]
                    proc.kill()
                    pause(stop)
                    raise RuntimeError("The model timed out.")
        if backend == "ollama":
            # Ten abstracts need more room than Ollama gives by default. A model that repeats itself has to end.
            body = json.dumps(dict(model=name, prompt=prompt, options=dict(num_ctx=16384, num_predict=6000)))
            answer = ""
            with closing(HTTPConnection("127.0.0.1", 11434, timeout=300)) as line:
                line.request("POST", "/api/generate", body, {"Content-Type": "application/json"})
                while not select([line.sock], [], [], .2)[0]:  # It says nothing while it reads the prompt.
                    pause(stop)
                response = line.getresponse()
                if response.status != 200:
                    raise RuntimeError("Download the missing model in Ollama or choose another one." if response.status == 404
                                       else "Ollama could not run the selected model.")
                for piece in response:  # One piece of the answer per line, so a stop takes effect.
                    pause(stop)
                    answer += json.loads(piece)["response"]
            return answer
    except (ValueError, KeyError, TypeError, AttributeError):
        return ""  # Retry malformed replies.
    except (OSError, HTTPException) as exc:
        if backend == "claude-cli" and isinstance(exc, FileNotFoundError):
            raise RuntimeError("Install the missing claude program" + OPTIONS) from None
        if backend == "ollama":
            raise RuntimeError("Cannot reach Ollama, so start it on this computer.") from None
        raise RuntimeError("Could not reach the selected model.") from None
    raise RuntimeError("Unknown model.")
