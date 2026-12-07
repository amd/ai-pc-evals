# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Is the local model server set up for an agent run? Run it once before the first run on a new setup.

usage: python tools/check_server.py [--base-url URL] [--model ID] [--fill [SHARE]]
       python tools/run_eval.py ... --check-server        (the same checks before the first task)

One ``key: value`` line per check, with the fix when one fails:

    server      the server answers at the URL and its /models lists the model
    context     the window one request gets is at least 65,536 tokens (llama-server: a slot's n_ctx from /slots,
                else /props; vLLM and SGLang: max_model_len; Lemonade: its llama-server's, else its ctx_size)
    tool calls  one chat request with one tool comes back as a structured tool call, not as text
    metrics     /metrics answers with llama-server's, vLLM's or SGLang's counters (only --telemetry needs it;
                for Lemonade, the llama-server it runs)
    fill        (only with --fill) one prompt that fills SHARE of the window (default 0.9) is read in full and
                answered: catches a server that runs out of memory, crashes or cuts the prompt to a smaller window
                than it reports (Ollama's num_ctx, LM Studio's loaded length). It takes minutes.

The URL is --base-url, else $KW_LOCAL_BASE_URL (where the local agents are pointed), else the one model server
running on this PC, found as telemetry finds it (tools/local_servers.py; vLLM and SGLang also on their default
ports). The model is --model (an agent's provider/model, such as lmstudio/qwen/qwen3.8-27b, matches the server's
qwen/qwen3.8-27b), else the one model the server lists (Lemonade: the one it has loaded). A server that needs a key
gets $KW_LOCAL_API_KEY. Exit 0 when no check fails, 1 otherwise.

It installs, starts and loads nothing: a model Lemonade lists but hasn't loaded fails the check instead of being
loaded (with a small default window) by the test request.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parent))  # kwengine
import local_servers  # noqa: E402
import telemetry  # noqa: E402
from agents import trace as trace_mod  # noqa: E402

#: Below this, OpenCode stops without a word when the window fills and Hermes refuses to start a turn.
MIN_CONTEXT = 65_536
TIMEOUT_S = 10
#: The tool-call request: a thinking model may reason for a while before it calls.
CHAT_TIMEOUT_S = 300
CHAT_MAX_TOKENS = 2048
#: The OpenAI base path of each kind of server, after its host and port.
BASE_PATHS = {"lemonade": "/api/v1"}
LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1", "0.0.0.0")
#: /models' owned_by -> kind of server.
OWNERS = {"llamacpp": "llama-server", "vllm": "vllm", "sglang": "sglang", "lemonade": "lemonade"}
TOOL = {"type": "function", "function": {
    "name": "get_weather", "description": "Get the current weather in a city.",
    "parameters": {"type": "object", "properties": {"city": {"type": "string", "description": "The city"}},
                   "required": ["city"]}}}
PROMPT = "What is the weather in Paris right now? Use the get_weather tool."
#: How to fix each failing check, by kind of server.
TOOL_FIX = {"llama-server": "start llama-server with --jinja (recent builds have it on unless --no-jinja is given)",
            "vllm": "start vLLM with --enable-auto-tool-choice --tool-call-parser <the model's parser>",
            "sglang": "start SGLang with --tool-call-parser <the model's parser>",
            "lemonade": "Lemonade starts its llama-server with --jinja: check that the model can call tools"}
CONTEXT_FIX = {"llama-server": "restart llama-server with -c 65536 or more",
               "vllm": "restart vLLM with --max-model-len 65536 or more",
               "sglang": "restart SGLang with --context-length 65536 or more",
               "lemonade": "reload it with lemonade load {model} --ctx-size 65536"}
METRICS_FIX = {"llama-server": "start llama-server with --metrics", "sglang": "start SGLang with --enable-metrics",
               "vllm": telemetry.NO_METRICS["vllm"], "lemonade": "Lemonade's llama-server has no /metrics"}
