import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;
import '../models/opportunity.dart';

class ApiService {
  // Override via --dart-define=API_BASE_URL=https://your-server.com
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000',
  );

  static const String collegeName = String.fromEnvironment(
    'USER_COLLEGE_NAME',
    defaultValue: 'NIT Trichy',
  );

  static String get wsUrl =>
      baseUrl.replaceFirst('https://', 'wss://').replaceFirst('http://', 'ws://') +
      '/ws/feed';

  static Future<List<Opportunity>> fetchOpportunities({
    required String category,
    String locationScope = 'ALL_INDIA',
    String? city,
    bool finalYearOnly = false,
    String? stipendFilter,
    String? source,
    String? search,
  }) async {
    final params = <String, String>{
      'category': category,
      'location_scope': locationScope,
      'status_filter': 'ACTIVE',
    };
    if (city != null && city.isNotEmpty) params['city'] = city;
    if (finalYearOnly) params['final_year_only'] = 'true';
    if (stipendFilter != null && stipendFilter.isNotEmpty) params['stipend_filter'] = stipendFilter;
    if (source != null && source.isNotEmpty) params['source'] = source;
    if (search != null && search.isNotEmpty) params['search'] = search;

    final uri = Uri.parse('$baseUrl/api/v1/opportunities').replace(queryParameters: params);
    final resp = await http.get(uri).timeout(const Duration(seconds: 15));
    if (resp.statusCode != 200) {
      throw Exception('Failed to load opportunities: ${resp.statusCode}');
    }
    final data = jsonDecode(resp.body) as Map<String, dynamic>;
    final list = data['items'] as List<dynamic>;
    return list.map((e) => Opportunity.fromJson(e as Map<String, dynamic>)).toList();
  }

  static Future<void> setAction(String opportunityId, String status) async {
    final uri = Uri.parse('$baseUrl/api/v1/opportunities/$opportunityId/action');
    final resp = await http.post(
      uri,
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'status': status}),
    );
    if (resp.statusCode != 200) {
      throw Exception('Failed to update status');
    }
  }

  static Future<void> registerDeviceToken(String token) async {
    final uri = Uri.parse('$baseUrl/api/v1/devices/register');
    await http.post(
      uri,
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'token': token, 'platform': 'ANDROID'}),
    );
  }

  static Future<Opportunity> uploadPoster(File imageFile, {String? cityState}) async {
    final uri = Uri.parse('$baseUrl/api/v1/ingest/poster');
    final req = http.MultipartRequest('POST', uri);
    req.files.add(await http.MultipartFile.fromPath('file', imageFile.path));
    if (cityState != null && cityState.isNotEmpty) {
      req.fields['city_state'] = cityState;
    }
    final streamed = await req.send().timeout(const Duration(seconds: 30));
    final body = await streamed.stream.bytesToString();
    if (streamed.statusCode != 200) {
      throw Exception('Poster OCR failed: $body');
    }
    return Opportunity.fromJson(jsonDecode(body) as Map<String, dynamic>);
  }

  static Future<Map<String, dynamic>> draftReferral({
    required String opportunityId,
    required String targetName,
    required String targetType,
  }) async {
    final uri = Uri.parse('$baseUrl/api/v1/referrals/draft');
    final resp = await http.post(
      uri,
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'opportunity_id': opportunityId,
        'target_name': targetName,
        'target_type': targetType,
      }),
    );
    if (resp.statusCode != 200) throw Exception('Draft failed');
    return jsonDecode(resp.body) as Map<String, dynamic>;
  }

  static Future<void> createReferral({
    required String opportunityId,
    required String contactName,
    required String contactType,
    required String status,
    String? profileUrl,
  }) async {
    final uri = Uri.parse('$baseUrl/api/v1/referrals');
    await http.post(
      uri,
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'opportunity_id': opportunityId,
        'contact_name': contactName,
        'contact_type': contactType,
        'status': status,
        'profile_url': profileUrl,
      }),
    );
  }

  static Future<List<ReferralItem>> fetchReferrals({bool pendingOnly = false}) async {
    final uri = Uri.parse('$baseUrl/api/v1/referrals?pending_followup_only=$pendingOnly');
    final resp = await http.get(uri);
    if (resp.statusCode != 200) throw Exception('Failed to load referrals');
    final list = jsonDecode(resp.body) as List<dynamic>;
    return list.map((e) => ReferralItem.fromJson(e as Map<String, dynamic>)).toList();
  }

  static Future<void> updateReferralStatus(String id, String status) async {
    final uri = Uri.parse('$baseUrl/api/v1/referrals/$id');
    await http.patch(
      uri,
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'status': status}),
    );
  }
}
