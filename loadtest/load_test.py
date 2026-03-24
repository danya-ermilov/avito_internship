from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import random
import statistics
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib import error, request

UTC = dt.timezone.utc


def now_iso() -> str:
    return dt.datetime.now(UTC).isoformat()


def join_url(base_url: str, path: str) -> str:
    return base_url.rstrip("/") + path


def http_json(method: str, url: str, payload: dict[str, Any] | None = None,
              headers: dict[str, str] | None = None, timeout: float = 10.0) -> tuple[int, dict[str, Any] | str]:
    data = None
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    req = request.Request(url, data=data, headers=req_headers, method=method.upper())

    try:
        with request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            if not raw:
                return resp.status, {}
            try:
                return resp.status, json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                return resp.status, raw.decode("utf-8", errors="replace")
    except error.HTTPError as exc:
        raw = exc.read()
        body = raw.decode("utf-8", errors="replace") if raw else ""
        try:
            return exc.code, json.loads(body) if body else {}
        except json.JSONDecodeError:
            return exc.code, body
    except Exception as exc:
        return 0, {"error": str(exc)}


def login(base_url: str, role: str) -> str:
    status, body = http_json("POST", join_url(base_url, "/dummyLogin"), {"role": role})
    if status != 200:
        raise RuntimeError(f"/dummyLogin failed for role={role}: {status} {body}")
    if not isinstance(body, dict) or "token" not in body:
        raise RuntimeError(f"Unexpected /dummyLogin payload: {body}")
    return body["token"]


