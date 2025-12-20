# Quick Start - IKS/ROKS Scraper

## TL;DR - What Works Now

```bash
# Scrape all K8s worker nodes (all use cases, deduplicated)
python scrape_all_k8s_use_cases.py

# Output: ibm_cloud_k8s_all_use_cases.xlsx
# Result: 62 unique worker node flavors with use_cases column
```

## What Was Completed

✅ **Fully functional K8s worker node pricing scraper**
- Scrapes 5 use cases: Balanced, Additional storage, GPU, RAM intensive, Data intensive
- Deduplicates 111 total nodes → 62 unique flavors
- Tracks which use cases each flavor appears in
- Auto-detects 8 worker node families (bx2, cx3d, mx3d, ox2, gx3, etc.)

## Key Learning - Dropdown Selection

**❌ What Failed:**
1. Position-based selection (5th dropdown) - order not consistent
2. Generic "Open menu" selector - matched wrong dropdown
3. Hardcoded "Balanced" button - text changes after selection

**✅ What Works:**
```python
# Keyword-based adaptive dropdown detection
use_case_keywords = ["Balanced", "Additional storage", "GPU", ...]
all_dropdowns = page.locator('button.cds--list-box__field')

for i in range(await all_dropdowns.count()):
    dropdown_text = await all_dropdowns.nth(i).text_content()
    if any(keyword in dropdown_text for keyword in use_case_keywords):
        await all_dropdowns.nth(i).click()
        break
```

## Files to Know

**Production:**
- `k8s_scraper.py` - Main scraper
- `scrape_all_k8s_use_cases.py` - Multi-use-case with dedup
- `k8s_config.py` - Configuration
- `K8S_README.md` - Full documentation

**Can Delete:**
- All `explore_*.py` and `test_*.py` files

## If Something Breaks

1. **Check screenshots:** `screenshots/k8s_*.png`
2. **Run with browser visible:** Set `headless=False` in scripts
3. **Add debug logging:** See lines 68-85 in `scrape_all_k8s_use_cases.py`
4. **Verify selectors:** Page structure in `.prompt-extraction/k8s-scraper-summary.md`

## No Pending Work

All requested features completed. Scraper is production-ready.
