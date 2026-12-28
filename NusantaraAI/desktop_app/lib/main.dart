// import 'dart:convert';
// import 'package:flutter/material.dart';
// import 'package:shared_preferences/shared_preferences.dart';
// import 'services/nusantara_api.dart';

// void main() => runApp(const NusantaraAiApp());

// class NusantaraAiApp extends StatelessWidget {
//   const NusantaraAiApp({super.key});

//   @override
//   Widget build(BuildContext context) {
//     return MaterialApp(
//       title: 'Nusantara AI',
//       debugShowCheckedModeBanner: false,
//       theme: ThemeData(colorSchemeSeed: const Color(0xFF247B72), useMaterial3: true),
//       home: const NusantaraHomePage(),
//     );
//   }
// }

// class ChatEntry {
//   ChatEntry({required this.role, required this.text, this.plan, this.result});
//   final String role;
//   final String text;
//   final Map<String, dynamic>? plan;
//   final Map<String, dynamic>? result;
// }

// class NusantaraHomePage extends StatefulWidget {
//   const NusantaraHomePage({super.key});

//   @override
//   State<NusantaraHomePage> createState() => _NusantaraHomePageState();
// }

// class _NusantaraHomePageState extends State<NusantaraHomePage> {
//   final TextEditingController _input = TextEditingController();
//   final ScrollController _scroll = ScrollController();
//   final List<ChatEntry> _messages = [];
//   String _baseUrl = 'http://127.0.0.1:8765';
//   String _token = '';
//   bool _busy = false;
//   bool _connected = false;
//   bool _readOnly = true;
//   String _statusText = 'Belum terhubung';
//   String _projectId = 'nusantara-test';

//   NusantaraApi get _api => NusantaraApi(baseUrl: _baseUrl, token: _token);

//   @override
//   void initState() {
//     super.initState();
//     _loadSettings();
//   }

//   @override
//   void dispose() {
//     _input.dispose();
//     _scroll.dispose();
//     super.dispose();
//   }

//   Future<void> _loadSettings() async {
//     final prefs = await SharedPreferences.getInstance();
//     setState(() {
//       _baseUrl = prefs.getString('api_url') ?? _baseUrl;
//       _token = prefs.getString('api_token') ?? '';
//     });
//     if (_token.isNotEmpty) await _refreshStatus();
//   }

//   Future<void> _saveSettings(String url, String token) async {
//     final prefs = await SharedPreferences.getInstance();
//     await prefs.setString('api_url', url.trim());
//     await prefs.setString('api_token', token.trim());
//     setState(() {
//       _baseUrl = url.trim();
//       _token = token.trim();
//     });
//     await _refreshStatus();
//   }

//   Future<void> _refreshStatus() async {
//     if (_token.isEmpty) {
//       setState(() { _connected = false; _statusText = 'Token belum diisi'; });
//       return;
//     }
//     try {
//       final status = await _api.status();
//       setState(() {
//         _connected = status['connected'] == true;
//         _readOnly = status['read_only'] != false;
//         _projectId = status['project_id']?.toString() ?? _projectId;
//         _statusText = _connected ? 'Blender MCP terhubung' : 'Engine belum terhubung';
//       });
//     } catch (error) {
//       setState(() { _connected = false; _statusText = error.toString(); });
//     }
//   }

//   Future<void> _send() async {
//     final text = _input.text.trim();
//     if (text.isEmpty || _busy) return;
//     if (_token.isEmpty) {
//       await _showSettings();
//       return;
//     }
//     _input.clear();
//     setState(() {
//       _messages.add(ChatEntry(role: 'user', text: text));
//       _busy = true;
//     });
//     _scrollToBottom();
//     try {
//       final response = await _api.chat(text);
//       setState(() {
//         _messages.add(ChatEntry(
//           role: 'assistant',
//           text: response['answer']?.toString() ?? 'Tidak ada jawaban.',
//           plan: response['plan'] is Map<String, dynamic> ? response['plan'] as Map<String, dynamic> : null,
//         ));
//       });
//     } catch (error) {
//       setState(() => _messages.add(ChatEntry(role: 'system', text: 'Gagal: $error')));
//     } finally {
//       setState(() => _busy = false);
//       _scrollToBottom();
//     }
//   }

//   void _scrollToBottom() {
//     WidgetsBinding.instance.addPostFrameCallback((_) {
//       if (_scroll.hasClients) _scroll.animateTo(_scroll.position.maxScrollExtent, duration: const Duration(milliseconds: 220), curve: Curves.easeOut);
//     });
//   }

//   Future<void> _toggleReadOnly(bool enabled) async {
//     try {
//       final result = await _api.setReadOnly(enabled);
//       setState(() => _readOnly = result['read_only'] != false);
//       _snack(enabled ? 'READ-ONLY aktif.' : 'Mode mutasi dibuka. Eksekusi tetap perlu konfirmasi.');
//     } catch (error) {
//       _snack('Gagal mengubah mode: $error');
//       await _refreshStatus();
//     }
//   }

