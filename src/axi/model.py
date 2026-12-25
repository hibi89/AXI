"""A fixed loopback endpoint. Model output is data, never executable source."""
import http.client
import re
import time
from dataclasses import dataclass, field

from .task import canonical, parse, require


class ModelError(RuntimeError):
    pass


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
    history: list = field(default_factory=list, init=False)

    def __post_init__(self):
        require(re.fullmatch(r"[A-Za-z0-9._:/-]{1,128}", self.model)
                and type(self.limit) is int and 1 <= self.limit <= 8
                and 0 < self.timeout <= 300, "model configuration")

    def generate(self, prompt):
        if len(self.history) >= self.limit:
            raise ModelError("budget")
        require(len(prompt.encode()) <= 32768, "prompt budget")
        entry = {"prompt_tokens": None, "eval_tokens": None, "status": "failed"}
        self.history.append(entry)
        start = time.monotonic()
        try:
            response = self.transport(dict(model=self.model, prompt=prompt, stream=False,
                                           format="json", options=dict(seed=42, temperature=0,
                                                                       num_predict=256)), self.timeout)
            if time.monotonic() - start > self.timeout:
                raise TimeoutError()
            if not isinstance(response, dict) or response.get("done") is not True or "error" in response:
                raise ModelError("incomplete")
            for src, dst in (("prompt_eval_count", "prompt_tokens"), ("eval_count", "eval_tokens")):
                if src in response:
                    count = response[src]
                    require(type(count) is int and count >= 0, "usage")
                    entry[dst] = count
            result = parse(response["response"])
            require(isinstance(result, dict), "model output")
            entry["status"] = "ok"
            return result
        except TimeoutError as exc:
            raise ModelError("timeout") from exc
        except (OSError, http.client.HTTPException) as exc:
            raise ModelError("unavailable") from exc
        except (KeyError, ValueError, TypeError, RecursionError) as exc:
            raise ModelError("malformed") from exc
        finally:
            entry["elapsed_ms"] = round((time.monotonic() - start) * 1000, 3)
