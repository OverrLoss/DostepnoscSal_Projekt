import 'package:flutter/material.dart';
import '../app_config.dart';
import '../theme/app_theme.dart';

/// Karta informacyjna o aplikacji webowej i synchronizacji.
class WebAppInfoCard extends StatelessWidget {
  const WebAppInfoCard({super.key});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.blueGrey.withValues(alpha: 0.15),
        borderRadius: BorderRadius.circular(5),
        border: Border.all(color: AppColors.textSecondary.withValues(alpha: 0.3)),
      ),
      child: const Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.language, color: AppColors.textSecondary, size: 16),
              SizedBox(width: 6),
              Text('Aplikacja w przeglądarce Web:',
                  style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 12)),
            ],
          ),
          SizedBox(height: 6),
          SelectableText(
            AppConfig.defaultServerUrl,
            style: TextStyle(color: AppColors.cyan, fontSize: 13, fontWeight: FontWeight.bold),
          ),
          SizedBox(height: 4),
          Text(
            'Każda zmiana na telefonie lub w przeglądarce natychmiast synchronizuje się ze wszystkimi urządzeniami.',
            style: TextStyle(color: Colors.white60, fontSize: 11),
          ),
        ],
      ),
    );
  }
}
