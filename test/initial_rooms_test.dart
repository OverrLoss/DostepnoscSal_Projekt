import 'package:flutter_test/flutter_test.dart';
import 'package:dostepnosc_sal/data/initial_rooms.dart';
import 'package:dostepnosc_sal/utils/last_seen_format.dart';

void main() {
  group('initialRooms', () {
    test('zawiera unikalne numery sal z poprawnymi piętrami', () {
      final rooms = initialRooms();
      expect(rooms.length, greaterThanOrEqualTo(15));

      final numbers = rooms.map((room) => room.number).toList();
      expect(numbers.toSet().length, numbers.length, reason: 'numery sal muszą być unikalne');

      const allowedFloors = {'Parter', 'Piętro', 'Garaż podziemny'};
      for (final room in rooms) {
        expect(room.name.trim(), isNotEmpty);
        expect(allowedFloors, contains(room.floor));
      }
    });

    test('zawiera sale kluczowe dla planu budynku', () {
      final numbers = initialRooms().map((room) => room.number).toSet();
      for (final number in ['105', '112', 'Aula 101_102', 'HOL', 'Garaż']) {
        expect(numbers, contains(number));
      }
    });
  });

  group('formatLastSeen', () {
    test('skraca pełny znacznik ISO do sekund', () {
      expect(formatLastSeen('2026-12-14T03:04:05.123456Z'), '2026-12-14 03:04:05');
    });

    test('zostawia krótkie wartości bez zmian', () {
      expect(formatLastSeen('brak'), 'brak');
    });
  });
}
