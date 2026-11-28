#!/usr/bin/env bash
# Fills in links that depend on the GitHub account at deploy time, so the
# source never contains placeholders. Inputs (env): OWNER, REPO, LINKEDIN_URL, QA_REPO_NAME
set -euo pipefail
owner_lc="${OWNER,,}"; repo_lc="${REPO,,}"
if [ "$repo_lc" = "${owner_lc}.github.io" ]; then BASE="https://${owner_lc}.github.io"; else BASE="https://${owner_lc}.github.io/${REPO}"; fi
# The PROFILE settings live in assets/js/main.js and in the copy embedded in every page
FILES=$(find . \( -name '*.html' -o -path './assets/js/main.js' \) -not -path './.git/*')
for f in $FILES; do
  sed -i "s#  github: \"\",#  github: \"https://github.com/${OWNER}\",#" "$f"
  sed -i "s#  qaRepo: \"\"#  qaRepo: \"https://github.com/${OWNER}/${QA_REPO_NAME}\"#" "$f"
  if [ -n "${LINKEDIN_URL:-}" ]; then sed -i "s#  linkedin: \"\",#  linkedin: \"${LINKEDIN_URL}\",#" "$f"; fi
done
# absolute social preview image (LinkedIn needs an absolute URL)
find . -name '*.html' -not -path './.git/*' -exec sed -i -E "s#content=\"(\.\./|/)?assets/og-image\.png\"#content=\"${BASE}/assets/og-image.png\"#" {} +
# root-relative links in 404.html when the site lives under /REPO
if [ "$BASE" != "https://${owner_lc}.github.io" ]; then sed -i -E "s#(href|src)=\"/#\1=\"/${REPO}/#g" 404.html; fi
echo "Configured for ${BASE}"
