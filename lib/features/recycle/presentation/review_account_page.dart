import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:flutter/material.dart';
import 'package:path_provider/path_provider.dart';

class ReviewAccountPage extends StatefulWidget {
  const ReviewAccountPage({super.key});

  @override
  State<ReviewAccountPage> createState() => _ReviewAccountPageState();
}

class _ReviewAccountPageState extends State<ReviewAccountPage> {
  final _code = TextEditingController();
  final _amount = TextEditingController();
  final _http = HttpClient()..connectionTimeout = const Duration(seconds: 6);
  String _material = 'Paper';
  bool _byCount = false;
  bool _busy = false;
  String _message = '';
  Map<String, dynamic>? _account;
  Map<String, dynamic>? _pending;
  File? _outbox;

  @override
  void dispose() {
    _http.close(force: true);
    _amount.dispose();
    _code.dispose();
    super.dispose();
  }

  Future<Map<String, dynamic>> _request(
    String path, [
    Map<String, dynamic>? payload,
  ]) async {
    final uri = Uri.http('127.0.0.1:8765', path);
    final request = await _http.openUrl(payload == null ? 'GET' : 'POST', uri);
    request.followRedirects = false;
    request.headers.set(
      HttpHeaders.authorizationHeader,
      'Bearer ${_code.text.trim()}',
    );
    if (payload != null) {
      request.headers.contentType = ContentType.json;
      request.write(jsonEncode(payload));
    }
    final response = await request.close().timeout(const Duration(seconds: 12));
    final text = await response
        .transform(utf8.decoder)
        .join()
        .timeout(const Duration(seconds: 12));
    final result = jsonDecode(text) as Map<String, dynamic>;
    if (response.statusCode != 200)
      throw FormatException(
        result['error']?.toString() ?? '服务返回 ${response.statusCode}',
      );
    return result;
  }

  Future<void> _refresh() async {
    final account = await _request('/account');
    final binding = account['binding'] as String;
    if (!RegExp(r'^[0-9a-f]{64}$').hasMatch(binding))
      throw const FormatException('账户识别码无效');
    final dir = await getApplicationSupportDirectory();
    final file = File('${dir.path}/greenloop-$binding.json');
    final pending = await file.exists()
        ? jsonDecode(await file.readAsString()) as Map<String, dynamic>
        : null;
    _outbox = file;
    _pending = pending;
    _account = account;
  }

  Future<void> _submit() async {
    if (_pending == null) {
      final text = _amount.text.trim();
      final num? amount = _byCount ? int.tryParse(text) : double.tryParse(text);
      if (amount == null || !amount.isFinite || amount <= 0 || amount > 10000) {
        throw FormatException(
          _byCount ? '请填写1到10000之间的整数件数' : '重量须大于0且不超过10000公斤',
        );
      }
      final random = Random.secure();
      final receipt = List.generate(
        16,
        (_) => random.nextInt(256).toRadixString(16).padLeft(2, '0'),
      ).join();
      final payload = <String, dynamic>{
        'binding': _account!['binding'],
        'request_id': receipt,
        'material': _material,
        'kg': _byCount ? 0 : amount,
        'count': _byCount ? amount : 0,
      };
      final temporary = File('${_outbox!.path}.tmp');
      await temporary.writeAsString(jsonEncode(payload), flush: true);
      await temporary.rename(_outbox!.path);
      _pending = payload;
    }
    final result = await _request('/submissions', _pending!);
    // Keep the same receipt if the server accepted it but the refresh failed.
    await _refresh();
    await _outbox!.delete();
    _pending = null;
    _amount.clear();
    _message = '登记 ${result['id']} 已送交社区审核。';
  }

  Future<void> _run(Future<void> Function() action) async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _message = '';
    });
    try {
      await action();
    } on FormatException catch (e) {
      _message = e.message;
    } on Exception {
      _message = '连接或保存失败。请检查电脑服务和 USB 转发后重试。';
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final account = _account;
    final pending = _pending;
    return PopScope(
      canPop: !_busy,
      child: Scaffold(
        appBar: AppBar(title: const Text('社区审核账户')),
        body: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            if (account == null) ...[
              const Text('连接电脑上的 Green Loop 审核服务，查看这个居民账户的登记和余额。'),
              const SizedBox(height: 12),
              TextField(
                controller: _code,
                obscureText: true,
                autocorrect: false,
                enableSuggestions: false,
                enabled: !_busy,
                decoration: const InputDecoration(labelText: '电脑端配对码'),
              ),
              FilledButton(
                onPressed: _busy ? null : () => _run(_refresh),
                child: const Text('连接账户'),
              ),
            ] else ...[
              Text(
                account['name'] as String,
                style: Theme.of(context).textTheme.titleLarge,
              ),
              Text(
                '积分 ${account['points']}　水滴 ${account['drops']}　收获代币 ${account['tokens']}',
              ),
              const SizedBox(height: 16),
              if (pending == null) ...[
                DropdownButton<String>(
                  value: _material,
                  isExpanded: true,
                  items: ['Paper', 'Plastics', 'Metals', 'Glass Bottles']
                      .map((m) => DropdownMenuItem(value: m, child: Text(m)))
                      .toList(),
                  onChanged: _busy
                      ? null
                      : (v) => setState(() => _material = v!),
                ),
                SegmentedButton<bool>(
                  segments: const [
                    ButtonSegment(value: false, label: Text('按公斤')),
                    ButtonSegment(value: true, label: Text('按件数')),
                  ],
                  selected: {_byCount},
                  onSelectionChanged: _busy
                      ? null
                      : (v) => setState(() {
                          _byCount = v.first;
                          _amount.clear();
                        }),
                ),
                const SizedBox(height: 8),
                TextField(
                  controller: _amount,
                  enabled: !_busy,
                  keyboardType: TextInputType.numberWithOptions(
                    decimal: !_byCount,
                  ),
                  decoration: InputDecoration(
                    labelText: _byCount ? '件数' : '重量（公斤）',
                  ),
                ),
              ] else
                Text(
                  '待确认的登记：${pending['material']}，${pending['count'] == 0 ? "${pending['kg']} 公斤" : "${pending['count']} 件"}',
                ),
              FilledButton(
                onPressed: _busy ? null : () => _run(_submit),
                child: Text(pending == null ? '提交给社区审核' : '用原收据重试'),
              ),
              OutlinedButton(
                onPressed: _busy ? null : () => _run(_refresh),
                child: const Text('刷新余额和最近登记'),
              ),
              if ((account['history'] as List).isEmpty) const Text('暂无回收登记'),
              for (final item in account['history'] as List)
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(switch (item['status']) {
                    'verified' => '已通过 · +${item['awarded']} 积分',
                    'rejected' => '已驳回 · ${item['rejected_reason'] ?? ''}',
                    _ => '待审核',
                  }),
                  subtitle: SelectableText(
                    '${item['id']}\n${DateTime.parse(item['submitted_at'] as String).toLocal()}',
                  ),
                ),
            ],
            if (_busy) const LinearProgressIndicator(),
            if (_message.isNotEmpty)
              Semantics(liveRegion: true, child: Text(_message)),
          ],
        ),
      ),
    );
  }
}
