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

apk_info=$(printf '%s' "$meta" | python3 -c 'import json,sys; d=json.load(sys.stdin); a=next((x for x in d.get("assets",[]) if x["name"].endswith(".apk")),None); print((a["browser_download_url"]+"|"+str(a["size"])) if a else "|")' 2>/dev/null)
apk_url="${apk_info%%|*}"; apk_size="${apk_info##*|}"
if [ -n "$apk_url" ]; then
  curl -fsSL --max-time 180 "$apk_url" -o "$BASE/server/DostepnoscSal.apk" || { echo "Ostrzezenie: nie pobrano APK"; }
  if [ -f "$BASE/server/DostepnoscSal.apk" ] && [ -n "$apk_size" ] && [ "$(wc -c < "$BASE/server/DostepnoscSal.apk")" != "$apk_size" ]; then
    echo "ERROR: zly rozmiar APK"; rm -rf "$BASE"; cp -a "$tmp/backup" "$BASE"; rm -rf "$tmp"; exit 1
  fi
fi

# Web SPA jako asset Release (opcjonalnie)
web_info=$(printf '%s' "$meta" | python3 -c 'import json,sys; d=json.load(sys.stdin); a=next((x for x in d.get("assets",[]) if x["name"].startswith("web_") and x["name"].endswith(".zip")),None); print((a["browser_download_url"]+"|"+str(a["size"])) if a else "|")' 2>/dev/null)
web_url="${web_info%%|*}"; web_size="${web_info##*|}"
if [ -n "$web_url" ]; then
  mkdir -p "$tmp/web" && curl -fsSL --max-time 180 "$web_url" -o "$tmp/web.zip" || { echo "ERROR: nie pobrano SPA"; rm -rf "$BASE"; cp -a "$tmp/backup" "$BASE"; rm -rf "$tmp"; exit 1; }
  if [ -n "$web_size" ] && [ "$(wc -c < "$tmp/web.zip")" != "$web_size" ]; then
    echo "ERROR: zly rozmiar SPA"; rm -rf "$BASE"; cp -a "$tmp/backup" "$BASE"; rm -rf "$tmp"; exit 1
  fi
  python3 -c 'import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])' "$tmp/web.zip" "$tmp/web" &&     rsync -a --delete --exclude '*.apk' "$tmp/web/" "$BASE/build/web/" ||     echo "Ostrzezenie: nie zaktualizowano SPA"
fi

# Firmware jako assety Release - nadpisuje lokalne binarki uzywane przez OTA
for fw in cyd_firmware.bin esp8266_firmware.bin; do
  fw_info=$(printf '%s' "$meta" | python3 -c 'import json,sys; d=json.load(sys.stdin); a=next((x for x in d.get("assets",[]) if x["name"]==sys.argv[1]),None); print((a["browser_download_url"]+"|"+str(a["size"])) if a else "|")' "$fw" 2>/dev/null)
  fw_url="${fw_info%%|*}"; fw_size="${fw_info##*|}"
  if [ -n "$fw_url" ]; then
    curl -fsSL --max-time 180 "$fw_url" -o "$BASE/server/$fw" || { echo "ERROR: nie pobrano $fw"; rm -rf "$BASE"; cp -a "$tmp/backup" "$BASE"; rm -rf "$tmp"; exit 1; }
    if [ -n "$fw_size" ] && [ "$(wc -c < "$BASE/server/$fw")" != "$fw_size" ]; then
      echo "ERROR: zly rozmiar $fw"; rm -rf "$BASE"; cp -a "$tmp/backup" "$BASE"; rm -rf "$tmp"; exit 1
    fi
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
