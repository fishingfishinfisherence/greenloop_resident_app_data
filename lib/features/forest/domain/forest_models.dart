enum ForestStage {
  seed,
  sprout,
  seedling,
  smallTree,
  bigTree,
  mature,
}

enum ForestFilter {
  all,
  growing,
  mature,
}

enum SurpriseType {
  chest,
  rainbow,
  animal,
}

enum ForestSeason {
  spring,
  summer,
  autumn,
  winter,
}

class ForestTree {
  const ForestTree({
    required this.id,
    required this.name,
    required this.progress,
  });

  final String id;
  final String name;
  final double progress;

  ForestTree copyWith({
    String? id,
    String? name,
    double? progress,
  }) {
    return ForestTree(
      id: id ?? this.id,
      name: name ?? this.name,
      progress: progress ?? this.progress,
    );
  }
}

class ForestSlot {
  const ForestSlot({
    required this.index,
    required this.tree,
  });

  final int index;
  final ForestTree? tree;

  bool get isEmpty => tree == null;

  ForestSlot copyWith({
    int? index,
    ForestTree? tree,
    bool clearTree = false,
  }) {
    return ForestSlot(
      index: index ?? this.index,
      tree: clearTree ? null : (tree ?? this.tree),
    );
  }
}

class SurpriseItem {
  const SurpriseItem({
    required this.id,
    required this.type,
    required this.rewardPoints,
    required this.leftFactor,
    required this.topFactor,
  });

  final String id;
  final SurpriseType type;
  final int rewardPoints;
  final double leftFactor;
  final double topFactor;
}
