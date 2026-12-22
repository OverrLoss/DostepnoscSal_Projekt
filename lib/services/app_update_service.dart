import 'dart:async';
import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;
import '../app_config.dart';
import 'room_sync_service.dart';
import 'app_update_downloader.dart';

part 'app_update_info.dart';
part 'app_update_dialogs.dart';

class AppUpdateService {
  static final AppUpdateService instance = AppUpdateService._init();
  AppUpdateService._init();

  static const MethodChannel _channel = MethodChannel('io.github.overrloss.roomavailability/app_updater');

  bool _isChecking = false;
  bool _isDownloading = false;
  DateTime? _lastCheckTime;

  DateTime? get lastCheckTime => _lastCheckTime;

  /// W wersji z Google Play samoaktualizacja APK jest wyłączona (podpis Play).
  Future<bool> isInstalledFromPlay() async {
    if (kIsWeb || defaultTargetPlatform != TargetPlatform.android) return false;
    try {
      return await _channel.invokeMethod<bool>('isInstalledFromPlay') ?? false;
    } catch (e) {
      debugPrint('[AppUpdateService] Error reading installer: $e');
      return false;
    }
  }

  Future<Map<String, dynamic>> getLocalAppVersion() async {
    if (kIsWeb) {
      return {'versionCode': 44, 'versionName': '1.3.39'};
    }
    try {
      final res = await _channel.invokeMethod<Map<dynamic, dynamic>>('getAppVersion');
      if (res != null) {
        return {
          'versionCode': (res['versionCode'] as num?)?.toInt() ?? 1,
          'versionName': res['versionName']?.toString() ?? '1.0.0',
        };
      }
    } catch (e) {
      debugPrint('[AppUpdateService] Error getting local version: $e');
    }
    return {'versionCode': 1, 'versionName': '1.0.0'};
  }

  Future<AppUpdateInfo?> checkUpdate() async {
    if (_isChecking) return null;
    _isChecking = true;

    try {
      final local = await getLocalAppVersion();
      final localCode = local['versionCode'] as int;
      final localName = local['versionName'] as String;

      final serverBase = RoomSyncService.instance.serverUrl.isNotEmpty
          ? RoomSyncService.instance.serverUrl
          : AppConfig.defaultServerUrl;

      // Add cache-buster to prevent any caching layer from serving stale response
      final ts = DateTime.now().millisecondsSinceEpoch;
      final uri = Uri.parse('$serverBase/api/v1/app-version?_t=$ts');
      final res = await http.get(uri, headers: {
        'Cache-Control': 'no-cache, no-store',
        'Pragma': 'no-cache',
      }).timeout(const Duration(seconds: 6));

      if (res.statusCode == 200) {
        final data = json.decode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
        final remoteCode = (data['versionCode'] as num?)?.toInt() ?? 0;
        final remoteName = data['versionName']?.toString() ?? '1.0.0';

        // Always ensure APK URL has cache-buster ?v=N query param
        String apkUrl = data['apkUrl']?.toString() ?? '$serverBase/DostepnoscSal.apk';
        if (!apkUrl.contains('?v=') && !apkUrl.contains('&v=')) {
          apkUrl = '$apkUrl?v=$remoteCode';
        }

        final apkSize = (data['apkSize'] as num?)?.toInt() ?? 0;
        final releaseNotes = data['releaseNotes']?.toString() ?? 'Nowa wersja jest dostępna.';

        final bool isUpdateAvailable = shouldOfferUpdate(localCode, remoteCode);
        _lastCheckTime = DateTime.now();

        debugPrint('[AppUpdateService] local=$localCode remote=$remoteCode isUpdateAvailable=$isUpdateAvailable apkUrl=$apkUrl');

        return AppUpdateInfo(
          versionCode: remoteCode,
          versionName: remoteName,
          apkUrl: apkUrl,
          apkSize: apkSize,
          releaseNotes: releaseNotes,
          isUpdateAvailable: isUpdateAvailable,
          currentVersionName: localName,
          currentVersionCode: localCode,
        );
      }
    } catch (e) {
      debugPrint('[AppUpdateService] Error checking update: $e');
    } finally {
      _isChecking = false;
    }
    return null;
  }

  Future<void> checkForUpdate(
    BuildContext context, {
    bool autoPrompt = false,
    bool showUpToDate = false,
  }) async {
    // Aktualizacje przez APK istnieją tylko na Androidzie.
    // Na iOS / macOS / Windows aplikację instaluje się na nowo (Xcode, TestFlight).
    if (!kIsWeb && defaultTargetPlatform != TargetPlatform.android) {
      if (showUpToDate && context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Na tym urządzeniu aktualizację instaluje się przez Xcode lub TestFlight.'),
          ),
        );
      }
      return;
    }
    if (kIsWeb) {
      if (showUpToDate && context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Wersja Web jest zawsze na bieżąco z serwerem.'),
            backgroundColor: Color(0xFF141414),
          ),
        );
      }
      return;
    }

    if (await isInstalledFromPlay()) {
      if (showUpToDate && context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Aktualizacje instaluje Google Play.'),
            backgroundColor: Color(0xFF141414),
          ),
        );
      }
      return;
    }

    final updateInfo = await checkUpdate();
    if (!context.mounted) return;

    if (updateInfo != null && updateInfo.isUpdateAvailable) {
      _showUpdateAvailableDialog(context, updateInfo);
    } else if (showUpToDate && context.mounted) {
      final local = await getLocalAppVersion();
      if (!context.mounted) return;
      final name = local['versionName'];
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Twoja aplikacja jest aktualna (v$name).'),
          backgroundColor: Colors.green,
          duration: const Duration(seconds: 3),
        ),
      );
    }
  }
}
