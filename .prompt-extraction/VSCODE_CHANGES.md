# Playwright IBM Scraper - Session Changes (Dec 22, 2025)

## Summary
Fixed GitHub Actions Playwright headless mode issues and HTTP/2 navigation errors by implementing browser engine fallback (Chromium → Firefox), improving navigation handling, and ensuring proper headless mode defaults.

## Files Modified

### 1. `.github/workflows/scrape-and-upload.yml`

**Changes:**
- Added `playwright install firefox` and `playwright install-deps firefox` to browser installation steps in both `scrape-vpc-pricing` and `scrape-k8s-pricing` jobs
- Added `HEADLESS: true` environment variable to the VPC scraper step
- Added `HEADLESS: true` environment variable to the K8s scraper step

**Lines affected:**
- VPC scraper job browser installation (lines 37-41)
- VPC scraper run step (lines 44-47)
- K8s scraper job browser installation (lines 102-106)
- K8s scraper run step (lines 108-111)

**Why:** Ensures Playwright runs in headless mode in CI/CD and provides Firefox as a fallback when Chromium encounters HTTP/2 protocol errors.

---

### 2. `scraper.py`

**Key Changes:**

#### Browser Launch & Navigation (lines 73-117)
- **OLD:** Single Chromium launch with direct goto
- **NEW:** Engine fallback loop that tries Chromium first, then Firefox on failure
- Launches with `--no-sandbox` and `--disable-dev-shm-usage` flags
- Creates browser context with:
  - `ignore_https_errors=True` (tolerates TLS interception/proxies)
  - Desktop user agent (Chrome 120 on macOS)
  - Consistent 1920x1080 viewport
- Navigation waits for `domcontentloaded` instead of `load` (faster, more reliable)
- Timeout increased to 90 seconds
- Proper error capture and browser cleanup between engine attempts

#### JavaScript Block (line 287)
- Changed `page.evaluate("""` to `page.evaluate(r"""` (raw string)
- This prevents Python from interpreting `\d` regex patterns as escape sequences, eliminating `SyntaxWarning`

#### Regex Escaping (lines 506, 572)
- Escaped `\d` as `\\d` in two regex patterns within the JavaScript block:
  - `^([a-z0-9]+-\d+x\d+)` → `^([a-z0-9]+-\\d+x\\d+)`
  - `/[a-z]+f-\d+x\d+$/i` → `/[a-z]+f-\\d+x\\d+$/i`

#### CLI Arguments & Environment (lines 987-1001)
- Added support for optional third CLI argument for custom output filename
- Updated environment variable handling to default `HEADLESS` to `'true'` instead of `'false'`
- Parses `HEADLESS` env var as: `env_headless = os.getenv('HEADLESS', 'true').lower()`

#### Resource Cleanup (lines 213-219)
- **OLD:** Single `await browser.close()` in finally
- **NEW:** Nested try/except to safely close context and browser:
  ```python
  try:
      if context:
          await context.close()
  finally:
      if browser:
          await browser.close()
  ```

---

### 3. `scrape_all_k8s_use_cases.py`

**Changes:**

#### Browser Launch & Navigation (lines 141-200)
- Replaced simple `await p.chromium.launch(headless=headless)` with full engine fallback loop
- Mirrors the pattern from `scraper.py`:
  - Tries Chromium with sandbox & shm flags
  - Falls back to Firefox on navigation error
  - Uses same secure context (ignore HTTPS errors, desktop user agent, viewport)
  - Changed `wait_until="load"` to `wait_until="domcontentloaded"`

#### Resource Cleanup (lines 223-230)
- Updated finally block to properly close context and browser with nested try/except

---

## Testing Results

### Local Verification (Dec 22, 2025 10:50 UTC)

**VPC Scraper:**
```
HEADLESS=true python scraper.py us-south all ibm_cloud_vpc_pricing.xlsx
✅ Result: 194 profiles extracted
✅ Output: ibm_cloud_vpc_pricing.xlsx (12K)
✅ No HTTP/2 errors
✅ No syntax warnings
```

**K8s Scraper:**
```
HEADLESS=true python scrape_all_k8s_use_cases.py
✅ Result: 62 unique flavors extracted
✅ Output: ibm_cloud_k8s_all_use_cases.xlsx (8.6K)
✅ Chromium HTTP/2 error caught → Firefox fallback triggered ✓
✅ Successful navigation and data extraction via Firefox
```

---

## How It Works Now

1. **GitHub Actions Workflow:**
   - Installs Chromium + Firefox with all dependencies
   - Sets `HEADLESS=true` for both scraper jobs
   - No X11/XServer required

2. **Scraper Execution:**
   - Attempts Chromium launch first (preferred for speed)
   - If Chromium navigation fails (e.g., HTTP/2 error), logs warning and tries Firefox
   - Firefox typically succeeds via HTTP/1.1
   - Both browsers use same secure context and user agent for consistency
   - Outputs data to Excel files

3. **Error Handling:**
   - Navigates with 90s timeout to accommodate slow page loads
   - Waits for `domcontentloaded` instead of full page `load`
   - Clean resource cleanup even if errors occur

---

## Environment Variable Support

All scrapers now respect the `HEADLESS` environment variable:
- `HEADLESS=true` → headless mode (default in CI/CD)
- `HEADLESS=false` → headed mode (for local debugging)
- Not set → defaults to `true`

Example:
```bash
# Headless (CI/CD default)
HEADLESS=true python scraper.py us-south all output.xlsx

# Headed (local debugging)
HEADLESS=false python scraper.py us-south all output.xlsx
```

---

## Files Generated/Modified

| File | Status | Changes |
|------|--------|---------|
| `.github/workflows/scrape-and-upload.yml` | Modified | Added Firefox install, HEADLESS env vars |
| `scraper.py` | Modified | Browser fallback, secure context, nav fixes, CLI arg, resource cleanup |
| `scrape_all_k8s_use_cases.py` | Modified | Browser fallback, secure context, nav fixes, resource cleanup |

---

## Next Steps (Optional)

1. **Monitor first CI/CD run:** Check GitHub Actions logs to confirm Firefox fallback works in cloud environment
2. **Add error alerting:** Consider adding Slack/email notification if Firefox fallback is triggered (indicates site issues)
3. **Performance tuning:** If needed, adjust `wait_until` or timeout values based on actual CI/CD run times

---

## References

- **Issue Fixed:** Playwright HTTP/2 protocol errors in GitHub Actions
- **Error Pattern:** `net::ERR_HTTP2_PROTOCOL_ERROR`
- **Solution:** Engine fallback + secure context + improved navigation waits
- **Testing Date:** December 22, 2025
