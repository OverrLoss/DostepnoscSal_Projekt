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
LOCK="/tmp/deploy_from_github.lock"

# Jeden deploy naraz - dublowany timer nie moze podmienic plikow w trakcie wdrozenia.
exec 9>"$LOCK"
if ! flock -n 9; then
  echo "Inny deploy trwa - pomijam ten przebieg"
  exit 0
fi

meta_list=$(curl -fsSL --max-time 20 "$API") || { echo "API GitHub niedostepne"; exit 0; }
tag=$(printf '%s' "$meta_list" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d[0].get("tag_name","") if d else "")' 2>/dev/null)
id=$(printf '%s' "$meta_list" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d[0].get("id","") if d else "")' 2>/dev/null)
[ -z "$tag" ] && { echo "Brak tagu w Release"; exit 0; }
meta=$(curl -fsSL --max-time 20 "https://api.github.com/repos/$REPO/releases/tags/$tag") || { echo "Szczegoly Release niedostepne"; exit 0; }
deployed=$(cat "$MARKER" 2>/dev/null || true)
marker_expected="$tag:$id"
if [ "$marker_expected" = "$deployed" ]; then exit 0; fi

# Release bez wymaganych assetow (APK + SPA) nie moze wywolywac serii nieudanych
# wdrozen i restartow. Taki Release jest pomijany do czasu uzupelnienia assetow.
complete=$(printf '%s' "$meta" | python3 -c '
import json,sys
d=json.load(sys.stdin)
names=[a.get("name","") for a in d.get("assets",[])]
has_apk=any(n.endswith(".apk") for n in names)
has_web=any(n.startswith("web_") and n.endswith(".zip") for n in names)
print(1 if has_apk and has_web else 0)
' 2>/dev/null || echo 0)
if [ "$complete" != "1" ]; then
  echo "Release $tag niekompletny (brak APK lub SPA) - czekam na assety, produkcja bez zmian"
  exit 0
fi

echo "Nowa wersja: $tag release=$id (poprzednia: ${deployed:-brak})"
tmp=$(mktemp -d)
mkdir -p "$BASE"

# Kopia tylko kodu i SPA. Baza, APK i firmware zostaja nietkniete przy rollbacku.
mkdir -p "$tmp/backup"
if [ -n "$(ls -A "$BASE" 2>/dev/null)" ]; then
  rsync -a --exclude 'server/*.db' --exclude 'server/*.db-*' --exclude '*.apk' --exclude '*.bin' \
    "$BASE/" "$tmp/backup/" || { rm -rf "$tmp"; exit 1; }
fi

rollback() {
  echo "ROLLBACK: $1"
  rsync -a --delete --exclude 'server/*.db' --exclude 'server/*.db-*' --exclude '*.apk' --exclude '*.bin' \
    "$tmp/backup/" "$BASE/" || true
  if [ -n "$deployed" ]; then printf '%s' "$deployed" > "$MARKER"; else rm -f "$MARKER"; fi
  systemctl restart dostepnosc-sal
  rm -rf "$tmp"
  exit 1
}

# Pobiera asset i weryfikuje rozmiar oraz skrot sha256 z API GitHuba (jesli dostepny).
download_asset() {
  url=$1; out=$2; size=$3; digest=$4; label=$5
  curl -fsSL --max-time 180 "$url" -o "$out" || { echo "ERROR: nie pobrano $label"; return 1; }
  if [ -n "$size" ] && [ "$(wc -c < "$out" | tr -d '[:space:]')" != "$size" ]; then
    echo "ERROR: zly rozmiar $label"; return 1
  fi
  case "$digest" in
    sha256:*)
      expected="${digest#sha256:}"
      actual=$(sha256sum "$out" | cut -d' ' -f1)
      if [ "$actual" != "$expected" ]; then
        echo "ERROR: zly skrot sha256 $label"; return 1
      fi
      ;;
  esac
  return 0
}

curl -fsSL --max-time 120 "https://github.com/$REPO/archive/refs/tags/$tag.tar.gz" -o "$tmp/src.tgz" || rollback "nie pobrano kodu zrodlowego"
tar -xzf "$tmp/src.tgz" -C "$tmp" || rollback "nie rozpakowano kodu zrodlowego"
src=$(find "$tmp" -maxdepth 1 -type d -name 'DostepnoscSal_Projekt-*' | head -1)
[ -z "$src" ] && rollback "brak katalogu z kodem"

# Baza, APK, firmware i SPA zostaja lokalne (nie sa w repozytorium)
rsync -a --delete \
  --exclude '.git' --exclude '.cloudflared' --exclude '.deployed_tag' --exclude '.venv' \
  --exclude 'server/*.db' --exclude 'server/*.db-*' \
  --exclude 'server/*.apk' --exclude 'server/*firmware*.bin' --exclude 'build' \
  "$src/" "$BASE/" || rollback "nie zsynchronizowano kodu"

# Kopia bazy przed restartem - rollback przywraca tylko kod, więc dane chroni backup.
python3 "$BASE/server/backup_db.py" --keep 7 >> "$BASE/backup.log" 2>&1 \
  || echo "Ostrzezenie: kopia bazy nie powiodla sie (patrz $BASE/backup.log)"

