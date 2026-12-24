import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';
import '../models/opportunity.dart';

class OpportunityCard extends StatelessWidget {
  final Opportunity opp;
  final void Function(String status) onAction;
  final VoidCallback onGetReferral;

  const OpportunityCard({
    super.key,
    required this.opp,
    required this.onAction,
    required this.onGetReferral,
  });

  Color _badgeColor() {
    switch (opp.finalYearStatus) {
      case 'ELIGIBLE':
        return const Color(0xFF10B981);
      case 'NOT_ELIGIBLE':
        return const Color(0xFFF43F5E);
      default:
        return const Color(0xFFF59E0B);
    }
  }

  String _badgeLabel() {
    switch (opp.finalYearStatus) {
      case 'ELIGIBLE':
        return 'FINAL YEAR ELIGIBLE';
      case 'NOT_ELIGIBLE':
        return 'GRADUATED ONLY';
      default:
        return 'CHECK JD / UNCLEAR';
    }
  }

  String _timeAgo(DateTime dt) {
    final diff = DateTime.now().toUtc().difference(dt.toUtc());
    if (diff.inSeconds < 60) return 'Just now';
    if (diff.inMinutes < 60) return '${diff.inMinutes} min ago';
    if (diff.inHours < 24) return '${diff.inHours} hr ago';
    return '${diff.inDays}d ago';
  }

  @override
  Widget build(BuildContext context) {
    final badgeColor = _badgeColor();
    final locationLabel = opp.locationType == 'REMOTE'
        ? 'REMOTE'
        : '${opp.locationType}${opp.cityState != null ? ' • ${opp.cityState}' : ''}';
    final applyUrl = opp.directApplyUrl ?? opp.sourceUrl;

    return Card(
      color: const Color(0xFF111827),
      margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: const BorderSide(color: Color(0xFF1F2937)),
      ),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Badges + Timestamp
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Flexible(
                  child: Wrap(
                    spacing: 6,
                    runSpacing: 4,
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                        decoration: BoxDecoration(
                          color: badgeColor.withValues(alpha: 0.15),
                          borderRadius: BorderRadius.circular(20),
                          border: Border.all(color: badgeColor.withValues(alpha: 0.5)),
                        ),
                        child: Text(
                          _badgeLabel(),
                          style: TextStyle(
                            color: badgeColor,
                            fontSize: 10,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                        decoration: BoxDecoration(
                          color: const Color(0xFF1E293B),
                          borderRadius: BorderRadius.circular(20),
                        ),
                        child: Text(
                          locationLabel,
                          style: const TextStyle(color: Colors.lightBlueAccent, fontSize: 10),
                        ),
                      ),
                    ],
                  ),
                ),
                Text(
                  '${_timeAgo(opp.detectedAt)} via ${opp.primarySource}',
                  style: const TextStyle(color: Colors.grey, fontSize: 11),
                ),
              ],
            ),
            const SizedBox(height: 10),

            // Title & Company
            Text(
              opp.title,
              style: const TextStyle(
                color: Colors.white,
                fontSize: 16,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 2),
            Text(
              '${opp.companyName} • ${opp.experienceRequired} • Stipend: ${opp.stipendOrSalary}${opp.isOfficialAts ? ' • Official ATS' : ''}',
              style: const TextStyle(color: Colors.white70, fontSize: 13),
            ),

            // Walk-in Date & Venue
            if (opp.category == 'WALK_IN' &&
                (opp.walkinDatetime != null || opp.walkinVenue != null)) ...[
              const SizedBox(height: 8),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: Colors.amber.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: Colors.amber.withValues(alpha: 0.4)),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (opp.walkinDatetime != null)
                      Text(
                        opp.walkinDatetime!,
                        style: const TextStyle(
                          color: Colors.amber,
                          fontWeight: FontWeight.bold,
                          fontSize: 12,
                        ),
                      ),
                    if (opp.walkinVenue != null)
                      Text(
                        opp.walkinVenue!,
                        style: const TextStyle(color: Colors.amberAccent, fontSize: 12),
                      ),
                  ],
                ),
              ),
            ],

            const SizedBox(height: 8),
            Text(
              opp.summary,
              maxLines: 3,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(color: Colors.white70, fontSize: 13, height: 1.35),
            ),

            if (opp.matchedSkills.isNotEmpty) ...[
              const SizedBox(height: 8),
              Wrap(
                spacing: 6,
                runSpacing: 4,
                children: opp.matchedSkills
                    .map(
                      (s) => Chip(
                        label: Text(s, style: const TextStyle(fontSize: 11, color: Color(0xFF6EE7B7))),
                        backgroundColor: const Color(0xFF064E3B).withValues(alpha: 0.4),
                        side: const BorderSide(color: Color(0xFF059669)),
                        padding: EdgeInsets.zero,
                        visualDensity: VisualDensity.compact,
                      ),
                    )
                    .toList(),
              ),
            ],

            const Divider(color: Color(0xFF1F2937), height: 20),

            // Actions Row
            Row(
              children: [
                if (applyUrl != null)
                  ElevatedButton.icon(
                    onPressed: () => launchUrl(
                      Uri.parse(applyUrl),
                      mode: LaunchMode.externalApplication,
                    ),
                    icon: const Icon(Icons.open_in_new, size: 14),
                    label: const Text('Apply', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFF10B981),
                      foregroundColor: Colors.black,
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                    ),
                  ),
                const SizedBox(width: 8),
                OutlinedButton.icon(
                  onPressed: onGetReferral,
                  icon: const Icon(Icons.person_add_alt_1, size: 14),
                  label: const Text('Referral', style: TextStyle(fontSize: 12)),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: Colors.indigoAccent,
                    side: const BorderSide(color: Colors.indigoAccent),
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                  ),
                ),
                const Spacer(),
                IconButton(
                  tooltip: 'Save',
                  icon: Icon(
                    opp.userStatus == 'SAVED' ? Icons.bookmark : Icons.bookmark_border,
                    color: opp.userStatus == 'SAVED' ? Colors.amber : Colors.grey,
                    size: 20,
                  ),
                  onPressed: () => onAction('SAVED'),
                ),
                IconButton(
                  tooltip: 'Mark Applied',
                  icon: Icon(
                    Icons.check_circle,
                    color: opp.userStatus == 'APPLIED' ? const Color(0xFF10B981) : Colors.grey,
                    size: 20,
                  ),
                  onPressed: () => onAction('APPLIED'),
                ),
                IconButton(
                  tooltip: 'Dismiss',
                  icon: const Icon(Icons.cancel_outlined, color: Colors.grey, size: 20),
                  onPressed: () => onAction('DISMISSED'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
