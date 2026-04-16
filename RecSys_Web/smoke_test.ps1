param(
  [string]$PythonExe = "D:\Program\miniconda3\envs\bishe\python.exe",
  [switch]$SkipFrontendBuild
)

$ErrorActionPreference = "Stop"

function Step($msg) {
  Write-Host "`n=== $msg ===" -ForegroundColor Cyan
}

function Ok($msg) {
  Write-Host "[OK] $msg" -ForegroundColor Green
}

function WarnMsg($msg) {
  Write-Host "[WARN] $msg" -ForegroundColor Yellow
}

function Fail($msg) {
  Write-Host "[FAIL] $msg" -ForegroundColor Red
  exit 1
}

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

Step "Check Python executable"
if (-not (Test-Path $PythonExe)) {
  Fail "Python not found: $PythonExe"
}
& $PythonExe --version
if ($LASTEXITCODE -ne 0) {
  Fail "Python command failed"
}
Ok "Python is ready: $PythonExe"

Step "Backend API smoke test"
$pyCode = @'
import json
import sys

try:
    import app
except Exception as e:
    print(json.dumps({"ok": False, "step": "import_app", "error": str(e)}, ensure_ascii=False))
    sys.exit(1)

c = app.app.test_client()
route_set = {str(r.rule) for r in app.app.url_map.iter_rules()}
checks = [
    ("health", "/api/health", 200, lambda j: bool(j.get("success"))),
    ("search_anime", "/api/search?type=anime&q=CLANNAD&limit=2", 200, lambda j: bool(j.get("success"))),
    ("search_manga", "/api/search?type=manga&q=One%20Piece&limit=2", 200, lambda j: bool(j.get("success"))),
    ("bangumi_route", "/api/personal/bangumi?bangumi_user=&topn=12&model=final", 400, lambda j: j.get("message") == "missing_bangumi_user"),
]

results = []
ok = True
for name, url, expected_code, checker in checks:
    try:
        resp = c.get(url)
        payload = resp.json if isinstance(resp.json, dict) else {}
        pass_code = (resp.status_code == expected_code)
        pass_logic = checker(payload)
        pass_all = bool(pass_code and pass_logic)
        if not pass_all:
            ok = False
        results.append({
            "name": name,
            "status": resp.status_code,
            "expected": expected_code,
            "pass": pass_all,
            "message": payload.get("message", ""),
        })
    except Exception as e:
        ok = False
        results.append({"name": name, "pass": False, "error": str(e)})

results.append({
    "name": "route_exists_steam_personal",
    "pass": ("/api/game/personal/steam" in route_set),
    "status": "present" if ("/api/game/personal/steam" in route_set) else "missing",
})
results.append({
    "name": "route_exists_bangumi_personal",
    "pass": ("/api/personal/bangumi" in route_set),
    "status": "present" if ("/api/personal/bangumi" in route_set) else "missing",
})
if not results[-1]["pass"] or not results[-2]["pass"]:
    ok = False

print(json.dumps({"ok": ok, "results": results}, ensure_ascii=False))
sys.exit(0 if ok else 2)
'@

$backendOut = $pyCode | & $PythonExe -
if ($LASTEXITCODE -ne 0) {
  Write-Host $backendOut
  Fail "Backend smoke test failed"
}

Write-Host $backendOut
Ok "Backend smoke test passed"

if ($SkipFrontendBuild) {
  WarnMsg "Frontend build check skipped"
  Ok "Smoke test complete"
  exit 0
}

Step "Frontend build check"
$frontendDir = Join-Path $root "frontend"
if (-not (Test-Path (Join-Path $frontendDir "package.json"))) {
  Fail "frontend/package.json not found: $frontendDir"
}

Push-Location $frontendDir
try {
  npm run build
  if ($LASTEXITCODE -ne 0) {
    Fail "Frontend build failed"
  }
} finally {
  Pop-Location
}

Ok "Frontend build passed"
Ok "Smoke test complete"
