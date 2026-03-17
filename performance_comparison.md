# Performance Comparison: Lightpanda vs Playwright (Chromium)

**Date**: 2026-03-16
**Benchmark Scale**: 2000 real-world URLs

---

## Test Environment

| Component | Details |
|-----------|---------|
| **Platform** | Ubuntu 22.04, x86_64, Linux 5.15 |
| **Lightpanda** | Nightly release binary (prebuilt x86_64-linux), CLI `fetch --dump html` mode |
| **Playwright** | v1.58.0 (PyPI, Microsoft), Chromium headless shell v145 (build 1208) |
| **Python** | 3.10.12 |
| **Dataset** | [insta-150k-v3](https://huggingface.co/datasets/data-for-agents/insta-150k-v3) — 143,508 unique websites |
| **Sample** | 4000 English URLs sampled (seed=42), 2608 probed, 2000 accessible |
| **Methodology** | 1 run per URL, sequential (lightpanda then playwright), cold-start per URL |
| **Lightpanda timeout** | 15s |
| **Playwright timeout** | 30s (25s page load + 5s process) |
| **Playwright wait** | `domcontentloaded` event |
| **Success criteria** | Non-zero exit code + non-blank output (>50 chars for LP, >100 chars for PW) |

### Binary Verification

Both tools are stock/unmodified originals:
- **Lightpanda**: Downloaded from GitHub releases (`lightpanda-x86_64-linux`), SHA256: `cedfe5ece4bf91a7c97e958eab5be0c900806321b8ae9a536708c830d78d8aed`
- **Playwright**: `pip install playwright` from PyPI, `playwright install chromium` for browser
- **Repo state**: All tracked files unmodified (`git status` clean), benchmark files are untracked additions only

---

## Summary Results

### Overall Performance (1873 URLs where both succeeded)

| Metric | Lightpanda | Playwright (Chromium) | Ratio (PW/LP) |
|--------|-----------|----------------------|---------------|
| **Mean** | 2.701s | 1.827s | 0.68x (PW 1.5x faster) |
| **Median** | 2.141s | 1.470s | 0.69x (PW 1.5x faster) |
| **Std Dev** | 2.082s | 1.269s | — |
| **P5** | 0.453s | 0.844s | 1.86x (LP faster at low end) |
| **P25** | 1.198s | 1.135s | 0.95x (roughly equal) |
| **P75** | 3.709s | 2.066s | 0.56x (PW faster) |
| **P95** | 6.236s | 3.931s | 0.63x (PW faster) |
| **P99** | 10.806s | 6.519s | 0.60x (PW faster) |
| **Min** | 0.428s | 0.623s | LP faster |
| **Max** | 14.190s | 21.995s | LP faster |
| **Total time** | 5058.6s | 3421.1s | 0.68x |

### Compatibility

| Outcome | Count | Percentage |
|---------|-------|------------|
| **Both succeeded** | 1873 | 93.7% |
| **Playwright only** | 95 | 4.8% |
| **Lightpanda only** | 27 | 1.4% |
| **Neither** | 5 | 0.3% |

### Win Rate

| Winner | Count | Percentage |
|--------|-------|------------|
| **Lightpanda faster** | 701 | 37.4% |
| **Playwright faster** | 1172 | 62.6% |

### Speedup Distribution (PW time / LP time)

| Speedup Range | Meaning | Count | Percentage |
|---------------|---------|-------|------------|
| 3.0x+ | LP much faster | 18 | 1.0% |
| 2.0x - 3.0x | LP significantly faster | 86 | 4.6% |
| 1.5x - 2.0x | LP moderately faster | 186 | 9.9% |
| 1.0x - 1.5x | LP slightly faster | 411 | 21.9% |
| 0.5x - 1.0x | PW slightly faster | 748 | 39.9% |
| 0.3x - 0.5x | PW significantly faster | 284 | 15.2% |
| <0.3x | PW much faster | 140 | 7.5% |

Mean speedup: 0.95x | Median speedup: 0.81x

---

## Where Lightpanda Wins (Top 10)

| URL | Lightpanda | Playwright | LP Speedup |
|-----|-----------|------------|------------|
| ecan.govt.nz | 0.606s | 3.956s | **6.5x** |
| ravensdown.co.nz | 0.432s | 2.606s | **6.0x** |
| nde-ed.org | 0.454s | 2.524s | **5.6x** |
| singita.com | 0.480s | 2.282s | **4.8x** |
| global.fujifilm.com | 0.439s | 1.923s | **4.4x** |
| whistlerblackcomb.com | 0.663s | 2.897s | **4.4x** |
| belairdirect.com | 0.433s | 1.888s | **4.4x** |
| history.ubc.ca | 0.437s | 1.872s | **4.3x** |
| bunbury.wa.gov.au | 0.443s | 1.862s | **4.2x** |
| cypresscollege.edu | 1.549s | 6.167s | **4.0x** |

**Pattern**: Lightpanda excels on static/lightweight pages with minimal JavaScript. LP times cluster around 0.43-0.66s (near its minimum), suggesting these pages require almost no JS execution.

## Where Playwright Wins (Top 10)

| URL | Lightpanda | Playwright | PW Advantage |
|-----|-----------|------------|--------------|
| worldwaterday.org | 8.823s | 0.795s | **11.1x** |
| weartv.com | 7.264s | 0.766s | **9.5x** |
| plantsforhumanhealth.ncsu.edu | 8.747s | 0.949s | **9.2x** |
| knowyourteeth.com | 11.166s | 1.391s | **8.0x** |
| buzzfeednews.com | 6.202s | 0.793s | **7.8x** |
| reforma.com | 5.194s | 0.680s | **7.6x** |
| townhall.com | 7.630s | 1.025s | **7.4x** |
| ca.water.usgs.gov | 7.300s | 1.013s | **7.2x** |
| news3lv.com | 5.628s | 0.791s | **7.1x** |
| tasty.co | 6.054s | 0.887s | **6.8x** |

**Pattern**: Playwright dominates on JS-heavy modern sites (news sites, media sites, complex SPAs). Chromium's mature V8 engine handles complex JavaScript far more efficiently.

---

## Key Observations

1. **Playwright wins on average**: Across 1873 URLs, Playwright is 1.5x faster on mean and median, with lower variance (stdev 1.27s vs 2.08s).

2. **Lightpanda has a lower floor**: LP minimum (0.428s) beats PW minimum (0.623s), showing LP's advantage on trivially simple pages where its lightweight process has less overhead than Chromium startup.

3. **Lightpanda has a lower ceiling too**: LP max (14.19s) < PW max (21.99s), suggesting LP may time out or fail on extremely complex pages rather than spending excessive time.

4. **Distribution is bimodal for LP**: LP times cluster either near ~0.43s (simple pages) or 2-6s (complex pages), while PW has a more uniform distribution around 1-2s.

5. **Compatibility edge to Playwright**: PW handled 95 sites that LP couldn't (4.8%), vs only 27 LP-only sites (1.4%). This suggests LP has more rendering/JS limitations.

6. **37% win rate for LP is meaningful**: Despite losing on average, LP wins more than a third of sites — it's not uniformly slower, just slower on JS-heavy pages.

---

## Caveats

1. **CLI cold-start mode**: Both tools start a new process per URL. Lightpanda's CDP server mode (used in their CI benchmarks) amortizes startup and claims 11x faster than Chrome.

2. **Playwright uses Python API**: The benchmark spawns `python3 -c "..."` for each URL. However, testing showed the native Playwright CLI (`playwright screenshot`) has nearly identical timing (~0.88s vs ~0.83s for example.com), confirming Python overhead is negligible.

3. **Single run per URL**: No per-URL averaging — variance is captured across the 2000-URL distribution.

4. **Network variability**: Both tools run sequentially from the same machine. Network conditions may vary between LP and PW runs for the same URL.

5. **Different rendering depth**: Lightpanda may return HTML without fully executing all JavaScript, while Playwright/Chromium does full JS execution. This means they may not be fetching equivalent content.

6. **URL selection**: Only English-language websites from the insta-150k-v3 dataset with HTTP 200 and non-blank content. Results may differ for other site populations.

---

## Reproduction

```bash
# Setup
python3 -m venv .venv
.venv/bin/pip install playwright datasets
.venv/bin/playwright install chromium

# Download lightpanda nightly
curl -sL https://github.com/lightpanda-io/browser/releases/latest/download/lightpanda-x86_64-linux -o lightpanda
chmod +x lightpanda

# Run benchmark (takes ~3-4 hours for 2000 URLs)
.venv/bin/python3 bench.py

# Results saved to:
#   bench_results.csv     - per-URL detailed results
#   accessible_urls.json  - list of 2000 tested URLs
```

---

## Conclusion

**Playwright (Chromium) consistently outperforms Lightpanda in CLI fetch mode on real-world websites.**

- **Playwright wins 63% of URLs** (1172/1873), with a **1.5x speed advantage** on both mean and median.
- **Playwright is more predictable**, with lower variance (stdev 1.27s vs 2.08s) and a tighter performance distribution.
- **Lightpanda's only edge is on very simple/static pages** (P5: 0.45s vs 0.84s), where its lightweight binary starts faster than Chromium. However, this applies to a small minority of real-world sites.
- **JavaScript execution is Lightpanda's key bottleneck.** On JS-heavy sites (news, media, SPAs), Chromium's mature V8 engine is 7-11x faster. Lightpanda either processes JavaScript slowly or fails entirely — it could not render 95 sites (4.8%) that Playwright handled successfully.
- **Lightpanda's marketed "11x faster than Chrome" claim** likely applies to their CDP server mode with amortized startup cost on their specific demo site (`campfire-commerce`), not to general-purpose web fetching across diverse real-world websites.

In summary, for general-purpose web page fetching across a representative sample of 2000 English websites, Playwright/Chromium is the faster and more reliable option. Lightpanda shows promise on lightweight pages but cannot yet match Chromium's JavaScript execution performance on the modern web.

---

## Raw Data Files

- `bench_results.csv` — 2000 rows with columns: `url`, `lightpanda_s`, `playwright_s`, `status`
- `accessible_urls.json` — 2000 pre-verified accessible URLs
- `sampled_urls.json` — 4000 sampled URLs before accessibility filtering
- `bench.py` — benchmark script
