import 'dart:math';

class ProductItem {
  ProductItem({
    required this.id,
    required this.name,
    required this.description,
    required this.tokenCost,
  });

  final String id;
  final String name;
  final String description;
  final int tokenCost;
}

class LedgerEntry {
  LedgerEntry({
    required this.reason,
    required this.delta,
    required this.createdAt,
  });

  final String reason;
  final int delta;
  final DateTime createdAt;
}

class MockApi {
  static Future<String> submitDropoff({
    required Map<String, double> kgByWaste,
    required Map<String, int> countByWaste,
  }) async {
    await Future<void>.delayed(const Duration(milliseconds: 520));
    final int payloadSize = kgByWaste.length + countByWaste.length;
    return 'sub_${DateTime.now().millisecondsSinceEpoch}_$payloadSize';
  }

  static Future<String> submitPickupDemand({
    required List<String> wasteTypes,
    required Map<String, double> estimatedKg,
    required List<String> preferredSlots,
    required bool needTruck,
    required bool needOnSite,
    required String notes,
  }) async {
    await Future<void>.delayed(const Duration(milliseconds: 650));
    final int hash = wasteTypes.join('-').hashCode.abs() % 1000;
    return 'dem_${DateTime.now().millisecondsSinceEpoch}_$hash';
  }

  static Future<LedgerEntry> redeemProduct({
    required ProductItem product,
    required int qty,
  }) async {
    await Future<void>.delayed(const Duration(milliseconds: 420));
    return LedgerEntry(
      reason: 'shop_redemption_deduct_tokens',
      delta: -(product.tokenCost * qty),
      createdAt: DateTime.now(),
    );
  }

  static Future<void> saveCommunityProfile({
    required Map<String, String> address,
  }) async {
    await Future<void>.delayed(const Duration(milliseconds: 480));
    if (['city', 'district', 'compound'].any((key) => (address[key] ?? '').trim().isEmpty)) {
      throw Exception('社区信息不能为空');
    }
  }
}

class RecycleMath {
  static const Map<String, double> _countFactor = <String, double>{
    'Paper': 0.2,
    'Plastics': 0.25,
    'Metals': 0.10,
    'Glass': 0.30,
  };

  static const Map<String, double> _pointsPerKg = <String, double>{
    'Paper': 2.5,
    'Plastics': 2,
    'Metals': 3.5,
    'Glass': 2,
  };

  static const Map<String, double> _treesPerKg = <String, double>{
    'Paper': 0.004,
    'Plastics': 0.002,
    'Metals': 0.003,
    'Glass': 0.002,
  };

  static ({double points, double trees}) estimate({
    required Map<String, double> kgByWaste,
    required Map<String, int> countByWaste,
  }) {
    double points = 0;
    double trees = 0;
    for (final waste in {...kgByWaste.keys, ...countByWaste.keys}) {
      final value = kgByWaste[waste] ?? 0;
      final double kg = value.isFinite ? max(0, value) : 0;
      final int count = max(0, countByWaste[waste] ?? 0);
      final double kgEq = kg + count * (_countFactor[waste] ?? 0.2);
      points += kgEq * (_pointsPerKg[waste] ?? 1);
      trees += kgEq * (_treesPerKg[waste] ?? 0);
    }
    return (points: points, trees: trees);
  }
}
