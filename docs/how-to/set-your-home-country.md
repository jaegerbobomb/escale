# Set your home country and your home place

1. Open the main menu (☰), then **Preferences**.
2. Under **Home**, pick your country in **Home country**. Type a few letters to find it.

The choice applies at once and is kept on this device; close Preferences to see your
trip again.

Until you pick one, Escale takes your device's region (the language setting, such as
`fr_FR`) as a first guess. When the device gives none, there is no home country.

Escale uses it for the border cards of a trip: a trip that starts abroad gets one for its
first country, and the plugs are those of your chargers from home. See
[Crossing a border](../explanation/crossing-a-border.md). Nothing is sent anywhere.

## Your home place

Under the home country, **Home place** keeps the address you live at, for the way from
home to your first train (coming with the transfer cards, S043b).

1. Turn on **Live trains from Transitous** under **Online services**: the address is
   found with Transitous. While it is off, the row says so and nothing is searched.
2. Type your address in **Home place**, then press Return or the search button.
3. Pick your address among the answers.

**Remove** forgets it. The address stays on this device: it is not written to your
calendar nor sent to your Nextcloud. Searching sends what you typed to Transitous
(api.transitous.org), once per search.

## When to leave home

With a home place and **Live trains from Transitous** on, a trip's timeline starts with
a **From home** card before its first train or bus: when to leave, how long it takes and
the lines (walk, metro, tram, bus), to be at the station 10 minutes before the
departure. It ends with a **Home** card after the last train: the way back. **Get
There** opens the way in your maps app.

A station more than 50 km from home has no card (a one-way trip's arrival in another
town). While the source is off, the cards offer only **Get There**, and nothing is sent.
Each way sends the home point and the station's to Transitous, once per trip.

Once the way from home is known, it also reminds you: on a phone, **Leave home for
TGV 6613** comes 5 minutes before the time to leave, in place of the usual reminder
half an hour before the train, and tapping it opens the trip on its **From home** card.
In your calendar, the alarm Escale puts on that train's event moves to the time to leave
home, at the next sync: your other devices ring once, as before, but then. Your own
alarms stay as they are. Without a home place, or with Transitous off, both go back to
half an hour before the train.

## Between two places of a trip

With **Live trains from Transitous** on, and no home place needed, the timeline also
shows the way between two places of a trip more than 300 m apart: from the station to
the hotel (leaving when the train arrives), from the hotel to an event (arriving at its
start) or to the next train (arriving 10 minutes before it). There is none back to the
hotel's check-out, nor for a place without its coordinates.
