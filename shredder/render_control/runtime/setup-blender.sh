#!/usr/bin/env bash
# Packaging adapter only: original package/runtime section from pinned setup.sh.
# Never fetch the EP02 city. Default to no historical artifact fallback.
set -euo pipefail
: "${RUNNER_TEMP:?GitHub runner environment required}"
: "${GITHUB_PATH:?GitHub runner environment required}"
[[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]
export RC1_BLENDER_ARTIFACT_ID="${RC1_BLENDER_ARTIFACT_ID:-0}"
packages=(xvfb xauth libgl1 libgl1-mesa-dri libegl1 libxi6 libxrender1 libxfixes3 libxkbcommon0 libsm6 libice6 libxxf86vm1)
missing=()
for package in "${packages[@]}"; do
  if ! dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null | grep -qx installed; then
    missing+=("$package")
  fi
done
if ! command -v ffmpeg >/dev/null || ! command -v ffprobe >/dev/null; then
  missing+=(ffmpeg)
fi
if (( ${#missing[@]} )); then
  sudo apt-get -o Acquire::Retries=2 -o Acquire::http::Timeout=30 update -qq
  sudo apt-get -o Acquire::Retries=2 -o Acquire::http::Timeout=30 install -y --no-install-recommends "${missing[@]}"
fi
cache="$HOME/.cache/bo-blender-5.0.1"
mkdir -p "$cache"
archive=blender-5.0.1-linux-x64.tar.xz
checksum=blender-5.0.1.sha256
# Exact upstream release checksum, verified against the official archive used in R3.
archive_sha=8019580ee1b7262e505f4196a00237ccf743c88d205b38d34201510676e60b09
fallback_id="${RC1_BLENDER_ARTIFACT_ID:-16258450948}"
start_blender=$SECONDS
verify_archive() {
  [[ -s "$1" ]] && printf "%s  %s\n" "$archive_sha" "$1" | sha256sum -c --status
}
if verify_archive "$cache/$archive"; then
  echo "BLENDER_SOURCE=cache"
else
  rm -f "$cache/$archive"
  tmp="$(mktemp -d "$cache/.download.XXXXXX")"
  trap 'rm -rf "$tmp"' EXIT
  fetched=0
  # Independent backup; expiry, access errors and corruption are nonfatal.
  if [[ "$fallback_id" =~ ^[1-9][0-9]*$ ]]; then
    echo "BLENDER_TRY=artifact:$fallback_id"
    t=$SECONDS
    if timeout --kill-after=5s 60s gh api "repos/$GITHUB_REPOSITORY/actions/artifacts/$fallback_id/zip" > "$tmp/runtime.zip" &&
       unzip -p "$tmp/runtime.zip" "$archive" > "$tmp/$archive" &&
       verify_archive "$tmp/$archive"; then
      echo "BLENDER_SOURCE=artifact elapsed=$((SECONDS-t))s"
      fetched=1
    else
      echo "BLENDER_FALLBACK=artifact_unavailable_or_invalid elapsed=$((SECONDS-t))s"
    fi
    rm -f "$tmp/runtime.zip"
  fi
  # A slow transfer must not occupy the runner for 14 minutes.
  if (( ! fetched )); then
    for base in https://mirror.blender.org/release/Blender5.0 https://download.blender.org/release/Blender5.0; do
      echo "BLENDER_TRY=$base"
      t=$SECONDS
      rm -f "$tmp/$archive"
      if timeout --kill-after=5s 65s curl -fsSL --connect-timeout 10 --max-time 60 --speed-time 15 --speed-limit 1048576 --retry 0 "$base/$archive" -o "$tmp/$archive" &&
         verify_archive "$tmp/$archive"; then
        echo "BLENDER_SOURCE=$base elapsed=$((SECONDS-t))s"
        fetched=1
        break
      fi
      echo "BLENDER_FALLBACK=source_failed elapsed=$((SECONDS-t))s"
    done
  fi
  (( fetched )) || { echo "Blender sources exhausted; stop this shard instead of hanging." >&2; exit 1; }
  mv "$tmp/$archive" "$cache/$archive"
  rm -rf "$tmp"
  trap - EXIT
fi
verify_archive "$cache/$archive"
printf "%s  %s\n" "$archive_sha" "$archive" > "$cache/$checksum"
echo "BLENDER_ARCHIVE_READY elapsed=$((SECONDS-start_blender))s"
tar -xf "$cache/$archive" -C "$RUNNER_TEMP"
echo "$RUNNER_TEMP/blender-5.0.1-linux-x64" >> "$GITHUB_PATH"
echo "BLENDER_READY elapsed=$((SECONDS-start_blender))s"

"$RUNNER_TEMP/blender-5.0.1-linux-x64/blender" --version | sed -n '1p' | grep -E '^Blender 5\.0\.1([[:space:]]|$)'
