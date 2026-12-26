# GitHub Profile Audit & Backlog (`N-AVTEJ`)

Generated via `/plan-ceo-review` (Scope Expansion) and `/hallmark` (`Studio` editorial direction).

## Fixed in This Repository (`N-AVTEJ/N-AVTEJ`)

- **Dead 404 links eliminated**: Replaced `apex-moto-speedo` (404) with `speed_meter_gps` (200) and `build-mate-phi.vercel.app` (404) with `nbuildmate.vercel.app` (200).
- **Factual stack mismatch fixed**: Updated `VelvetCycle` from React Native/Expo to Kotlin / Android Native matching the actual repository.
- **Hidden live deployments surfaced**: Linked verified HTTP 200 live demos (`devlens-git.vercel.app`, `nbuildmate.vercel.app`, `bat-sense-two.vercel.app`, `speedmetergps.vercel.app`, `learnova-ai-omega.vercel.app`, `algo-visualizer-main.vercel.app`).
- **Unified visual system**: Replaced three clashing neon palettes (electric blue lightning, chartreuse shields.io, matrix green streak) and 20+ emoji icons with static Light/Dark adaptive `Studio` editorial SVG plates (`tools/build_bento.py`).
- **Profile repo cleanup**: Removed 5 unused boilerplate Python files (`scripts/`), legacy Matrix-rain `portfolio.html`, unused `hero.png` / `footer.png` / `snake.yml` / `p-docdrift.svg`, and stopped hourly bot-commit spam (`.github/workflows/main.yml`, `.github/workflows/snake.yml`).
- **Hallmark Portfolio built**: Created a deployable `Studio`-themed personal portfolio in `portfolio/` with real live-app captures (`DevLens AI`, `BuildMate`, `Learnova AI`, `BATsense`).

## Remaining Account-Level Actions (Requires Your GitHub Auth)

Run `gh auth login` and execute `tools/github_hygiene.ps1` (dry-run by default):

```powershell
# Preview all changes safely:
.\tools\github_hygiene.ps1

# Apply profile sidebar + flagship repo metadata + archive/private 35 noise repos:
.\tools\github_hygiene.ps1 -PortfolioUrl "https://<your-deployed-portfolio>.vercel.app" -Apply -CleanNoise
```

### Manual GitHub Web UI Steps (2 Minutes)
1. **Pin these exact 6 repositories** on `https://github.com/N-AVTEJ`:
   `devlens_git`, `BuildMate`, `BAT-sense`, `VelvetCycle_tracker_app`, `AutoDoc-ai-ForDevlopers`, `speed_meter_gps`
2. **Add Social Links** under Settings → Profile → Social accounts (LinkedIn, X if active).
3. **Copy missing flagship READMEs**:
   - `docs/repo-readmes/VelvetCycle_README.md` → `N-AVTEJ/VelvetCycle_tracker_app/README.md`
   - `docs/repo-readmes/speed_meter_gps_README.md` → `N-AVTEJ/speed_meter_gps/README.md`
4. **Add MIT `LICENSE`** files to your 6 pinned repositories.

## Explicitly Deferred (NOT in This Pass)
- Renaming existing repos (`AutoDoc-ai-ForDevlopers` → `autodoc-ai`, `Promptfordge` → `promptforge`, `speed_meter_gps` → `apex-moto-speedo`) — tracked in `docs/PLACEMENT_ROADMAP.md` Month 1 so Vercel/remote links are updated cleanly together.
- Adding GitHub Actions CI + unit test suites inside each individual flagship repository — tracked in `docs/PLACEMENT_ROADMAP.md` Month 2.
- Fixing desktop GPS-denied UX fallback on `speedmetergps.vercel.app` (currently shows an access-denied modal on desktop) — tracked in `docs/PLACEMENT_ROADMAP.md` Month 1.
