import 'package:flutter_test/flutter_test.dart';
import 'package:pw180088/models/room_model.dart';
import 'package:pw180088/theme/app_theme.dart';
import 'package:pw180088/utils/room_colors.dart';

void main() {
  group('Room.fromMap', () {
    test('wolna sala bez flag jest dostępna', () {
      final room = Room.fromMap({
        'number': '112',
        'name': 'Druk 3D',
        'floor': 'Piętro',
        'status': 'free',
        'is_break': 0,
      });
      expect(room.isAvailable, isTrue);
      expect(room.isBreak, isFalse);
      expect(room.statusText, 'Dostępna (Wolna)');
    });

    test('przerwa wymusza niedostępność i brak timera', () {
      final room = Room.fromMap({
        'number': '113',
        'name': 'Zabawa światłem',
        'floor': 'Piętro',
        'status': 'occupied',
        'is_break': 1,
      });
      expect(room.isAvailable, isFalse);
      expect(room.isBreak, isTrue);
      expect(room.statusText, 'Niedostępna (Przerwa)');
      expect(room.durationFormatted, '');
    });

    test('zajęta sala z sesją zwraca osobę i alert', () {
      final room = Room.fromMap({
        'number': '114',
        'name': 'Sala 114',
        'floor': 'Piętro',
        'status': 'occupied',
        'active_session': {
          'id': 's1',
          'started_at': '',
          'duration_seconds': 125,
          'alert_limit_seconds': 900,
          'alert_due': true,
          'occupant_name': '  Anna  ',
        },
      });
      expect(room.isAvailable, isFalse);
      expect(room.isAlertDue, isTrue);
      expect(room.occupantName, 'Anna');
      expect(room.currentDurationSeconds, 125);
      expect(room.durationFormatted, '02:05');
    });

    test('flagi blokad są czytane z bool, int i string', () {
      final room = Room.fromMap({
        'number': '115',
        'name': 'CAD',
        'floor': 'Piętro',
        'lock_status': 1,
        'lock_info': '1',
        'lock_layout': true,
      });
      expect(room.lockStatus, isTrue);
      expect(room.lockInfo, isTrue);
      expect(room.lockLayout, isTrue);
    });

    test('puste svg_id i custom_path dają null', () {
      final room = Room.fromMap({
        'number': '116',
        'name': 'Chemia',
        'floor': 'Piętro',
        'svg_id': '',
        'custom_path': '   ',
      });
      expect(room.svgId, isNull);
      expect(room.customPath, isNull);
    });

    test('numerowy identyfikator tekstowy jest parsowany', () {
      final room = Room.fromMap({'id': '112', 'name': 'Druk 3D', 'floor': 'Piętro'});
      expect(room.id, 112);
      expect(room.number, '112');
    });
  });

  group('Room.toMap', () {
    test('flagi są zapisywane jako 0/1, a pola opcjonalne pomijane', () {
      final room = Room(
        number: '120',
        name: 'Roboty',
        floor: 'Piętro',
        isAvailable: false,
        isBreak: true,
        lockStatus: true,
      );
      final map = room.toMap();
      expect(map['isAvailable'], 0);
      expect(map['is_break'], 1);
      expect(map['lock_status'], 1);
      expect(map['lock_info'], 0);
      expect(map.containsKey('layout_scale'), isFalse);
      expect(map.containsKey('operator_id'), isFalse);
    });

    test('displayName skraca nazwę równą numerowi', () {
      final same = Room(number: '112', name: '112', floor: 'Piętro');
      final different = Room(number: '112', name: 'Druk 3D', floor: 'Piętro');
      expect(same.displayName, '112');
      expect(different.displayName, '112 - Druk 3D');
    });

    test('przerwa w konstruktorze wymusza isAvailable=false', () {
      final room = Room(number: '121', name: 'Sala', floor: 'Piętro', isBreak: true, isAvailable: true);
      expect(room.isAvailable, isFalse);
      expect(room.status, 'occupied');
    });
  });

  group('roomStatusColor', () {
    test('blokada ma pierwszeństwo przed alertem i przerwą', () {
      final room = Room(
        number: '1',
        name: 'Sala',
        floor: 'Parter',
        isBreak: true,
        lockInfo: true,
        activeSession: RoomSession(id: 's', startedAt: '', durationSeconds: 1, alertLimitSeconds: 900, alertDue: true),
      );
      expect(roomStatusColor(room), AppColors.locked);
    });

    test('alert przekroczenia czasu bije przerwę', () {
      final room = Room(
        number: '2',
        name: 'Sala',
        floor: 'Parter',
        isBreak: true,
        activeSession: RoomSession(id: 's', startedAt: '', durationSeconds: 1, alertLimitSeconds: 900, alertDue: true),
      );
      expect(roomStatusColor(room), AppColors.warning);
    });

    test('przerwa ma własny kolor, wolna i zajęta standardowe', () {
      expect(roomStatusColor(Room(number: '3', name: 'S', floor: 'Parter', isBreak: true)), AppColors.breakRoom);
      expect(roomStatusColor(Room(number: '4', name: 'S', floor: 'Parter', isAvailable: true)), AppColors.success);
      expect(roomStatusColor(Room(number: '5', name: 'S', floor: 'Parter', isAvailable: false)), AppColors.danger);
    });
  });
}
