import 'package:flutter/widgets.dart';
import 'package:greenloop_resident_app/shared/services/mock_api.dart';

class ResidentWallet extends ChangeNotifier {
  int _drops = 96;
  int _tokens = 28;
  int _points = 1280;
  final Set<String> _harvested = {};
  final List<LedgerEntry> _entries = [
    LedgerEntry(reason: 'submission_verified_base', delta: 82, createdAt: DateTime(2026, 4, 7, 10, 24)),
    LedgerEntry(reason: 'shop_redemption_deduct_tokens', delta: -12, createdAt: DateTime(2026, 4, 6, 20, 11)),
  ];

  int get drops => _drops;
  int get tokens => _tokens;
  int get points => _points;
  List<LedgerEntry> get entries => List.unmodifiable(_entries);
  bool hasHarvested(String treeId) => _harvested.contains(treeId);

  bool water() {
    if (_drops < 8) return false;
    _drops -= 8;
    notifyListeners();
    return true;
  }

  bool harvest(String treeId) {
    if (!_harvested.add(treeId)) return false;
    _tokens++;
    _entries.insert(0, LedgerEntry(reason: 'forest_tree_harvest', delta: 1, createdAt: DateTime.now()));
    notifyListeners();
    return true;
  }

  void creditSurprise(int points) {
    _points += points;
    _entries.insert(0, LedgerEntry(reason: 'forest_surprise', delta: points, createdAt: DateTime.now()));
    notifyListeners();
  }

  bool applyRedemption(LedgerEntry entry) {
    if (entry.delta >= 0 || entry.delta < -_tokens) return false;
    _tokens += entry.delta;
    _entries.insert(0, entry);
    notifyListeners();
    return true;
  }
}

class WalletScope extends InheritedNotifier<ResidentWallet> {
  const WalletScope({required ResidentWallet wallet, required super.child, super.key})
      : super(notifier: wallet);

  static ResidentWallet of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<WalletScope>()!.notifier!;
}