apk_info=$(printf '%s' "$meta" | python3 -c 'import json,sys; d=json.load(sys.stdin); a=next((x for x in d.get("assets",[]) if x["name"].endswith(".apk")),None); print("|".join([a["browser_download_url"], str(a["size"]), a.get("digest") or ""]) if a else "||")' 2>/dev/null)
apk_url="${apk_info%%|*}"; apk_rest="${apk_info#*|}"
apk_size="${apk_rest%%|*}"; apk_digest="${apk_rest#*|}"
[ -z "$apk_url" ] && rollback "Release $tag nie zawiera APK"
download_asset "$apk_url" "$BASE/server/DostepnoscSal.apk" "$apk_size" "$apk_digest" APK || rollback "blad pobierania APK"

web_info=$(printf '%s' "$meta" | python3 -c 'import json,sys; d=json.load(sys.stdin); a=next((x for x in d.get("assets",[]) if x["name"].startswith("web_") and x["name"].endswith(".zip")),None); print("|".join([a["browser_download_url"], str(a["size"]), a.get("digest") or ""]) if a else "||")' 2>/dev/null)
web_url="${web_info%%|*}"; web_rest="${web_info#*|}"
web_size="${web_rest%%|*}"; web_digest="${web_rest#*|}"
[ -z "$web_url" ] && rollback "Release $tag nie zawiera SPA (web_*.zip)"
download_asset "$web_url" "$tmp/web.zip" "$web_size" "$web_digest" SPA || rollback "blad pobierania SPA"
mkdir -p "$tmp/web" && python3 -c 'import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])' "$tmp/web.zip" "$tmp/web" \
  || rollback "nie rozpakowano SPA"
mkdir -p "$BASE/build/web"
rsync -a --delete --exclude '*.apk' "$tmp/web/" "$BASE/build/web/" || rollback "nie zaktualizowano SPA"

# Firmware jako assety Release - nadpisuje lokalne binarki uzywane przez OTA.
for fw in cyd_firmware.bin esp8266_firmware.bin; do
  fw_info=$(printf '%s' "$meta" | python3 -c 'import json,sys; d=json.load(sys.stdin); a=next((x for x in d.get("assets",[]) if x["name"]==sys.argv[1]),None); print("|".join([a["browser_download_url"], str(a["size"]), a.get("digest") or ""]) if a else "||")' "$fw" 2>/dev/null)
  fw_url="${fw_info%%|*}"; fw_rest="${fw_info#*|}"
  fw_size="${fw_rest%%|*}"; fw_digest="${fw_rest#*|}"
  if [ -n "$fw_url" ]; then
    download_asset "$fw_url" "$BASE/server/$fw" "$fw_size" "$fw_digest" "$fw" || rollback "blad pobierania $fw"
  else
    echo "Ostrzezenie: brak assetu $fw w Release"
  fi
done

# Uvicorn potrzebuje websockets/wsproto do obslugi /api/v1/ws - bez tego handshake konczy sie 404.
ensure_ws_lib() {
  py="$BASE/.venv/bin/python"
  if [ ! -x "$py" ]; then
    py=$(systemctl show -p ExecStart --value dostepnosc-sal 2>/dev/null | grep -oE '/[^ ;]+/python[0-9.]*' | head -1)
  fi
  [ -z "$py" ] || [ ! -x "$py" ] && return 0
  "$py" -c 'import websockets' 2>/dev/null && return 0
  "$py" -c 'import wsproto' 2>/dev/null && return 0
  "$py" -m pip install --quiet 'websockets>=13,<17' >> "$BASE/deploy.log" 2>&1 \
    || echo "Ostrzezenie: nie zainstalowano websockets (WebSocket moze nie dzialac)"
}
ensure_ws_lib

systemctl restart dostepnosc-sal
sleep 4

version_code=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["versionCode"])' "$BASE/server/app_version.json" 2>/dev/null || true)
home_ok=0
home_html=$(curl -fsS --max-time 5 http://127.0.0.1:8081/ 2>/dev/null) && home_ok=1
if [ "$home_ok" = 1 ]; then
  # Strona główna musi serwować SPA, nie JSON API.
  printf '%s' "$home_html" | grep -q "flutter_bootstrap\|main.dart" || home_ok=0
  # Niezgodność znacznika wersji to tylko ostrzeżenie - SPA mogła zostać zbudowana osobno.
  if [ -n "$version_code" ] && ! printf '%s' "$home_html" | grep -q "v=$version_code"; then
    echo "Ostrzezenie: SPA nie zawiera znacznika wersji $version_code"
  fi
fi
if curl -fsS --max-time 5 http://127.0.0.1:8081/api/v1/health >/dev/null && [ "$home_ok" = 1 ]; then
  printf '%s' "$marker_expected" > "$MARKER"
  echo "Wdrozono $tag"
  rm -rf "$tmp"
  exit 0
fi

rollback "health nie odpowiada lub SPA ma inna wersje"
