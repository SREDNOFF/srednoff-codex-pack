#!/usr/bin/env bash
set -euo pipefail

script_dir="$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)"
local_package_root="$(CDPATH='' cd -- "$script_dir/.." && pwd -P)"
codex_home="${CODEX_HOME:-$HOME/.codex}"
global_template_dir="$codex_home/templates/codex-md-os"

if [ -f "$local_package_root/.srednoff-package.json" ] && [ -d "$local_package_root/.codex/skills" ]; then
  template_dir="$local_package_root"
elif [ -f "$global_template_dir/.srednoff-package.json" ]; then
  template_dir="$global_template_dir"
else
  printf '%s\n' 'Clean Srednoff OS distribution template not found; use the distribution init script.' >&2
  exit 1
fi

find_powershell() {
  if command -v pwsh >/dev/null 2>&1; then
    printf '%s\n' "pwsh"
    return 0
  fi
  if command -v powershell >/dev/null 2>&1; then
    printf '%s\n' "powershell"
    return 0
  fi
  return 1
}

target_input="${1:-.}"
mkdir -p "$target_input"
target_dir="$(CDPATH='' cd -- "$target_input" && pwd -P)"
project_dir="$target_dir"

if git_root="$(git -C "$target_dir" rev-parse --show-toplevel 2>/dev/null)"; then
  git_root="$(CDPATH='' cd -- "$git_root" && pwd -P)"
  home_dir="$(CDPATH='' cd -- "$HOME" && pwd -P)"
  case "$git_root" in
    "$home_dir"|/|[A-Za-z]:/)
      printf 'warning: git root resolved to %s; using requested directory %s instead\n' "$git_root" "$target_dir"
      ;;
    *)
      project_dir="$git_root"
      ;;
  esac
fi

fresh_skills="true"
if [ -d "$project_dir/.codex/skills" ]; then fresh_skills="false"; fi
native_preexisting="false"
if [ -e "$project_dir/.agents/skills" ]; then native_preexisting="true"; fi

if command -v python3 >/dev/null 2>&1; then
  python_cmd="python3"
elif command -v python >/dev/null 2>&1; then
  python_cmd="python"
else
  printf '%s\n' 'Python is required for project initialization.' >&2
  exit 1
fi

init_args=(--package "$template_dir" --project "$project_dir" --apply)
if [ "${SREDNOFF_LEGACY_DISCOVERY:-0}" = "1" ]; then init_args+=(--legacy-discovery); fi
if "$python_cmd" "$template_dir/scripts/init_project_files.py" "${init_args[@]}"; then
  :
else
  result=$?
  if [ "$result" -eq 10 ]; then exit 0; fi
  exit "$result"
fi

project_skills_root="$project_dir/.codex/skills"
project_skill_index="$project_dir/.codex/skill-index.json"
"$python_cmd" "$template_dir/scripts/skill_catalog.py" index --skills-root "$project_skills_root" --relative-base "$project_dir" --output "$project_skill_index"

if [ "$native_preexisting" = "true" ] || [ "${SREDNOFF_SKIP_NATIVE_SKILLS:-0}" = "1" ]; then
  printf '%s\n' 'Native skills kept unchanged. Use the explicit profile command to install selected skills.'
else
  "$python_cmd" "$template_dir/scripts/skill_catalog.py" profile --skills-root "$template_dir/.codex/skills" --project "$project_dir" "--brief=${2:-}" --max-skills 12 --install
fi

if [ "$fresh_skills" = "true" ] && [ "${SREDNOFF_LEGACY_DISCOVERY:-0}" != "1" ]; then
  "$python_cmd" "$template_dir/scripts/compact_skill_discovery.py" --package "$template_dir" --previous-package "$template_dir" --active-root "$project_skills_root" --apply
fi

printf '\nSrednoff OS initialized in:\n  %s\n' "$project_dir"

status_script="$codex_home/scripts/srednoff-os-status.ps1"
if [ -f "$status_script" ] && powershell_cmd="$(find_powershell)"; then
  "$powershell_cmd" -ExecutionPolicy Bypass -File "$status_script" -ProjectPath "$project_dir"
elif [ -f "$status_script" ]; then
  printf 'skip status check: PowerShell not found\n'
fi
