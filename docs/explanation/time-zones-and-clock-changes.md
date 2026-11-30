# Time zones and clock changes

Escale shows every time in the time of the place it happens in, as on your ticket: a
train leaving Paris at 08:01 and reaching London at 09:30 takes 2 h 29, not 1 h 29.

So that a change of clock does not catch you out, the timeline adds a line between the
cards when the clock changes:

- **Another time zone**: after a journey that arrives at another time than it left,
  for example "London time: 1 h behind" after a train from Paris. The difference comes
  from the times on the booking itself.
- **Summer time**: when the clocks go forward or back while you are somewhere, for
  example "Clocks go back 1 h · Sun 25 Oct, 03:00". It is placed where it falls in the
  trip.

For summer time, Escale needs the place's time zone. It takes it from the booking when
KDE Itinerary's extractor gave it, else from the place's country when that country has
a single time zone (France, the United Kingdom, Germany…). For a country with several
time zones (Spain with the Canary Islands, the United States), or a place with no
country, Escale shows no summer time line rather than a wrong one.
