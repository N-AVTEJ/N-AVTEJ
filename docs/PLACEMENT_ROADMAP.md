# 6-Month Placement GitHub Execution Roadmap (`N-AVTEJ`)

Prepared via `/plan-ceo-review` for campus placements (6-month horizon). Every milestone directly strengthens what technical recruiters and senior interviewers evaluate in a 30-second scan and a 15-minute repo deep-dive.

---

## Baseline Audit Snapshot (Before Overhaul)

| Signal | Before | Target (Placement-Ready) |
|---|---|---|
| Dead links on Profile README | 2 (`apex-moto-speedo`, `build-mate-phi.vercel.app`) | **0** |
| Stack contradictions | 1 (`VelvetCycle` listed as React Native, repo is Kotlin) | **0** |
| Profile sidebar bio & links | Truncated mid-word (`"Always l"`), all metadata blank | Complete bio, Hyderabad, University, Portfolio, LinkedIn |
| Pinned repositories | 5 / 6 used, mismatched with Featured Work | **6 / 6** exact match with Featured Work |
| Original repos with descriptions | 14 / 55 (75% blank) | **100%** of public repos described |
| Original repos with GitHub topics | 0 / 55 | **100%** of flagship repos tagged (4–6 topics each) |
| Original repos with LICENSE | 0 / 55 | MIT `LICENSE` on all public flagships |
| Profile repo bot-commit spam | 234 hourly bot commits + 5 unused boilerplate scripts | **0** bot spam; clean organic commit graph |

---

## Month-by-Month Plan

### Week 1 — Immediate High-Leverage Fixes (Done / Ready to Apply)
1. **Push this cleaned `N-AVTEJ` repo**: Editorial Studio `README.md`, light/dark SVGs, zero bot-commit workflows, zero legacy junk.
2. **Deploy `portfolio/`**: Deploy `c:\Users\navtej\Downloads\N-AVTEJ-1\portfolio` to Vercel (`vercel --prod` inside `portfolio/`) or GitHub Pages, then link the live URL in your GitHub sidebar `Website` field and `README.md`.
3. **Run `tools/github_hygiene.ps1`**:
   ```powershell
   gh auth login
   .\tools\github_hygiene.ps1 -PortfolioUrl "https://<your-deployed-portfolio>.vercel.app" -Apply -CleanNoise
   ```
4. **Update your 6 Pinned Repositories** on `github.com/N-AVTEJ`:
   `devlens_git` · `BuildMate` · `BAT-sense` · `VelvetCycle_tracker_app` · `AutoDoc-ai-ForDevlopers` · `speed_meter_gps`
5. **Copy drop-in READMEs** from `docs/repo-readmes/` into `VelvetCycle_tracker_app` and `speed_meter_gps` (both currently have 0-byte READMEs).

### Month 1 — Naming Hygiene & License Compliance
- Rename typo/inconsistent flagship repos (GitHub automatically redirects old links, then update `README.md` and `portfolio/index.html`):
  - `AutoDoc-ai-ForDevlopers` → `autodoc-ai`
  - `Promptfordge` → `promptforge`
  - `speed_meter_gps` → `apex-moto-speedo`
  - `devlens_git` → `devlens-ai`
- Add an MIT `LICENSE` file to all 6 pinned repos (plus `Learnova-AI` and `PromptForge`).
- Fix `Apex Moto Speedo` demo entry UX: on desktop browsers where GPS permission is denied, default smoothly into a preview telemetry mode (or allow `?demo=1`) so recruiters testing on a laptop immediately see the Kalman-filtered gauge instead of an error modal.

### Month 2 — Engineering Rigor on Top 3 Flagships
Pick your **3 strongest interview anchors** (`DevLens AI`, `BuildMate`, `AutoDoc AI` or `Learnova AI`) and add what separates new-grad engineers from students:
- **Automated Tests + GitHub Actions CI**: Unit tests (Vitest/Jest or Pytest) running on every push with a clean workflow (`ci.yml`).
- **Architecture Diagram + Tradeoff Notes**: Add an `ARCHITECTURE.md` or README section explaining *why* you chose specific schemas, HMAC payment verification, rate limiting, or LLM structured-output validation.
- **`.env.example` + 3-command local setup**: Verify a stranger can clone and run each flagship locally in under 2 minutes.

### Month 3 — Organic Commit Cadence (Zero Fake Green Squares)
- Replace automated streak bots with **real, atomic feature commits** (3–5 meaningful commits/week across `PromptForge`, `DevLens v2`, and `VelvetCycle`).
- Write Conventional Commit messages (`feat:`, `fix:`, `test:`, `docs:`) — interviewers frequently run `git log --oneline -20` on pinned repos.
- Open Issues and Pull Requests *even on solo repos* for major milestones (e.g., `feat: add streaming AST analysis`) to demonstrate clean PR review hygiene.

### Month 4 — Open-Source Signal & Real-World Validation
- Submit **2–4 meaningful pull requests** to active open-source repositories you actually use (Next.js ecosystem, Expo/Android libraries, Python/FastAPI tools, or documentation/bug fixes).
- Even 1 merged PR in an external project adds massive external credibility during technical screening.

### Month 5 — Resume ↔ GitHub ↔ Portfolio 1:1 Alignment
- Ensure every project on your 1-page placement resume links directly to its corresponding **pinned GitHub repo** AND **live Vercel URL**.
- Add 1 concrete architectural or latency/accuracy metric you personally measured (e.g., API p95 latency, test coverage %, Lighthouse score) to each flagship README — never invented numbers.

### Month 6 — Pre-Placement Dry Run & Interview Readiness
- Run a link-checker across your README, portfolio, and top 6 repo READMEs (verify 0 broken links and 0 expired Vercel previews).
- Prepare a **3-minute whiteboard walkthrough** for each of your top 3 pinned repos:
  1. Problem & constraints
  2. Data model & failure modes (e.g., BuildMate webhook replay / payment verification; DevLens GitHub API rate-limit handling; VelvetCycle local encryption model)
  3. One thing you would redesign with 10x traffic.
