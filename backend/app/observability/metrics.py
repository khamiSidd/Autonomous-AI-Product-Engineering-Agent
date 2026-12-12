from collections import defaultdict
from threading import Lock


class HttpMetrics:
    """Small in-process HTTP metrics collector with bounded route labels."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._request_counts: dict[tuple[str, str, int], int] = defaultdict(int)
        self._duration_totals: dict[tuple[str, str], float] = defaultdict(float)
        self._duration_counts: dict[tuple[str, str], int] = defaultdict(int)

    def record(self, method: str, route: str, status_code: int, duration_seconds: float) -> None:
        key = (method, route, status_code)
        duration_key = (method, route)
        with self._lock:
            self._request_counts[key] += 1
            self._duration_totals[duration_key] += max(0.0, duration_seconds)
            self._duration_counts[duration_key] += 1

    def render_prometheus(self) -> str:
        with self._lock:
            requests = dict(self._request_counts)
            totals = dict(self._duration_totals)
            counts = dict(self._duration_counts)

        lines = [
            "# HELP agent_http_requests_total Total HTTP requests handled by the application.",
            "# TYPE agent_http_requests_total counter",
        ]
        for (method, route, status_code), value in sorted(requests.items()):
            lines.append(
                f'agent_http_requests_total{{method="{method}",route="{route}",status="{status_code}"}} {value}'
            )

        lines.extend([
            "# HELP agent_http_request_duration_seconds_sum Total HTTP request duration in seconds.",
            "# TYPE agent_http_request_duration_seconds_sum counter",
        ])
        for (method, route), value in sorted(totals.items()):
            lines.append(
                f'agent_http_request_duration_seconds_sum{{method="{method}",route="{route}"}} {value:.6f}'
            )

        lines.extend([
            "# HELP agent_http_request_duration_seconds_count Number of timed HTTP requests.",
            "# TYPE agent_http_request_duration_seconds_count counter",
        ])
        for (method, route), value in sorted(counts.items()):
            lines.append(
                f'agent_http_request_duration_seconds_count{{method="{method}",route="{route}"}} {value}'
            )
        return "\n".join(lines) + "\n"


http_metrics = HttpMetrics()
