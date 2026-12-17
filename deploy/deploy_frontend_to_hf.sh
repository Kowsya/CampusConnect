#!/usr/bin/env bash
# Usage: ./deploy/deploy_frontend_to_hf.sh <hf-username> <space-name> <backend-url>
# Prereqs: a Static Space already created on huggingface.co, and git logged in with an HF write token.
set -euo pipefail
USER_NAME="${1:?hf username}"; SPACE="${2:?space name}"; API_URL="${3:?backend url, e.g. https://campusconnect-api.onrender.com}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
( cd "$ROOT/frontend" && npm ci --silent && VITE_API_URL="$API_URL" npm run build )
WORK="$(mktemp -d)"
git clone "https://huggingface.co/spaces/$USER_NAME/$SPACE" "$WORK/space"
find "$WORK/space" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
cp -r "$ROOT/frontend/dist/." "$WORK/space/"
cp "$ROOT/deploy/hf-space/README.md" "$WORK/space/README.md"
cd "$WORK/space" && git add -A && git commit -m "Deploy CampusConnect frontend" && git push
echo "Live at: https://${USER_NAME}-${SPACE}.hf.space"