//   Future<void> _executePlan(Map<String, dynamic> plan) async {
//     if (_readOnly) {
//       _snack('Aktifkan mode mutasi terlebih dahulu setelah meninjau rencana.');
//       return;
//     }
//     final operations = (plan['operations'] as List<dynamic>? ?? []);
//     final approved = await showDialog<bool>(
//       context: context,
//       builder: (context) => AlertDialog(
//         title: const Text('Konfirmasi eksekusi Blender'),
//         content: Text('Jalankan ${operations.length} operasi pembuatan object? Object lama tidak boleh diubah atau dihapus. Periksa kembali nama dan parameter di rencana sebelum menyetujui.'),
//         actions: [
//           TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Batal')),
//           FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Setujui dan jalankan')),
//         ],
//       ),
//     );
//     if (approved != true) return;
//     setState(() => _busy = true);
//     try {
//       final result = await _api.executePlan(plan['plan_id'].toString());
//       setState(() => _messages.add(ChatEntry(role: 'system', text: 'Hasil verifikasi:\n${const JsonEncoder.withIndent('  ').convert(result)}', result: result)));
//       _snack(result['verified'] == true ? 'Model berhasil dibuat dan diverifikasi.' : 'Eksekusi selesai tetapi perlu pemeriksaan manual.');
//     } catch (error) {
//       setState(() => _messages.add(ChatEntry(role: 'system', text: 'Eksekusi gagal: $error')));
//     } finally {
//       setState(() => _busy = false);
//       _scrollToBottom();
//       await _refreshStatus();
//     }
//   }

//   Future<void> _showSettings() async {
//     final urlController = TextEditingController(text: _baseUrl);
//     final tokenController = TextEditingController(text: _token);
//     final saved = await showDialog<bool>(
//       context: context,
//       builder: (context) => AlertDialog(
//         title: const Text('Koneksi Nusantara AI Engine'),
//         content: SizedBox(
//           width: 460,
//           child: Column(mainAxisSize: MainAxisSize.min, children: [
//             TextField(controller: urlController, decoration: const InputDecoration(labelText: 'Local API URL', hintText: 'http://127.0.0.1:8765')),
//             const SizedBox(height: 12),
//             TextField(controller: tokenController, obscureText: true, decoration: const InputDecoration(labelText: 'Access token')),
//           ]),
//         ),
//         actions: [
//           TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Batal')),
//           FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Simpan dan hubungkan')),
//         ],
//       ),
//     );
//     if (saved == true) await _saveSettings(urlController.text, tokenController.text);
//     urlController.dispose();
//     tokenController.dispose();
//   }

//   Future<void> _showMemory() async {
//     try {
//       final response = await _api.memory();
//       if (!mounted) return;
//       showDialog<void>(context: context, builder: (context) => AlertDialog(
//         title: const Text('Project Memory'),
//         content: SizedBox(width: 620, child: SingleChildScrollView(child: SelectableText(response['context']?.toString() ?? 'Tidak ada konteks.'))),
//         actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Tutup'))],
//       ));
//     } catch (error) { _snack('Tidak dapat membaca memory: $error'); }
//   }

//   void _snack(String text) {
//     if (!mounted) return;
//     ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(text)));
//   }

//   @override
//   Widget build(BuildContext context) {
//     return Scaffold(
//       appBar: AppBar(
//         title: const Text('Nusantara AI'),
//         actions: [
//           Row(children: [
//             Text(_readOnly ? 'READ-ONLY' : 'MUTASI', style: Theme.of(context).textTheme.labelMedium),
//             Switch(value: !_readOnly, onChanged: _busy ? null : (value) => _toggleReadOnly(!value)),
//           ]),
//           IconButton(tooltip: 'Project memory', onPressed: _showMemory, icon: const Icon(Icons.account_tree_outlined)),
//           IconButton(tooltip: 'Pengaturan koneksi', onPressed: _showSettings, icon: const Icon(Icons.settings_outlined)),
//           const SizedBox(width: 8),
//         ],
//       ),
//       body: Column(children: [
//         Container(
//           width: double.infinity,
//           padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
//           color: Theme.of(context).colorScheme.surfaceContainerHighest,
//           child: Row(children: [
//             Icon(_connected ? Icons.circle : Icons.circle_outlined, size: 11, color: _connected ? Colors.green : Colors.orange),
//             const SizedBox(width: 8),
//             Expanded(child: Text(_statusText, maxLines: 1, overflow: TextOverflow.ellipsis)),
//             Text('Project: $_projectId', style: Theme.of(context).textTheme.labelSmall),
//           ]),
//         ),
//         Expanded(
//           child: _messages.isEmpty
//               ? const _WelcomePanel()
//               : ListView.builder(
//                   controller: _scroll,
//                   padding: const EdgeInsets.all(18),
//                   itemCount: _messages.length,
//                   itemBuilder: (context, index) => _MessageBubble(entry: _messages[index], onExecute: _executePlan),
//                 ),
//         ),
//         if (_busy) const LinearProgressIndicator(minHeight: 2),
//         SafeArea(
//           top: false,
//           child: Padding(
//             padding: const EdgeInsets.fromLTRB(16, 10, 16, 16),
//             child: Row(crossAxisAlignment: CrossAxisAlignment.end, children: [
//               Expanded(child: TextField(
//                 controller: _input,
//                 minLines: 1,
//                 maxLines: 6,
//                 enabled: !_busy,
//                 onSubmitted: (_) => _send(),
//                 decoration: const InputDecoration(hintText: 'Instruksikan Nusantara AI...', border: OutlineInputBorder(), alignLabelWithHint: true),
//               )),
//               const SizedBox(width: 10),
//               IconButton.filled(onPressed: _busy ? null : _send, icon: const Icon(Icons.send), iconSize: 26),
//             ]),
//           ),
//         ),
//       ]),
//     );
//   }
// }

