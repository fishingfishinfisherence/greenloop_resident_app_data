import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'review_account_page.dart';
import 'package:greenloop_resident_app/shared/animation/firework_burst_overlay.dart';
import 'package:greenloop_resident_app/shared/services/mock_api.dart';
import 'package:greenloop_resident_app/shared/widgets/ui_primitives.dart';

class RecyclePage extends StatefulWidget {
  const RecyclePage({super.key});

  @override
  State<RecyclePage> createState() => _RecyclePageState();
}

class _RecyclePageState extends State<RecyclePage> {
  static const List<String> _wastes = <String>['Paper', 'Plastics', 'Metals', 'Glass'];

  int _mode = 0;
  bool _submittingDropoff = false;
  bool _submittingPickup = false;
  int _burstTrigger = 0;

  final Map<String, TextEditingController> _kgControllers = <String, TextEditingController>{};
  final Map<String, TextEditingController> _countControllers = <String, TextEditingController>{};

  final Map<String, TextEditingController> _pickupKgControllers = <String, TextEditingController>{
    'Paper': TextEditingController(),
    'Plastics': TextEditingController(),
    'Glass': TextEditingController(),
  };
  final TextEditingController _preferredSlotsController =
      TextEditingController(text: 'Weekday evenings 18:00-21:00');
  final TextEditingController _notesController = TextEditingController();

  bool _needTruck = true;
  bool _needOnSite = false;

  final List<_RecycleHistoryItem> _history = <_RecycleHistoryItem>[
    _RecycleHistoryItem(id: 'sub_01', status: 'pending_verification', timeLabel: '2026-04-07 10:20'),
    _RecycleHistoryItem(id: 'sub_00', status: 'verified', timeLabel: '2026-04-06 18:40'),
  ];

  @override
  void initState() {
    super.initState();
    for (final String waste in _wastes) {
      _kgControllers[waste] = TextEditingController();
      _countControllers[waste] = TextEditingController();
    }
  }

