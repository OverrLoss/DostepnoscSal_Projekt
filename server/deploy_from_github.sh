#!/bin/bash
# Auto-deploy produkcyjnego serwera z najnowszego Release na GitHub.
# Uruchamiany co kilka minut przez systemd timer. Nie wymaga sekretow ani runnera.
set -u
REPO="OverrLoss/DostepnoscSal_Projekt"

# Skrypt sam pobiera najnowsza wersje z main - nie trzeba go recznie wdrozyc na serwerze.
if [ -z "${DEPLOY_SELF_UPDATED:-}" ]; then
  self_tmp="/tmp/deploy_from_github_main.sh"
  if curl -fsSL --max-time 20 "https://raw.githubusercontent.com/$REPO/main/server/deploy_from_github.sh" -o "$self_tmp" && bash -n "$self_tmp"; then
    exec env DEPLOY_SELF_UPDATED=1 bash "$self_tmp" "$@"
  fi
  rm -f "$self_tmp"
fi

BASE="/opt/dostepnosc-sal"
MARKER="$BASE/.deployed_tag"
API="https://api.github.com/repos/$REPO/releases?per_page=20&x=$(date +%s)"

meta_list=$(curl -fsSL --max-time 20 "$API") || { echo "API GitHub niedostepne"; exit 0; }
tag=$(printf '%s' "$meta_list" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d[0].get("tag_name","") if d else "")' 2>/dev/null)
id=$(printf '%s' "$meta_list" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d[0].get("id","") if d else "")' 2>/dev/null)
[ -z "$tag" ] && { echo "Brak tagu w Release"; exit 0; }
meta=$(curl -fsSL --max-time 20 "https://api.github.com/repos/$REPO/releases/tags/$tag") || { echo "Szczegoly Release niedostepne"; exit 0; }
deployed=$(cat "$MARKER" 2>/dev/null || true)
marker_expected="$tag:$id"
if [ "$marker_expected" = "$deployed" ]; then exit 0; fi

echo "Nowa wersja: $tag release=$id (poprzednia: ${deployed:-brak})"
tmp=$(mktemp -d)
mkdir -p "$BASE"
cp -a "$BASE" "$tmp/backup"

curl -fsSL --max-time 120 "https://github.com/$REPO/archive/refs/tags/$tag.tar.gz" -o "$tmp/src.tgz" || { rm -rf "$tmp"; exit 1; }
tar -xzf "$tmp/src.tgz" -C "$tmp" || { rm -rf "$tmp"; exit 1; }
src=$(find "$tmp" -maxdepth 1 -type d -name 'DostepnoscSal_Projekt-*' | head -1)
[ -z "$src" ] && { rm -rf "$tmp"; exit 1; }

# Baza, APK, firmware i SPA zostaja lokalne (nie sa w repozytorium)
rsync -a --delete \
  --exclude '.git' --exclude '.cloudflared' --exclude '.deployed_tag' --exclude '.venv' \
  --exclude 'server/rooms_backend.db' --exclude 'server/*.db' \
  --exclude 'server/*.apk' --exclude 'server/*firmware*.bin' --exclude 'build' \
  "$src/" "$BASE/" || { rm -rf "$BASE"; cp -a "$tmp/backup" "$BASE"; rm -rf "$tmp"; exit 1; }

apk_url=$(printf '%s' "$meta" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(next((a["browser_download_url"] for a in d.get("assets",[]) if a["name"].endswith(".apk")), ""))' 2>/dev/null)
if [ -n "$apk_url" ]; then
  curl -fsSL --max-time 180 "$apk_url" -o "$BASE/server/DostepnoscSal.apk" || echo "Ostrzezenie: nie pobrano APK"
fi

# Web SPA jako asset Release (opcjonalnie)
web_url=$(printf '%s' "$meta" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(next((a["browser_download_url"] for a in d.get("assets",[]) if a["name"].startswith("web_") and a["name"].endswith(".zip")), ""))' 2>/dev/null)
if [ -n "$web_url" ]; then
  mkdir -p "$tmp/web" && curl -fsSL --max-time 180 "$web_url" -o "$tmp/web.zip" && \
    python3 -c 'import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])' "$tmp/web.zip" "$tmp/web" && \
    rsync -a --delete --exclude '*.apk' "$tmp/web/" "$BASE/build/web/" || \
    echo "Ostrzezenie: nie zaktualizowano SPA"
fi

# Firmware jako assety Release - nadpisuje lokalne binarki uzywane przez OTA
for fw in cyd_firmware.bin esp8266_firmware.bin; do
  fw_url=$(printf '%s' "$meta" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(next((a["browser_download_url"] for a in d.get("assets",[]) if a["name"]==sys.argv[1]), ""))' "$fw" 2>/dev/null)
  if [ -n "$fw_url" ]; then
    curl -fsSL --max-time 180 "$fw_url" -o "$BASE/server/$fw" || { echo "ERROR: nie pobrano $fw"; rm -rf "$BASE"; cp -a "$tmp/backup" "$BASE"; rm -rf "$tmp"; exit 1; }
  else
    echo "Ostrzezenie: brak assetu $fw w Release"
  fi
done

printf '%s' "$marker_expected" > "$MARKER"
systemctl restart dostepnosc-sal
sleep 4
if curl -fsS --max-time 5 http://127.0.0.1:8081/api/v1/health >/dev/null; then
  echo "Wdrozono $tag"
  rm -rf "$tmp"
  exit 0
fi

echo "Health nie odpowiada - rollback do ${deployed:-poprzedniego stanu}"
rm -rf "$BASE" && cp -a "$tmp/backup" "$BASE"
if [ -n "$deployed" ]; then printf '%s' "$deployed" > "$MARKER"; else rm -f "$MARKER"; fi
systemctl restart dostepnosc-sal
rm -rf "$tmp"
exit 1
