/// Wspólna konfiguracja aplikacji (jedno źródło adresów i ścieżek).
class AppConfig {
  const AppConfig._();

  /// Domyślny publiczny adres backendu.
  static const String defaultServerUrl = 'https://sale.pwojtaszek.5g.in';

  /// Publiczny adres najnowszego APK.
  static const String apkUrl = '$defaultServerUrl/DostepnoscSal.apk';
}