  @override
  void dispose() {
    for (final TextEditingController c in _kgControllers.values) {
      c.dispose();
    }
    for (final TextEditingController c in _countControllers.values) {
      c.dispose();
    }
    for (final TextEditingController c in _pickupKgControllers.values) {
      c.dispose();
    }
    _preferredSlotsController.dispose();
    _notesController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final Map<String, double> kgByWaste = <String, double>{
      for (final String w in _wastes) w: _readDouble(_kgControllers[w]),
    };
    final Map<String, int> countByWaste = <String, int>{
      for (final String w in _wastes) w: _readInt(_countControllers[w]),
    };
    final ({double points, double trees}) estimate =
        RecycleMath.estimate(kgByWaste: kgByWaste, countByWaste: countByWaste);

    return Stack(
      children: <Widget>[
        AppPage(
          title: 'Recycle Center · 演示',
          trailing: FilledButton.tonal(
            onPressed: _openHistorySheet,
            child: const Text('History'),
          ),
          children: <Widget>[
        if (kDebugMode && defaultTargetPlatform == TargetPlatform.android)
          OutlinedButton.icon(
            onPressed: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const ReviewAccountPage())),
            icon: const Icon(Icons.usb),
            label: const Text('连接社区审核账户（USB）'),
          ),
        AppCard(
          child: SegmentedButton<int>(
            showSelectedIcon: false,
            segments: const <ButtonSegment<int>>[
              ButtonSegment<int>(value: 0, label: Text('Drop-off Recycling')),
              ButtonSegment<int>(value: 1, label: Text('Request Pickup')),
            ],
            selected: <int>{_mode},
            onSelectionChanged: (Set<int> selected) {
              setState(() {
                _mode = selected.first;
              });
            },
          ),
        ),
        if (_mode == 0) ...<Widget>[
          const SectionTitle('回收登记'),
          AppCard(
            padding: const EdgeInsets.all(0),
            child: Container(
              height: 140,
              decoration: const BoxDecoration(
                borderRadius: BorderRadius.all(Radius.circular(18)),
                gradient: LinearGradient(
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                  colors: <Color>[Color(0xFFE0F1E5), Color(0xFFF8FFF6), Color(0xFFEAF4FF)],
                ),
              ),
              child: const Padding(
                padding: EdgeInsets.all(14),
                child: Row(
                  children: <Widget>[
                    Icon(Icons.forest, size: 42, color: Color(0xFF5A7F64)),
                    SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        '回收登记\n按重量或件数填写，提交后等待核实',
                        style: TextStyle(fontWeight: FontWeight.w700, height: 1.4),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
          AppCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                Text('同一批物品请选择重量或件数，避免重复计入', style: Theme.of(context).textTheme.bodyMedium),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: const <Widget>[
                    Chip(avatar: Icon(Icons.description_outlined, size: 16), label: Text('Paper')),
                    Chip(avatar: Icon(Icons.local_drink_outlined, size: 16), label: Text('Plastics')),
                    Chip(avatar: Icon(Icons.hardware_outlined, size: 16), label: Text('Metals')),
                    Chip(avatar: Icon(Icons.wine_bar_outlined, size: 16), label: Text('Glass')),
                  ],
                ),
                const SizedBox(height: 14),
                _wasteLine('Paper'),
                const SizedBox(height: 10),
                _wasteLine('Plastics'),
                const SizedBox(height: 10),
                _wasteLine('Metals'),
                const SizedBox(height: 10),
                _wasteLine('Glass'),
                const SizedBox(height: 12),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: const Color(0xFFF1F6F2),
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: const Color(0xFFCFE1D4)),
                  ),
                  child: Text(
                    'Estimate: base points +${estimate.points.toStringAsFixed(0)}, '
                    'grove +${estimate.trees.toStringAsFixed(3)} trees-equivalent',
                  ),
                ),
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton(
                    onPressed: _submittingDropoff ? null : _submitDropoff,
                    child: Text(_submittingDropoff ? 'Submitting...' : 'Submit (pending verification)'),
                  ),
                ),
              ],
            ),
          ),
        ] else ...<Widget>[
          const SectionTitle('上门需求'),
          AppCard(
            child: Row(
              children: <Widget>[
                Container(
                  width: 56,
                  height: 56,
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(28),
                    gradient: const LinearGradient(colors: <Color>[Color(0xFFECCDE3), Color(0xFFF8EEF5)]),
                  ),
                  child: const Icon(Icons.chat_bubble_outline),
                ),
                const SizedBox(width: 12),
                const Expanded(child: Text('提出你的需求吧\n提交后等待社区审核排程', style: TextStyle(height: 1.4))),
              ],
            ),
          ),
          AppCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                const Text('需求明细', style: TextStyle(fontWeight: FontWeight.w700)),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: const <Widget>[
                    Chip(label: Text('Paper')),
                    Chip(label: Text('Plastics')),
                    Chip(label: Text('Glass')),
                  ],
                ),
                const SizedBox(height: 12),
                _pickupField('Paper'),
                const SizedBox(height: 10),
                _pickupField('Plastics'),
                const SizedBox(height: 10),
                _pickupField('Glass'),
                const SizedBox(height: 10),
                TextField(controller: _preferredSlotsController, decoration: const InputDecoration(labelText: 'Preferred time slots')),
                const SizedBox(height: 8),
                CheckboxListTile(
                  value: _needTruck,
                  onChanged: (bool? v) => setState(() => _needTruck = v ?? false),
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Need pickup truck'),
                ),
                CheckboxListTile(
                  value: _needOnSite,
                  onChanged: (bool? v) => setState(() => _needOnSite = v ?? false),
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Need on-site help'),
                ),
                const SizedBox(height: 6),
                TextField(
                  controller: _notesController,
                  maxLines: 3,
                  decoration: const InputDecoration(labelText: 'Notes (optional)'),
                ),
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton(
                    onPressed: _submittingPickup ? null : _submitPickupDemand,
                    child: Text(_submittingPickup ? 'Submitting...' : 'Submit pickup demand'),
                  ),
                ),
              ],
            ),
          ),
        ],
        const SectionTitle('Recent Activity'),
        AppCard(
          child: Column(
            children: _history
                .map(
                  (_RecycleHistoryItem item) => ListTile(
                    contentPadding: EdgeInsets.zero,
                    leading: CircleAvatar(
                      radius: 14,
                      child: Icon(
                        item.status == 'verified' ? Icons.verified : Icons.schedule,
                        size: 16,
                      ),
                    ),
                    title: Text(item.id),
                    subtitle: Text('${item.status} • ${item.timeLabel}'),
                    trailing: item.status == 'verified'
                        ? const Icon(Icons.verified, color: Colors.green)
                        : const Icon(Icons.chevron_right),
                  ),
                )
                .toList(),
          ),
        ),
          ],
        ),
        Positioned.fill(
          child: FireworkBurstOverlay(trigger: _burstTrigger),
        ),
      ],
    );
  }

  Widget _wasteLine(String wasteType) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: <Widget>[
        Text(wasteType, style: const TextStyle(fontWeight: FontWeight.w600)),
        const SizedBox(height: 8),
        Row(
          children: <Widget>[
            Expanded(
              child: TextField(
                controller: _kgControllers[wasteType],
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: const InputDecoration(labelText: 'Kg'),
                onChanged: (_) => setState(() {}),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: TextField(
                controller: _countControllers[wasteType],
                keyboardType: TextInputType.number,
                decoration: const InputDecoration(labelText: 'Count'),
                onChanged: (_) => setState(() {}),
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _pickupField(String wasteType) {
    return TextField(
      controller: _pickupKgControllers[wasteType],
      keyboardType: const TextInputType.numberWithOptions(decimal: true),
      decoration: InputDecoration(labelText: '$wasteType estimated (kg)'),
    );
  }

  Future<void> _submitDropoff() async {
    final Map<String, double> kgByWaste = <String, double>{
      for (final String w in _wastes) w: _readDouble(_kgControllers[w]),
    };
    final Map<String, int> countByWaste = <String, int>{
      for (final String w in _wastes) w: _readInt(_countControllers[w]),
    };

    final bool hasInput = kgByWaste.values.any((double v) => v > 0) || countByWaste.values.any((int v) => v > 0);
    if (!hasInput) {
      _toast('请至少填写一项回收数量');
      return;
    }

    setState(() => _submittingDropoff = true);
    try {
      final String submissionId = await MockApi.submitDropoff(kgByWaste: kgByWaste, countByWaste: countByWaste);
      if (!mounted) return;
      setState(() {
        _history.insert(
          0,
          _RecycleHistoryItem(
            id: submissionId,
            status: 'pending_verification',
            timeLabel: _formatTime(DateTime.now()),
          ),
        );
        _burstTrigger += 1;
      });
      _toast('提交成功：$submissionId');
    } catch (e) {
      _toast('提交失败：$e');
    } finally {
      if (mounted) {
        setState(() => _submittingDropoff = false);
      }
    }
  }

  Future<void> _submitPickupDemand() async {
    final Map<String, double> estimatedKg = <String, double>{
      for (final MapEntry<String, TextEditingController> e in _pickupKgControllers.entries)
        e.key: _readDouble(e.value),
    };
    final List<String> selected = estimatedKg.entries.where((MapEntry<String, double> e) => e.value > 0).map((MapEntry<String, double> e) => e.key).toList();

    if (selected.isEmpty) {
      _toast('请填写至少一个回收品类的预估量');
      return;
    }
    if (!_needTruck && !_needOnSite) {
      _toast('请至少选择一种服务方式');
      return;
    }

    setState(() => _submittingPickup = true);
    try {
      final String demandId = await MockApi.submitPickupDemand(
        wasteTypes: selected,
        estimatedKg: estimatedKg,
        preferredSlots: _preferredSlotsController.text.split(',').map((String s) => s.trim()).where((String s) => s.isNotEmpty).toList(),
        needTruck: _needTruck,
        needOnSite: _needOnSite,
        notes: _notesController.text.trim(),
      );
      if (!mounted) return;
      setState(() {
        _history.insert(
          0,
          _RecycleHistoryItem(
            id: demandId,
            status: 'submitted',
            timeLabel: _formatTime(DateTime.now()),
          ),
        );
      });
      _toast('需求已提交：$demandId');
    } catch (e) {
      _toast('提交失败：$e');
    } finally {
      if (mounted) {
        setState(() => _submittingPickup = false);
      }
    }
  }

  void _openHistorySheet() {
    showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (BuildContext context) {
        return ListView.separated(
          padding: const EdgeInsets.all(16),
          itemCount: _history.length,
          separatorBuilder: (_, unusedIndex) => const Divider(height: 1),
          itemBuilder: (BuildContext context, int index) {
            final _RecycleHistoryItem item = _history[index];
            return ListTile(
              contentPadding: EdgeInsets.zero,
              title: Text(item.id),
              subtitle: Text('${item.status} • ${item.timeLabel}'),
            );
          },
        );
      },
    );
  }

  int _readInt(TextEditingController? controller) {
    final int? value = int.tryParse((controller?.text ?? '').trim());
    return value == null || value < 0 ? 0 : value;
  }

  double _readDouble(TextEditingController? controller) {
    final double? value = double.tryParse((controller?.text ?? '').trim());
    return value == null || !value.isFinite || value < 0 ? 0 : value;
  }

  String _formatTime(DateTime dt) {
    String two(int v) => v.toString().padLeft(2, '0');
    return '${dt.year}-${two(dt.month)}-${two(dt.day)} ${two(dt.hour)}:${two(dt.minute)}';
  }

  void _toast(String msg) {
    if (!mounted) {
      return;
    }
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
  }
}

class _RecycleHistoryItem {
  _RecycleHistoryItem({
    required this.id,
    required this.status,
    required this.timeLabel,
  });

  final String id;
  final String status;
  final String timeLabel;
}
