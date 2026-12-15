#!/usr/bin/env bash
# Configurable, verified runtime for a GitHub Linux x64 worker. No fixed project.
set -euo pipefail
manifest="${1:-render-project.json}"
[[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]
mapfile -t spec < <(python - "$manifest" <<'PY2'
import json,re,sys,urllib.parse
r=json.load(open(sys.argv[1]))['runtime']; assert r['kind']=='blender'
assert re.fullmatch(r'[0-9a-f]{64}',r['sha256']) and re.fullmatch(r'[0-9]+\.[0-9]+(?:\.[0-9]+)?',r['version'])
u=urllib.parse.urlsplit(r['url']); assert u.scheme=='https' and u.netloc and not u.username and not u.password and not u.query and not u.fragment
print(r['version']); print(r['sha256']); print(r['url'])
PY2
)
[[ ${#spec[@]} == 3 ]]
version="${spec[0]}"; hash="${spec[1]}"; url="${spec[2]}"
packages=(xvfb xauth libgl1 libgl1-mesa-dri libegl1 libxi6 libxrender1 libxfixes3 libxkbcommon0 libsm6 libice6 libxxf86vm1)
missing=(); for p in "${packages[@]}"; do if ! dpkg-query -W -f='${db:Status-Status}' "$p" 2>/dev/null | grep -qx installed; then missing+=("$p"); fi; done
if ! command -v ffmpeg >/dev/null || ! command -v ffprobe >/dev/null; then missing+=(ffmpeg); fi
if ((${#missing[@]})); then sudo apt-get -o Acquire::Retries=2 -o Acquire::http::Timeout=30 update -qq; sudo apt-get -o Acquire::Retries=2 -o Acquire::http::Timeout=30 install -y --no-install-recommends "${missing[@]}"; fi
cache="$HOME/.cache/renderctl/blender/$hash"; mkdir -p "$cache"; archive="$cache/archive.tar.xz"
check(){ [[ -s "$1" ]] && printf '%s  %s\n' "$hash" "$1" | sha256sum -c --status; }
if ! check "$archive"; then
 tmp=$(mktemp "$cache/.archive.XXXXXX"); trap 'rm -f "$tmp"' EXIT
 timeout 180 curl -fsSL --connect-timeout 10 --max-time 160 --retry 1 "$url" -o "$tmp"; check "$tmp"; mv "$tmp" "$archive"; trap - EXIT
fi
install_dir="$cache/installed"
if [[ ! -x "$install_dir/blender" || ! -f "$install_dir/.verified-$hash" ]]; then
  install_tmp=$(mktemp -d "$cache/.install.XXXXXX")
  tar -xJf "$archive" --strip-components=1 -C "$install_tmp"
  touch "$install_tmp/.verified-$hash"
  if [[ -d "$install_dir" ]]; then rm -rf "$install_dir"; fi
  mv "$install_tmp" "$install_dir"
fi
"$install_dir/blender" --version | sed -n '1p' | grep -E "^Blender ${version//./\\.}([[:space:]]|$)"
if [[ -n "${GITHUB_PATH:-}" ]]; then echo "$install_dir" >> "$GITHUB_PATH"; else printf '%s\n' "$install_dir"; fi
