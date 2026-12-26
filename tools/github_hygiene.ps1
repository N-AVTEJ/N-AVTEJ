<#
.SYNOPSIS
    Audits and updates GitHub profile metadata and repository hygiene for N-AVTEJ.
    Runs in DRY-RUN mode by default. Pass -Apply after running `gh auth login`.

.USAGE
    # Preview all planned changes (no writes):
    .\tools\github_hygiene.ps1

    # Execute metadata updates (descriptions, topics, homepages, sidebar bio):
    .\tools\github_hygiene.ps1 -Apply

    # Also archive/private the noisy stub/duplicate/fork repos:
    .\tools\github_hygiene.ps1 -Apply -CleanNoise
#>
param(
    [switch]$Apply,
    [switch]$CleanNoise,
    [string]$PortfolioUrl = "",
    [string]$LinkedInUrl = ""
)

$ErrorActionPreference = "Stop"
$Owner = "N-AVTEJ"

function Invoke-GhAction {
    param([string]$Label, [string[]]$ArgsList)
    if ($Apply) {
        Write-Host "[APPLY] $Label" -ForegroundColor Green
        & gh @ArgsList
    } else {
        Write-Host "[DRY-RUN] $Label" -ForegroundColor Cyan
        Write-Host "          gh $($ArgsList -join ' ')" -ForegroundColor DarkGray
    }
}

if ($Apply) {
    if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
        throw "GitHub CLI (gh) is required. Install via: winget install GitHub.cli"
    }
    gh auth status | Out-Null
}

Write-Host "`n=== 1. PROFILE SIDEBAR METADATA ===" -ForegroundColor Yellow
$Bio = "Full-Stack & AI Engineer | B.Tech CS '28, Hyderabad. Building Next.js, TypeScript, Python & LLM systems end to end."
if ($Bio.Length -gt 160) { throw "Bio exceeds GitHub's 160-character limit ($($Bio.Length))." }

$profileArgs = @(
    "api", "-X", "PATCH", "/user",
    "-f", "name=Navtej Madipadiga",
    "-f", "bio=$Bio",
    "-f", "location=Hyderabad, India",
    "-f", "company=Aurora University (B.Tech CS '28)",
    "-F", "hireable=true"
)
if ($PortfolioUrl) { $profileArgs += @("-f", "blog=$PortfolioUrl") }
Invoke-GhAction "Update GitHub sidebar bio, location, company, hireable" $profileArgs

Write-Host "`n=== 2. FLAGSHIP & CORE REPO METADATA (DESCRIPTIONS, HOMEPAGES, TOPICS) ===" -ForegroundColor Yellow
$Flagships = @(
    @{
        Repo = "devlens_git"
        Desc = "Developer career intelligence platform scoring GitHub profiles across six engineering dimensions with Gemini API roadmaps."
        Home = "https://devlens-git.vercel.app"
        Topics = @("nextjs", "react", "gemini-api", "developer-tools", "threejs", "ai")
    },
    @{
        Repo = "BuildMate"
        Desc = "Escrow-style student project marketplace with locked scope, server-verified Razorpay HMAC payments, OAuth, and RBAC."
        Home = "https://nbuildmate.vercel.app"
        Topics = @("typescript", "razorpay", "rbac", "oauth", "marketplace", "full-stack")
    },
    @{
        Repo = "BAT-sense"
        Desc = "Motion-controlled smartphone cricket game using deterministic gyroscope and accelerometer swing-to-shot physics."
        Home = "https://bat-sense-two.vercel.app"
        Topics = @("javascript", "gyroscope", "devicemotion", "web-audio", "game")
    },
    @{
        Repo = "VelvetCycle_tracker_app"
        Desc = "Privacy-first native Android period tracker built in Kotlin with calculator disguise lock, encrypted local storage, and Hindi/Telugu support."
        Home = ""
        Topics = @("kotlin", "android", "privacy-first", "health-tech", "mobile-app")
    },
    @{
        Repo = "AutoDoc-ai-ForDevlopers"
        Desc = "Automated code documentation generator with drift detection across Gemini, Claude, and OpenAI providers."
        Home = ""
        Topics = @("javascript", "llm", "documentation", "gemini-api", "claude-api", "developer-tools")
    },
    @{
        Repo = "speed_meter_gps"
        Desc = "Apex Moto Speedo: Kalman-filtered motorcycle GPS speedometer PWA with jump rejection and dropout watchdog."
        Home = "https://speedmetergps.vercel.app"
        Topics = @("pwa", "javascript", "geolocation", "kalman-filter", "speedometer")
    },
    @{
        Repo = "Promptfordge"
        Desc = "Interactive prompt engineering academy with structured modules and live AI evaluation labs."
        Home = ""
        Topics = @("typescript", "react", "prompt-engineering", "ai", "edtech")
    },
    @{
        Repo = "Learnova-AI"
        Desc = "AI-assisted adaptive learning platform with interactive concept mastery graphs and structured study paths."
        Home = "https://learnova-ai-omega.vercel.app"
        Topics = @("python", "ai", "edtech", "adaptive-learning")
    },
    @{
        Repo = "Algo-Visualizer"
        Desc = "Interactive algorithm visualizer for graph pathfinding and sorting routines built in TypeScript."
        Home = "https://algo-visualizer-main.vercel.app"
        Topics = @("typescript", "algorithms", "data-structures", "visualization")
    },
    @{
        Repo = "pharmacy_protect"
        Desc = "Dual-portal pharmacy management system using Flask and normalized 3NF MySQL schema with triggers, stored procedures, and views."
        Home = ""
        Topics = @("flask", "mysql", "python", "sql", "full-stack")
    },
    @{
        Repo = "Java_Secure-Intelligent-Password-Manager"
        Desc = "Encrypted Java credential vault with strength scoring and intelligent password generation."
        Home = ""
        Topics = @("java", "security", "cryptography", "password-manager")
    },
    @{
        Repo = "Movie_recommendation_system"
        Desc = "Hybrid movie recommendation engine combining collaborative filtering and content-based cosine similarity in Streamlit."
        Home = ""
        Topics = @("python", "scikit-learn", "streamlit", "machine-learning", "recommender-system")
    }
)

