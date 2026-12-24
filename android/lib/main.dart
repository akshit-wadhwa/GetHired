import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

import 'models/opportunity.dart';
import 'screens/referral_tracker_screen.dart';
import 'services/api_service.dart';
import 'services/fcm_service.dart';
import 'widgets/opportunity_card.dart';
import 'widgets/referral_sheet.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const GetHiredApp());
}

class GetHiredApp extends StatelessWidget {
  const GetHiredApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'GetHired',
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark(useMaterial3: true).copyWith(
        scaffoldBackgroundColor: const Color(0xFF090D16),
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFF10B981),
          secondary: Colors.indigoAccent,
        ),
      ),
      home: const RadarHomeScreen(),
    );
  }
}

class RadarHomeScreen extends StatefulWidget {
  const RadarHomeScreen({super.key});

  @override
  State<RadarHomeScreen> createState() => _RadarHomeScreenState();
}

class _RadarHomeScreenState extends State<RadarHomeScreen> {
  static const _categories = ['INTERNSHIP', 'JOB', 'WALK_IN', 'STARTUP'];

  int _tabIndex = 0;
  String _locationScope = 'ALL_INDIA';
  bool _finalYearOnly = false;
  String _stipendFilter = '';
  String _searchQuery = '';
  List<Opportunity> _items = [];
  bool _loading = true;
  WebSocketChannel? _ws;

  @override
  void initState() {
    super.initState();
    _loadFeed();
    _connectWs();
    FcmService.init(onOpportunityTap: (_) => _loadFeed());
  }

  void _connectWs() {
    try {
      _ws = WebSocketChannel.connect(Uri.parse(ApiService.wsUrl));
      _ws!.stream.listen(
        (raw) {
          final msg = jsonDecode(raw as String) as Map<String, dynamic>;
          if (msg['event'] == 'NEW_OPPORTUNITY') {
            final opp = Opportunity.fromJson(msg['data'] as Map<String, dynamic>);
            if (opp.category == _categories[_tabIndex] && mounted) {
              setState(() => _items = [opp, ..._items]);
            }
          }
        },
        onError: (_) {},
      );
    } catch (_) {}
  }

