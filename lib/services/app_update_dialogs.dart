part of 'app_update_service.dart';

extension AppUpdateDialogActions on AppUpdateService {
  void _showUpdateAvailableDialog(BuildContext context, AppUpdateInfo info) {
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (ctx) {
        return AlertDialog(
          backgroundColor: const Color(0xFF141414),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
          title: Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: Colors.green.withValues(alpha: 0.2),
                  shape: BoxShape.circle,
                ),
                child: const Icon(Icons.system_update_rounded, color: Colors.greenAccent, size: 28),
              ),
              const SizedBox(width: 12),
              const Expanded(
                child: Text(
                  'Wersja na serwerze',
                  style: TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.bold),
                ),
              ),
            ],
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Dostępna jest wersja ${info.versionName} (${info.formattedSize})',
                style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 14),
              ),
              const SizedBox(height: 6),
              Text(
                'Obecna wersja: v${info.currentVersionName}',
                style: const TextStyle(color: Colors.white54, fontSize: 12),
              ),
              if (info.versionCode < info.currentVersionCode)
                const Padding(
                  padding: EdgeInsets.only(top: 6),
                  child: Text(
                    'Wersja serwera jest starsza. Android może wymagać odinstalowania obecnej aplikacji przed instalacją.',
                    style: TextStyle(color: Colors.amber, fontSize: 12),
                  ),
                ),
              const SizedBox(height: 12),
              const Text(
                'Co nowego:',
                style: TextStyle(color: Colors.white70, fontWeight: FontWeight.w600, fontSize: 12),
              ),
              const SizedBox(height: 4),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: Colors.black26,
                  borderRadius: BorderRadius.circular(5),
                  border: Border.all(color: Colors.white12),
                ),
                child: Text(
                  info.releaseNotes,
                  style: const TextStyle(color: Colors.white70, fontSize: 12, height: 1.4),
                ),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(),
              child: const Text('Później', style: TextStyle(color: Colors.white60)),
            ),
            ElevatedButton.icon(
              onPressed: () {
                Navigator.of(ctx).pop();
                _startDownloadAndInstall(context, info);
              },
              icon: const Icon(Icons.download_rounded, color: Colors.black, size: 18),
              label: const Text('Pobierz i zainstaluj', style: TextStyle(color: Colors.black, fontWeight: FontWeight.bold)),
              style: ElevatedButton.styleFrom(
                backgroundColor: Colors.greenAccent,
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
              ),
            ),
          ],
        );
      },
    );
  }

  void _startDownloadAndInstall(BuildContext context, AppUpdateInfo info) {
    if (_isDownloading) return;
    _isDownloading = true;

    final ValueNotifier<double> progressNotifier = ValueNotifier<double>(0.0);
    final ValueNotifier<String> statusNotifier = ValueNotifier<String>('Przygotowywanie...');

    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (ctx) {
        return PopScope(
          canPop: false,
          child: AlertDialog(
            backgroundColor: const Color(0xFF141414),
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
            title: const Row(
              children: [
                Icon(Icons.downloading_rounded, color: Colors.white),
                SizedBox(width: 10),
                Text('Pobieranie aktualizacji', style: TextStyle(color: Colors.white, fontSize: 16)),
              ],
            ),
            content: ValueListenableBuilder<double>(
              valueListenable: progressNotifier,
              builder: (context, progress, _) {
                final percent = (progress * 100).toInt();
                return Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    ClipRRect(
                      borderRadius: BorderRadius.circular(4),
                      child: LinearProgressIndicator(
                        value: progress > 0 ? progress : null,
                        minHeight: 12,
                        backgroundColor: Colors.white12,
                        valueColor: const AlwaysStoppedAnimation<Color>(Colors.greenAccent),
                      ),
                    ),
                    const SizedBox(height: 14),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        ValueListenableBuilder<String>(
                          valueListenable: statusNotifier,
                          builder: (context, status, _) {
                            return Text(
                              status,
                              style: const TextStyle(color: Colors.white70, fontSize: 12),
                            );
                          },
                        ),
                        Text(
                          '$percent%',
                          style: const TextStyle(color: Colors.greenAccent, fontWeight: FontWeight.bold),
                        ),
                      ],
                    ),
                  ],
                );
              },
            ),
          ),
        );
      },
    );

    _executeDownloadAndInstall(info, progressNotifier, statusNotifier, context);
  }

  Future<void> _executeDownloadAndInstall(
    AppUpdateInfo info,
    ValueNotifier<double> progressNotifier,
    ValueNotifier<String> statusNotifier,
    BuildContext context,
  ) async {
    try {
      final cacheDir = await AppUpdateService._channel.invokeMethod<String>('getCacheDir');
      if (cacheDir == null || cacheDir.isEmpty) {
        throw Exception('Nie można uzyskać dostępu do pamięci podręcznej');
      }

      final targetPath = '$cacheDir/DostepnoscSal_update.apk';

      // Build a download URL that always bypasses Cloudflare / CDN cache
      final ts = DateTime.now().millisecondsSinceEpoch;
      String downloadUrl = info.apkUrl;
      // Replace or add cache-busting params
      if (downloadUrl.contains('?v=')) {
        downloadUrl = downloadUrl.replaceFirst(RegExp(r'\?v=\d+'), '?v=${info.versionCode}&_t=$ts');
      } else if (downloadUrl.contains('?')) {
        downloadUrl = '$downloadUrl&_t=$ts';
      } else {
        downloadUrl = '$downloadUrl?v=${info.versionCode}&_t=$ts';
      }

      debugPrint('[AppUpdateService] Downloading from: $downloadUrl');

      await downloadApkFile(
        url: downloadUrl,
        targetPath: targetPath,
        expectedSize: info.apkSize,
        onProgress: (p, status) {
          progressNotifier.value = p;
          statusNotifier.value = status;
        },
      );

      statusNotifier.value = 'Uruchamianie instalatora...';
      await Future.delayed(const Duration(milliseconds: 600));

      // Close the downloading dialog
      if (context.mounted) {
        Navigator.of(context, rootNavigator: true).pop();
      }

      // Check permission to install unknown apps
      final canInstall = await AppUpdateService._channel.invokeMethod<bool>('canInstallPackages') ?? true;
      if (!canInstall) {
        // Show info and open settings so user can grant permission
        if (context.mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Zezwól na instalację z nieznanych źródeł w Ustawieniach, a następnie wróć do aplikacji.'),
              backgroundColor: Color(0xFF1F1F1F),
              duration: Duration(seconds: 5),
            ),
          );
        }
        await AppUpdateService._channel.invokeMethod('openInstallPermissionSettings');
        // Wait for user to come back and retry
        await Future.delayed(const Duration(seconds: 4));
      }

      // Trigger native package install intent
      final success = await AppUpdateService._channel.invokeMethod<bool>('installApk', {'filePath': targetPath});
      if (success != true && context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Błąd podczas uruchamiania instalatora APK'),
            backgroundColor: Colors.redAccent,
          ),
        );
      }
    } catch (e) {
      debugPrint('[AppUpdateService] Download failed: $e');
      if (context.mounted) {
        Navigator.of(context, rootNavigator: true).pop();
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Błąd pobierania aktualizacji: $e'),
            backgroundColor: Colors.redAccent,
            action: SnackBarAction(
              label: 'Ponów',
              textColor: Colors.white,
              onPressed: () {
                checkForUpdate(context, autoPrompt: true);
              },
            ),
          ),
        );
      }
    } finally {
      _isDownloading = false;
    }
  }
}
