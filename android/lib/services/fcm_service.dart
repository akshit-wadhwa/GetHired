import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'api_service.dart';

@pragma('vm:entry-point')
Future<void> firebaseMessagingBackgroundHandler(RemoteMessage message) async {
  await Firebase.initializeApp();
}

class FcmService {
  static final FlutterLocalNotificationsPlugin _localNotifications =
      FlutterLocalNotificationsPlugin();

  static Future<void> init({
    required void Function(String opportunityId) onOpportunityTap,
  }) async {
    try {
      await Firebase.initializeApp();
      FirebaseMessaging.onBackgroundMessage(firebaseMessagingBackgroundHandler);

      const androidChannel = AndroidNotificationChannel(
        'gethired_alerts',
        'GetHired Job Alerts',
        description: 'High-priority alerts for MCA-eligible roles & walk-ins',
        importance: Importance.high,
      );

      await _localNotifications
          .resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>()
          ?.createNotificationChannel(androidChannel);

      const initSettings = InitializationSettings(
        android: AndroidInitializationSettings('@mipmap/ic_launcher'),
      );
      await _localNotifications.initialize(
        initSettings,
        onDidReceiveNotificationResponse: (details) {
          if (details.payload != null && details.payload!.isNotEmpty) {
            onOpportunityTap(details.payload!);
          }
        },
      );

      final messaging = FirebaseMessaging.instance;
      await messaging.requestPermission(alert: true, badge: true, sound: true);

      final token = await messaging.getToken();
      if (token != null) {
        await ApiService.registerDeviceToken(token);
      }

      messaging.onTokenRefresh.listen((newToken) {
        ApiService.registerDeviceToken(newToken);
      });

      FirebaseMessaging.onMessage.listen((RemoteMessage message) {
        final notif = message.notification;
        if (notif != null) {
          _localNotifications.show(
            notif.hashCode,
            notif.title,
            notif.body,
            NotificationDetails(
              android: AndroidNotificationDetails(
                androidChannel.id,
                androidChannel.name,
                channelDescription: androidChannel.description,
                importance: Importance.high,
                priority: Priority.high,
              ),
            ),
            payload: message.data['opportunity_id']?.toString(),
          );
        }
      });

      FirebaseMessaging.onMessageOpenedApp.listen((RemoteMessage message) {
        final oppId = message.data['opportunity_id']?.toString();
        if (oppId != null && oppId.isNotEmpty) {
          onOpportunityTap(oppId);
        }
      });
    } catch (e) {
      // Gracefully continue if Firebase google-services.json is not yet added in local dev
      debugPrint('FCM init skipped: $e');
    }
  }
}
