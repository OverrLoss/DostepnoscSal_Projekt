import 'package:flutter/material.dart';

import '../models/room_model.dart';
import '../services/room_sync_service.dart';
import '../theme/app_theme.dart';

/// Menu „Widok”: przełączanie mapy/listy, piętra, jednej sali, TV i edycji układu.
class ViewMenuBar extends StatelessWidget {
  const ViewMenuBar({
    super.key,
    required this.currentViewIndex,
    required this.selectedFloor,
    required this.singleRoom,
    required this.floors,
    required this.allRooms,
    required this.onSelectView,
    required this.onSelectFloor,
    required this.onToggleSingleRoom,
    required this.onSelectSingleRoom,
    required this.onOpenTv,
    required this.onToggleEditMode,
    required this.onOpenMyRoom,
  });

  final int currentViewIndex;
  final String selectedFloor;
  final String? singleRoom;
  final List<String> floors;
  final List<Room> allRooms;
  final void Function(int index) onSelectView;
  final void Function(String floor) onSelectFloor;
  final VoidCallback onToggleSingleRoom;
  final void Function(String roomNumber) onSelectSingleRoom;
  final VoidCallback onOpenTv;
  final VoidCallback onToggleEditMode;
  final VoidCallback onOpenMyRoom;

  @override
  Widget build(BuildContext context) {
    final sync = RoomSyncService.instance;
    final modeLabel = currentViewIndex == 0 ? 'Mapa' : 'Lista';
    final label = 'Widok: $modeLabel · $selectedFloor'
        '${singleRoom != null ? ' · $singleRoom' : ''}';

    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
      child: PopupMenuButton<String>(
        // ignore: sort_child_properties_last
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: AppColors.glass,
            borderRadius: BorderRadius.circular(AppColors.radiusPill),
            border: Border.all(color: AppColors.glassStroke),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.view_module_outlined, color: AppColors.primary, size: 16),
              const SizedBox(width: 8),
              ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 260),
                child: Text(
                  label,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.bold),
                ),
              ),
              const SizedBox(width: 4),
              const Icon(Icons.arrow_drop_down, color: Colors.white70, size: 16),
            ],
          ),
        ),
        color: const Color(0xFF2A2A2A),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
        onSelected: (value) {
          if (value == 'view_map') {
            onSelectView(0);
          } else if (value == 'view_list') {
            onSelectView(1);
          } else if (value == 'floor_all') {
            onSelectFloor('Wszystkie');
          } else if (value.startsWith('floor:')) {
            onSelectFloor(value.substring(6));
          } else if (value == 'single_toggle') {
            onToggleSingleRoom();
          } else if (value.startsWith('room:')) {
            onSelectSingleRoom(value.substring(5));
          } else if (value == 'tv') {
            onOpenTv();
          } else if (value == 'layout') {
            onToggleEditMode();
          } else if (value == 'my_room') {
            onOpenMyRoom();
          }
        },
        itemBuilder: (ctx) => [
          PopupMenuItem(
            value: 'view_map',
            child: Row(children: [
              Icon(Icons.map_outlined,
                  color: currentViewIndex == 0 ? AppColors.primary : AppColors.textSecondary, size: 18),
              const SizedBox(width: 10),
              const Text('Plan budynku (Mapa)', style: TextStyle(color: Colors.white)),
            ]),
          ),
          PopupMenuItem(
            value: 'view_list',
            child: Row(children: [
              Icon(Icons.list_alt_rounded,
                  color: currentViewIndex == 1 ? AppColors.primary : AppColors.textSecondary, size: 18),
              const SizedBox(width: 10),
              const Text('Lista sal', style: TextStyle(color: Colors.white)),
            ]),
          ),
          const PopupMenuDivider(),
          PopupMenuItem(
            value: 'floor_all',
            child: Text('Wszystkie piętra${selectedFloor == 'Wszystkie' ? ' ✓' : ''}',
                style: const TextStyle(color: Colors.white)),
          ),
          ...floors.map((f) => PopupMenuItem(
                value: 'floor:$f',
                child: Text('$f${selectedFloor == f ? ' ✓' : ''}', style: const TextStyle(color: Colors.white)),
              )),
          const PopupMenuDivider(),
          PopupMenuItem(
            value: 'single_toggle',
            child: Row(children: [
              Icon(singleRoom == null ? Icons.meeting_room_outlined : Icons.grid_view_rounded,
                  color: AppColors.primary, size: 18),
              const SizedBox(width: 10),
              Text(singleRoom == null ? 'Jedna sala' : 'Wszystkie sale',
                  style: const TextStyle(color: Colors.white)),
            ]),
          ),
          if (singleRoom != null)
            ...allRooms.map((r) => PopupMenuItem(
                  value: 'room:${r.number}',
                  child: Text('Sala: ${r.number}${singleRoom == r.number ? ' ✓' : ''}',
                      style: const TextStyle(color: Colors.white)),
                )),
          const PopupMenuDivider(),
          const PopupMenuItem(
            value: 'tv',
            child: Row(children: [
              Icon(Icons.tv_rounded, color: AppColors.cyan, size: 18),
              SizedBox(width: 10),
              Text('Tryb TV / Kiosk', style: TextStyle(color: Colors.white)),
            ]),
          ),
          if (sync.isOperator)
            const PopupMenuItem(
              value: 'my_room',
              child: Row(children: [
                Icon(Icons.meeting_room_outlined, color: AppColors.warning, size: 18),
                SizedBox(width: 10),
                Text('Moja sala', style: TextStyle(color: Colors.white)),
              ]),
            ),
          if (sync.isAdmin && currentViewIndex == 0)
            const PopupMenuItem(
              value: 'layout',
              child: Row(children: [
                Icon(Icons.edit_location_alt_rounded, color: AppColors.primary, size: 18),
                SizedBox(width: 10),
                Text('Edycja układu sal', style: TextStyle(color: Colors.white)),
              ]),
            ),
        ],
      ),
    );
  }
}
