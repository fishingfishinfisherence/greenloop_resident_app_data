import 'package:flutter_test/flutter_test.dart';
import 'package:greenloop_resident_app/shared/services/mock_api.dart';
import 'package:greenloop_resident_app/shared/services/resident_wallet.dart';

void main() {
  test('a harvest pays once and overlapping redemptions cannot overdraw it', () {
    final wallet = ResidentWallet();
    addTearDown(wallet.dispose);
    expect(wallet.harvest('tree_05'), isTrue);
    expect(wallet.harvest('tree_05'), isFalse);
    final purchase = LedgerEntry(reason: 'shop_redemption_deduct_tokens', delta: -24, createdAt: DateTime(2026));
    expect(wallet.applyRedemption(purchase), isTrue);
    expect(wallet.applyRedemption(purchase), isFalse);
    expect(wallet.tokens, 5);
    expect(wallet.entries.first, same(purchase));
  });

  test('count-only metal and weighed paper use the Streamlit defaults', () {
    final estimate = RecycleMath.estimate(kgByWaste: {'Paper': 2}, countByWaste: {'Metals': 10});
    expect(estimate.points, 8.5);
    expect(estimate.trees, closeTo(0.011, 1e-10));
  });
}
