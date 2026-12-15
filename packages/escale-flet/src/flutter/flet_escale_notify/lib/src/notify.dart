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
/// With them, the tickets' lasting notices (S083), from shortly before a booking until
/// it ends. Tapping a reminder or a ticket's notice, or its "Show Ticket", sends an
/// `opened` event with the booking's key, also when the tap launched Escale.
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

  // Tickets' ids come from Python, from here up (S083).
  static const _firstTicket = 2000000;
  static const _ticketsId = "escale_tickets";
  static const _ticketsName = "Your ticket at hand";
  static const _ticketsDescription = "The ticket of a booking about to start";

  final FlutterLocalNotificationsPlugin _plugin = FlutterLocalNotificationsPlugin();
  Future<void>? _initialized;
  bool? _ready;

  @override
  void init() {
    super.init();
    debugPrint("EscaleNotifyService(${control.id}).init");
    control.addInvokeMethodListener(_invokeMethod);
    _initialized = _initialize();
  }

  /// Taps are heard from the start: one that launched Escale is sent at once.
  Future<void> _initialize() async {
    await _plugin.initialize(
      settings: const InitializationSettings(
        // packaging/android/res: a white silhouette, as Android draws a small icon
        // from its alpha only (the launcher's full colour icon came out as a disc).
        android: AndroidInitializationSettings("ic_stat_escale"),
      ),
      onDidReceiveNotificationResponse: _tapped,
    );
    final launch = await _plugin.getNotificationAppLaunchDetails();
    final response = launch?.notificationResponse;
    if ((launch?.didNotificationLaunchApp ?? false) && response != null) {
      _tapped(response);
    }
  }

  void _tapped(NotificationResponse response) {
    final key = response.payload;
    if (key != null && key.isNotEmpty) {
      control.triggerEvent("opened", {"key": key});
    }
  }

  Future<bool> _start() async {
    if (_ready != null) {
      return _ready!;
    }
    await _initialized;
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
              payload: item["key"] as String?,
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
          // A ticket's notice keeps its id (from its booking): planned again while shown,
          // it is replaced rather than doubled; one no longer wanted goes.
          final tickets = (args["tickets"] as List? ?? const []);
          final wanted = tickets.map((item) => item["id"] as int).toSet();
          for (final shown in await _plugin.getActiveNotifications()) {
            final shownId = shown.id;
            if (shownId != null && shownId >= _firstTicket && !wanted.contains(shownId)) {
              await _plugin.cancel(id: shownId);
            }
          }
          for (final item in tickets) {
            final start = DateTime.fromMillisecondsSinceEpoch(item["start"] as int, isUtc: true);
            final end = DateTime.fromMillisecondsSinceEpoch(item["end"] as int, isUtc: true);
            final now = DateTime.now().toUtc();
            final shown = start.isAfter(now) ? start : now.add(const Duration(seconds: 5));
            await _plugin.zonedSchedule(
              id: item["id"] as int,
              scheduledDate: tz.TZDateTime.from(shown, tz.UTC),
              title: item["title"] as String?,
              body: (item["body"] as String?) ?? "",
              payload: item["key"] as String?,
              androidScheduleMode: AndroidScheduleMode.inexactAllowWhileIdle,
              notificationDetails: NotificationDetails(
                android: AndroidNotificationDetails(
                  _ticketsId,
                  _ticketsName,
                  channelDescription: _ticketsDescription,
                  importance: Importance.defaultImportance,
                  priority: Priority.defaultPriority,
                  ongoing: true,
                  autoCancel: false,
                  onlyAlertOnce: true,
                  // removed at the booking's end, counted from when it is shown
                  timeoutAfter: end.difference(shown).inMilliseconds,
                  actions: const [
                    AndroidNotificationAction(
                      "show_ticket",
                      "Show Ticket",
                      showsUserInterface: true,
                    ),
                  ],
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