#: --fill: the share of the window one request fills by default, and its time cap (reading 64K tokens can take
#: minutes on a laptop GPU).
FILL_SHARE = 0.9
FILL_TIMEOUT_S = 1800
#: Room left in the window for the reply (a thinking model reasons before it answers).
FILL_REPLY_TOKENS = 2048
#: Without a tokenizer to ask (anything but llama-server), the prompt is sized at this many characters a token;
#: the reply's usage says how many tokens it really was.
CHARS_PER_TOKEN = 4.0
#: The server read under this share of the tokens sent: it cut the prompt.
CUT_BELOW = 0.8
#: After a dropped request, how long to wait before asking whether the server is still up.
CRASH_WAIT_S = 5
OOM = re.compile(r"out of (device )?memory|failed to allocate|\boom\b|insufficient memory|ErrorOutOfDeviceMemory|"
                 r"(cuda|hip)Malloc", re.I)
TOO_LONG = re.compile(r"exceed|too long|context (length|size|window)|n_ctx", re.I)
WINDOW_FIX = {"llama-server": "restart llama-server with a smaller -c, or use a smaller quant or model",
              "vllm": "lower --max-model-len or --gpu-memory-utilization, or use a smaller model",
              "sglang": "lower --context-length or --mem-fraction-static, or use a smaller model",
              "lemonade": "reload it with a smaller --ctx-size, or use a smaller model"}
#: When the server's kind is unknown: every server's fix.
ANY = "llama-server: {}; vLLM: {}; SGLang: {}"


@dataclass
class Check:
    key: str
    status: str  # "ok", "FAIL", or "note" (printed, not a failure: not checked, unknown, not needed)
    text: str
    window: Optional[int] = None  # the context check's window, in tokens, when the server reports it

    @property
    def value(self) -> str:
        return f"ok ({self.text})" if self.status == "ok" else (
            f"FAIL: {self.text}" if self.status == "FAIL" else self.text)

    def line(self) -> str:
        """``key: value``, values aligned as run_eval.py prints its lines."""
        return f"{(self.key + ':').ljust(11)} {self.value}"


def _fix(table: Dict[str, str], kind: Optional[str], **fill: str) -> str:
    if kind in table:
        return table[kind].format(**fill)
    return ANY.format(table["llama-server"], table["vllm"], table["sglang"])


def is_local(url: str) -> bool:
    return (urllib.parse.urlsplit(url).hostname or "") in LOCAL_HOSTS


def root(url: str) -> str:
    """http://host:port of a base URL."""
    parts = urllib.parse.urlsplit(url)
    return f"{parts.scheme}://{parts.netloc.rpartition('@')[2]}"  # never a user name or password


