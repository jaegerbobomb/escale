# Online services

Escale works without the Internet. A few features ask an online service. Each of these
is a *source* with its own switch in **Preferences › Online services**. Every source is
off until you turn it on, and Escale sends nothing to a source that is off.

| Source | What it does | What is sent | To whom |
|---|---|---|---|
| Places from OpenStreetMap | Completes a stay's address and contact; finds places to stay nearby | The hotel's name and town, or the place searched | Nominatim (nominatim.openstreetmap.org), Overpass (overpass-api.de) |
| Weather from MET Norway | Shows the forecast of your trips' places for the next days | The places' coordinates (4 decimals) | MET Norway (api.met.no) |
| Google Maps links | Reads a place shared from Google Maps as a stay | Each shared short link, once, its redirect not followed | Google (maps.app.goo.gl) |
| Live trains from Transitous | Finds your trains and buses and reads their live times, platforms and cancellations; finds other connections for a train or a bus | A station's coordinates (4 decimals) or name, a day and a time; then the trip found | Transitous (api.transitous.org) |
| Pass updates | Fetches the newer versions of your boarding passes (gate, seat, time) on "Refresh" and every 15 minutes during the trip | Each updatable pass's type, serial and token, and the time of the version kept | The issuer's web service, named in the pass (HTTPS only) |

Transitous is run by volunteers for free and open-source apps, on a best-effort basis.
Its data comes from the operators listed on transitous.org/sources and from
OpenStreetMap. Coverage measured on 2026-12-02: SNCF trains (TGV, OUIGO, TER), RER and
Transilien, NS in real time; SNCB in part; Eurostar timetables without real time.

## Not sources

- **Your Nextcloud** is the account you set up yourself (Preferences › Account). Escale
  reaches it to sync your trips and documents. It is not a switch here: remove the
  account to stop it.
- **Links** to a map or to a booking's "manage" page open in your browser or map app
  when you choose them. That app sends the request, not Escale.

## For developers

Sources are declared in `escale_core.sources` with their key, title, what they send and
the hosts they call; "Pass updates" lists none, as each pass names its issuer's host. An adapter raises `SourceOff` before any request when its source
is off. A test fails when a core module that can reach the network is not declared there.
