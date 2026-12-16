/// Wspólna konfiguracja aplikacji (jedno źródło adresów, ścieżek i wersji).
class AppConfig {
  const AppConfig._();

  /// Domyślny publiczny adres backendu.
  static const String defaultServerUrl = 'https://sale.pwojtaszek.5g.in';

  /// Publiczny adres najnowszego APK.
  static const String apkUrl = '$defaultServerUrl/DostepnoscSal.apk';

  /// Wersja aplikacji — musi być spójna z pubspec.yaml i server/app_version.json.
  static const String appVersion = '1.3.36';
  static const int appVersionCode = 41;
}