foreach ($f in $Flagships) {
    $editArgs = @("repo", "edit", "$Owner/$($f.Repo)", "--description", $f.Desc)
    if ($f.Home) { $editArgs += @("--homepage", $f.Home) }
    foreach ($topic in $f.Topics) { $editArgs += @("--add-topic", $topic) }
    Invoke-GhAction "Update metadata & topics for $($f.Repo)" $editArgs
}

Write-Host "`n=== 3. NOISE CLEANUP CANDIDATES (35 REPOS TO PRIVATE OR ARCHIVE) ===" -ForegroundColor Yellow
$WidgetForksToDeleteOrArchive = @(
    "github-readme-stats",
    "github-readme-streak-stats",
    "github-profile-trophy"
)

$StubsAndPracticeToPrivate = @(
    "learnova-AIv2",
    "scrollanimation-page-real-estate",
    "scrollanimation-page-real-estate-summit",
    "landing_page_scroll_building",
    "api-and-rag-based-code-",
    "Day-2-landing-page",
    "Day-3-loginand-sign-page",
    "clock-",
    "blog_website-",
    "Open_Weather_Map",
    "rock_paper_scgame-",
    "Client_Project",
    "dashboard",
    "college--website-using-html-css",
    "microsopy_steamlit_",
    "null_class-client",
    "ai-resume-builder-",
    "BAT-senseTestUpdates",
    "Medicene_reminder",
    "mediminder",
    "MediMind",
    "Personal-portfolio",
    "portfolio_template",
    "QR--genrator",
    "djikstraas-algro_code",
    "lamborgini-landing-page",
    "defender-110-v8",
    "defender-scrollanimation--landing-page",
    "Ecommerce-fashion-website",
    "premium-theater-view",
    "LUSTRE-3D-Website",
    "studymind_gpt_challlange"
)

if ($CleanNoise) {
    foreach ($r in $WidgetForksToDeleteOrArchive) {
        Invoke-GhAction "Archive forked widget repo $r (consider deleting in GitHub Settings)" @("repo", "archive", "$Owner/$r", "--yes")
    }
    foreach ($r in $StubsAndPracticeToPrivate) {
        Invoke-GhAction "Set low-signal / duplicate / practice repo $r to PRIVATE" @("repo", "edit", "$Owner/$r", "--visibility", "private", "--accept-visibility-change-consequences")
    }
} else {
    Write-Host "Skipped noise cleanup. Re-run with -Apply -CleanNoise to archive 3 widget forks and set $($StubsAndPracticeToPrivate.Count) practice/duplicate/stub repos to Private." -ForegroundColor DarkYellow
}

Write-Host "`n=== 4. MANUAL 2-MINUTE CHECKLIST (GITHUB WEB UI) ===" -ForegroundColor Yellow
Write-Host "1. Pin these exact 6 repos on https://github.com/$Owner :"
Write-Host "   1) devlens_git  2) BuildMate  3) BAT-sense  4) VelvetCycle_tracker_app  5) AutoDoc-ai-ForDevlopers  6) speed_meter_gps"
Write-Host "2. Add your LinkedIn URL under Settings -> Profile -> Social accounts."
Write-Host "3. Optional clean renames (GitHub auto-redirects old URLs):"
Write-Host "   - AutoDoc-ai-ForDevlopers -> autodoc-ai"
Write-Host "   - Promptfordge            -> promptforge"
Write-Host "   - speed_meter_gps         -> apex-moto-speedo"
Write-Host "   (After renaming, update links in README.md and portfolio/index.html.)"
Write-Host ""
