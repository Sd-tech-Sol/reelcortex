## What does this change?

<!-- One or two sentences. Link the issue it fixes: "Fixes #123". -->

## How was it tested?

<!-- Commands you ran and what you checked by hand (OS, browser). -->

- [ ] `python -m pytest -q tests` passes
- [ ] `node --check` passes on every JavaScript file I changed
- [ ] New visible text uses `_t('…')` (JavaScript) or `t("…")` (Python) with a French source key, and its English
      translation is in `reelcortex/langues/en.json` (see [CONTRIBUTING.md](https://github.com/Sd-tech-Sol/reelcortex/blob/main/CONTRIBUTING.md))
- [ ] No personal data: no real names, personal paths, emails, cookies, keys or real notes in code, tests or screenshots
- [ ] A new route, file format or displayed text is covered: refused without rights, broken input gives a clear error
      (never a 500), and `tests/test_securite.py` still passes
- [ ] Checked with the keyboard and on a phone-sized screen (360 px), if the interface changed
- [ ] Docs updated if behaviour changed (README, CHANGELOG under “Unreleased”)

## Screenshots

<!-- For visual changes: before / after, taken on a demo brain (`s2b demo`). -->
