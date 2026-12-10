"""本机 SQLite 并发写入与上传落盘基准。

用途：给答辩一个可复现的数字，而不是“感觉很快”。
注意：这是单机、单盘、进程内线程的基准，不等同于生产压力测试；
      结果文件会把机器、磁盘、负载写清楚，避免把数字说成普遍结论。

用法：
    python tools/bench_sqlite.py --out docs/bench-result.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sqlite3
import statistics
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

WRITERS = 8
COMMITS_PER_WRITER = 60
PAYLOAD = "x" * 240


def _connect(path: str, journal: str, synchronous: str = "NORMAL") -> sqlite3.Connection:
    conn = sqlite3.connect(path, timeout=10, isolation_level=None)
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute(f"PRAGMA journal_mode={journal}")
    conn.execute(f"PRAGMA synchronous={synchronous}")
    return conn


def _prepare(path: str, journal: str, synchronous: str) -> None:
    conn = _connect(path, journal, synchronous)
    conn.execute("DROP TABLE IF EXISTS bench")
    conn.execute("CREATE TABLE bench (id INTEGER PRIMARY KEY AUTOINCREMENT, worker INTEGER, payload TEXT)")
    conn.close()


def _writer(
    path: str,
    journal: str,
    synchronous: str,
    worker: int,
    out: list[float],
    errors: list[str],
    barrier: threading.Barrier,
) -> None:
    conn = _connect(path, journal, synchronous)
    barrier.wait()
    for _ in range(COMMITS_PER_WRITER):
        start = time.perf_counter()
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("INSERT INTO bench (worker, payload) VALUES (?, ?)", (worker, PAYLOAD))
            conn.execute("COMMIT")
            out.append((time.perf_counter() - start) * 1000)
        except sqlite3.Error as exc:  # noqa: BLE001 - 记录真实错误，不掩盖
            errors.append(str(exc))
            try:
                conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass
    conn.close()


def bench_db(root: Path, journal: str, synchronous: str = "NORMAL") -> dict:
    path = str(root / f"bench_{journal.lower()}_{synchronous.lower()}.db")
    _prepare(path, journal, synchronous)
    latencies: list[float] = []
    errors: list[str] = []
    barrier = threading.Barrier(WRITERS)
    threads = [
        threading.Thread(target=_writer, args=(path, journal, synchronous, i, latencies, errors, barrier))
        for i in range(WRITERS)
    ]
    started = time.perf_counter()
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    elapsed = time.perf_counter() - started
    latencies.sort()
    total = len(latencies)

    def pct(p: float) -> float:
        return round(latencies[min(total - 1, int(total * p))], 2) if total else 0.0

    conn = sqlite3.connect(path)
    mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
    rows = conn.execute("SELECT COUNT(*) FROM bench").fetchone()[0]
    conn.close()
    return {
        "journal_mode": mode,
        "synchronous": synchronous,
        "writers": WRITERS,
        "attempted": WRITERS * COMMITS_PER_WRITER,
        "committed": total,
        "errors": len(errors),
        "error_samples": errors[:3],
        "elapsed_seconds": round(elapsed, 3),
        "throughput_per_second": round(total / elapsed, 1) if elapsed else 0,
        "p50_ms": pct(0.50),
        "p95_ms": pct(0.95),
        "p99_ms": pct(0.99),
        "table_rows": rows,
    }


def bench_files(root: Path, threads: int = 6, files_per_thread: int = 3, size_mb: int = 5, fsync: bool = False) -> dict:
    chunk = os.urandom(1024 * 1024)
    latencies: list[float] = []
    errors: list[str] = []
    barrier = threading.Barrier(threads)

    def worker(worker_id: int) -> None:
        barrier.wait()
        for index in range(files_per_thread):
            start = time.perf_counter()
            try:
                digest = hashlib.sha256()
                with tempfile.NamedTemporaryFile(dir=root, delete=False) as handle:
                    temp_name = handle.name
                    for _ in range(size_mb):
                        handle.write(chunk)
                        digest.update(chunk)
                    if fsync:
                        handle.flush()
                        os.fsync(handle.fileno())
                final = root / f"upload_{worker_id}_{index}.bin"
                os.replace(temp_name, final)
                latencies.append((time.perf_counter() - start) * 1000)
            except OSError as exc:  # noqa: BLE001
                errors.append(str(exc))

    workers = [threading.Thread(target=worker, args=(i,)) for i in range(threads)]
    started = time.perf_counter()
    for item in workers:
        item.start()
    for item in workers:
        item.join()
    elapsed = time.perf_counter() - started
    latencies.sort()
    total = len(latencies)

    def pct(p: float) -> float:
        return round(latencies[min(total - 1, int(total * p))], 1) if total else 0.0

    return {
        "threads": threads,
        "files": total,
        "size_mb_per_file": size_mb,
        "fsync": fsync,
        "total_mb": total * size_mb,
        "errors": len(errors),
        "elapsed_seconds": round(elapsed, 3),
        "aggregate_mb_per_second": round(total * size_mb / elapsed, 1) if elapsed else 0,
        "p50_ms": pct(0.50),
        "p95_ms": pct(0.95),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="docs/bench-result.json")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="hh_bench_") as tmp:
        root = Path(tmp)
        db_results = {
            "wal_normal": bench_db(root, "WAL", "NORMAL"),
            "wal_full": bench_db(root, "WAL", "FULL"),
            "delete_full": bench_db(root, "DELETE", "FULL"),
        }
        file_results = {
            "cached": bench_files(root),
            "fsync": bench_files(root, fsync=True),
        }

    payload = {
        "measured_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "machine": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "sqlite": sqlite3.sqlite_version,
            "cpu_count": os.cpu_count(),
            "disk": os.environ.get("SystemDrive", "?"),
        },
        "workload": {
            "db": f"{WRITERS} 线程 × {COMMITS_PER_WRITER} 次短事务（BEGIN IMMEDIATE + INSERT + COMMIT）",
            "files": "6 线程 × 3 个 5MB 文件，边写边算 SHA-256 后 os.replace；cached 不 fsync，fsync 每文件落盘",
            "caveat": "单机单盘、进程内线程，不是网络并发；数字仅用于同机对比 WAL/DELETE 与缓存/落盘差异。",
        },
        "db": db_results,
        "files": file_results,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"machine: {payload['machine']['platform']} / Python {payload['machine']['python']} / SQLite {payload['machine']['sqlite']}")
    for name, row in db_results.items():
        print(
            f"DB {name:12s} mode={row['journal_mode']:6s} sync={row['synchronous']:6s} committed={row['committed']:4d} "
            f"errors={row['errors']} {row['throughput_per_second']:6.1f} commit/s "
            f"p50={row['p50_ms']}ms p95={row['p95_ms']}ms"
        )
    for name, row in file_results.items():
        print(
            f"FILES {name:7s} {row['files']}×{row['size_mb_per_file']}MB fsync={row['fsync']} "
            f"{row['aggregate_mb_per_second']}MB/s p95={row['p95_ms']}ms errors={row['errors']}"
        )
    print(f"written: {out}")


if __name__ == "__main__":
    main()
