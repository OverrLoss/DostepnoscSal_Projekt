import 'package:flutter_test/flutter_test.dart';
import 'package:pw180088/utils/plural_pl.dart';

void main() {
  test('liczba pojedyncza', () {
    expect(pluralPl(1, 'sala', 'sale', 'sal'), 'sala');
  });

  test('2-4 poza nastekami', () {
    for (final n in [2, 3, 4, 22, 23, 24, 32, 102, 1003]) {
      expect(pluralPl(n, 'sala', 'sale', 'sal'), 'sale', reason: 'n=$n');
    }
  });

  test('nastki 12-14 i pozostałe liczby', () {
    for (final n in [0, 5, 11, 12, 13, 14, 15, 21, 25, 111, 112, 1000]) {
      expect(pluralPl(n, 'sala', 'sale', 'sal'), 'sal', reason: 'n=$n');
    }
  });
}
