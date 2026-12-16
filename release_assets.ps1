param(
    [Parameter(Mandatory = $true)][string]$Tag,
    [string]$Notes = '',
    [string]$Version = '',
    [switch]$Force
)

# Tworzy Release i uploaduje APK, SPA oraz binarki firmware. Nie zawiera danych tunelu ani Cloudflare.
# Release powstaje jako draft i jest publikowany dopiero po uploadzie wszystkich assetow,
# zeby autodeploy nie zobaczyl wersji bez APK/SPA.
$ErrorActionPreference = 'Stop'
if (-not $Version) { $Version = $Tag -replace '^v', '' }

$root = Split-Path -Parent $MyInvocation.MyCommand.Path

# Tag jest punktem powrotu - Release musi wskazywac na istniejacy tag wersji.
git -C $root rev-parse -q --verify "refs/tags/$Tag" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Brak lokalnego tagu $Tag - utworz annotowany tag na commicie z nowa wersja." }

if (-not $Notes) {
    $changelog = Join-Path $root 'CHANGELOG.md'
    if (Test-Path $changelog) {
        $txt = Get-Content -Raw -Encoding UTF8 $changelog
        $pattern = '(?ms)^##\s+' + [regex]::Escape($Version) + '\s*$\r?\n(.*?)(?=^##\s|\z)'
        $m = [regex]::Match($txt, $pattern)
        if ($m.Success) { $Notes = $m.Groups[1].Value.Trim() }
    }
}

$apk = Join-Path $root "build\web\DostepnoscSal_v$Version.apk"
if (-not (Test-Path $apk)) { $apk = Join-Path $root 'DostepnoscSal.apk' }
if (-not (Test-Path $apk)) { throw "Brak APK: $apk - zbuduj aplikacje przed wydaniem." }
$web = Join-Path $root "web_v$Version.zip"
if (-not (Test-Path $web)) { throw "Brak SPA: $web - zbuduj paczke WWW przed wydaniem." }
$firmware = @(
    (Join-Path $root 'server\cyd_firmware.bin'),
    (Join-Path $root 'server\esp8266_firmware.bin')
)

$cred = ("protocol=https`nhost=github.com`n`n" | git credential fill)
$tok = ($cred | Where-Object { $_ -like 'password=*' }).Substring(9)
$h = @{ Authorization = "Bearer $tok"; Accept = 'application/vnd.github+json' }

# 1. Istniejący Release (nawet opublikowany) uzupełniamy assetami; nowy tworzymy jako draft.
try {
    $r = Invoke-RestMethod -Uri "https://api.github.com/repos/OverrLoss/DostepnoscSal_Projekt/releases/tags/$Tag" -Headers $h -TimeoutSec 30
    $isDraft = [bool]$r.draft
    if (-not $Notes -and $r.body) { $Notes = $r.body }
    if ($isDraft) { Write-Output ("RELEASE-DRAFT-EXISTS " + $r.tag_name) }
    else { Write-Output ("RELEASE-PUBLISHED-EXISTS " + $r.tag_name) }
} catch {
    $status = $_.Exception.Response.StatusCode.value__
    if ($status -ne 404) { throw }
    $body = @{
        tag_name = $Tag
        name = $Tag
        body = if ($Notes) { $Notes } else { "Wersja $Version" }
        draft = $true
        prerelease = $false
    } | ConvertTo-Json -Compress
    $r = Invoke-RestMethod -Method Post -Uri 'https://api.github.com/repos/OverrLoss/DostepnoscSal_Projekt/releases' `
        -Headers $h -ContentType 'application/json; charset=utf-8' `
        -Body ([Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec 30
    $isDraft = $true
    Write-Output ("RELEASE-DRAFT " + $r.tag_name)
}

# 2. Upload assetow. APK i SPA sa obowiazkowe, firmware opcjonalny (ostrzezenie).
$up = $r.upload_url -replace '\{.*$', ''
$assets = Invoke-RestMethod -Uri $r.assets_url -Headers $h -TimeoutSec 30
foreach ($file in @($apk, $web) + $firmware) {
    if (-not (Test-Path $file)) {
        if ($file -in $firmware) { Write-Output ("POMINIETO-FIRMWARE " + (Split-Path $file -Leaf)); continue }
        throw "Brak wymaganego assetu: $file"
    }
    $name = Split-Path $file -Leaf
    $expectedSize = (Get-Item $file).Length
    $existingAsset = $assets | Where-Object { $_.name -eq $name } | Select-Object -First 1
    if ($existingAsset) {
        if (-not $Force -and $existingAsset.size -eq $expectedSize) { Write-Output ("SKIP " + $name); continue }
        if (-not $Force) { throw "Asset $name istnieje z innym rozmiarem - uruchom ponownie z -Force." }
        Invoke-RestMethod -Method Delete -Uri $existingAsset.url -Headers $h -TimeoutSec 30 | Out-Null
        Write-Output ("REPLACE " + $name)
    }
    $a = Invoke-RestMethod -Method Post -Uri ($up + '?name=' + $name) -Headers $h `
        -ContentType 'application/octet-stream' -InFile $file -TimeoutSec 600
    if ($a.size -ne $expectedSize) { throw "Zly rozmiar po uploadzie $name ($($a.size) != $expectedSize)." }
    Write-Output ("ASSET " + $a.name + " " + $a.size)
}

# 3. Publikacja draftu - od tego momentu autodeploy moze zobaczyc kompletna wersje.
if ($isDraft) {
    $publish = @{ draft = $false; prerelease = $false } | ConvertTo-Json -Compress
    $r = Invoke-RestMethod -Method Patch -Uri $r.url -Headers $h -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($publish)) -TimeoutSec 30
    Write-Output ("RELEASE " + $r.tag_name)
} else {
    Write-Output ("RELEASE " + $r.tag_name)
}
