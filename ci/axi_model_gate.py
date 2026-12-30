"""Single-threaded session guard. Never retries or approves model text."""
from dataclasses import dataclass
import subprocess


@dataclass(frozen=True)
class Proposal:
    state: str
    expression: str | None
    reason: str | None
    elapsed_ms: float | None


class Session:
    """After an infrastructure error, a fresh explicit session is required."""
    def __init__(self, infer):
        self.infer = infer
        self.failure = None
        self.attempts = 0

    def propose(self, request):
        if self.failure is not None:
            return Proposal("HOLD",None,self.failure,None)
        self.attempts += 1
        try:
            value,elapsed,_ = self.infer(request)
        except subprocess.TimeoutExpired:
            self.failure = "model_timeout"
        except UnicodeError:
            self.failure = "model_encoding"
        except OSError:
            self.failure = "model_io"
        except RuntimeError as exc:
            # Only handle the CLI adapter's explicit (exit_code, diagnostic) error.
            if not (len(exc.args)==1 and type(exc.args[0]) is tuple and len(exc.args[0])==2
                    and type(exc.args[0][0]) is int and exc.args[0][0]!=0
                    and type(exc.args[0][1]) is str):
                raise
            self.failure = "model_exit_"+str(exc.args[0][0])
        else:
            if type(value) is not str or not value.strip():
                return Proposal("HOLD",None,"invalid_candidate",elapsed)
            return Proposal("UNVERIFIED",value,None,elapsed)
        return Proposal("FAILED",None,self.failure,None)
