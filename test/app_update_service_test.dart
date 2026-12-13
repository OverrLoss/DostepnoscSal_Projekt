import 'package:flutter_test/flutter_test.dart';
import 'package:pw180088/services/app_update_service.dart';

void main() {
  test('aktualizacja jest oferowana tylko dla nowszego versionCode', () {
    expect(shouldOfferUpdate(40, 41), isTrue);
    expect(shouldOfferUpdate(40, 40), isFalse);
    expect(shouldOfferUpdate(40, 39), isFalse);
    expect(shouldOfferUpdate(0, 1), isTrue);
  });
}
