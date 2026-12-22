#!/usr/bin/env bash
# publish.sh <branch> <dir> <message> : replaces a picture-only branch with the files in <dir>
set -euo pipefail
cd "$2"
echo '{"git":{"deploymentEnabled":false}}' > vercel.json # these branches hold pictures, not the live banner
git init -q -b "$1"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add .
git commit -q -m "$3"
git push -q --force "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" "$1"
git rev-parse HEAD
