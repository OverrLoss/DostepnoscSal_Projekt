/// Wspólna konfiguracja aplikacji (jedno źródło adresów i ścieżek).
class AppConfig {
  const AppConfig._();

  /// Domyślny publiczny adres backendu.
  static const String defaultServerUrl = 'https://sale.pwojtaszek.5g.in';

  /// Publiczny adres najnowszego APK.
  static const String apkUrl = '$defaultServerUrl/DostepnoscSal.apk';
  /// Build iOS (symulatora) z najnowszego Release.
  static const String iosUrl =
      'https://github.com/OverrLoss/DostepnoscSal_Projekt/releases/latest/download/DostepnoscSal_iOS_Simulator_v1.3.36.zip';
}