// class _WelcomePanel extends StatelessWidget {
//   const _WelcomePanel();

//   @override
//   Widget build(BuildContext context) {
//     return Center(child: ConstrainedBox(
//       constraints: const BoxConstraints(maxWidth: 620),
//       child: Padding(
//         padding: const EdgeInsets.all(28),
//         child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
//           Icon(Icons.view_in_ar_outlined, size: 64, color: Theme.of(context).colorScheme.primary),
//           const SizedBox(height: 16),
//           Text('Nusantara AI', style: Theme.of(context).textTheme.headlineMedium),
//           const SizedBox(height: 8),
//           const Text('Asisten modeling Blender lokal. Mulai dengan pertanyaan tentang scene, dokumentasi API, atau minta AI menyusun rencana modeling. Mode READ-ONLY aktif secara default.'),
//           const SizedBox(height: 14),
//           const Text('Contoh: “Rencanakan jalan akses selebar 4 meter di sisi timur fondasi.”'),
//         ]),
//       ),
//     ));
//   }
// }

// class _MessageBubble extends StatelessWidget {
//   const _MessageBubble({required this.entry, required this.onExecute});
//   final ChatEntry entry;
//   final Future<void> Function(Map<String, dynamic>) onExecute;

//   @override
//   Widget build(BuildContext context) {
//     final isUser = entry.role == 'user';
//     final color = isUser ? Theme.of(context).colorScheme.primaryContainer : Theme.of(context).colorScheme.surfaceContainerHigh;
//     return Align(
//       alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
//       child: Container(
//         constraints: const BoxConstraints(maxWidth: 860),
//         margin: const EdgeInsets.symmetric(vertical: 7),
//         padding: const EdgeInsets.all(14),
//         decoration: BoxDecoration(color: color, borderRadius: BorderRadius.circular(16)),
//         child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
//           Text(entry.role.toUpperCase(), style: Theme.of(context).textTheme.labelSmall),
//           const SizedBox(height: 6),
//           SelectableText(entry.text),
//           if (entry.plan != null) ...[
//             const SizedBox(height: 12),
//             _PlanCard(plan: entry.plan!, onExecute: onExecute),
//           ],
//         ]),
//       ),
//     );
//   }
// }

// class _PlanCard extends StatelessWidget {
//   const _PlanCard({required this.plan, required this.onExecute});
//   final Map<String, dynamic> plan;
//   final Future<void> Function(Map<String, dynamic>) onExecute;

//   @override
//   Widget build(BuildContext context) {
//     final steps = plan['operations'] as List<dynamic>? ?? [];
//     return Card(
//       child: Padding(
//         padding: const EdgeInsets.all(12),
//         child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
//           Text(plan['title']?.toString() ?? 'Modeling plan', style: Theme.of(context).textTheme.titleMedium),
//           const SizedBox(height: 6),
//           Text(plan['summary']?.toString() ?? ''),
//           const SizedBox(height: 8),
//           Text('${steps.length} operation create-only', style: Theme.of(context).textTheme.labelMedium),
//           const SizedBox(height: 8),
//           SelectableText(const JsonEncoder.withIndent('  ').convert(steps)),
//           const SizedBox(height: 10),
//           Row(children: [
//             const Expanded(child: Text('Rencana belum dijalankan. READ-ONLY harus dimatikan secara sadar sebelum eksekusi.')),
//             FilledButton.icon(onPressed: () => onExecute(plan), icon: const Icon(Icons.play_arrow), label: const Text('Setujui & jalankan')),
//           ]),
//         ]),
//       ),
//     );
//   }
// }
