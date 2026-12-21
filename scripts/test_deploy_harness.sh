#!/bin/bash
# Testy logiki autodeployu (server/deploy_from_github.sh) na atrapach curl/systemctl.
# Sprawdza: poprawne wdrożenie, brak APK, zły sha256, zachowanie bazy i markera.
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEPLOY="$ROOT/server/deploy_from_github.sh"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
FAILURES=0

fail() {
  echo "FAIL: $1"
  FAILURES=$((FAILURES + 1))
}

pass() {
  echo "OK: $1"
}

# --- atrapy poleceń -----------------------------------------------------------
mkdir -p "$WORK/bin" "$WORK/fixtures"
cat > "$WORK/bin/curl" <<'STUB'
#!/bin/bash
out=""; url=""; prev=""
for a in "$@"; do
  if [ "$prev" = "-o" ]; then out="$a"; fi
  case "$a" in http*) url="$a";; esac
  prev="$a"
done
case "$url" in
  *"/releases?per_page"*) echo '[{"tag_name":"v9.9.9","id":7}]'; exit 0;;
  *"/releases/tags/v9.9.9"*) cat "$FIXTURES/${RELEASE_FILE:-release.json}"; exit 0;;
  *"archive/refs/tags/"*) cp "$FIXTURES/src.tgz" "$out"; exit 0;;
  *"fixtures/app.apk"*) cp "$FIXTURES/app.apk" "$out"; exit 0;;
  *"fixtures/web.zip"*) cp "$FIXTURES/web.zip" "$out"; exit 0;;
  *"fixtures/cyd_firmware.bin"*) cp "$FIXTURES/cyd_firmware.bin" "$out"; exit 0;;
  *"fixtures/esp8266_firmware.bin"*) cp "$FIXTURES/esp8266_firmware.bin" "$out"; exit 0;;
  *"127.0.0.1:8081/api/v1/health"*) if [ "${HEALTH_FAIL:-0}" = "1" ]; then exit 22; fi; echo '{"status":"ok"}'; exit 0;;
  *"127.0.0.1:8081/"*) echo '<html><script src="flutter_bootstrap.js?v=40"></script></html>'; exit 0;;
  *) exit 22;;
esac
STUB
chmod +x "$WORK/bin/curl"
cat > "$WORK/bin/systemctl" <<'STUB'
#!/bin/bash
exit 0
STUB
chmod +x "$WORK/bin/systemctl"
# BSD/macOS wc zwraca wiodace spacje - symulujemy to na kazdej platformie.
cat > "$WORK/bin/wc" <<'STUB'
#!/bin/bash
if [ "$1" = "-c" ] && [ "$#" -eq 1 ]; then
  size=$(/usr/bin/wc -c)
  printf '   %s\n' "$size"
  exit 0
fi
exec /usr/bin/wc "$@"
STUB
chmod +x "$WORK/bin/wc"

# --- fixtures -----------------------------------------------------------------
mkdir -p "$WORK/src/DostepnoscSal_Projekt-9.9.9/server" "$WORK/src/DostepnoscSal_Projekt-9.9.9/build/web"
printf '{"versionCode": 40, "versionName": "9.9.9"}' > "$WORK/src/DostepnoscSal_Projekt-9.9.9/server/app_version.json"
echo '# placeholder' > "$WORK/src/DostepnoscSal_Projekt-9.9.9/server/sync_server.py"
echo '<html>SPA</html>' > "$WORK/src/DostepnoscSal_Projekt-9.9.9/build/web/index.html"
tar -czf "$WORK/fixtures/src.tgz" -C "$WORK/src" .
printf 'APKDATA' > "$WORK/fixtures/app.apk"
mkdir -p "$WORK/webdir" && echo '<html>new SPA</html>' > "$WORK/webdir/index.html"
python3 -c 'import sys,zipfile; z=zipfile.ZipFile(sys.argv[1],"w"); z.write(sys.argv[2],"index.html"); z.close()' \
  "$WORK/fixtures/web.zip" "$WORK/webdir/index.html"
