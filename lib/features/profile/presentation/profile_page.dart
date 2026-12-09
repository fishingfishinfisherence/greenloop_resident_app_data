import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:greenloop_resident_app/shared/services/resident_wallet.dart';
import 'package:greenloop_resident_app/shared/services/mock_api.dart';
import 'package:greenloop_resident_app/shared/widgets/ui_primitives.dart';

class ProfilePage extends StatefulWidget {
  const ProfilePage({super.key});

  @override
  State<ProfilePage> createState() => _ProfilePageState();
}

class _ProfilePageState extends State<ProfilePage> {
  final List<Color> _avatarPalette = <Color>[
    const Color(0xFFE8D4FF),
    const Color(0xFFC8F0E0),
    const Color(0xFFFFD9E8),
    const Color(0xFFE5EAFB),
  ];
  int _avatarIndex = 0;

  final double _verifiedKg = 148.2;
  final int _itemCount = 364;

  List<_CommunityOption> _communityOptions = <_CommunityOption>[];
  bool _loadingCommunities = true;
  String? _selectedRegion;
  String? _selectedDistrict;
  String? _selectedEstate;

  bool _savingCommunity = false;
  String _communityId = 'comm_hk_kowloon_mk_langham';

  @override
  void initState() {
    super.initState();
    _loadCommunityOptions();
  }

