import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:url_launcher/url_launcher.dart';
import '../models/opportunity.dart';
import '../services/api_service.dart';

class ReferralBottomSheet extends StatefulWidget {
  final Opportunity opp;
  const ReferralBottomSheet({super.key, required this.opp});

  @override
  State<ReferralBottomSheet> createState() => _ReferralBottomSheetState();
}

class _ReferralBottomSheetState extends State<ReferralBottomSheet> {
  final _nameCtrl = TextEditingController();
  final _urlCtrl = TextEditingController();
  String _targetType = 'ALUMNI';
  String? _connectionNote;
  String? _coldDm;
  bool _loading = false;

  Future<void> _openXray(String query, String type) async {
    setState(() => _targetType = type);
    final url = Uri.parse(
      'https://www.google.com/search?q=${Uri.encodeComponent(query)}',
    );
    await launchUrl(url, mode: LaunchMode.externalApplication);
  }

  Future<void> _generateDraft() async {
    setState(() => _loading = true);
    try {
      final res = await ApiService.draftReferral(
        opportunityId: widget.opp.id,
        targetName: _nameCtrl.text.trim().isEmpty ? 'there' : _nameCtrl.text.trim(),
        targetType: _targetType,
      );
      setState(() {
        _connectionNote = res['connection_note'] as String?;
        _coldDm = res['cold_email_or_dm'] as String?;
      });
    } finally {
      setState(() => _loading = false);
    }
  }

  Future<void> _saveToCrm(String status) async {
    if (_nameCtrl.text.trim().isEmpty) return;
    await ApiService.createReferral(
      opportunityId: widget.opp.id,
      contactName: _nameCtrl.text.trim(),
      contactType: _targetType,
      status: status,
      profileUrl: _urlCtrl.text.trim().isEmpty ? null : _urlCtrl.text.trim(),
    );
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Saved to Referral Tracker ($status)')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final company = widget.opp.companyName;
    final college = ApiService.collegeName;

    return DraggableScrollableSheet(
      initialChildSize: 0.85,
      maxChildSize: 0.95,
      minChildSize: 0.5,
      expand: false,
      builder: (_, scrollCtrl) => Container(
        padding: const EdgeInsets.all(16),
        decoration: const BoxDecoration(
          color: Color(0xFF0F172A),
          borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
        ),
        child: ListView(
          controller: scrollCtrl,
          children: [
            Text(
              'Get Referral • $company',
              style: const TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.bold),
            ),
            Text(
              widget.opp.title,
              style: const TextStyle(color: Colors.white60, fontSize: 13),
            ),
            const SizedBox(height: 16),
            const Text(
              '1. One-Tap Google X-Ray Finder',
              style: TextStyle(color: Colors.lightBlueAccent, fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 8),
            ElevatedButton(
              onPressed: () => _openXray(
                'site:linkedin.com/in "$company" "$college"',
                'ALUMNI',
              ),
              child: const Text('College Alumni'),
            ),
            const SizedBox(height: 6),
            ElevatedButton(
              onPressed: () => _openXray(
                'site:linkedin.com/in "$company" ("Software Engineer" OR "SDE" OR "Developer") "India" -jobs -recruiter',
                'ENGINEER',
              ),
              child: const Text('Role Peers (SDE / Engineers)'),
            ),
            const SizedBox(height: 6),
            ElevatedButton(
              onPressed: () => _openXray(
                'site:linkedin.com/in "$company" ("University Recruiter" OR "Technical Recruiter" OR "Talent Acquisition") "India"',
                'RECRUITER',
              ),
              child: const Text('Campus / Tech Recruiters'),
            ),
            const SizedBox(height: 16),
            const Text(
              '2. AI Referral Message Generator',
              style: TextStyle(color: Color(0xFF10B981), fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 8),
            TextField(
              controller: _nameCtrl,
              style: const TextStyle(color: Colors.white),
              decoration: const InputDecoration(
                labelText: 'Contact Name',
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 8),
            TextField(
              controller: _urlCtrl,
              style: const TextStyle(color: Colors.white),
              decoration: const InputDecoration(
                labelText: 'LinkedIn Profile URL (optional)',
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 10),
            ElevatedButton.icon(
              onPressed: _loading ? null : _generateDraft,
              icon: const Icon(Icons.auto_awesome),
              label: Text(_loading ? 'Drafting...' : 'Generate Referral Messages'),
              style: ElevatedButton.styleFrom(
                backgroundColor: Colors.indigoAccent,
                foregroundColor: Colors.white,
              ),
            ),
            if (_connectionNote != null) ...[
              const SizedBox(height: 12),
              _CopyCard(
                title: 'Connection Note (${_connectionNote!.length}/300 chars)',
                body: _connectionNote!,
              ),
            ],
            if (_coldDm != null) ...[
              const SizedBox(height: 10),
              _CopyCard(title: 'Cold Email / DM', body: _coldDm!),
            ],
            const SizedBox(height: 14),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton(
                    onPressed: () => _saveToCrm('TO_MESSAGE'),
                    child: const Text('Save To-Message'),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: ElevatedButton(
                    onPressed: () => _saveToCrm('SENT'),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFF10B981),
                      foregroundColor: Colors.black,
                    ),
                    child: const Text('Mark Sent (3d)'),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _CopyCard extends StatelessWidget {
  final String title;
  final String body;
  const _CopyCard({required this.title, required this.body});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: const Color(0xFF1E293B),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(title, style: const TextStyle(color: Colors.emeraldAccent, fontSize: 12, fontWeight: FontWeight.bold)),
              IconButton(
                icon: const Icon(Icons.copy, size: 16, color: Colors.white70),
                onPressed: () {
                  Clipboard.setData(ClipboardData(text: body));
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('Copied to clipboard')),
                  );
                },
              ),
            ],
          ),
          Text(body, style: const TextStyle(color: Colors.white, fontSize: 13)),
        ],
      ),
    );
  }
}
