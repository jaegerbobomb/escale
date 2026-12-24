# Get notified of changes

While Escale is open, on Linux or on an Android phone, it tells you through the
system's notifications when a refresh finds a change to a train, a bus or a flight of
the current trip. Nothing more to turn on: the changes come from **Live trains from
Transitous** and, on Linux, **Pass updates** (see
[Follow your trains live](follow-your-trains-live.md) and
[Keep a boarding pass up to date](keep-a-boarding-pass-up-to-date.md); a phone does not
fetch pass updates yet).

You are told:

- **Leaves from platform 4**: Transitous gives a departure platform where the booking
  had none;
- **Platform now 9**: the departure platform is not the one known before;
- **15 min late: leaves at 10:27**: a delay of 5 minutes or more, and again when it
  moves by 5 minutes or more;
- **Cancelled by the operator**;
- **Gate now K40**, **Boarding now 10:30**, and the like: what a newer boarding pass
  moved.

The platform Transitous gives is also written into the booking (departure and arrival),
so its detail and your calendar show it.

One notification per train or flight and per refresh, titled with the train or flight
and its route. The same change is told once while Escale stays open; it may be told
again after you restart it. A pass you import yourself is not told: you made that change.

To silence Escale, use your desktop's settings (GNOME: **Settings → Notifications →
Escale**; KDE Plasma: **System Settings → Notifications → Applications**).

On Android 13 and later, the phone asks whether Escale may send notifications the first
time it has something to tell. If you refuse, changes are only shown in the app; to
change your mind, open the phone's **Settings → Apps → Escale → Notifications**. Escale's
notifications are in a channel called **Changes to your trips**.

Escale must be open. Notifications while it is closed are not available yet.

## Reminders before each departure, Escale closed

On an Android phone, Escale also plans a reminder before each train, bus, ferry or flight
of the coming week: 30 minutes before a train, a bus or a ferry, 3 hours before a flight
and at its boarding time when the boarding pass gives it. The phone shows them at their
time even with Escale closed, and after it restarts.

They are planned again each time Escale learns something new: an import, an edit, a sync,
a live refresh (a delay known then moves the reminder). They may come a few minutes late
when the phone is in deep sleep. A cancelled or replaced booking has none.

Tapping a reminder opens the booking's ticket in Escale, or its detail when it has
none.

To turn them off: **Preferences → Reminders → Departure reminders on this phone**. On
Linux, your calendar's reminders do the same when your Nextcloud calendar is synced
(see [Get reminders in your calendar](get-reminders-in-your-calendar.md)).

## Your ticket at hand in a notification

On an Android phone, a booking with a ticket (a barcode, or the ticket's file) also has a
lasting notification while the ticket is about to be needed: from 30 minutes before a
train, a bus or a ferry, 3 hours before a flight, an hour before an event or a visit,
until the arrival or the end of the event (3 hours after it starts when its end is not
known). It names the booking and the seat, with **Show Ticket**.

Tapping it, or **Show Ticket**, opens the ticket full screen in Escale, whether Escale
was running or not. The barcode itself is never in the notification nor on the lock
screen. Swipe the notification away if you do not want it; it goes by itself at the end.

To turn it off: **Preferences → Reminders → The ticket in a notification during a trip**.

