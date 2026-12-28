// import 'dart:convert';
// import 'package:http/http.dart' as http;

// class NusantaraApi {
//   NusantaraApi({required this.baseUrl, required this.token});

//   final String baseUrl;
//   final String token;

//   Map<String, String> get _headers => {
//         'Content-Type': 'application/json',
//         'Authorization': 'Bearer $token',
//       };

//   Uri _uri(String path) => Uri.parse('${baseUrl.replaceAll(RegExp(r'/+$'), '')}$path');

//   Future<Map<String, dynamic>> health() async {
//     final response = await http.get(_uri('/health')).timeout(const Duration(seconds: 8));
//     return _decode(response);
//   }

//   Future<Map<String, dynamic>> status() async {
//     final response = await http.get(_uri('/api/status'), headers: _headers).timeout(const Duration(seconds: 15));
//     return _decode(response);
//   }

//   Future<Map<String, dynamic>> chat(String message) async {
//     final response = await http
//         .post(_uri('/api/chat'), headers: _headers, body: jsonEncode({'message': message}))
//         .timeout(const Duration(minutes: 5));
//     return _decode(response);
//   }

//   Future<Map<String, dynamic>> setReadOnly(bool enabled) async {
//     final response = await http
//         .post(_uri('/api/read-only'), headers: _headers, body: jsonEncode({'enabled': enabled}))
//         .timeout(const Duration(seconds: 15));
//     return _decode(response);
//   }

//   Future<Map<String, dynamic>> executePlan(String planId) async {
//     final response = await http
//         .post(_uri('/api/plans/$planId/execute'), headers: _headers, body: jsonEncode({'confirmed': true}))
//         .timeout(const Duration(minutes: 5));
//     return _decode(response);
//   }

//   Future<Map<String, dynamic>> memory() async {
//     final response = await http.get(_uri('/api/memory'), headers: _headers).timeout(const Duration(seconds: 20));
//     return _decode(response);
//   }

//   Map<String, dynamic> _decode(http.Response response) {
//     dynamic decoded;
//     try {
//       decoded = jsonDecode(response.body);
//     } catch (_) {
//       throw Exception('Respons server bukan JSON (${response.statusCode}).');
//     }
//     if (response.statusCode < 200 || response.statusCode >= 300) {
//       final detail = decoded is Map ? decoded['detail'] : null;
//       throw Exception(detail?.toString() ?? 'HTTP ${response.statusCode}');
//     }
//     if (decoded is Map<String, dynamic>) return decoded;
//     throw Exception('Format respons API tidak sesuai.');
//   }
// }