def create_room_and_schedule(base_url: str, admin_token: str) -> str:
    room_name = f"LoadTest-{int(time.time())}-{random.randint(1000, 9999)}"
    status, body = http_json(
        "POST",
        join_url(base_url, "/rooms/create"),
        {"name": room_name, "description": "load test room", "capacity": 8},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    if status not in (200, 201):
        raise RuntimeError(f"/rooms/create failed: {status} {body}")
    room_id = body["room"]["id"]

    status, body = http_json(
        "POST",
        join_url(base_url, f"/rooms/{room_id}/schedule/create"),
        {
            "roomId": room_id,
            "daysOfWeek": [1, 2, 3, 4, 5, 6, 7],
            "startTime": "09:00",
            "endTime": "18:00",
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    if status not in (200, 201):
        raise RuntimeError(f"/rooms/{{roomId}}/schedule/create failed: {status} {body}")
    return room_id


def get_slots(base_url: str, token: str, room_id: str, date_: dt.date) -> tuple[int, dict[str, Any] | str]:
    return http_json(
        "GET",
        join_url(base_url, f"/rooms/{room_id}/slots/list?date={date_.isoformat()}"),
        headers={"Authorization": f"Bearer {token}"},
    )


def get_rooms(base_url: str, token: str) -> tuple[int, dict[str, Any] | str]:
    return http_json(
        "GET",
        join_url(base_url, "/rooms/list"),
        headers={"Authorization": f"Bearer {token}"},
    )


@dataclass
class Metrics:
    total: int = 0
    ok: int = 0
    errors: int = 0
    latencies_ms: list[float] | None = None
    statuses: Counter | None = None
    errors_by_type: Counter | None = None
    lock: threading.Lock | None = None

    def __post_init__(self) -> None:
        self.latencies_ms = []
        self.statuses = Counter()
        self.errors_by_type = Counter()
        self.lock = threading.Lock()

    def add(self, status: int, latency_ms: float, error_key: str | None = None) -> None:
        with self.lock:
            self.total += 1
            self.latencies_ms.append(latency_ms)
            self.statuses[status] += 1
            if 200 <= status < 300:
                self.ok += 1
            else:
                self.errors += 1
                if error_key:
                    self.errors_by_type[error_key] += 1

    def summary(self) -> dict[str, Any]:
        lat = sorted(self.latencies_ms)
        if not lat:
            return {}
        def percentile(p: float) -> float:
            if len(lat) == 1:
                return lat[0]
            k = (len(lat) - 1) * (p / 100.0)
            f = math.floor(k)
            c = math.ceil(k)
            if f == c:
                return lat[int(k)]
            return lat[f] * (c - k) + lat[c] * (k - f)

        return {
            "total": self.total,
            "ok": self.ok,
            "errors": self.errors,
            "success_rate": (self.ok / self.total * 100.0) if self.total else 0.0,
            "avg_ms": statistics.mean(lat),
            "p50_ms": percentile(50),
            "p90_ms": percentile(90),
            "p95_ms": percentile(95),
            "p99_ms": percentile(99),
            "min_ms": min(lat),
            "max_ms": max(lat),
            "statuses": dict(self.statuses),
            "errors_by_type": dict(self.errors_by_type),
        }


def worker(base_url: str, token: str, room_id: str, dates: list[dt.date], metrics: Metrics,
           stop_at: float, per_worker_rps: float, mode: str) -> None:
    sleep_s = 1.0 / per_worker_rps if per_worker_rps > 0 else 0.0
    while time.time() < stop_at:
        started = time.perf_counter()
        try:
            if mode == "mixed" and random.random() >= 0.95:
                status, _ = get_rooms(base_url, token)
            else:
                status, _ = get_slots(base_url, token, room_id, random.choice(dates))
            latency_ms = (time.perf_counter() - started) * 1000.0
            metrics.add(status, latency_ms)
        except Exception as exc:  # noqa: BLE001
            latency_ms = (time.perf_counter() - started) * 1000.0
            metrics.add(0, latency_ms, error_key=type(exc).__name__)
        elapsed = time.perf_counter() - started
        if sleep_s > elapsed:
            time.sleep(sleep_s - elapsed)


def main() -> int:
    parser = argparse.ArgumentParser(description="Load test for room booking service")
    parser.add_argument("--base-url", default="http://localhost:8080")
    parser.add_argument("--duration", type=int, default=60)
    parser.add_argument("--rps", type=float, default=100.0)
    parser.add_argument("--concurrency", type=int, default=20)
    parser.add_argument("--mode", choices=["slots", "mixed"], default="slots")
    parser.add_argument("--warmup", type=int, default=5)
    parser.add_argument("--dates", type=int, default=7, help="How many future dates to use")
    parser.add_argument("--room-id", default="", help="Use an existing room instead of creating one")
    parser.add_argument("--skip-prepare", action="store_true", help="Do not create room/schedule automatically")
    parser.add_argument("--output", default="", help="Write JSON report to a file")
    args = parser.parse_args()

    admin_token = login(args.base_url, "admin")
    user_token = login(args.base_url, "user")

    room_id = args.room_id.strip()
    if not room_id and not args.skip_prepare:
        room_id = create_room_and_schedule(args.base_url, admin_token)
        print(f"Prepared room: {room_id}", flush=True)

    if not room_id:
        print("ERROR: room_id is required unless room creation is enabled.", file=sys.stderr)
        return 2

    today = dt.datetime.now(UTC).date()
    dates = [today + dt.timedelta(days=i + 1) for i in range(args.dates)]
    if not dates:
        print("ERROR: no benchmark dates available", file=sys.stderr)
        return 2

    print(
        f"Load test started at {now_iso()} | base={args.base_url} | room={room_id} | "
        f"duration={args.duration}s | rps={args.rps} | concurrency={args.concurrency} | mode={args.mode}",
        flush=True,
    )

    # Warm-up
    for _ in range(max(0, args.warmup)):
        get_slots(args.base_url, user_token, room_id, random.choice(dates))
        time.sleep(1.0)

    metrics = Metrics()
    stop_at = time.time() + args.duration
    per_worker_rps = max(args.rps / max(1, args.concurrency), 0.1)

    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = [
            pool.submit(worker, args.base_url, user_token, room_id, dates, metrics, stop_at, per_worker_rps, args.mode)
            for _ in range(args.concurrency)
        ]
        for future in as_completed(futures):
            future.result()

    summary = metrics.summary()
    report = {
        "timestamp": now_iso(),
        "base_url": args.base_url,
        "room_id": room_id,
        "duration_s": args.duration,
        "warmup_s": args.warmup,
        "target_rps": args.rps,
        "concurrency": args.concurrency,
        "mode": args.mode,
        "summary": summary,
        "sli_targets": {
            "success_rate_target": 99.9,
            "slots_p99_ms_target": 200,
        },
        "notes": [
            "Primary focus: GET /rooms/{roomId}/slots/list",
            "Mixed mode adds a small share of GET /rooms/list requests",
        ],
    }

    print("\n=== Summary ===")
    print(json.dumps(report, ensure_ascii=False, indent=2))

    if args.output:
        out_path = Path(args.output)
        out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nReport written to: {out_path}", flush=True)

    if summary:
        if summary["success_rate"] < 99.9:
            print("FAIL: success rate below 99.9%", file=sys.stderr)
            return 1
        if args.mode == "slots" and summary["p99_ms"] > 200:
            print("FAIL: p99 latency above 200 ms for slots endpoint", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
