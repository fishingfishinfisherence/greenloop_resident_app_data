import 'dart:math' as math;

import 'package:greenloop_resident_app/features/forest/domain/forest_models.dart';

class ForestEngine {
  static const int slotCount = 12;

  static const List<double> _stageThresholds = <double>[
    0.08,
    0.22,
    0.45,
    0.72,
    0.95,
  ];

  static List<ForestSlot> seedSlots() {
    return List<ForestSlot>.generate(slotCount, (int i) {
      if (i == 1) {
        return ForestSlot(index: i, tree: const ForestTree(id: 'tree_01', name: 'Paper Pine', progress: 0.18));
      }
      if (i == 3) {
        return ForestSlot(index: i, tree: const ForestTree(id: 'tree_03', name: 'Glass Willow', progress: 0.63));
      }
      if (i == 5) {
        return ForestSlot(index: i, tree: const ForestTree(id: 'tree_05', name: 'Metal Cedar', progress: 1));
      }
      if (i == 8) {
        return ForestSlot(index: i, tree: const ForestTree(id: 'tree_08', name: 'Leaf Mint', progress: 0.49));
      }
      return ForestSlot(index: i, tree: null);
    });
  }

  static ForestStage stageOf(double progress) {
    final double p = progress.clamp(0, 1).toDouble();
    if (p >= 1) {
      return ForestStage.mature;
    }
    if (p >= _stageThresholds[4]) {
      return ForestStage.bigTree;
    }
    if (p >= _stageThresholds[3]) {
      return ForestStage.smallTree;
    }
    if (p >= _stageThresholds[2]) {
      return ForestStage.seedling;
    }
    if (p >= _stageThresholds[1]) {
      return ForestStage.sprout;
    }
    return ForestStage.seed;
  }

  static bool isMature(ForestTree tree) => stageOf(tree.progress) == ForestStage.mature;

  static bool matchesFilter(ForestSlot slot, ForestFilter filter) {
    if (filter == ForestFilter.all) {
      return true;
    }
    if (slot.tree == null) {
      return false;
    }
    final bool mature = isMature(slot.tree!);
    return filter == ForestFilter.mature ? mature : !mature;
  }

  static int pointsForProgress(double progress, {int nextNeed = 150}) {
    return (progress.clamp(0, 1) * nextNeed).round();
  }

  static ForestSlot applyGrowth(ForestSlot slot, {required double gain}) {
    if (slot.tree == null) {
      return slot;
    }
    final double next = math.min(1, slot.tree!.progress + gain);
    return slot.copyWith(tree: slot.tree!.copyWith(progress: next));
  }

  static String stageLabel(ForestStage stage) {
    switch (stage) {
      case ForestStage.seed:
        return 'Seed';
      case ForestStage.sprout:
        return 'Sprout';
      case ForestStage.seedling:
        return 'Seedling';
      case ForestStage.smallTree:
        return 'Small Tree';
      case ForestStage.bigTree:
        return 'Big Tree';
      case ForestStage.mature:
        return 'Mature';
    }
  }

  static ForestSeason seasonOfMonth(int month) {
    if (month == 12 || month == 1 || month == 2) {
      return ForestSeason.winter;
    }
    if (month >= 9 && month <= 11) {
      return ForestSeason.autumn;
    }
    if (month >= 6 && month <= 8) {
      return ForestSeason.summer;
    }
    return ForestSeason.spring;
  }

  static int rewardForSurprise(SurpriseType type) {
    switch (type) {
      case SurpriseType.chest:
        return 25;
      case SurpriseType.rainbow:
        return 18;
      case SurpriseType.animal:
        return 12;
    }
  }
}
