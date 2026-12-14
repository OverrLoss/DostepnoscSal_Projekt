import 'dart:ui';

import 'package:flutter_test/flutter_test.dart';
import 'package:pw180088/utils/svg_path.dart';

void main() {
  test('pojedyncza podścieżka z literą Z', () {
    final subs = svgSubpaths('M10 20L30 40Z');
    expect(subs.length, 1);
    expect(subs.first, [const Offset(10, 20), const Offset(30, 40)]);
  });

  test('wiele podścieżek nie jest scalanych', () {
    final subs = svgSubpaths('M0 0L1 1Z M5 5L6 6Z');
    expect(subs.length, 2);
    expect(subs[0], [Offset.zero, const Offset(1, 1)]);
    expect(subs[1], [const Offset(5, 5), const Offset(6, 6)]);
  });

  test('liczby ujemne i dziesiętne', () {
    final subs = svgSubpaths('M-1.5 2.25L3 4');
    expect(subs.first.first.dx, -1.5);
    expect(subs.first.first.dy, 2.25);
    expect(subs.first.last, const Offset(3, 4));
  });

  test('nieparzysta liczba współrzędnych jest pomijana', () {
    final subs = svgSubpaths('M1 2L3');
    expect(subs.first, [const Offset(1, 2)]);
  });

  test('pusta ścieżka daje pustą listę', () {
    expect(svgSubpaths(''), isEmpty);
    expect(svgSubpaths('   '), isEmpty);
  });

  test('serializacja zaokrągla i zamyka podścieżki', () {
    final path = subpathsToPath([
      [const Offset(1.234, 5.678)],
    ]);
    expect(path, 'M1.2 5.7Z');
  });

  test('roundtrip zachowuje wierzchołki w tolerancji 0.05', () {
    final subs = svgSubpaths('M0 0L10 0L10 10L0 10Z M2 2L8 8Z');
    final parsed = svgSubpaths(subpathsToPath(subs));
    expect(parsed.length, subs.length);
    for (var i = 0; i < subs.length; i++) {
      expect(parsed[i].length, subs[i].length);
      for (var j = 0; j < subs[i].length; j++) {
        expect((parsed[i][j] - subs[i][j]).distance, lessThan(0.05));
      }
    }
  });
}