  @override
  void dispose() {
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final Color avatarA = _avatarPalette[_avatarIndex % _avatarPalette.length];
    final Color avatarB = _avatarPalette[(_avatarIndex + 1) % _avatarPalette.length];

    return Scaffold(
      backgroundColor: Theme.of(context).scaffoldBackgroundColor,
      body: AppPage(
        title: 'Profile',
        children: <Widget>[
          AppCard(
            child: Row(
              children: <Widget>[
                Container(
                  width: 72,
                  height: 72,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    gradient: LinearGradient(
                      colors: <Color>[avatarA, avatarB],
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                    ),
                  ),
                  child: const Icon(Icons.person, size: 36),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: <Widget>[
                      Text(
                        'Resident Demo User',
                        style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
                      ),
                      const SizedBox(height: 4),
                      Text('user_res_001', style: Theme.of(context).textTheme.bodySmall),
                      const SizedBox(height: 8),
                      Wrap(
                        spacing: 8,
                        children: <Widget>[
                          OutlinedButton(
                            onPressed: _uploadAvatar,
                            child: const Text('Upload Avatar'),
                          ),
                          TextButton(
                            onPressed: _clearAvatar,
                            child: const Text('Clear'),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          AppCard(
            child: Row(
              children: <Widget>[
                Expanded(child: _StatTile(label: 'Drops', value: '${WalletScope.of(context).drops}')),
                const SizedBox(width: 8),
                Expanded(child: _StatTile(label: 'Verified kg', value: _verifiedKg.toStringAsFixed(2))),
                const SizedBox(width: 8),
                Expanded(child: _StatTile(label: 'Item Count', value: '$_itemCount')),
              ],
            ),
          ),
          const SectionTitle('Community Selector'),
          AppCard(
            child: Column(
              children: <Widget>[
                if (_loadingCommunities)
                  const Padding(
                    padding: EdgeInsets.symmetric(vertical: 18),
                    child: CircularProgressIndicator(strokeWidth: 2.2),
                  )
                else ...<Widget>[
                  DropdownButtonFormField<String>(
                    initialValue: _selectedRegion,
                    decoration: const InputDecoration(labelText: 'Region / 区域'),
                    items: _regions
                        .map((String region) => DropdownMenuItem<String>(value: region, child: Text(region)))
                        .toList(),
                    onChanged: (String? value) {
                      setState(() {
                        _selectedRegion = value;
                        _selectedDistrict = null;
                        _selectedEstate = null;
                      });
                    },
                  ),
                  const SizedBox(height: 10),
                  DropdownButtonFormField<String>(
                    initialValue: _selectedDistrict,
                    decoration: const InputDecoration(labelText: 'District / 区'),
                    items: _districts
                        .map((String district) => DropdownMenuItem<String>(value: district, child: Text(district)))
                        .toList(),
                    onChanged: _selectedRegion == null
                        ? null
                        : (String? value) {
                            setState(() {
                              _selectedDistrict = value;
                              _selectedEstate = null;
                            });
                          },
                  ),
                  const SizedBox(height: 10),
                  DropdownButtonFormField<String>(
                    initialValue: _selectedEstate,
                    decoration: const InputDecoration(labelText: 'Estate / 社区'),
                    items: _estates
                        .map((String estate) => DropdownMenuItem<String>(value: estate, child: Text(estate)))
                        .toList(),
                    onChanged: (_selectedRegion == null || _selectedDistrict == null)
                        ? null
                        : (String? value) => setState(() => _selectedEstate = value),
                  ),
                ],
                const SizedBox(height: 8),
                Align(
                  alignment: Alignment.centerLeft,
                  child: Text('当前社区 ID：$_communityId', style: Theme.of(context).textTheme.bodySmall),
                ),
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton(
                    onPressed: _savingCommunity ? null : _saveCommunity,
                    child: Text(_savingCommunity ? 'Saving...' : '保存为我的社区'),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  void _uploadAvatar() {
    setState(() {
      _avatarIndex = (_avatarIndex + 1) % _avatarPalette.length;
    });
    _toast('头像已更新（演示）');
  }

  void _clearAvatar() {
    setState(() {
      _avatarIndex = 0;
    });
    _toast('头像已清除');
  }

  Future<void> _saveCommunity() async {
    if (_selectedRegion == null || _selectedDistrict == null || _selectedEstate == null) {
      _toast('请选择完整社区信息');
      return;
    }

    final Map<String, String> address = <String, String>{
      'country': 'China',
      'province': 'Hong Kong',
      'city': _selectedRegion!,
      'district': _selectedDistrict!,
      'street': '-',
      'compound': _selectedEstate!,
    };

    setState(() => _savingCommunity = true);
    try {
      await MockApi.saveCommunityProfile(address: address);
      if (!mounted) return;
      setState(() {
        _communityId = _buildCommunityId(address);
      });
      _toast('社区信息已保存');
    } catch (e) {
      _toast('保存失败：$e');
    } finally {
      if (mounted) {
        setState(() => _savingCommunity = false);
      }
    }
  }

  List<String> get _regions => _communityOptions.map((_CommunityOption c) => c.region).toSet().toList()..sort();

  List<String> get _districts {
    if (_selectedRegion == null) {
      return <String>[];
    }
    return _communityOptions
        .where((_CommunityOption c) => c.region == _selectedRegion)
        .map((_CommunityOption c) => c.district)
        .toSet()
        .toList()
      ..sort();
  }

  List<String> get _estates {
    if (_selectedRegion == null || _selectedDistrict == null) {
      return <String>[];
    }
    return _communityOptions
        .where((_CommunityOption c) => c.region == _selectedRegion && c.district == _selectedDistrict)
        .map((_CommunityOption c) => c.estate)
        .toSet()
        .toList()
      ..sort();
  }

  Future<void> _loadCommunityOptions() async {
    try {
      final String csv = await rootBundle.loadString('assets/data/hk_communities.csv');
      final List<String> lines = csv.split(RegExp(r'\r?\n')).where((String l) => l.trim().isNotEmpty).toList();
      if (lines.length <= 1) {
        throw const FormatException('社区列表为空');
      }

      final List<_CommunityOption> options = <_CommunityOption>[];
      for (int i = 1; i < lines.length; i++) {
        final List<String> parts = lines[i].split(',');
        if (parts.length < 3) {
          continue;
        }
        final String region = parts[0].replaceAll('"', '').trim();
        final String district = parts[1].replaceAll('"', '').trim();
        final String estate = parts[2].replaceAll('"', '').trim();
        if (region.isEmpty || district.isEmpty || estate.isEmpty) {
          continue;
        }
        options.add(_CommunityOption(region: region, district: district, estate: estate));
      }

      if (!mounted) {
        return;
      }

      setState(() {
        _communityOptions = options;
        _loadingCommunities = false;
        if (options.isNotEmpty) {
          _selectedRegion = options.first.region;
          _selectedDistrict = options.first.district;
          _selectedEstate = options.first.estate;
        }
      });
    } catch (_) {
      if (!mounted) {
        return;
      }
      setState(() {
        _loadingCommunities = false;
      });
      _toast('社区数据加载失败');
    }
  }

  String _buildCommunityId(Map<String, String> address) {
    String clean(String value) {
      final String compact = value.toLowerCase().replaceAll(RegExp(r'\s+'), '_');
      return compact.replaceAll(RegExp(r'[^a-z0-9_]+'), '');
    }

    return 'comm_${clean(address['country']!)}_${clean(address['district']!)}_${clean(address['compound']!)}';
  }

  void _toast(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }
}

class _StatTile extends StatelessWidget {
  const _StatTile({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: const Color(0xFFFFFCFE),
        borderRadius: BorderRadius.circular(12),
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

class _CommunityOption {
  const _CommunityOption({required this.region, required this.district, required this.estate});

  final String region;
  final String district;
  final String estate;
}
