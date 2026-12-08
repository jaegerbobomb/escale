# Window layout

Escale has three top-level views: **Current** (the trip you are on), **My trips** and
**Statistics**. It opens on **Current**.

| Window width | Where the views are | "Add" |
|---|---|---|
| 550 px and more | a switcher in the middle of the header | button with a menu, left of the header |
| under 550 px | a bar at the bottom of the window | "+" menu, left of the header |

The layout changes as soon as the window is resized; the selected view stays selected.

The "Add" menu follows the view:

| View | "Add" menu |
|---|---|
| a trip on screen (**Current**, or a trip opened from **My trips**) | Import a file…, Scan or paste…, Add a booking… (it goes into that trip) |
| **Current** with no trip coming | Import a file…, Scan or paste…, New trip…, Add a booking… |
| **My trips** (the list), **Statistics** | Import a file…, New trip…, New outing… |

A booking added anywhere joins the trip its dates and places belong to, or makes one.

The main menu (☰) is the last button at the right of the header bar, on the three
views; it opens **Preferences** (see [Connect your Nextcloud](../how-to/connect-your-nextcloud.md)).
Preferences open over the window, and slide up from the bottom under 450 px.

The theme follows the system's light or dark preference.

A view can be opened directly by its path in the web version: `/trips`, `/statistics`.

**Current** shows the trip in progress, or else the next one: its name, dates and
travellers, then one card per booking in time order. The next one is outlined and says
how long until it leaves. With no trip ahead, the view says so.

Cards come in three densities:

| Card | When | Shows |
|---|---|---|
| Compact | the booking is over | one line: icon, name, day and time |
| Detailed | every other booking | times, places, platform, seat, duration; the next one outlined in blue |
| Disruption | the booking is cancelled | a red "CANCELLED" band, the details, and what can be done: **Find another connection…** for a train or a bus, **Manage booking on …** when the ticket has the seller's link, and **Ticket** |

A rental car shows two cards, as in KDE Itinerary: **Rental Car Pick-up** at the
pick-up time and place, with the drop-off time, and **Rental Car Drop-off** at the
drop-off time and place. Both open the same detail: pick-up, drop-off, vehicle and
company. A rental car has no editor.

A cancelled booking is never the "next" one. Alternative connections are not offered
yet. The cancellation comes from the ticket or the confirmation itself; Escale does not
fetch real-time data yet.

In a trip, **Jump to** lists its bookings: a panel on the left of a wide window, a menu
next to the travellers on a medium one, a button opening a sheet on a narrow one. It
scrolls to the booking and highlights it. Clicking a booking opens its detail;
**‹ trip name**, at the left of the header bar (an arrow on a narrow window), comes back
to the same place.

**My trips** lists every trip and outing as cards: **Upcoming** first (in progress or to
come, soonest first), then past ones under their year, most recent first. Each card
gives the kind (Trip, or Outing in purple), the name, the dates, the number of segments
(or places for an outing) and the kinds of bookings. Above the list, **All / Trips /
Outings** filters it, and **Search** keeps the trips whose name, places, names or
booking references hold the text typed (case does not matter). The cards are three
across a wide window, two on a medium one, one under 550 px.

Clicking a card opens that trip's timeline in place of the list: the views give way to
**‹ My trips** at the left of the header bar (an arrow on a narrow window), which comes
back to the list, then "Add" with the trip's menu. Bookings open their detail as in **Current**.

In a booking's detail, the header bar follows it: its title on a narrow window, **Edit**
(a pencil) at the right when the booking can be edited, and no "Add". The main action
("Show Ticket", or "Manage booking on …" for a stay) is the one blue button; the others
("Share flight", "Booking document") are rows under the details.

A train's or a flight's detail shows its number and kind, then departure and arrival
times large with their stations or airports (and the time zone of each when they
differ), the seat, the booking reference and the travellers, and **Show Ticket** at
the bottom.
