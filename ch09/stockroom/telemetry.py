"""A small, dependency-free stand-in for the OpenTelemetry SDK.

Every record is one JSON line with a "signal" field (span, log, metric).
Field names follow OpenTelemetry's data model (trace_id, span_id,
parent_span_id, severity_text, attributes) so the files can be read the
same way an OTLP export would be. Production StockRoom uses
opentelemetry-sdk; this module exists so the chapter's scripts run offline.
"""
import contextlib, contextvars, json, os, threading, time

_current = contextvars.ContextVar("span", default=None)
_lock = threading.Lock()


class Telemetry:
    def __init__(self, path, service, clock=time.time):
        self.path, self.service, self.clock = path, service, clock

    def _emit(self, record):
        record["service"] = self.service
        with _lock, open(self.path, "a") as f:
            f.write(json.dumps(record, sort_keys=True) + "\n")

    @contextlib.contextmanager
    def span(self, name, **attributes):
        parent = _current.get()
        ctx = {"trace_id": parent["trace_id"] if parent else os.urandom(16).hex(),
               "span_id": os.urandom(8).hex()}
        token = _current.set(ctx)
        start, status, error = self.clock(), "OK", None
        try:
            yield ctx
        except Exception as exc:
            status, error = "ERROR", f"{type(exc).__name__}: {exc}"
            raise
        finally:
            _current.reset(token)
            self._emit({"signal": "span", "name": name, **ctx,
                        "parent_span_id": parent["span_id"] if parent else None,
                        "start": round(start, 3), "end": round(self.clock(), 3),
                        "status": status, "error": error, "attributes": attributes})

    def log(self, severity, body, **attributes):
        ctx = _current.get() or {}
        self._emit({"signal": "log", "time": round(self.clock(), 3),
                    "severity_text": severity, "body": body,
                    "trace_id": ctx.get("trace_id"), "span_id": ctx.get("span_id"),
                    "attributes": attributes})

    def count(self, name, value=1, **attributes):
        self._emit({"signal": "metric", "name": name, "kind": "counter",
                    "time": round(self.clock(), 3), "value": value,
                    "attributes": attributes})


def read(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]