printf 'FW1' > "$WORK/fixtures/cyd_firmware.bin"
printf 'FW2' > "$WORK/fixtures/esp8266_firmware.bin"

file_size() {
  wc -c < "$1" | tr -d '[:space:]'
}

APK_SIZE=$(file_size "$WORK/fixtures/app.apk")
APK_SHA=$(sha256sum "$WORK/fixtures/app.apk" | cut -d' ' -f1)
WEB_SIZE=$(file_size "$WORK/fixtures/web.zip")
WEB_SHA=$(sha256sum "$WORK/fixtures/web.zip" | cut -d' ' -f1)
FW_SIZE=$(file_size "$WORK/fixtures/cyd_firmware.bin")
FW_SHA=$(sha256sum "$WORK/fixtures/cyd_firmware.bin" | cut -d' ' -f1)

release_json() { # $1 = sha APK
  cat <<EOF
{"id": 7, "tag_name": "v9.9.9", "draft": false,
 "assets": [
  {"name": "DostepnoscSal_v9.9.9.apk", "browser_download_url": "https://fixtures/app.apk", "size": $APK_SIZE, "digest": "sha256:$1"},
  {"name": "web_v9.9.9.zip", "browser_download_url": "https://fixtures/web.zip", "size": $WEB_SIZE, "digest": "sha256:$WEB_SHA"},
  {"name": "cyd_firmware.bin", "browser_download_url": "https://fixtures/cyd_firmware.bin", "size": $FW_SIZE, "digest": "sha256:$FW_SHA"}
 ]}
EOF
}
release_json "$APK_SHA" > "$WORK/fixtures/release.json"
release_json "deadbeef" > "$WORK/fixtures/release_bad_digest.json"
cat > "$WORK/fixtures/release_missing_apk.json" <<EOF
{"id": 7, "tag_name": "v9.9.9", "draft": false,
 "assets": [
  {"name": "web_v9.9.9.zip", "browser_download_url": "https://fixtures/web.zip", "size": $WEB_SIZE, "digest": "sha256:$WEB_SHA"}
 ]}
EOF

# --- przygotowanie skryptu z podstawionym BASE -------------------------------
sed "s#^BASE=\"/opt/dostepnosc-sal\"#BASE=\"$WORK/base\"#" "$DEPLOY" > "$WORK/deploy_test.sh"
chmod +x "$WORK/deploy_test.sh"

run_deploy() { # $1 = base dir, $2 = release file
  PATH="$WORK/bin:$PATH" DEPLOY_SELF_UPDATED=1 FIXTURES="$WORK/fixtures" RELEASE_FILE="$2" \
    bash "$WORK/deploy_test.sh" > "$WORK/last.log" 2>&1
  echo $?
}

run_deploy_health_fail() { # $1 = base dir, $2 = release file
  PATH="$WORK/bin:$PATH" DEPLOY_SELF_UPDATED=1 FIXTURES="$WORK/fixtures" RELEASE_FILE="$2" HEALTH_FAIL=1 \
    bash "$WORK/deploy_test.sh" > "$WORK/last.log" 2>&1
  echo $?
}

# --- scenariusz 1: pełne wdrożenie --------------------------------------------
rm -rf "$WORK/base"; mkdir -p "$WORK/base"
code=$(run_deploy "$WORK/base" release.json)
if [ "$code" = "0" ] && grep -q 'Wdrozono v9.9.9' "$WORK/last.log" && [ "$(cat "$WORK/base/.deployed_tag" 2>/dev/null)" = "v9.9.9:7" ]; then
  pass "pełne wdrożenie zapisuje marker"
else
  fail "pełne wdrożenie (exit=$code): $(tail -5 "$WORK/last.log")"
fi
[ -f "$WORK/base/server/DostepnoscSal.apk" ] && pass "APK skopiowany" || fail "brak APK po wdrożeniu"

