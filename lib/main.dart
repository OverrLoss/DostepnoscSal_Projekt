import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'screens/room_main_screen.dart';
import 'services/room_sync_service.dart';
import 'theme/app_theme.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await RoomSyncService.instance.init();
  runApp(const RoomAvailabilityApp());
}

class RoomAvailabilityApp extends StatelessWidget {
  const RoomAvailabilityApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Dostępność Sal - Politechnika Rzeszowska',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.dark,
      // Polskie daty i etykiety wbudowanych widgetów (np. wybór daty wydarzenia).
      locale: const Locale('pl'),
      supportedLocales: const [Locale('pl')],
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      // Ograniczone skalowanie tekstu: duże czcionki systemowe nie rozbijają
      // układu mapy i pasków, a małe pozostają czytelne.
      builder: (context, child) => MediaQuery.withClampedTextScaling(
        minScaleFactor: 0.9,
        maxScaleFactor: 1.3,
        child: child ?? const SizedBox.shrink(),
      ),
      home: const RoomMainScreen(),
    );
  }
}
