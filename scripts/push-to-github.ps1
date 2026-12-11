# Push this project to GitHub.
# Run it yourself. The assistant never executes it on your machine.
#
# Usage (from the project root):
#   powershell -ExecutionPolicy Bypass -File scripts/push-to-github.ps1
#
# Requires: git installed and GitHub credentials configured
# (Git Credential Manager, or `gh auth login`).

param(
    [string]$Remote  = "https://github.com/bys10306-create/special-octo-waddle.git",
    [string]$Branch  = "main",
    [string]$Message = "chore: initial project scaffold"
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "git is not installed. Get it from https://git-scm.com/download/win"
}

if (-not (Test-Path ".git")) {
    git init
}

git add -A

$staged = git status --porcelain
if ($staged) {
    git commit -m $Message
} else {
    Write-Host "Nothing to commit."
}

$remotes = @(git remote 2>$null)
if ($remotes -contains "origin") {
    git remote set-url origin $Remote
} else {
    git remote add origin $Remote
}

git branch -M $Branch
git push -u origin $Branch

Write-Host "Done. Now open the Actions tab on GitHub to watch the CI run."
