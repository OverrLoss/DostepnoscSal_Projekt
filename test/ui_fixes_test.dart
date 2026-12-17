import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:pw180088/models/room_model.dart';
import 'package:pw180088/services/room_sync_service.dart';
import 'package:pw180088/widgets/room_detail_sheet.dart';
import 'package:pw180088/widgets/stats_banner.dart';
import 'package:pw180088/widgets/tv_dashboard_header.dart';

void main() {
  testWidgets('StatsBanner w wąskiej kolumnie nie ucina etykiet', (tester) async {
    await tester.pumpWidget(const MaterialApp(
      home: Scaffold(
        body: Center(
          child: SizedBox(width: 250, child: StatsBanner(total: 51, free: 51, occupied: 0)),
        ),
      ),
    ));
    expect(tester.takeException(), isNull);
    expect(find.text('51'), findsOneWidget);
    expect(find.text('wolnych sal z 51'), findsOneWidget);
    expect(find.text('0 zajętych'), findsOneWidget);
  });

  testWidgets('TvDashboardHeader w pionie mieści tytuł, zegar i kod', (tester) async {
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(
        body: SizedBox(
          width: 400,
          child: TvDashboardHeader(
            freeCount: 51,
            occupiedCount: 0,
            deviceCode: 'ABCD1234',
            time: '12:34',
            date: '17.12.2026',
            onClose: () {},
          ),
        ),
      ),
    ));
    expect(tester.takeException(), isNull);
    expect(find.text('POLITECHNIKA RZESZOWSKA'), findsOneWidget);
    expect(find.text('Tablica informacyjna, dostępność sal'), findsOneWidget);
    expect(find.text('KOD: ABCD1234'), findsOneWidget);
  });

  testWidgets('Gość nie widzi przycisków edycji i usuwania w szczegółach sali', (tester) async {
    expect(RoomSyncService.instance.isAdmin, isFalse);
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(
        body: Builder(
          builder: (context) => TextButton(
            onPressed: () => showRoomDetailSheet(
              context: context,
              room: Room(number: '111', name: 'Aula 111', floor: 'Piętro'),
              onToggleAvailability: (_) async {},
              onToggleBreak: (_) async {},
              onEdit: () {},
              onDelete: () {},
            ),
            child: const Text('Otwórz'),
          ),
        ),
      ),
    ));
    await tester.tap(find.text('Otwórz'));
    await tester.pumpAndSettle();
    expect(find.text('Usuń salę'), findsNothing);
    expect(find.text('Edytuj dane'), findsNothing);
  });
}
