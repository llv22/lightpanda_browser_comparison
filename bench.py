#!/usr/bin/env python3
"""Benchmark: lightpanda fetch vs playwright chromium on real-world URLs from insta-150k-v3."""

import subprocess
import time
import statistics
import json
import sys
import csv
import concurrent.futures
import urllib.request
import urllib.error
import ssl

SAMPLED_URLS_FILE = "sampled_urls.json"
ACCESSIBLE_URLS_FILE = "accessible_urls.json"
RESULTS_FILE = "bench_results.csv"
TARGET_COUNT = 2000
RUNS_PER_URL = 1  # 1 run per URL since we have many URLs
TIMEOUT_LIGHTPANDA = 15
TIMEOUT_PLAYWRIGHT = 30
VENV_PY = ".venv/bin/python3"
MAX_PROBE_WORKERS = 20

PLAYWRIGHT_SCRIPT = """\
import sys
from playwright.sync_api import sync_playwright
url = sys.argv[1]
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(url, wait_until="domcontentloaded", timeout=25000)
    content = page.content()
    browser.close()
    # Signal non-blank
    if len(content.strip()) > 100:
        sys.exit(0)
    else:
        print("BLANK", file=sys.stderr)
        sys.exit(1)
"""


def probe_url(url: str) -> tuple[str, bool, str]:
    """Check if URL returns HTTP 200 and non-blank content."""
    try:
        ctx = ssl.create_default_context()
        req = urllib.request.Request(url, method="GET", headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
        })
        with urllib.request.urlopen(req, timeout=10, context=ctx) as resp:
            if resp.status != 200:
                return url, False, f"HTTP {resp.status}"
            body = resp.read(8192).decode("utf-8", errors="replace")
            if len(body.strip()) < 100:
                return url, False, "blank content"
            return url, True, "ok"
    except Exception as e:
        return url, False, str(e)[:80]


def find_accessible_urls(urls: list[str], target: int) -> list[str]:
    """Probe URLs concurrently, return first `target` accessible ones."""
    accessible = []
    checked = 0
    print(f"Probing URLs for accessibility (target: {target})...")

    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_PROBE_WORKERS) as pool:
        futures = {pool.submit(probe_url, u): u for u in urls}
        for fut in concurrent.futures.as_completed(futures):
            url, ok, reason = fut.result()
            checked += 1
            if ok:
                accessible.append(url)
                if len(accessible) % 20 == 0:
                    print(f"  [{checked} checked, {len(accessible)} accessible]")
            if len(accessible) >= target:
                # Cancel remaining
                for f in futures:
                    f.cancel()
                break

    print(f"Found {len(accessible)} accessible URLs out of {checked} checked.\n")
    return accessible[:target]


def bench_lightpanda(url: str) -> tuple[float | None, bool]:
    """Returns (elapsed_seconds, success)."""
    try:
        start = time.perf_counter()
        r = subprocess.run(
            ["./lightpanda", "fetch", "--dump", "html", url],
            capture_output=True, timeout=TIMEOUT_LIGHTPANDA
        )
        elapsed = time.perf_counter() - start
        if r.returncode != 0:
            return None, False
        out = r.stdout.decode("utf-8", errors="replace")
        if len(out.strip()) < 50:
            return None, False
        return elapsed, True
    except (subprocess.TimeoutExpired, Exception):
        return None, False


def bench_playwright(url: str) -> tuple[float | None, bool]:
    """Returns (elapsed_seconds, success)."""
    try:
        start = time.perf_counter()
        r = subprocess.run(
            [VENV_PY, "-c", PLAYWRIGHT_SCRIPT, url],
            capture_output=True, timeout=TIMEOUT_PLAYWRIGHT
        )
        elapsed = time.perf_counter() - start
        if r.returncode != 0:
            return None, False
        return elapsed, True
    except (subprocess.TimeoutExpired, Exception):
        return None, False


