import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:pw180088/services/app_update_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('aktualizacja jest oferowana tylko dla nowszego versionCode', () {
    expect(shouldOfferUpdate(40, 41), isTrue);
    expect(shouldOfferUpdate(40, 40), isFalse);
    expect(shouldOfferUpdate(40, 39), isFalse);
    expect(shouldOfferUpdate(0, 1), isTrue);
  });

  test('instalacja z Google Play jest wykrywana przez kanal natywny', () async {
    const channel = MethodChannel('io.github.overrloss.roomavailability/app_updater');
    final messenger = TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
    messenger.setMockMethodCallHandler(channel, (call) async {
      expect(call.method, 'isInstalledFromPlay');
      return true;
    });
    addTearDown(() => messenger.setMockMethodCallHandler(channel, null));

    expect(await AppUpdateService.instance.isInstalledFromPlay(), isTrue);
  });
}
