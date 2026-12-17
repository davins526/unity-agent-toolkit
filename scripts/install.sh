#!/usr/bin/env bash
# Unity Agent Toolkit — installer for macOS / Linux (and Git-Bash on Windows).
#
# Copies the skill library into a shared directory and prints the Hermes wiring steps.
# It never edits your Hermes config automatically: the config patch is done by
# scripts/patch_config.py, which you run explicitly (see docs/INSTALL.md).
#
# Usage:
#   bash scripts/install.sh                       # ~/.hermes/shared-skills/unity
#   bash scripts/install.sh /opt/unity-skills      # custom location
#   HERMES_HOME=/tmp/hermes-test bash scripts/install.sh /tmp/unity-skills
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
hermes_home="${HERMES_HOME:-$HOME/.hermes}"
skills_dir="${1:-$hermes_home/shared-skills/unity}"

echo "[toolkit] repo       : $repo"
echo "[toolkit] hermes home: $hermes_home"
echo "[toolkit] skills dir : $skills_dir"

mkdir -p "$skills_dir"
cp -R "$repo/skills/." "$skills_dir/"
echo "[toolkit] skills copied"

count=$(find "$skills_dir" -name SKILL.md | wc -l | tr -d ' ')
echo "[toolkit] SKILL.md files: $count"

if command -v python3 >/dev/null 2>&1; then
  python3 "$repo/scripts/verify_skills.py" --skills-dir "$skills_dir" || true
else
  echo "[toolkit] python3 not found — skipping skill verification"
fi

cat <<EOF

Next steps
  1) add the library to a profile (Hermes):
       python3 $repo/scripts/patch_config.py --config "\$HERMES_HOME/profiles/<role>/config.yaml" \\
           --skills-dir "$skills_dir" --role <role>
  2) copy profiles/<role>/SOUL.md into the same profile directory
  3) add mcp-unity to platform_toolsets.cli and the mcp_servers.unity block
     (see profiles/<role>/config.fragment.yaml)
  4) open a new session so the MCP toolset is registered
EOF
