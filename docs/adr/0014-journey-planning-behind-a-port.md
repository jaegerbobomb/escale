# ADR-0014 — Journey planning behind a port, with replaceable providers

- **Status**: accepted (2026-12-09)
- **Date**: 2026-12-08
- **Deciders**: project maintainer (asked for S042a to keep the provider replaceable, "si
  Transitous disparaît ou qu'on fait trop de requêtes")
- **Related stories**: S042a, S042b; ADR-0002, ADR-0005

## Context

S042a lists the other journeys from a booking's departure station to its arrival
station. ADR-0005 chose Transitous, a community-run service with no service guarantee.
Two risks are costly if the UI talks to it directly: Transitous could go away or change
its API, and a traveller tapping "Find another connection…" again and again would send
it many requests. No request limit is published by Transitous that we found on
2026-12-08 (not verified beyond its API page); we stay well below any sensible one.

## Decision

- `escale_core.connections` owns the domain (`Query`, `Journey`, `Ride`, `Stop`), the
  port `JourneyPlanner` (`async plan(query) -> list[Journey]`), the errors it may raise
  (`PlannerOff`, `PlannerBusy`, `PlannerUnreachable`) and the use case `alternatives()`,
  which filters cancelled and earlier journeys, sorts them and turns errors into a
  reason the UI can say. Neither the UI nor the use case knows the provider.
- Each provider is an adapter under `escale_core.adapters`: the first is
  `TransitousPlanner` (MOTIS 2's `plan`, and `geocode` for a station without
  coordinates). Only it knows MOTIS's JSON.
- Cross-cutting rules are decorators that are planners themselves, composed in `app.py`:
  - `Gated`: asks nothing while the "Live trains from Transitous" source is off;
  - `Cached`: the same query within two minutes gets the same answer;
  - `Limited`: at most six requests a minute leave the app; beyond that, "busy";
  - `Fallback`: tries the next provider when one fails.
- Composition today: `Gated(Cached(Limited(TransitousPlanner())))`. The cache sits
  outside the limit, so an answer from the cache costs no request.

## Consequences

- Replacing Transitous, or adding a second provider behind `Fallback`, is a new adapter
  and one line in `app.py`; the domain, the use case and the sheet do not change.
- The limits live in the app, so they hold per device only; a shared service would need
  its own. Six a minute and two minutes of cache are guesses, to revisit with use.
- The domain keeps only what S042a shows and S042b needs to pick a journey. A provider
  that knows more (platforms, prices) needs the domain to grow first.