def request(url: str, body: Optional[Dict[str, Any]] = None, key: Optional[str] = None,
            timeout: float = TIMEOUT_S) -> Tuple[Optional[int], str]:
    """HTTP status and body of a GET (or a JSON POST), or (None, why) when nothing answered. A server on this PC is
    asked directly, never through a proxy that HTTP_PROXY names."""
    headers = {"Content-Type": "application/json"} if body is not None else {}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    handlers = [urllib.request.ProxyHandler({})] if is_local(url) else []
    try:  # Request() itself rejects a URL with no scheme: the same one-line failure, not a traceback
        req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None, headers)
        with urllib.request.build_opener(*handlers).open(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")
    except (OSError, ValueError) as e:  # refused, timed out, a malformed URL
        return None, str(getattr(e, "reason", None) or e)


def get_json(url: str, key: Optional[str] = None) -> Any:
    status, text = request(url, key=key)
    try:
        return json.loads(text) if status == 200 else None
    except ValueError:  # an HTML page (Lemonade's app answers paths it doesn't serve)
        return None


def find_base_url(servers: Optional[List[Dict[str, Any]]] = None) -> Tuple[Optional[str], str]:
    """The OpenAI base URL of the one model server running on this PC, and where it came from (or why there is none).
    A llama-server started with --embeddings serves an embedding model, and one in Lemonade's install is Lemonade's
    own: neither is the server an agent talks to."""
    servers = local_servers.list_servers() if servers is None else servers
    servers = [s for s in servers if not s.get("embeddings") and s.get("port")]
    if any(s["kind"] == "lemonade" for s in servers):
        servers = [s for s in servers if not (s["kind"] == "llama-server" and "lemonade" in (s.get("path") or "").lower())]
    found = list({s["port"]: s for s in reversed(servers)}.values())[::-1]  # one per port: Ollama's app and server
    if not found:
        found = [s for s, _ in telemetry.probe()]  # vLLM or SGLang in Docker Desktop, or psutil missing
    if len(found) == 1:
        s = found[0]
        return f"http://127.0.0.1:{s['port']}{BASE_PATHS.get(s['kind'], '/v1')}", f"the {s['kind']} running here"
    if not found:
        return None, "no model server is running on this PC: start one, or pass --base-url (or set KW_LOCAL_BASE_URL)"
    return None, (f"several model servers are running ({', '.join(local_servers.label(s) for s in found)}): "
                  "pass --base-url (or set KW_LOCAL_BASE_URL) to say which one the agent uses")


def match_model(wanted: str, ids: List[str]) -> Optional[str]:
    """The listed id that is ``wanted``, or that ``wanted`` ends with after a slash (an agent's provider/model)."""
    if wanted in ids:
        return wanted
    tails = [i for i in ids if wanted.endswith("/" + i)]
    return max(tails, key=len) if tails else None


def slot_window(base_root: str) -> Tuple[Optional[int], Optional[int]]:
    """A llama-server slot's n_ctx (/slots, else /props) and its number of slots."""
    slots = get_json(base_root + "/slots")
    props = get_json(base_root + "/props")
    total = props.get("total_slots") if isinstance(props, dict) else None
    if isinstance(slots, list) and slots and isinstance(slots[0], dict) and slots[0].get("n_ctx"):
        return int(slots[0]["n_ctx"]), total or len(slots)
    gen = (props or {}).get("default_generation_settings") if isinstance(props, dict) else None
    n = gen.get("n_ctx") if isinstance(gen, dict) else None
    return (int(n) if n else None), total


def check_context(kind: Optional[str], base: str, model: str, entry: Dict[str, Any],
                  loaded: Optional[Dict[str, Any]]) -> Check:
    n, where, slots = entry.get("max_model_len"), "max_model_len", None
    if not n and loaded:  # Lemonade: its llama-server's slot, else what it was loaded with
        backend = loaded.get("backend_url")
        n, slots = slot_window(root(backend)) if backend else (None, None)
        where = "its llama-server's slot n_ctx"
        if not n:
            n, where = (loaded.get("recipe_options") or {}).get("ctx_size"), "its ctx_size"
    if not n and kind in (None, "llama-server"):
        n, slots = slot_window(root(base))
        where = "slot n_ctx"
    if not n:
        return Check("context", "note", f"unknown: {shown(base)} doesn't report its window (only llama-server, vLLM, SGLang "
                                        f"and Lemonade are read): make sure it is {MIN_CONTEXT:,} tokens or more")
    n = int(n)
    if n >= MIN_CONTEXT:
        return Check("context", "ok", f"{n:,} tokens, {where}", window=n)
    shared = (f"; it has {slots} slots, and without --kv-unified each gets its share of -c"
              if slots and slots > 1 and kind != "lemonade" else "")
    return Check("context", "FAIL", f"{n:,} tokens ({where}), under {MIN_CONTEXT:,}: OpenCode stops without a word "
                                    f"when it fills and Hermes won't start; {_fix(CONTEXT_FIX, kind, model=model)}{shared}",
                 window=n)


def check_tool_call(kind: Optional[str], base: str, model: str, key: Optional[str]) -> Check:
    body = {"model": model, "messages": [{"role": "user", "content": PROMPT}], "tools": [TOOL],
            "max_tokens": CHAT_MAX_TOKENS}
    status, text = request(base + "/chat/completions", body, key, timeout=CHAT_TIMEOUT_S)
    fix = _fix(TOOL_FIX, kind)
    if status is None:
        return Check("tool calls", "FAIL", f"no reply to a chat request in {CHAT_TIMEOUT_S} s ({text})")
    if status != 200:
        return Check("tool calls", "FAIL", f"the server refused a request with a tool (HTTP {status}: "
                                           f"{' '.join(text.split())[:200]}): {fix}")
    try:
        choice = json.loads(text)["choices"][0]
        message = choice.get("message") or {}
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        return Check("tool calls", "FAIL", f"the reply isn't an OpenAI chat completion: {' '.join(text.split())[:200]}")
    calls = message.get("tool_calls") or []
    if calls:
        fn = (calls[0] or {}).get("function") or {}
        try:
            args = json.loads(fn.get("arguments") or "{}")
        except ValueError:
            return Check("tool calls", "FAIL", f"{fn.get('name')} was called with arguments that aren't JSON: "
                                               f"{str(fn.get('arguments'))[:120]}")
        return Check("tool calls", "ok", f"{fn.get('name')}({json.dumps(args, ensure_ascii=False)})")
    content = message.get("content") or ""
    if trace_mod.MARKUP.search(content) or trace_mod.BARE_CALL.search(content):
        return Check("tool calls", "FAIL", f"the model wrote the call as text, which the server didn't turn into a "
                                           f"tool call: {fix}")
    if choice.get("finish_reason") == "length":
        return Check("tool calls", "FAIL", f"the reply reached its {CHAT_MAX_TOKENS}-token limit without calling "
                                           "the tool (still thinking?): run the check again, or try another model")
    return Check("tool calls", "FAIL", f"the model answered in text instead of calling the tool: {fix}, or use a "
                                       "model that can call tools")


def check_metrics(kind: Optional[str], base: str, loaded: Optional[Dict[str, Any]], needed: bool) -> Check:
    why = "only --telemetry needs it"
    if not is_local(base):
        return Check("metrics", "note", f"not checked: --telemetry measures only a model server on this PC ({why})")
    where = [root(base)] + ([root(loaded["backend_url"])] if loaded and loaded.get("backend_url") else [])
    for i, at in enumerate(where):
        status, text = request(at + "/metrics")
        found = telemetry.metrics_kind(text) if status == 200 else None
        if found:
            return Check("metrics", "ok", f"{found} counters at {at}/metrics" + (", Lemonade's llama-server" if i else ""))
    fix = _fix(METRICS_FIX, kind)
    if needed:
        return Check("metrics", "FAIL", f"no llama-server, vLLM or SGLang counters at {root(base)}/metrics: {fix} ({why})")
    return Check("metrics", "note", f"none at {root(base)}/metrics ({why}: {fix})")


def count_tokens(base_root: str, text: str) -> Optional[int]:
    """How many tokens llama-server's tokenizer makes of *text* (POST /tokenize), or None where there's no such
    endpoint."""
    status, body = request(base_root + "/tokenize", {"content": text})
    try:
        return len(json.loads(body)["tokens"]) if status == 200 else None
    except (ValueError, KeyError, TypeError):
        return None


def prompt_tokens(base: str, model: str, key: Optional[str], text: str) -> Optional[int]:
    """How many prompt tokens the server counts for *text* as one chat message (its reply's usage), asking for a
    one-token answer; None when it doesn't say. Works on any OpenAI-compatible server."""
    body = {"model": model, "messages": [{"role": "user", "content": text}], "max_tokens": 1}
    status, out = request(base + "/chat/completions", body, key, timeout=CHAT_TIMEOUT_S)
    try:
        return int(json.loads(out)["usage"]["prompt_tokens"]) if status == 200 else None
    except (ValueError, KeyError, TypeError):
        return None


def fill_prompt(tokens: int, tokenize: Callable[[str], Optional[int]],
                count: Callable[[str], Optional[int]]) -> Tuple[str, str, str]:
    """A prompt of about *tokens* tokens, the code word in it, and how it was sized. The prompt is the code word,
    numbered log lines (all the same width, so each takes about as many tokens), then the question about the code
    word. Sized by *tokenize* (llama-server's tokenizer: exact, the whole prompt checked), else by *count* (the
    server's own count of two short prompts: tokens per line), else at CHARS_PER_TOKEN."""
    code = "fill-" + secrets.token_hex(4)
    head = f"The code word is {code}. Remember it.\n\n"
    tail = ("\n\nThat is the end of the log. What was the code word given at the very start? "
            "Reply with the code word only.")

    def build(n: int) -> str:
        return head + "".join(f"Line {i:06d}: station {i % 97:02d} logged {i * 37 % 1000:03d} units at "
                              f"{i % 24:02d}:{i * 7 % 60:02d}.\n" for i in range(n)) + tail

    # Short calibration prompts (about 700 tokens), so an app that cuts long prompts still counts them in full.
    short, longer = build(1), build(41)
    for how, measure in (("its tokenizer", tokenize), ("its token count", count)):
        a, b = measure(short), measure(longer)
        if a and b and b > a:
            per_line, base_tokens = (b - a) / 40, a - (b - a) / 40
            break
    else:
        how, per_line, base_tokens = "characters", len(build(2)) - len(build(1)), len(build(0))
        per_line, base_tokens = per_line / CHARS_PER_TOKEN, base_tokens / CHARS_PER_TOKEN
    n = max(int((tokens - base_tokens) / per_line), 1)
    prompt = build(n)
    if how == "its tokenizer":
        over = (tokenize(prompt) or 0) - tokens
        if over > 0:  # the line estimate ran over: take off as many lines as it overshot
            prompt = build(max(n - int(over / per_line) - 1, 1))
    return prompt, code, how


def check_fill(kind: Optional[str], base: str, model: str, key: Optional[str], window: Optional[int],
               share: float, loaded: Optional[Dict[str, Any]] = None) -> Check:
    """One request that fills *share* of the window: the server must read all of it and answer. A server that
    doesn't report its window (Ollama, LM Studio) is filled to *share* of 65,536, the least an agent needs."""
    assumed = "" if window else f" (its window is unknown: sized for {MIN_CONTEXT:,})"
    window = window or MIN_CONTEXT
    tokenizer = root(loaded["backend_url"]) if loaded and loaded.get("backend_url") else (
        root(base) if kind in (None, "llama-server") else None)
    sent = min(int(window * share), window - FILL_REPLY_TOKENS)
    prompt, code, how = fill_prompt(sent, lambda t: count_tokens(tokenizer, t) if tokenizer else None,
                                    lambda t: prompt_tokens(base, model, key, t))
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": FILL_REPLY_TOKENS,
            "temperature": 0}
    start = time.monotonic()
    status, text = request(base + "/chat/completions", body, key, timeout=FILL_TIMEOUT_S)
    secs = time.monotonic() - start
    fix = _fix(WINDOW_FIX, kind)
    what = f"a {sent:,}-token prompt{assumed}" + (" (sized by characters: the server gives no token count)"
                                                 if how == "characters" else "")
    if status is None:
        time.sleep(CRASH_WAIT_S)  # a server that is going down can still answer for a moment
        alive, _ = request(base + "/models", key=key)
        if alive is None:
            return Check("fill", "FAIL", f"the server stopped answering during {what}: it most likely ran out of "
                                         f"memory and crashed; {fix}")
        if "timed out" in text.lower():
            return Check("fill", "FAIL", f"no reply to {what} in {FILL_TIMEOUT_S} s: too slow to read a full window")
        return Check("fill", "FAIL", f"the connection broke during {what} ({text}); the server is still up")
    said = " ".join(text.split())[:200]
    if status != 200:
        if OOM.search(text):
            return Check("fill", "FAIL", f"out of memory on {what} (HTTP {status}: {said}): {fix}")
        if TOO_LONG.search(text):
            why = (f"its window is smaller than the {MIN_CONTEXT:,} tokens an agent needs (Ollama: num_ctx; LM Studio: "
                   "the context length it loaded the model with)" if assumed else
                   f"its real window is smaller than the {window:,} tokens it reports")
            return Check("fill", "FAIL", f"the server refused {what} (HTTP {status}: {said}): {why}")
        return Check("fill", "FAIL", f"the server refused {what} (HTTP {status}: {said})")
    try:
        reply = json.loads(text)
        choice = reply["choices"][0]
        content = str((choice.get("message") or {}).get("content") or "")
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        return Check("fill", "FAIL", f"the reply to {what} isn't an OpenAI chat completion: {said}")
    read = (reply.get("usage") or {}).get("prompt_tokens")
    if read and read < sent * CUT_BELOW:
        return Check("fill", "FAIL", f"the server read only {read:,} of the about {sent:,} tokens sent{assumed}: it "
                                     "cut the prompt to a smaller window (Ollama: num_ctx; LM Studio: the context "
                                     "length it loaded the model with)")
    took = f"{read or sent:,} tokens read in {secs:.0f} s" + (f" ({read / secs:,.0f} tokens/s)" if read and secs else "")
    if code in content:
        return Check("fill", "ok", f"{took}, and the answer recalled a word from the start")
    if not read:
        return Check("fill", "FAIL", f"the answer to {what} didn't recall the word from its start, and the server "
                                     "didn't say how many tokens it read: the prompt may have been cut")
    if choice.get("finish_reason") == "length":
        return Check("fill", "note", f"{took}, but the answer reached its {FILL_REPLY_TOKENS}-token limit before "
                                     "naming the word (still thinking?)")
    return Check("fill", "note", f"{took}, but the model didn't recall the word from the start: the server read it "
                                 "all, so it's the model's long-context recall, not the server")