# --- scenariusz 2: ten sam marker -> brak ponownego wdrożenia ----------------
code=$(run_deploy "$WORK/base" release.json)
if [ "$code" = "0" ] && [ ! -s "$WORK/last.log" ]; then
  pass "aktualny marker pomija deploy"
else
  fail "marker nie pominął deployu (exit=$code): $(tail -3 "$WORK/last.log")"
fi

# --- scenariusz 3: niekompletny Release -> pominięty bez dotykania produkcji --
rm -rf "$WORK/base"; mkdir -p "$WORK/base"
echo 'STARY KOD' > "$WORK/base/stary_marker.txt"
code=$(run_deploy "$WORK/base" release_missing_apk.json)
if [ "$code" = "0" ] && grep -q 'niekompletny' "$WORK/last.log" \
   && [ ! -f "$WORK/base/.deployed_tag" ] \
   && [ "$(cat "$WORK/base/stary_marker.txt")" = "STARY KOD" ]; then
  pass "niekompletny Release pomijany bez zmian produkcji"
else
  fail "niekompletny Release (exit=$code): $(tail -5 "$WORK/last.log")"
fi

# --- scenariusz 3: zły sha256 -> rollback, baza i marker zachowane -----------
rm -rf "$WORK/base"; mkdir -p "$WORK/base/server"
echo 'STARA BAZA' > "$WORK/base/server/rooms_backend.db"
printf 'v1:1' > "$WORK/base/.deployed_tag"
code=$(run_deploy "$WORK/base" release_bad_digest.json)
if [ "$code" != "0" ] && grep -q 'zly skrot sha256' "$WORK/last.log" \
   && [ "$(cat "$WORK/base/.deployed_tag")" = "v1:1" ] \
   && [ "$(cat "$WORK/base/server/rooms_backend.db")" = "STARA BAZA" ]; then
  pass "zły sha256 robi rollback i nie rusza bazy"
else
  fail "zły sha256 (exit=$code): $(tail -5 "$WORK/last.log")"
fi

# --- scenariusz 5: health nie odpowiada -> rollback kodu i brak markera ------
rm -rf "$WORK/base"; mkdir -p "$WORK/base/server"
echo 'STARY KOD' > "$WORK/base/server/stary_marker.txt"
printf 'v1:1' > "$WORK/base/.deployed_tag"
code=$(run_deploy_health_fail "$WORK/base" release.json)
if [ "$code" != "0" ] && grep -q 'health nie odpowiada' "$WORK/last.log" \
   && [ "$(cat "$WORK/base/.deployed_tag")" = "v1:1" ] \
   && [ -f "$WORK/base/server/stary_marker.txt" ]; then
  pass "brak health robi rollback kodu bez markera"
else
  fail "brak health (exit=$code): $(tail -5 "$WORK/last.log")"
fi

# --- scenariusz 6: brak websockets w venv -> deploy instaluje biblioteke --------
rm -rf "$WORK/base"; mkdir -p "$WORK/base/.venv/bin"
cat > "$WORK/base/.venv/bin/python" <<'STUB'
#!/bin/bash
if [ "$1" = "-c" ]; then
  case "$2" in *websockets*|*wsproto*) exit 1;; esac
  exit 0
fi
if [ "$1" = "-m" ] && [ "$2" = "pip" ]; then
  echo "$*" >> "$(dirname "$0")/pip.log"
  exit 0
fi
exit 0
STUB
chmod +x "$WORK/base/.venv/bin/python"
code=$(run_deploy "$WORK/base" release.json)
if [ "$code" = "0" ] && grep -q 'websockets' "$WORK/base/.venv/bin/pip.log" 2>/dev/null; then
  pass "brak websockets w venv uruchamia pip install"
else
  fail "pip install websockets (exit=$code): $(tail -5 "$WORK/last.log")"
fi

if [ "$FAILURES" -ne 0 ]; then
  echo "\n$FAILURES test(ów) autodeployu nie przeszło."
  exit 1
fi
echo "\nTesty autodeployu OK."
exit 0
