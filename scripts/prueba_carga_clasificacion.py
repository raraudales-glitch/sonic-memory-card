#!/usr/bin/env python3
"""Prueba de carga HTTP contra una ruta concreta, con muestreo de `docker stats`.

Sustituye a `ab` (no instalado en el host) manteniendo el mismo esquema:
N solicitudes, C concurrentes, conexiones HTTP persistentes por hilo.

Uso:
  python3 scripts/prueba_carga_clasificacion.py \
      http://localhost:8081/clasificacion/?nivel=facil 300 10
"""
from __future__ import annotations

import argparse
import http.client
import json
import statistics
import subprocess
import threading
import time
from collections import Counter
from urllib.parse import urlsplit

SAMPLES: list[str] = []
STOP = threading.Event()


def stats_sampler() -> None:
    while not STOP.is_set():
        try:
            out = subprocess.run(
                ["docker", "stats", "--no-stream", "--format",
                 "{{.Name}}|{{.CPUPerc}}|{{.MemUsage}}|{{.MemPerc}}"],
                capture_output=True, text=True, timeout=20, check=False,
            ).stdout.strip()
            if out:
                SAMPLES.append(out)
        except Exception as error:  # noqa: BLE001
            SAMPLES.append(f"ERROR docker stats: {error!r}")
        STOP.wait(0.5)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("total", type=int)
    parser.add_argument("concurrency", type=int)
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument("--label", default="")
    parser.add_argument("--json-out", default="")
    args = parser.parse_args()

    parts = urlsplit(args.url)
    host = parts.hostname or "localhost"
    port = parts.port or (443 if parts.scheme == "https" else 80)
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    secure = parts.scheme == "https"

    results: list[tuple[int | str, float]] = []
    lock = threading.Lock()
    start_gate = threading.Barrier(args.concurrency + 1)

    def worker(count: int) -> None:
        if secure:
            conn = http.client.HTTPSConnection(host, port, timeout=args.timeout)
        else:
            conn = http.client.HTTPConnection(host, port, timeout=args.timeout)
        local: list[tuple[int | str, float]] = []
        start_gate.wait()
        for _ in range(count):
            began = time.perf_counter()
            try:
                conn.request("GET", path, headers={
                    "User-Agent": "SonicQA-Load/1.0",
                    "Accept": "text/html",
                    "Connection": "keep-alive",
                })
                response = conn.getresponse()
                response.read()
                code: int | str = response.status
            except Exception as error:  # noqa: BLE001
                code = type(error).__name__
                try:
                    conn.close()
                except Exception:  # noqa: BLE001
                    pass
                if secure:
                    conn = http.client.HTTPSConnection(host, port, timeout=args.timeout)
                else:
                    conn = http.client.HTTPConnection(host, port, timeout=args.timeout)
            local.append((code, (time.perf_counter() - began) * 1000))
        with lock:
            results.extend(local)
        conn.close()

    per_worker = args.total // args.concurrency
    remainder = args.total % args.concurrency
    threads = [
        threading.Thread(target=worker, args=(per_worker + (1 if i < remainder else 0),))
        for i in range(args.concurrency)
    ]

    sampler = threading.Thread(target=stats_sampler, daemon=True)
    sampler.start()
    began = time.perf_counter()
    for thread in threads:
        thread.start()
    start_gate.wait()
    for thread in threads:
        thread.join()
    duration = time.perf_counter() - began
    STOP.set()
    sampler.join(timeout=5)

    latencies = sorted(item[1] for item in results)
    codes = Counter(str(item[0]) for item in results)
    failed = sum(count for code, count in codes.items() if code != "200")
    summary = {
        "etiqueta": args.label or args.url,
        "url": args.url,
        "solicitudes": args.total,
        "concurrencia": args.concurrency,
        "duracion_s": round(duration, 3),
        "solicitudes_por_s": round(args.total / duration, 2),
        "latencia_media_ms": round(statistics.mean(latencies), 2),
        "latencia_p50_ms": round(latencies[len(latencies) // 2], 2),
        "latencia_p95_ms": round(latencies[min(len(latencies) - 1, int(len(latencies) * 0.95))], 2),
        "latencia_max_ms": round(latencies[-1], 2),
        "codigos": dict(codes),
        "fallidas": failed,
        "docker_stats": SAMPLES,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as handle:
            json.dump(summary, handle, indent=2, ensure_ascii=False)
            handle.write("\n")


if __name__ == "__main__":
    main()