def lemonade_loaded(base: str, model: str, key: Optional[str] = None
                   ) -> Tuple[Optional[Dict[str, Any]], List[str], List[Dict[str, Any]]]:
    """Lemonade's entry for ``model`` among its loaded models (None when it isn't loaded), every loaded name, and
    every loaded entry."""
    health = get_json(base + "/health", key) or get_json(root(base) + "/api/v1/health", key) or {}
    entries = [e for e in health.get("all_models_loaded") or [] if isinstance(e, dict)] if isinstance(health, dict) else []
    names = [e.get("model_name") for e in entries if e.get("model_name")]
    return next((e for e in entries if e.get("model_name") == model), None), names, entries


def shown(url: str) -> str:
    """*url* as printed: a user name, password or query (a token some proxies take there) left out."""
    parts = urllib.parse.urlsplit(url)
    host = parts.netloc.rpartition("@")[2]
    return urllib.parse.urlunsplit((parts.scheme, host, parts.path, "", "")) + ("?…" if parts.query else "")


def scrubber(key: Optional[str]) -> Callable[[str], str]:
    """What every printed line goes through: the run's secrets scrubbed as result.json is (kwengine's Scrubber), and
    the server's key itself, however short."""
    from kwengine import _support as ft  # noqa: PLC0415

    scrub = ft.Scrubber.from_environment(extra=[key] if key else [])

    def clean(text: str) -> str:
        text = scrub.scrub(text)
        return text.replace(key, "[REDACTED:key]") if key and len(key) >= 4 else text
    return clean


