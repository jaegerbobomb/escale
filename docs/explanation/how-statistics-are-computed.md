# How the statistics are computed

The **Statistics** tab sums up a year of travel, or every year, from the bookings on
this device. Nothing is sent anywhere to compute it.

- **Trips** are the trips that start in the year and hold at least one journey (a
  flight, a train, a bus, a ferry or a rental car). An evening out is not a trip.
- A booking counts in the year it starts. Cancelled bookings do not count.
- **Distance** is measured as the crow flies, between a journey's departure and arrival
  places, from their coordinates. A train from Paris to Lyon counts about 390 km, not
  the 430 km of track. A journey whose places have no coordinates, typically one typed
  by hand, counts as a journey but adds no distance, and the page says how many there
  are.
- **CO₂** is an estimate per passenger: the distance times an average emission per
  kilometre for each mode. The averages are KDE Itinerary's, so both apps give the same
  figures. In grams per kilometre: flight 285, train 14, bus 68, ferry 113, car 158. KDE
  Itinerary's source says they come from Wikipedia's "Environmental impact of transport"
  article. Real emissions depend on the train, the aircraft and how full they are; this
  is an order of magnitude, useful to compare modes.
- **Nights** are the nights booked in a stay (check-in to check-out).
- **Countries** are those of the stations, airports and stays, by their country code.

KDE Itinerary also uses a journey's own CO₂ figure when its public transport source
gives one. Escale will do so when it gets live journey data.
