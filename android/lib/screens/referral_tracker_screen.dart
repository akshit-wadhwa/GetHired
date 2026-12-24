import 'package:flutter/material.dart';
import '../models/opportunity.dart';
import '../services/api_service.dart';

class ReferralTrackerScreen extends StatefulWidget {
  const ReferralTrackerScreen({super.key});

  @override
  State<ReferralTrackerScreen> createState() => _ReferralTrackerScreenState();
}

class _ReferralTrackerScreenState extends State<ReferralTrackerScreen> {
  List<ReferralItem> _items = [];
  bool _pendingOnly = false;
  bool _loading = true;

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final res = await ApiService.fetchReferrals(pendingOnly: _pendingOnly);
      setState(() => _items = res);
    } finally {
      setState(() => _loading = false);
    }
  }

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF090D16),
      appBar: AppBar(
        backgroundColor: const Color(0xFF0F172A),
        title: const Text('Referral Tracker'),
        actions: [
          Row(
            children: [
              const Text('Follow-ups', style: TextStyle(fontSize: 12)),
              Switch(
                value: _pendingOnly,
                onChanged: (v) {
                  setState(() => _pendingOnly = v);
                  _load();
                },
              ),
            ],
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _items.isEmpty
              ? const Center(
                  child: Text(
                    'No referrals tracked yet.',
                    style: TextStyle(color: Colors.white60),
                  ),
                )
              : ListView.builder(
                  itemCount: _items.length,
                  itemBuilder: (_, i) {
                    final r = _items[i];
                    return ListTile(
                      title: Text(
                        '${r.contactName} (${r.contactType})',
                        style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w600),
                      ),
                      subtitle: Text(
                        '${r.opportunityTitle ?? ''} • ${r.companyName ?? ''}${r.needsFollowUp ? ' • FOLLOW-UP DUE' : ''}',
                        style: TextStyle(
                          color: r.needsFollowUp ? Colors.amber : Colors.white60,
                          fontSize: 12,
                        ),
                      ),
                      trailing: DropdownButton<String>(
                        value: r.status,
                        dropdownColor: const Color(0xFF1E293B),
                        style: const TextStyle(color: Colors.white, fontSize: 12),
                        items: const ['TO_MESSAGE', 'SENT', 'REPLIED', 'REFERRED', 'GHOSTED']
                            .map((s) => DropdownMenuItem(value: s, child: Text(s)))
                            .toList(),
                        onChanged: (val) async {
                          if (val != null) {
                            await ApiService.updateReferralStatus(r.id, val);
                            _load();
                          }
                        },
                      ),
                    );
                  },
                ),
    );
  }
}
