import 'package:flutter/material.dart';
import '../models/room_model.dart';
import '../theme/app_theme.dart';

/// Jedna skala kolorów sal na mapie, liście i w panelach.
/// Blokada administracyjna ma pierwszeństwo przed przerwą i zajętością.
Color roomStatusColor(Room room) {
  if (room.lockStatus || room.lockInfo || room.lockLayout) return AppColors.locked;
  if (room.isAlertDue) return AppColors.warning;
  if (room.isBreak) return AppColors.breakRoom;
  return room.isAvailable ? AppColors.success : AppColors.danger;
}
