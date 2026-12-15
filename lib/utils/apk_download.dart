import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../app_config.dart';
import '../theme/app_theme.dart';

/// Otwiera pobieranie APK (na web ścieżką względną, na urządzeniu adresem z konfiguracji).
Future<void> downloadApkFile(BuildContext context) async {
  const apkUrl = AppConfig.apkUrl;
  try {
    final uri = Uri.parse(kIsWeb ? '/DostepnoscSal.apk' : apkUrl);
    final launched = await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (!launched) {
      await launchUrl(Uri.parse(apkUrl), mode: LaunchMode.externalApplication);
    }
  } catch (_) {
    try {
      await launchUrl(Uri.parse(apkUrl), mode: LaunchMode.externalApplication);
    } catch (e) {
      debugPrint('Error launching APK download: $e');
    }
  }

  if (!context.mounted) return;
  ScaffoldMessenger.of(context).showSnackBar(
    const SnackBar(
      content: Row(
        children: [
          Icon(Icons.download_done, color: AppColors.success, size: 20),
          SizedBox(width: 10),
          Expanded(
            child: Text(
              'Rozpoczęto pobieranie pliku DostepnoscSal.apk! Po pobraniu otwórz plik, aby zainstalować aplikację.',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
          ),
        ],
      ),
      backgroundColor: Color(0xFF141414),
      duration: Duration(seconds: 4),
    ),
  );
}

/// Otwiera pobranie buildu iOS (symulatora) z najnowszego Release.
Future<void> downloadIosFile(BuildContext context) async {
  const iosUrl = AppConfig.iosUrl;
  try {
    final launched = await launchUrl(Uri.parse(iosUrl), mode: LaunchMode.externalApplication);
    if (!launched) debugPrint('iOS download launch returned false');
  } catch (e) {
    debugPrint('Error launching iOS download: $e');
  }
  if (!context.mounted) return;
  ScaffoldMessenger.of(context).showSnackBar(
    const SnackBar(
      content: Row(
        children: [
          Icon(Icons.download_done, color: AppColors.success, size: 20),
          SizedBox(width: 10),
          Expanded(
            child: Text(
              'Pobrano build symulatora iOS. Jest przeznaczony do Xcode, nie do instalacji na telefonie.',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
          ),
        ],
      ),
      backgroundColor: Color(0xFF141414),
      duration: Duration(seconds: 4),
    ),
  );
}

/// Otwiera stronę PWA z instrukcją dodania aplikacji do ekranu głównego iOS.
Future<void> openPwaInstallGuide(BuildContext context) async {
  try {
    await launchUrl(Uri.parse(AppConfig.defaultServerUrl), mode: LaunchMode.externalApplication);
  } catch (e) {
    debugPrint('Error launching PWA install guide: $e');
  }
  if (!context.mounted) return;
  ScaffoldMessenger.of(context).showSnackBar(
    const SnackBar(
      content: Row(
        children: [
          Icon(Icons.install_mobile, color: AppColors.success, size: 20),
          SizedBox(width: 10),
          Expanded(
            child: Text(
              'W Safari: Udostępnij → Dodaj do ekranu głównego.',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
          ),
        ],
      ),
      backgroundColor: Color(0xFF141414),
      duration: Duration(seconds: 6),
    ),
  );
}
