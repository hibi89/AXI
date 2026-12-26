"""A fixed loopback endpoint. Model output is data, never executable source."""
import http.client
import re
import time
from dataclasses import dataclass, field

from .task import canonical, parse, require


class ModelError(RuntimeError):
    pass


def local_model(name, timeout=5):
    """Inspect only loopback metadata. Never pull a model or send a prompt here."""
    if not isinstance(name, str):
        raise ModelError("local_id_required")
    name, separator, expected = name.partition("@")
    if separator and not re.fullmatch(r"sha256:[0-9a-f]{64}", expected):
        raise ModelError("invalid_model_pin")
    if (not re.fullmatch(r"[A-Za-z0-9._/-]+(?::[A-Za-z0-9._-]+)?", name)
            or len(name) > 128 or "cloud" in name.casefold()):
        raise ModelError("local_id_required")
    target = name if ":" in name else name + ":latest"
    if len(target) > 128:
        raise ModelError("local_id_required")
    client = http.client.HTTPConnection("127.0.0.1", 11434, timeout=timeout)
    try:
        client.request("GET", "/api/tags")
        reply = client.getresponse()
        raw = reply.read(1048577)
        if reply.status != 200 or len(raw) > 1048576:
            raise ModelError("inventory_failed")
        items = parse(raw)["models"]
        require(type(items) is list and all(type(x) is dict for x in items), "inventory")
        found = [x for x in items if x.get("name") == target]
        if len(found) != 1:
            raise ModelError("local_model_missing_or_ambiguous")
        item = found[0]
        details = item["details"]
        if (item.get("model", target) != target or item.get("remote_host") or item.get("remote_model")
                or type(details) is not dict or details.get("format") != "gguf"
                or type(item.get("size")) is not int or item["size"] <= 0
                or not re.fullmatch("[0-9a-f]{64}", item.get("digest", ""))):
            raise ModelError("local_weights_unconfirmed")
        if separator and expected != "sha256:" + item["digest"]:
            raise ModelError("model_pin_mismatch")
        quant = details.get("quantization_level")
        require(isinstance(quant, str) and re.fullmatch("[A-Za-z0-9._-]{1,48}", quant), "quantization")
        return dict(name=target, digest=item["digest"], size=item["size"], quantization=quant)
    except TimeoutError as exc:
        raise ModelError("timeout") from exc
    except (OSError, http.client.HTTPException) as exc:
        raise ModelError("unavailable") from exc
    except (TypeError, KeyError, ValueError, RecursionError) as exc:
        raise ModelError("invalid_inventory") from exc
    finally:
        client.close()


def request(payload, timeout):
    client = http.client.HTTPConnection("127.0.0.1", 11434, timeout=timeout)
    try:
        client.request("POST", "/api/generate", canonical(payload).encode(),
                       {"Content-Type": "application/json"})
        reply = client.getresponse()
        raw = reply.read(1048577)
        if len(raw) > 1048576:
            raise ModelError("oversize")
        if reply.status != 200:
            if b"out of memory" in raw.lower():
                raise ModelError("oom")
            raise ModelError("http_" + str(reply.status))
        return parse(raw)
    finally:
        client.close()


@dataclass
class Ollama:
    model: str
    limit: int = 1
    timeout: float = 30
    transport: object = request
    session: object = None
    pinned: dict = field(default=None, init=False)
    history: list = field(default_factory=list, init=False)

    def __post_init__(self):
        require(re.fullmatch(r"[A-Za-z0-9._:/-]{1,128}(?:@sha256:[0-9a-f]{64})?", self.model)
                and type(self.limit) is int and 1 <= self.limit <= 8
                and 0 < self.timeout <= 300, "model configuration")

    def generate(self, prompt):
        if len(self.history) >= self.limit:
            raise ModelError("budget")
        require(len(prompt.encode()) <= 32768, "prompt budget")
        entry = {"prompt_tokens": None, "eval_tokens": None, "status": "failed"}
        start = time.monotonic()
        target = self.model
        if self.transport is request:
            current = (self.session.check(target, min(5, self.timeout)) if self.session
                       else local_model(target, min(5, self.timeout)))
            if self.pinned is not None and current != self.pinned:
                raise ModelError("model_changed")
            self.pinned = current
            target = current["name"]
            entry["weights"] = dict(current)
            entry["identity_verified"] = False
        remaining = self.timeout - (time.monotonic() - start)
        if remaining <= 0:
            raise ModelError("timeout")
        self.history.append(entry)
        try:
            response = self.transport(dict(model=target, prompt=prompt, stream=False,
                                           format="json", options=dict(seed=42, temperature=0,
                                                                       num_predict=256)), remaining if self.transport is request else self.timeout)
            if time.monotonic() - start > self.timeout:
                raise TimeoutError()
            if not isinstance(response, dict) or response.get("done") is not True or "error" in response:
                raise ModelError("incomplete")
            for src, dst in (("prompt_eval_count", "prompt_tokens"), ("eval_count", "eval_tokens")):
                if src in response:
                    count = response[src]
                    require(type(count) is int and count >= 0, "usage")
                    entry[dst] = count
            if self.transport is request:
                # The last generation in a run must be checked too.
                if response.get("model") != target:
                    raise ModelError("response_model_mismatch")
                remaining = self.timeout - (time.monotonic() - start)
                if remaining <= 0:
                    raise TimeoutError()
                current = (self.session.check(target, min(5, remaining)) if self.session
                           else local_model(target, min(5, remaining)))
                if current != self.pinned:
                    raise ModelError("model_changed")
                if time.monotonic() - start > self.timeout:
                    raise TimeoutError()
                entry["identity_verified"] = True
            if response.get("done_reason") == "length":
                raise ModelError("generation_limit")
            result = parse(response["response"])
            require(isinstance(result, dict), "model output")
            entry["status"] = "ok"
            return result
        except ModelError as exc:
            if self.session and entry.get("identity_verified") is False:
                self.session.hold = str(exc)
            raise
        except TimeoutError as exc:
            raise ModelError("timeout") from exc
        except (OSError, http.client.HTTPException) as exc:
            raise ModelError("unavailable") from exc
        except (KeyError, ValueError, TypeError, RecursionError) as exc:
            raise ModelError("malformed") from exc
        finally:
            if self.session and entry.get("identity_verified") is False and not self.session.hold:
                self.session.hold = "identity_unconfirmed"
            entry["elapsed_ms"] = round((time.monotonic() - start) * 1000, 3)


class ModelSession:
    """One identity across all arms, repeats and per-task call budgets."""
    def __init__(self, name):
        self.weights = None
        self.hold = None
        if name:
            try:
                self.weights = local_model(name)
            except ModelError as exc:
                self.hold = str(exc)

    def check(self, name, timeout):
        if self.hold:
            raise ModelError(self.hold)
        try:
            current = local_model(name, timeout)
            if current != self.weights:
                raise ModelError("model_changed")
            return current
        except ModelError as exc:
            self.hold = str(exc)
            raise

    def __call__(self, name, limit):
        return Ollama(name, limit=limit, session=self)
