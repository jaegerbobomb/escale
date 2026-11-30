# How Escale groups bookings into trips

Escale makes trips by itself from your bookings; there is no list of trips to keep up
to date. It follows the places, as KDE Itinerary does, rather than the calendar alone.

- **A journey that starts with a departure** (a train, a flight, a coach, a ferry) stays
  one trip until you are back where it started: the days without bookings in between
  stay in it.
- **In the same town** as your last booking (where you arrived, where you stay), a
  booking joins the trip whatever the days in between: a hotel in Lyon, two free days,
  then a concert in Lyon is one trip.
- **In another town**, a booking joins the trip if it starts within three days of the
  trip's last booking: a hotel in Lyon, a free day, then a hotel in Annecy is one trip.
- **A week apart**, two stays in different towns are two trips.
- **Once you are back** where the trip started, the next booking starts a new trip unless
  it follows within a day.
- **No trip is longer than 20 days** (KDE Itinerary's limit too).

Bookings with no journey and no stay make **outings** rather than trips: a dinner and
a show on the same evening are one outing. They stay one while the next booking starts
at most 4 hours after the previous one ends, the same day, in the same town. A museum
in the morning and a dinner in the evening are two outings, and so are a concert on
Saturday night and a museum on Sunday. An outing is named after its bookings
("Le Grand Café + Concert at the Philharmonie").

When the grouping is wrong anyway, merge or split the trips by hand (see
[Merge or split trips, move a booking](../how-to/merge-or-split-trips.md)): your choice wins over these
rules, on every device.
