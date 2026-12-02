# ADR-0011 — Weather forecasts from MET Norway

- **Status**: accepted (2026-12-02)
- **Date**: 2026-12-01
- **Deciders**: project maintainer (written during a delegated night, accepted the next
  morning once the terms were read)
- **Related stories**: S051, S039; investigation #9 (its weather half)

## Context

S051 shows the weather of a trip's places. A source is needed that is free for an
open-source app, needs no account or API key, can be called from the user's device, and
respects privacy (investigation #9's criteria). Whatever the source, it only receives
what a forecast needs: a place's coordinates.

## Decision

Escale asks **MET Norway's Locationforecast 2.0** (`api.met.no`, the `compact` form) for
the forecast of a place's coordinates. It is a source of S039, **off by default**:
nothing is sent until the user turns "Weather from MET Norway" on.

Within MET Norway's terms of service (<https://api.met.no/doc/TermsOfService>, revision
of 2026-11-05, read on 2026-12-02):

- every request names Escale in its `User-Agent`, with the project's address;
- coordinates are sent with at most 4 decimals (about 10 m);
- an answer is kept for an hour, or until its `Expires` when that is later, then checked
  again with `If-Modified-Since` (a 304 keeps it);
- a 203 (the product is deprecated and will end) is logged;
- nothing is asked while the app is not in use (no background refresh), over HTTPS, with
  gzip (niquests);
- the data is credited to MET Norway, CC BY 4.0 with a link to the licence, and the
  change made (summarised per day) is said, under the source's switch.

The terms prefer apps to go through a caching proxy, but allow low-volume apps and
websites to call the API directly when they identify themselves. Escale calls it from
the device: one request per place per hour at most, and only for users who turned the
source on. A proxy would be needed if the traffic grew; Escale has no server today.

KDE Itinerary uses the same service: a code search of KDE's `itinerary` repository finds
`api.met.no` in it (2026-12-01), so the choice also keeps Escale close to it.

## Consequences

**Positive**
- No key, no account, no cost; one request per place and day range, cached.
- Only coordinates leave the device, and only once the user turns the source on.

**Costs / risks**
- The user's IP address and the places' coordinates reach MET Norway's logs (Oslo):
  said under the source's switch ("Sends the places' coordinates to MET Norway").
- A single provider: if MET Norway changes its terms or format, weather stops until it
  is adapted. The forecast covers about nine days ahead.
- Places without coordinates get no forecast; Escale does not geocode them for the
  weather.

## Rejected alternatives

- **Open-Meteo**: also free and keyless, but its free tier is for non-commercial use and
  KDE Itinerary does not use it.
- **OpenWeatherMap and other keyed services**: an API key cannot be kept secret in an
  open-source app, and an account per user is too much.

Exchange rates (the other half of #9, for S049b) are not decided here.
