# Follow your trains live

Escale can ask Transitous, a free and open public transport service, whether your
trains and buses run on time. It is off until you turn it on.

1. Open the main menu (☰), then **Preferences**.
2. Under **Online services**, turn on **Live trains from Transitous**.
3. Open your trip. Escale looks each train and bus up, and the **Refresh** button
   (↻, at the top) asks again.

A train's or bus's detail says, under **Live data**:

- **Live**: Transitous found it and follows it;
- **Not tracked**, and why: flights are not followed yet; live trains are off; Transitous
  does not know this train (the line or the time is not in its data); or there was no
  network at the last refresh.

On the timeline, a late train shows its booked time struck through and the expected
one in red, and the NEXT band counts down to the expected departure. A platform that
changed is shown in red. A train the operator cancelled becomes a red **Cancelled**
card. While the app is open, Escale asks again every two minutes for a train that leaves
within the next three hours or is under way; nothing is asked in the background.

## A ticket with a day but no time

Some tickets give the train's number and its day, not its time. Escale then looks for
that number among the trains leaving the station that day, and once it finds it, fills
in the departure and arrival times the booking lacked: the card shows them, your
calendar gets them at the next sync, and the train is followed live like any other. Times
the booking has are never changed. Without a number either, there is nothing to look
for: the detail says "Not tracked: no departure time".

## After the train: how late it was

Escale keeps the last times Transitous gave for each train or bus, on this device. Once
the train is over, its folded card says how late it arrived ("50 min late") and its
detail's **Live data** row "Arrived 13:00 · 50 min late", or "Arrived on time"; after a
restart too, and with live trains turned off. The booking itself keeps its ticket's
times. These times are not synced to your other devices, nor put in the calendar or in
an `.itinerary` export. Once the day it arrived on is over, Escale no longer asks
Transitous about it.

## When your booking's times are wrong

When a train with a number is not where the booking says, at another time on that day,
or arrives at another time than the booking says, its detail shows what the timetable
says ("The timetable says 17:34 → 20:34") and its card a "Timetable" chip. **Use These
Times** writes them into the booking, and into your calendar at the next sync; **Not
Now** hides the offer for that booking on this device. A delay is not offered: only the
timetable's times are.

## See the stops on the way

A train's or bus's detail lists, under **Stops**, the stations between your departure
and your arrival, each with its time (at the station's own time zone) and its platform
when Transitous knows it. A late stop shows its booked time struck through and the
expected one in red, as on the timeline; the stops already passed are dimmed.

The stops come with the live data: nothing more is asked for a train Escale already
follows. For one it does not follow yet (days ahead, or in a past trip), Escale asks
Transitous once, when you open its detail. With live trains off, **Stops** says so and
nothing is asked.

## See the next departures from your station

On a train's or bus's detail, **Departures** opens the next departures from its
departure station, from the booked time (or from now, once it has passed): each with its
time (struck through and the expected one in red when late), its train or line, its
direction when Transitous gives one, and its platform; a cancelled one is marked. For
some lines Transitous gives a code rather than a terminus as the direction (the Paris
RER, for example). With live trains off, the sheet says so and nothing is asked.

## Find another connection

When a train or a bus is cancelled, its card offers **Find another connection…**; any
train's or bus's detail has it too, in its menu (⋮). A sheet lists the next journeys
Transitous finds from the booked departure station to the booked arrival station, from
the booked time (or from now, once it has passed): the times, the trains or buses, the
changes and how long it takes. Cancelled journeys are left out. With live trains off,
the sheet says so and nothing is asked.

To take one of them, pick it, then **Use This Connection**. Each of its trains and buses
joins the trip as a planned booking (no ticket yet), and becomes the next segment. The old
booking stays in the trip, struck out and marked **Replaced**, with its ticket and
reference for a refund; in your calendar, and so in KDE Itinerary, it reads cancelled.
A walk, a tram or a metro between two stations is not added. This works for a cancelled
train as well as for a connection you will miss.

Escale asks at most six times a minute, for the connections and the departures
together, and the same question within two minutes is answered from what it already has.

On Linux and Android, Escale also tells you of a change through the system's
notifications:
see [Get notified of changes](get-notified-of-changes.md).

**Refresh** is greyed out when there is nothing to ask: the service is off, or the
trip has no train or bus still to come. Its tooltip says which.

What is sent: the stations' coordinates (or their names), the day and time of your
trains, then the trip Transitous found; to find another connection, the two stations'
coordinates (or names) and the time to leave from; for the departures, the station's
coordinates (or name) and the time. Nothing else about you or your bookings.
Coverage is best for SNCF trains, RER and Transilien, and NS; see
[Online services](../reference/online-services.md).
