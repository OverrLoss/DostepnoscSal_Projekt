import 'package:flutter/material.dart';

import '../theme/app_theme.dart';

/// Opcje pobierania i instalacji widoczne w menu na webie.
List<PopupMenuItem<String>> downloadMenuItems() => const [
      PopupMenuItem(
        value: 'download',
        child: Row(children: [
          Icon(Icons.android, color: AppColors.success, size: 18),
          SizedBox(width: 10),
          Text('Pobierz aplikację na Androida (.apk)', style: TextStyle(color: Colors.white)),
        ]),
      ),
      PopupMenuItem(
        value: 'download_ios',
        child: Row(children: [
          Icon(Icons.apple, color: AppColors.success, size: 18),
          SizedBox(width: 10),
          Text('Pobierz aplikację na iOS', style: TextStyle(color: Colors.white)),
        ]),
      ),
      PopupMenuItem(
        value: 'install_pwa',
        child: Row(children: [
          Icon(Icons.install_mobile, color: AppColors.success, size: 18),
          SizedBox(width: 10),
          Text('Zainstaluj na iOS (PWA)', style: TextStyle(color: Colors.white)),
        ]),
      ),
    ];