def main():
    # Step 1: Load or build accessible URL list
    try:
        with open(ACCESSIBLE_URLS_FILE) as f:
            urls = json.load(f)
        print(f"Loaded {len(urls)} pre-verified accessible URLs from {ACCESSIBLE_URLS_FILE}")
    except FileNotFoundError:
        with open(SAMPLED_URLS_FILE) as f:
            sampled = json.load(f)
        urls = find_accessible_urls(sampled, TARGET_COUNT)
        with open(ACCESSIBLE_URLS_FILE, "w") as f:
            json.dump(urls, f, indent=2)
        print(f"Saved {len(urls)} accessible URLs to {ACCESSIBLE_URLS_FILE}\n")

    if len(urls) < TARGET_COUNT:
        print(f"WARNING: Only {len(urls)} accessible URLs (target was {TARGET_COUNT})")

    # Step 2: Benchmark
    print(f"Benchmarking {len(urls)} URLs: lightpanda vs playwright (chromium)\n")
    header = f"{'#':>4} {'URL':<55} {'LP (s)':>8} {'PW (s)':>8} {'Speedup':>8} {'Status':>12}"
    print(header)
    print("-" * len(header))

    results = []
    lp_times = []
    pw_times = []
    both_ok = 0
    lp_only = 0
    pw_only = 0
    neither = 0

    for i, url in enumerate(urls, 1):
        lp_t, lp_ok = bench_lightpanda(url)
        pw_t, pw_ok = bench_playwright(url)

        status = ""
        speedup_str = ""
        if lp_ok and pw_ok:
            both_ok += 1
            lp_times.append(lp_t)
            pw_times.append(pw_t)
            speedup = pw_t / lp_t if lp_t > 0 else 0
            speedup_str = f"{speedup:.1f}x"
            status = "both_ok"
        elif lp_ok and not pw_ok:
            lp_only += 1
            status = "lp_only"
        elif pw_ok and not lp_ok:
            pw_only += 1
            status = "pw_only"
        else:
            neither += 1
            status = "neither"

        lp_str = f"{lp_t:.3f}" if lp_t is not None else "FAIL"
        pw_str = f"{pw_t:.3f}" if pw_t is not None else "FAIL"
        short_url = url[:53] + ".." if len(url) > 55 else url
        print(f"{i:>4} {short_url:<55} {lp_str:>8} {pw_str:>8} {speedup_str:>8} {status:>12}")

        results.append({
            "url": url,
            "lightpanda_s": lp_t,
            "playwright_s": pw_t,
            "status": status,
        })

    # Step 3: Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Total URLs tested:     {len(urls)}")
    print(f"Both succeeded:        {both_ok}")
    print(f"Lightpanda only:       {lp_only}")
    print(f"Playwright only:       {pw_only}")
    print(f"Neither:               {neither}")

    if lp_times and pw_times:
        lp_avg = statistics.mean(lp_times)
        pw_avg = statistics.mean(pw_times)
        lp_med = statistics.median(lp_times)
        pw_med = statistics.median(pw_times)
        lp_p95 = sorted(lp_times)[int(len(lp_times) * 0.95)]
        pw_p95 = sorted(pw_times)[int(len(pw_times) * 0.95)]

        print(f"\nOn {both_ok} URLs where both succeeded:")
        print(f"  {'':>20} {'Lightpanda':>12} {'Playwright':>12} {'Speedup':>10}")
        print(f"  {'Mean':>20} {lp_avg:>11.3f}s {pw_avg:>11.3f}s {pw_avg/lp_avg:>9.1f}x")
        print(f"  {'Median':>20} {lp_med:>11.3f}s {pw_med:>11.3f}s {pw_med/lp_med:>9.1f}x")
        print(f"  {'P95':>20} {lp_p95:>11.3f}s {pw_p95:>11.3f}s {pw_p95/lp_p95:>9.1f}x")
        print(f"  {'Min':>20} {min(lp_times):>11.3f}s {min(pw_times):>11.3f}s")
        print(f"  {'Max':>20} {max(lp_times):>11.3f}s {max(pw_times):>11.3f}s")

        # Distribution of speedups
        speedups = [pw / lp for lp, pw in zip(lp_times, pw_times) if lp > 0]
        faster_count = sum(1 for s in speedups if s > 1.0)
        slower_count = sum(1 for s in speedups if s < 1.0)
        print(f"\n  Lightpanda faster:   {faster_count}/{len(speedups)} URLs ({100*faster_count/len(speedups):.0f}%)")
        print(f"  Playwright faster:   {slower_count}/{len(speedups)} URLs ({100*slower_count/len(speedups):.0f}%)")

    # Step 4: Save CSV
    with open(RESULTS_FILE, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["url", "lightpanda_s", "playwright_s", "status"])
        w.writeheader()
        w.writerows(results)
    print(f"\nDetailed results saved to {RESULTS_FILE}")


if __name__ == "__main__":
    main()