  Future<void> _loadFeed() async {
    setState(() => _loading = true);
    try {
      final list = await ApiService.fetchOpportunities(
        category: _categories[_tabIndex],
        locationScope: _locationScope,
        finalYearOnly: _finalYearOnly,
        stipendFilter: _stipendFilter.isEmpty ? null : _stipendFilter,
        search: _searchQuery,
      );
      if (mounted) setState(() => _items = list);
    } catch (_) {
      if (mounted) setState(() => _items = []);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _uploadPoster() async {
    final picker = ImagePicker();
    final picked = await picker.pickImage(source: ImageSource.gallery);
    if (picked == null) return;
    try {
      await ApiService.uploadPoster(File(picked.path));
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Poster extracted into Walk-In Drives!')),
        );
        setState(() => _tabIndex = 2);
        _loadFeed();
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Poster upload failed: $e')),
        );
      }
    }
  }

  @override
  void dispose() {
    _ws?.sink.close();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        backgroundColor: const Color(0xFF0F172A),
        title: const Text('GetHired', style: TextStyle(fontWeight: FontWeight.bold)),
        actions: [
          IconButton(
            tooltip: 'Scan Walk-In Poster',
            icon: const Icon(Icons.camera_alt_outlined, color: Colors.amber),
            onPressed: _uploadPoster,
          ),
          IconButton(
            tooltip: 'Referral Tracker',
            icon: const Icon(Icons.people_outline, color: Colors.indigoAccent),
            onPressed: () => Navigator.push(
              context,
              MaterialPageRoute(builder: (_) => const ReferralTrackerScreen()),
            ),
          ),
        ],
      ),
      body: Column(
        children: [
          // Filter bar
          Container(
            color: const Color(0xFF0F172A),
            padding: const EdgeInsets.fromLTRB(12, 6, 12, 10),
            child: Column(
              children: [
                TextField(
                  onChanged: (v) {
                    _searchQuery = v;
                    _loadFeed();
                  },
                  decoration: InputDecoration(
                    hintText: 'Search role, company, or city...',
                    prefixIcon: const Icon(Icons.search, size: 18),
                    filled: true,
                    fillColor: const Color(0xFF090D16),
                    contentPadding: const EdgeInsets.symmetric(vertical: 8),
                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
                  ),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    DropdownButton<String>(
                      value: _locationScope,
                      dropdownColor: const Color(0xFF1E293B),
                      items: const [
                        DropdownMenuItem(value: 'ALL_INDIA', child: Text('All-India')),
                        DropdownMenuItem(value: 'REMOTE_ONLY', child: Text('Remote Only')),
                      ],
                      onChanged: (v) {
                        if (v != null) {
                          setState(() => _locationScope = v);
                          _loadFeed();
                        }
                      },
                    ),
                    DropdownButton<String>(
                      value: _stipendFilter,
                      dropdownColor: const Color(0xFF1E293B),
                      items: const [
                        DropdownMenuItem(value: '', child: Text('All Stipends')),
                        DropdownMenuItem(value: 'ANY_PAID', child: Text('Any Paid')),
                        DropdownMenuItem(value: '10K_PLUS', child: Text('₹10,000+ / mo')),
                        DropdownMenuItem(value: '20K_PLUS', child: Text('₹20,000+ / mo')),
                        DropdownMenuItem(value: '30K_PLUS', child: Text('₹30,000+ / mo')),
                        DropdownMenuItem(value: '50K_PLUS', child: Text('₹50,000+ / mo')),
                        DropdownMenuItem(value: 'NOT_MENTIONED', child: Text('Not Mentioned')),
                      ],
                      onChanged: (v) {
                        if (v != null) {
                          setState(() => _stipendFilter = v);
                          _loadFeed();
                        }
                      },
                    ),
                    const Spacer(),
                    FilterChip(
                      label: const Text('Final Year Only', style: TextStyle(fontSize: 12)),
                      selected: _finalYearOnly,
                      selectedColor: const Color(0xFF065F46),
                      onSelected: (v) {
                        setState(() => _finalYearOnly = v);
                        _loadFeed();
                      },
                    ),
                  ],
                ),
              ],
            ),
          ),

          // Feed list
          Expanded(
            child: RefreshIndicator(
              onRefresh: _loadFeed,
              child: _loading
                  ? const Center(child: CircularProgressIndicator())
                  : _items.isEmpty
                      ? const Center(
                          child: Text(
                            'No matching opportunities yet.',
                            style: TextStyle(color: Colors.white60),
                          ),
                        )
                      : ListView.builder(
                          itemCount: _items.length,
                          itemBuilder: (_, i) {
                            final opp = _items[i];
                            return OpportunityCard(
                              opp: opp,
                              onAction: (st) async {
                                await ApiService.setAction(opp.id, st);
                                if (st == 'DISMISSED') {
                                  setState(() => _items.removeAt(i));
                                } else {
                                  setState(() => _items[i] = opp.copyWith(userStatus: st));
                                }
                              },
                              onGetReferral: () => showModalBottomSheet(
                                context: context,
                                isScrollControlled: true,
                                backgroundColor: Colors.transparent,
                                builder: (_) => ReferralBottomSheet(opp: opp),
                              ),
                            );
                          },
                        ),
            ),
          ),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        backgroundColor: const Color(0xFF0F172A),
        selectedIndex: _tabIndex,
        onDestinationSelected: (idx) {
          setState(() => _tabIndex = idx);
          _loadFeed();
        },
        destinations: const [
          NavigationDestination(icon: Icon(Icons.school_outlined), label: 'Internships'),
          NavigationDestination(icon: Icon(Icons.work_outline), label: 'Jobs'),
          NavigationDestination(icon: Icon(Icons.location_on_outlined), label: 'Walk-In Drives'),
          NavigationDestination(icon: Icon(Icons.rocket_launch_outlined), label: 'Startups'),
        ],
      ),
    );
  }
}