#: Lemonade's loaded models that aren't the chat model an agent uses (GAIA loads an embedding model beside it).
NOT_CHAT = ("embedding", "reranking", "audio", "image", "tts", "transcription")


def _chat_models(entries: List[Dict[str, Any]]) -> List[str]:
    return [e["model_name"] for e in entries if e.get("model_name") and str(e.get("type") or "llm") not in NOT_CHAT
            and not any(w in str(e["model_name"]).lower() for w in ("embed", "rerank"))]


def run_checks(base_url: Optional[str] = None, model: Optional[str] = None, key: Optional[str] = None,
               need_metrics: bool = True, model_is_label: bool = False,
               report: Optional[Callable[[Check], None]] = None, context_only: bool = False,
               fill: Optional[float] = None) -> List[Check]:
    """Every check, in order; a check that can't run once an earlier one failed is a note. Each line is scrubbed of
    secrets, and *report* gets each check as soon as it is made (the tool-call request can take minutes). With
    *model_is_label* (a manual agent's --model names the leg, as an app shows it), a *model* the server doesn't list
    falls back to the one model it serves. With *context_only*, it stops after the context check: no request to
    the model, so it takes a second (run_eval.py's window warning). With *fill* (a share of the window), it ends with
    one request that fills that much of the window."""
    key = key if key is not None else os.environ.get("KW_LOCAL_API_KEY")
    clean, out = scrubber(key), []
    for c in _checks(base_url, model, key, need_metrics, model_is_label, context_only, fill):
        c.text = clean(c.text)
        out.append(c)
        if report:
            report(c)
    return out


