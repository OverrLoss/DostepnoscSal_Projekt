import 'package:flutter_test/flutter_test.dart';
import 'package:pw180088/models/room_model.dart';
import 'package:pw180088/theme/app_theme.dart';
import 'package:pw180088/utils/room_colors.dart';

void main() {
  test('zablokowana sala ma kolor locked', () {
    final room = Room(number: '1', name: 'Sala 1', floor: 'Parter', lockStatus: true);
    expect(roomStatusColor(room), AppColors.locked);
  });

  test('sala na przerwie ma kolor breakRoom', () {
    final room = Room(number: '2', name: 'Sala 2', floor: 'Parter', isBreak: true);
    expect(roomStatusColor(room), AppColors.breakRoom);
  });

  test('wolna sala ma kolor success, zajęta danger', () {
    final free = Room(number: '3', name: 'Sala 3', floor: 'Parter', isAvailable: true);
    final occupied = Room(number: '4', name: 'Sala 4', floor: 'Parter', isAvailable: false);
    expect(roomStatusColor(free), AppColors.success);
    expect(roomStatusColor(occupied), AppColors.danger);
  });
}
