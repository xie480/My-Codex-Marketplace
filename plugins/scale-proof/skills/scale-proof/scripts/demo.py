"""隔离自检，仅在本进程操作一条合成库存，不连接任何服务。"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gc
import json
import math
import os
import platform
import statistics
import threading
import time
import tracemalloc

WORKERS = 32
STOCK = 11
WINDOW = 3
SERVICE_SECONDS = 0.01
RECOVERY_BYTES = 1024 * 1024
SOAK_CYCLES = {"short": 2, "tenMinutes": 200, "twoHours": 2400}
RSS_GROWTH_BYTES = 32 * 1024 * 1024


def plan():
    """返回自检计划，授权标志由调用者根据实际范围设置。"""
    common = dict(api="reserve", concurrency=WORKERS, p95_ms=500, error_rate=0)
    return dict(approved_isolated=False, environment="local_" + platform.system(),
                dataset="single_sku", rows=1, mix="reserve_only", script="demo.py",
                limits=dict(workers=WORKERS, hostLogicalCpu=os.cpu_count(), recoveryBytes=RECOVERY_BYTES),
                command="python -I -B demo.py run", days=1, stages=dict(
                    race=dict(**common, phase="race", starts_s=0, seconds=SERVICE_SECONDS, samples=WORKERS),
                    steady=dict(**common, phase="step", starts_s=100, seconds=WINDOW, samples=300)))


def window(steady):
    """对单库存执行一次屏障竞争或短时闭环，返回窗口内真实聚合证据。"""
    barrier = threading.Barrier(WORKERS)
    lock = threading.Lock()
    stock = STOCK
    active = peak = 0
    gc.collect()
    before = threading.active_count()
    collections = gc.get_stats()[0]["collections"]
    tracemalloc.start()
    cpu = time.process_time()
    start = time.perf_counter()

    def worker():
        """同步进入首次调用并采集每次延迟及真实扣减结果。"""
        nonlocal active, peak, stock
        samples = []
        wins = 0
        while True:
            sent = time.perf_counter()
            with lock:
                active += 1
                peak = max(active, peak)
            if not samples:
                barrier.wait(timeout=10)
            # 模拟本地服务等待，保证多个调用重叠，不代表网络服务耗时。
            time.sleep(SERVICE_SECONDS)
            with lock:
                if stock:
                    stock -= 1
                    wins += 1
                active -= 1
            samples.append((time.perf_counter() - sent) * 1000)
            if not steady or time.perf_counter() - start >= WINDOW:
                return samples, wins

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(worker) for _ in range(WORKERS)]
        responses = [future.result() for future in futures]
    seconds = time.perf_counter() - start
    cpu_ms = (time.process_time() - cpu) * 1000
    samples = sorted(rt for values, _ in responses for rt in values)
    wins = sum(count for _, count in responses)
    count = len(samples)
    rt = dict(min=samples[0], avg=statistics.mean(samples), max=samples[-1])
    for percentile in (50, 95, 99):
        rt["p" + str(percentile)] = samples[math.ceil(count * percentile / 100) - 1]
    del samples, responses, futures
    gc.collect()
    retained, high = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    after = threading.active_count()
    resources = dict(cpuMs=cpu_ms, peakPythonBytes=high, recoveredPythonBytes=retained,
                     threadsBefore=before, threadsAfter=after, inFlightPeak=peak,
                     gcYoungCycles=gc.get_stats()[0]["collections"] - collections,
                     sold=wins, remaining=stock)
    return dict(seconds=seconds, starts=count, completed=count, errors=0, dropped=0,
                concurrency=peak, rt_ms=rt, resources=resources, bottleneck="unknown",
                stable=before == after and retained < RECOVERY_BYTES,
                assertions=dict(conservation=wins + stock == STOCK, soldOut=wins == STOCK,
                                drained=active == 0))


def soak(mode, prepare):
    """按固定档位生成循环计划或实测结果，跨轮观察同进程 RSS 与句柄。"""
    import psutil

    config = plan()
    count = SOAK_CYCLES[mode]
    config["command"] = "python -I -B demo.py " + mode
    config["limits"].update(cycles=count, rssGrowthBytes=RSS_GROWTH_BYTES)
    stage = dict(config["stages"]["steady"], phase="soak")
    config["stages"] = {f"cycle{i:04d}": stage for i in range(count)}
    if prepare:
        return config
    process = psutil.Process()
    windows = {}
    baseline = None
    for name in config["stages"]:
        row = window(True)
        rss = process.memory_info().rss
        handles = process.num_handles() if os.name == "nt" else process.num_fds()
        if baseline is None:
            baseline = rss
        row["resources"].update(postGcRssBytes=rss, postGcHandles=handles)
        row["stable"] = row["stable"] and rss <= baseline + RSS_GROWTH_BYTES
        windows[name] = row
        # 超过自检预算时停止加压，未完成的轮次留空交给归档器判断。
        if not row["stable"] or not all(row["assertions"].values()):
            break
    return dict(measured_at=datetime.now(timezone.utc).isoformat(), windows=windows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["plan", "run", *SOAK_CYCLES])
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    if args.action in SOAK_CYCLES:
        output = soak(args.action, args.plan)
    elif args.action == "plan":
        output = plan()
    else:
        windows = dict(race=window(False), steady=window(True))
        output = dict(measured_at=datetime.now(timezone.utc).isoformat(), windows=windows)
    print(json.dumps(output, indent=2))
