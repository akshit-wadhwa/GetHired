class Opportunity {
  final String id;
  final String title;
  final String companyName;
  final String category; // INTERNSHIP | JOB | WALK_IN
  final String finalYearStatus; // ELIGIBLE | UNCLEAR | NOT_ELIGIBLE
  final String locationType; // REMOTE | HYBRID | ONSITE
  final String? cityState;
  final String? walkinDatetime;
  final String? walkinVenue;
  final String experienceRequired;
  final String stipendOrSalary;
  final List<String> matchedSkills;
  final String? directApplyUrl;
  final String? sourceUrl;
  final bool isOfficialAts;
  final String primarySource;
  final List<String> sourcesSeen;
  final String summary;
  final String eligibilityReason;
  final DateTime detectedAt;
  final String? userStatus;

  Opportunity({
    required this.id,
    required this.title,
    required this.companyName,
    required this.category,
    required this.finalYearStatus,
    required this.locationType,
    this.cityState,
    this.walkinDatetime,
    this.walkinVenue,
    required this.experienceRequired,
    this.stipendOrSalary = 'Not mentioned',
    required this.matchedSkills,
    this.directApplyUrl,
    this.sourceUrl,
    required this.isOfficialAts,
    required this.primarySource,
    required this.sourcesSeen,
    required this.summary,
    required this.eligibilityReason,
    required this.detectedAt,
    this.userStatus,
  });

  factory Opportunity.fromJson(Map<String, dynamic> json) {
    return Opportunity(
      id: json['id'] as String,
      title: json['title'] as String,
      companyName: json['company_name'] as String,
      category: json['category'] as String,
      finalYearStatus: json['final_year_status'] as String,
      locationType: json['location_type'] as String,
      cityState: json['city_state'] as String?,
      walkinDatetime: json['walkin_datetime'] as String?,
      walkinVenue: json['walkin_venue'] as String?,
      experienceRequired: (json['experience_required'] ?? 'Fresher (0 yrs)') as String,
      stipendOrSalary: (json['stipend_or_salary'] ?? 'Not mentioned') as String,
      matchedSkills: List<String>.from(json['matched_skills'] ?? []),
      directApplyUrl: json['direct_apply_url'] as String?,
      sourceUrl: json['source_url'] as String?,
      isOfficialAts: (json['is_official_ats'] ?? false) as bool,
      primarySource: (json['primary_source'] ?? 'Unknown') as String,
      sourcesSeen: List<String>.from(json['sources_seen'] ?? []),
      summary: (json['summary'] ?? '') as String,
      eligibilityReason: (json['eligibility_reason'] ?? '') as String,
      detectedAt: DateTime.parse(json['detected_at'] as String),
      userStatus: json['user_status'] as String?,
    );
  }

  Opportunity copyWith({String? userStatus}) {
    return Opportunity(
      id: id,
      title: title,
      companyName: companyName,
      category: category,
      finalYearStatus: finalYearStatus,
      locationType: locationType,
      cityState: cityState,
      walkinDatetime: walkinDatetime,
      walkinVenue: walkinVenue,
      experienceRequired: experienceRequired,
      matchedSkills: matchedSkills,
      directApplyUrl: directApplyUrl,
      sourceUrl: sourceUrl,
      isOfficialAts: isOfficialAts,
      primarySource: primarySource,
      sourcesSeen: sourcesSeen,
      summary: summary,
      eligibilityReason: eligibilityReason,
      detectedAt: detectedAt,
      userStatus: userStatus ?? this.userStatus,
    );
  }
}

class ReferralItem {
  final String id;
  final String opportunityId;
  final String? opportunityTitle;
  final String? companyName;
  final String contactName;
  final String? profileUrl;
  final String contactType;
  final String status;
  final bool needsFollowUp;

  ReferralItem({
    required this.id,
    required this.opportunityId,
    this.opportunityTitle,
    this.companyName,
    required this.contactName,
    this.profileUrl,
    required this.contactType,
    required this.status,
    required this.needsFollowUp,
  });

  factory ReferralItem.fromJson(Map<String, dynamic> json) {
    return ReferralItem(
      id: json['id'] as String,
      opportunityId: json['opportunity_id'] as String,
      opportunityTitle: json['opportunity_title'] as String?,
      companyName: json['company_name'] as String?,
      contactName: json['contact_name'] as String,
      profileUrl: json['profile_url'] as String?,
      contactType: json['contact_type'] as String,
      status: json['status'] as String,
      needsFollowUp: (json['needs_follow_up'] ?? false) as bool,
    );
  }
}
