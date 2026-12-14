import 'package:flutter/material.dart';

import '../models/room_model.dart';
import '../services/room_database_helper.dart';
import '../theme/app_theme.dart';
import 'interactive_floor_map.dart';
import 'room_detail_sheet.dart';

/// Zestaw akcji i danych wspólnych dla widoków mapy pięter.
class FloorMapActions {
  const FloorMapActions({
    required this.rooms,
    required this.isEditMode,
    required this.onToggleAvailability,
    required this.onToggleBreak,
    required this.onEdit,
    required this.onDelete,
    required this.onRoomsChanged,
    required this.onLayoutSaveError,
  });

  final List<Room> rooms;
  final bool isEditMode;
  final Future<void> Function(Room room) onToggleAvailability;
  final Future<void> Function(Room room) onToggleBreak;
  final Future<void> Function(Room room) onEdit;
  final Future<void> Function(Room room) onDelete;
  final Future<void> Function() onRoomsChanged;
  final VoidCallback onLayoutSaveError;
}

/// Mapa jednego piętra z obsługą dotknięcia sali i edycji układu.
class FloorMapView extends StatelessWidget {
  const FloorMapView({super.key, required this.floor, required this.actions, this.controlsBottomOffset = 80});

  final String floor;
  final FloorMapActions actions;
  final double controlsBottomOffset;

  void _openRoomDetails(BuildContext context, Room room) {
    showRoomDetailSheet(
      context: context,
      room: room,
      onToggleAvailability: actions.onToggleAvailability,
      onToggleBreak: actions.onToggleBreak,
      onLocksChanged: actions.onRoomsChanged,
      onEdit: () => actions.onEdit(room),
      onDelete: () => actions.onDelete(room),
      onLimitChanged: (updatedRoom, newLimit) async => actions.onRoomsChanged(),
    );
  }

  @override
  Widget build(BuildContext context) {
    return InteractiveFloorMap(
      floor: floor,
      rooms: actions.rooms,
      isEditMode: actions.isEditMode,
      showEditToolbar: false,
      controlsBottomOffset: controlsBottomOffset,
      onRoomTap: (room) => _openRoomDetails(context, room),
      onRoomQuickToggle: (room) => actions.onToggleAvailability(room),
      onRoomPositionChanged: (room, newX, newY) async {
        final saved = await RoomDatabaseHelper.instance.updateRoomPosition(room, newX, newY);
        if (!saved) actions.onLayoutSaveError();
        return saved;
      },
      onRoomLayoutChanged: (room, scale, angle) async {
        final saved = await RoomDatabaseHelper.instance.updateRoomLayout(room, scale, angle);
        if (!saved) actions.onLayoutSaveError();
        return saved;
      },
      onRoomPathChanged: (room, path) async {
        final saved = await RoomDatabaseHelper.instance.updateRoomPath(room, path);
        if (!saved) actions.onLayoutSaveError();
        return saved;
      },
      onResetPositions: (fl) async {
        await RoomDatabaseHelper.instance.resetRoomPositions(floor: fl);
        await actions.onRoomsChanged();
      },
    );
  }
}

/// Karta piętra z nagłówkiem i mapą (używana w widoku „wszystkie piętra”).
class FloorCard extends StatelessWidget {
  const FloorCard({
    super.key,
    required this.floor,
    required this.title,
    required this.accentColor,
    required this.actions,
    this.fixedHeight,
    this.controlsBottomOffset = 12,
  });

  final String floor;
  final String title;
  final Color accentColor;
  final FloorMapActions actions;
  final double? fixedHeight;
  final double controlsBottomOffset;

  @override
  Widget build(BuildContext context) {
    final floorRooms = actions.rooms
        .where((r) => r.floor == floor || (floor == 'Parter' && r.floor == 'Garaż podziemny'))
        .toList();
    final free = floorRooms.where((r) => r.isAvailable).length;

    final cardContent = Column(
      children: [
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
          decoration: BoxDecoration(
            color: AppColors.glassHi,
            borderRadius: const BorderRadius.vertical(top: Radius.circular(8)),
          ),
          child: Row(
            children: [
              Container(width: 8, height: 8, decoration: BoxDecoration(shape: BoxShape.circle, color: accentColor)),
              const SizedBox(width: 8),
              Text(
                title,
                style: const TextStyle(
                  color: Colors.white,
                  fontWeight: FontWeight.bold,
                  fontSize: 13,
                  letterSpacing: 0.8,
                ),
              ),
              const Spacer(),
              Text(
                'Wolne: $free / ${floorRooms.length}',
                style: TextStyle(
                  color: free > 0 ? AppColors.success : AppColors.danger,
                  fontSize: 12,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ],
          ),
        ),
        Expanded(
          child: FloorMapView(
            floor: floor,
            actions: actions,
            controlsBottomOffset: controlsBottomOffset,
          ),
        ),
      ],
    );

    return Container(
      height: fixedHeight,
      decoration: BoxDecoration(
        color: AppColors.glass,
        borderRadius: BorderRadius.circular(AppColors.radiusCard),
        border: Border.all(color: AppColors.glassStroke),
      ),
      clipBehavior: Clip.antiAlias,
      child: cardContent,
    );
  }
}

/// Widok obu pięter: obok siebie na szerokich ekranach, pod sobą na wąskich.
class AllFloorsMapView extends StatelessWidget {
  const AllFloorsMapView({super.key, required this.actions});

  final FloorMapActions actions;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final isWide = constraints.maxWidth >= 820;
        if (isWide) {
          return Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Expanded(
                  child: FloorCard(
                    floor: 'Parter',
                    title: 'POZIOM 0 (PARTER)',
                    accentColor: AppColors.cyan,
                    actions: actions,
                  ),
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: FloorCard(
                    floor: 'Piętro',
                    title: 'POZIOM +1 (I PIĘTRO)',
                    accentColor: AppColors.primary,
                    actions: actions,
                    controlsBottomOffset: 80,
                  ),
                ),
              ],
            ),
          );
        }
        return SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(12, 8, 12, 88),
          child: Column(
            children: [
              FloorCard(
                floor: 'Parter',
                title: 'POZIOM 0 (PARTER)',
                accentColor: AppColors.cyan,
                actions: actions,
                fixedHeight: 760,
              ),
              const SizedBox(height: 16),
              FloorCard(
                floor: 'Piętro',
                title: 'POZIOM +1 (I PIĘTRO)',
                accentColor: AppColors.primary,
                actions: actions,
                fixedHeight: 760,
                controlsBottomOffset: 80,
              ),
            ],
          ),
        );
      },
    );
  }
}
