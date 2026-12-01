import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:pw180088/screens/room_main_screen.dart';
import 'package:pw180088/screens/guide_screen.dart';

void main() {
  testWidgets('RoomMainScreen buduje się i pokazuje tytuł', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: RoomMainScreen()));
    await tester.pump(const Duration(seconds: 2));
    expect(find.text('Dostępność sal'), findsOneWidget);
  });

  testWidgets('GuideScreen bez przypisania pokazuje przycisk szukania sali', (tester) async {
    await tester.pumpWidget(MaterialApp(home: GuideScreen(onLogout: () {})));
    await tester.pump(const Duration(seconds: 2));
    expect(find.text('Znajdź wolną salę'), findsOneWidget);
  });
}
