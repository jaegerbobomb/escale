import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:timezone/timezone.dart' as tz;

/// Shows what a refresh found as an Android notification (S041c), while Escale runs.
///
/// `notify` answers whether it was shown: false when the user refused notifications
/// (Android 13 and later ask the first time one is needed) or the plugin failed; the
/// change stays in the app either way.
///
/// `plan` replaces the reminders planned before each departure (S041d): Android shows
/// them at their time, Escale running or not, and after a restart (the plugin's two
/// receivers, declared in packaging/android). Inexact alarms: no extra permission.
class EscaleNotifyService extends FletService {
  EscaleNotifyService({required super.control});

  static const _channelId = "escale_changes";
  static const _channelName = "Changes to your trips";
  static const _channelDescription =
      "Delays, platforms, gates and cancellations found by a refresh";

  static const _remindersId = "escale_reminders";
  static const _remindersName = "Departure reminders";
  static const _remindersDescription = "A notification before each departure";
  // Apart from the changes' ids, which count up from 1.
  static const _firstReminder = 1000000;

  final FlutterLocalNotificationsPlugin _plugin = FlutterLocalNotificationsPlugin();
  bool? _ready;

  @override
  void init() {
    super.init();
    debugPrint("EscaleNotifyService(${control.id}).init");
    control.addInvokeMethodListener(_invokeMethod);
  }

  Future<bool> _start() async {
    if (_ready != null) {
      return _ready!;
    }
    await _plugin.initialize(
      settings: const InitializationSettings(
        android: AndroidInitializationSettings("@mipmap/ic_launcher"),
      ),
    );
    final android = _plugin.resolvePlatformSpecificImplementation<
        AndroidFlutterLocalNotificationsPlugin>();
    // null below Android 13, where no permission is asked
    final allowed = await android?.requestNotificationsPermission();
    _ready = allowed ?? true;
    return _ready!;
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case "notify":
        try {
          if (!await _start()) {
            return false;
          }
          final lines = (args["body"] as String?) ?? "";
          await _plugin.show(
            id: args["id"] as int,
            title: args["title"] as String?,
            body: lines,
            notificationDetails: NotificationDetails(
              android: AndroidNotificationDetails(
                _channelId,
                _channelName,
                channelDescription: _channelDescription,
                importance: Importance.high,
                priority: Priority.high,
                groupKey: args["group"] as String?,
                styleInformation: BigTextStyleInformation(lines),
              ),
            ),
          );
          return true;
        } catch (error) {
          debugPrint("EscaleNotifyService: $error");
          return false;
        }
      case "plan":
        try {
          if (!await _start()) {
            return false;
          }
          await _plugin.cancelAllPendingNotifications();
          var id = _firstReminder;
          for (final item in (args["reminders"] as List)) {
            final at = DateTime.fromMillisecondsSinceEpoch(item["at"] as int, isUtc: true);
            final body = (item["body"] as String?) ?? "";
            await _plugin.zonedSchedule(
              id: id++,
              scheduledDate: tz.TZDateTime.from(at, tz.UTC),
              title: item["title"] as String?,
              body: body,
              androidScheduleMode: AndroidScheduleMode.inexactAllowWhileIdle,
              notificationDetails: NotificationDetails(
                android: AndroidNotificationDetails(
                  _remindersId,
                  _remindersName,
                  channelDescription: _remindersDescription,
                  importance: Importance.high,
                  priority: Priority.high,
                  styleInformation: BigTextStyleInformation(body),
                ),
              ),
            );
          }
          return true;
        } catch (error) {
          debugPrint("EscaleNotifyService: $error");
          return false;
        }
      default:
        throw Exception("Unknown EscaleNotify method: $name");
    }
  }

  @override
  void dispose() {
    control.removeInvokeMethodListener(_invokeMethod);
    super.dispose();
  }
}
