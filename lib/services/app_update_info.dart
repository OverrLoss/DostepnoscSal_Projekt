part of 'app_update_service.dart';

/// Aktualizację oferujemy tylko wtedy, gdy serwer ma nowszy versionCode.
/// Starsza wersja na serwerze nie może wywoływać propozycji downgrade.
bool shouldOfferUpdate(int localCode, int remoteCode) => remoteCode > localCode;

class AppUpdateInfo {
  final int versionCode;
  final String versionName;
  final String apkUrl;
  final int apkSize;
  final String releaseNotes;
  final bool isUpdateAvailable;
  final String currentVersionName;
  final int currentVersionCode;

  AppUpdateInfo({
    required this.versionCode,
    required this.versionName,
    required this.apkUrl,
    required this.apkSize,
    required this.releaseNotes,
    required this.isUpdateAvailable,
    required this.currentVersionName,
    required this.currentVersionCode,
  });

  String get formattedSize {
    if (apkSize <= 0) return '';
    final mb = apkSize / (1024 * 1024);
    return '${mb.toStringAsFixed(1)} MB';
  }
}
