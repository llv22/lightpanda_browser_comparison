# Lightpanda vs Playwright-CLI (Chromium) Benchmark

## Setup

- **Lightpanda**: Nightly release binary (`fetch --dump html` mode, cold start per URL)
- **Playwright**: v1.58.0 + Chromium headless shell v145, Python sync API (`domcontentloaded`)
- **Dataset**: 200 accessible English URLs sampled from [insta-150k-v3](https://huggingface.co/datasets/data-for-agents/insta-150k-v3) (143K unique websites)
- **Platform**: Ubuntu 22.04, x86_64, Linux 5.15
- **Methodology**: 1 run per URL, HTTP 200 + non-blank content pre-filter, 15s timeout (lightpanda) / 30s timeout (playwright)

## Results

### Performance (187 URLs where both succeeded)

| Metric | Lightpanda | Playwright | Winner |
|--------|-----------|------------|--------|
| Mean   | 2.900s    | 1.686s     | Playwright (1.7x) |
| Median | 2.128s    | 1.405s     | Playwright (1.5x) |
| P95    | 6.826s    | 3.331s     | Playwright (2.0x) |
| Min    | 0.428s    | 0.635s     | Lightpanda |
| Max    | 13.716s   | 10.654s    | Playwright |

### Compatibility

| Outcome | Count | % |
|---------|-------|---|
| Both succeeded | 187 | 93.5% |
| Playwright only | 10 | 5.0% |
| Lightpanda only | 2 | 1.0% |
| Neither | 1 | 0.5% |

### Win Rate

- **Lightpanda faster**: 59/187 (32%)
- **Playwright faster**: 128/187 (68%)

## Where Lightpanda Wins

Lightpanda outperforms on lightweight/static pages with minimal JavaScript:

| URL | Lightpanda | Playwright | Speedup |
|-----|-----------|------------|---------|
| autonomousvehicleinternational.com | 0.436s | 1.208s | 2.8x |
| docs.nativescript.org | 0.432s | 1.100s | 2.5x |
| resumeperk.com | 1.440s | 3.662s | 2.5x |
| saarc-sec.org | 0.528s | 1.270s | 2.4x |
| ferrari.com | 0.436s | 1.034s | 2.4x |
| crcns.org | 0.429s | 0.990s | 2.3x |
| fallingfruit.org | 0.622s | 1.451s | 2.3x |
| gigwise.com | 0.476s | 1.088s | 2.3x |

## Where Playwright Wins

Playwright dominates on JS-heavy modern sites:

| URL | Lightpanda | Playwright | Ratio |
|-----|-----------|------------|-------|
| eu.techcrunch.com | 8.850s | 1.036s | 0.1x |
| malaysia.kinokuniya.com | 9.735s | 0.989s | 0.1x |
| ca.complex.com | 5.545s | 0.671s | 0.1x |
| hospicefoundation.org | 6.509s | 1.006s | 0.2x |
| coca-cola.co.uk | 5.738s | 1.215s | 0.2x |
| economichumanrights.org | 10.158s | 1.941s | 0.2x |
| messengernewspapers.co.uk | 10.676s | 2.267s | 0.2x |
| timeanddate.com | 5.328s | 1.217s | 0.2x |

## Caveats

1. **Cold-start CLI mode only**: Lightpanda's `fetch` command starts a new process per URL. Their CDP server mode (used in CI benchmarks) amortizes startup cost and claims 11x faster than Chrome.
2. **No JS execution comparison**: Lightpanda may not fully execute JavaScript on complex sites, leading to faster returns on simple pages but incomplete rendering on heavy ones.
3. **Network variability**: Both tools fetch from the same machine but network conditions can vary between sequential runs.
4. **Single run per URL**: No statistical averaging per URL — variance is captured across the 200-URL distribution instead.

## Reproducing

```bash
# Prerequisites
python3 -m venv .venv
.venv/bin/pip install playwright datasets
.venv/bin/playwright install chromium

# Download lightpanda nightly
curl -sL https://github.com/lightpanda-io/browser/releases/latest/download/lightpanda-x86_64-linux -o lightpanda
chmod +x lightpanda

# Run benchmark
.venv/bin/python3 bench.py
# Results saved to bench_results.csv
```
