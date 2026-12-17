import 'package:flutter_test/flutter_test.dart';
import 'package:pw180088/data/initial_rooms.dart';
import 'package:pw180088/utils/last_seen_format.dart';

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

    test('ma docelowe metadane z plakatu i wszystkie sale wolne', () {
      final rooms = {for (final room in initialRooms()) room.number: room};
      expect(rooms.values.every((room) => room.isAvailable), isTrue);
      expect(rooms['113']!.name, 'Mikroświat w powiększeniu');
      expect(rooms['113']!.capacity, 15);
      expect(rooms['113']!.description, 'Mikroskopy elektronowe i optyczne dużej rozdzielczości');
      expect(rooms['7']!.name, '7');
      expect(rooms['7']!.capacity, 0);
      expect(rooms['7']!.description, isEmpty);
      expect(rooms['7']!.lockStatus && rooms['7']!.lockInfo && rooms['7']!.lockLayout, isTrue);
      expect(rooms['Aula 111']!.description, contains('17:15 Rowerowe show'));
      expect(rooms['Aula 111']!.customNote, isEmpty);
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
