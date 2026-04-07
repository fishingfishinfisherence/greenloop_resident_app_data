import 'package:flutter/material.dart';
import 'package:greenloop_resident_app/shared/services/mock_api.dart';
import 'package:greenloop_resident_app/shared/widgets/ui_primitives.dart';

class RewardsPage extends StatefulWidget {
  const RewardsPage({super.key});

  @override
  State<RewardsPage> createState() => _RewardsPageState();
}

class _RewardsPageState extends State<RewardsPage> {
  final int _drops = 96;
  int _tokens = 28;
  final int _points = 1280;

  final List<ProductItem> _products = <ProductItem>[
    ProductItem(id: 'p_bottle', name: 'Reusable Bottle 500ml', description: '轻量不锈钢款，支持社区活动积分兑换', tokenCost: 12),
    ProductItem(id: 'p_tote', name: 'Eco Tote Bag', description: '环保布袋，适合日常购物', tokenCost: 8),
  ];

  final List<LedgerEntry> _ledger = <LedgerEntry>[
    LedgerEntry(reason: 'submission_verified_base', delta: 82, createdAt: DateTime(2026, 4, 7, 10, 24)),
    LedgerEntry(reason: 'shop_redemption_deduct_tokens', delta: -12, createdAt: DateTime(2026, 4, 6, 20, 11)),
  ];

  final Map<String, TextEditingController> _qtyControllers = <String, TextEditingController>{};
  final Set<String> _redeemingProductIds = <String>{};

  @override
  void initState() {
    super.initState();
    for (final ProductItem p in _products) {
      _qtyControllers[p.id] = TextEditingController(text: '1');
    }
  }

  @override
  void dispose() {
    for (final TextEditingController c in _qtyControllers.values) {
      c.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AppPage(
      title: 'Rewards Station',
      children: <Widget>[
        AppCard(
          child: Row(
            children: <Widget>[
              Expanded(child: _BalanceChip(label: 'Drops', value: '$_drops')),
              const SizedBox(width: 8),
              Expanded(child: _BalanceChip(label: 'Harvest tokens', value: '$_tokens')),
              const SizedBox(width: 8),
              Expanded(child: _BalanceChip(label: 'Points', value: '$_points')),
            ],
          ),
        ),
        const SectionTitle('Redeemable Items'),
        ..._products.map((ProductItem p) => _productCard(context, product: p)),
        const SectionTitle('Points Ledger'),
        AppCard(
          child: Column(
            children: _ledger
                .map(
                  (LedgerEntry e) => ListTile(
                    contentPadding: EdgeInsets.zero,
                    leading: Icon(
                      e.delta >= 0 ? Icons.add_circle_outline : Icons.remove_circle_outline,
                      color: e.delta >= 0 ? Colors.green : Colors.redAccent,
                    ),
                    title: Text(e.reason),
                    subtitle: Text(_formatTime(e.createdAt)),
                    trailing: Text('${e.delta >= 0 ? '+' : ''}${e.delta}'),
                  ),
                )
                .toList(),
          ),
        ),
      ],
    );
  }

  Widget _productCard(BuildContext context, {required ProductItem product}) {
    final bool redeeming = _redeemingProductIds.contains(product.id);
    return AppCard(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Container(
            width: 72,
            height: 72,
            decoration: BoxDecoration(
              color: const Color(0xFFEFF2F7),
              borderRadius: BorderRadius.circular(12),
              gradient: const LinearGradient(
                colors: <Color>[Color(0xFFFFF7FC), Color(0xFFEFF2F7)],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
            ),
            child: const Icon(Icons.inventory_2_outlined),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                Text(product.name, style: const TextStyle(fontWeight: FontWeight.w700)),
                const SizedBox(height: 4),
                Text(product.description, style: Theme.of(context).textTheme.bodySmall),
                const SizedBox(height: 8),
                Text('Cost: ${product.tokenCost} token(s)'),
                const SizedBox(height: 8),
                TextField(
                  controller: _qtyControllers[product.id],
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(labelText: 'Qty'),
                ),
                const SizedBox(height: 8),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton(
                    onPressed: redeeming ? null : () => _redeemProduct(product),
                    child: Text(redeeming ? 'Redeeming...' : 'Redeem'),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Future<void> _redeemProduct(ProductItem product) async {
    final int qty = int.tryParse((_qtyControllers[product.id]?.text ?? '0').trim()) ?? 0;
    if (qty <= 0) {
      _toast('数量必须大于 0');
      return;
    }
    final int cost = product.tokenCost * qty;
    if (_tokens < cost) {
      _toast('代币不足，需要 $cost，当前 $_tokens');
      return;
    }

    setState(() {
      _redeemingProductIds.add(product.id);
    });

    try {
      final LedgerEntry entry = await MockApi.redeemProduct(product: product, qty: qty);
      setState(() {
        _tokens += entry.delta;
        _ledger.insert(0, entry);
      });
      _toast('兑换成功：${product.name} x$qty');
    } catch (e) {
      _toast('兑换失败：$e');
    } finally {
      if (mounted) {
        setState(() {
          _redeemingProductIds.remove(product.id);
        });
      }
    }
  }

  String _formatTime(DateTime dt) {
    String two(int v) => v.toString().padLeft(2, '0');
    return '${dt.year}-${two(dt.month)}-${two(dt.day)} ${two(dt.hour)}:${two(dt.minute)}';
  }

  void _toast(String message) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }
}

class _BalanceChip extends StatelessWidget {
  const _BalanceChip({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(12),
        color: const Color(0xFFFFFCFE),
        border: Border.all(color: const Color(0xFFDCC8D8)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Text(label, style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 4),
          Text(value, style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
        ],
      ),
    );
  }
}