def _checks(base_url: Optional[str], model: Optional[str], key: Optional[str], need_metrics: bool,
            model_is_label: bool, context_only: bool = False, fill: Optional[float] = None) -> Iterator[Check]:
    where = "--base-url" if base_url else ""
    if not base_url and os.environ.get("KW_LOCAL_BASE_URL"):
        base_url, where = os.environ["KW_LOCAL_BASE_URL"], "KW_LOCAL_BASE_URL"
    if not base_url:
        base_url, where = find_base_url()
        if not base_url:
            yield Check("server", "FAIL", where)
            return
    base = base_url.rstrip("/")
    at = shown(base)
    later = ["context", "tool calls", "metrics"] + (["fill"] if fill else [])
    skipped = [Check(k, "note", "not checked") for k in later]
    status, text = request(base + "/models", key=key)
    if status is None:
        yield Check("server", "FAIL", f"nothing answers at {at} ({where}: {text}): start the model server, or "
                                      "point --base-url (KW_LOCAL_BASE_URL) at it")
        yield from skipped
        return
    if status in (401, 403):
        yield Check("server", "FAIL", f"{at} refused the request (HTTP {status}): set KW_LOCAL_API_KEY to its key")
        yield from skipped
        return
    try:
        data = json.loads(text)["data"] if status == 200 else None
        entries = {str(d["id"]): d for d in data}
    except (ValueError, KeyError, TypeError):
        entries = None
    if not entries:
        yield Check("server", "FAIL", f"{at}/models answered HTTP {status} with no model list: is {at} the "
                                      "server's OpenAI base URL (most end in /v1; Lemonade's is /api/v1)?")
        yield from skipped
        return
    kinds = {OWNERS.get(str(d.get("owned_by"))) for d in entries.values()} - {None}
    kind = kinds.pop() if len(kinds) == 1 else None
    if kind is None and is_local(base):  # LM Studio, Ollama: their owned_by doesn't say
        port = urllib.parse.urlsplit(base).port
        kind = next((s["kind"] for s in local_servers.list_servers() if s.get("port") == port), None)
    ids = list(entries)
    loaded_names = _chat_models(lemonade_loaded(base, "", key)[2]) if kind == "lemonade" else []
    shown_ids = ", ".join(ids[:8]) + (f" and {len(ids) - 8} more" if len(ids) > 8 else "")
    chosen = match_model(model, ids) if model else None
    label = ""
    if model and not chosen and not model_is_label:
        yield Check("server", "FAIL", f"{at} doesn't list the model {model}; it lists {shown_ids}: pass the id it "
                                      "lists")
        yield from skipped
        return
    if not chosen:
        if len(ids) == 1 or len(loaded_names) == 1:  # Lemonade lists every model it has downloaded
            chosen = ids[0] if len(ids) == 1 else loaded_names[0]
            label = f" (--model {model} is the leg's label, not an id it lists)" if model else ""
        else:
            fix = (f"none of them {model} (the leg's label): check the id the app uses with python "
                   "tools/check_server.py --model <id>" if model else "pass --model to say which one the agent uses")
            yield Check("server", "FAIL", f"{at} lists {len(ids)} models ({shown_ids}): {fix}")
            yield from skipped
            return
    loaded = None
    if kind == "lemonade":
        loaded, loaded_names, _ = lemonade_loaded(base, chosen, key)
        if not loaded:
            now = ", ".join(loaded_names) or "none"
            yield Check("server", "FAIL", f"Lemonade at {at} has {chosen} but hasn't loaded it (loaded: {now}); "
                                          f"this check loads nothing: lemonade load {chosen} --ctx-size 65536")
            yield from skipped
            return
    yield Check("server", "ok", f"{at}, {kind or 'an OpenAI-compatible server'}, model {chosen}{label}")
    context = check_context(kind, base, chosen, entries[chosen], loaded)
    yield context
    if context_only:
        return
    yield check_tool_call(kind, base, chosen, key)
    yield check_metrics(kind, base, loaded, need_metrics)
    if fill:
        yield check_fill(kind, base, chosen, key, context.window, fill, loaded)


def failed(checks: List[Check]) -> List[Check]:
    return [c for c in checks if c.status == "FAIL"]


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base-url", help="the server's OpenAI base URL, e.g. http://127.0.0.1:8080/v1 (default: "
                                       "$KW_LOCAL_BASE_URL, else the one model server running here)")
    ap.add_argument("--model", help="the model id the agent asks for (default: the one model the server lists)")
    ap.add_argument("--fill", nargs="?", type=float, const=FILL_SHARE, metavar="SHARE",
                    help=f"also send one prompt that fills SHARE of the window (default {FILL_SHARE}) and check it is "
                         "read in full and answered: catches running out of memory and prompts cut short (minutes)")
    args = ap.parse_args(argv)
    if args.fill is not None and not 0 < args.fill <= 1:
        ap.error("--fill takes a share of the window between 0 and 1, e.g. 0.9")
    sys.stdout.reconfigure(encoding="utf-8")
    checks = run_checks(args.base_url, args.model, report=lambda c: print(c.line(), flush=True), fill=args.fill)
    bad = failed(checks)
    print(f"{'result:'.ljust(11)} " + (f"{len(bad)} check(s) failed" if bad else "ready for a run"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
