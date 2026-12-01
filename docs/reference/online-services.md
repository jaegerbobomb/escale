# Online services

Escale works without the Internet. A few features ask an online service. Each of these
is a *source* with its own switch in **Preferences › Online services**. Every source is
off until you turn it on, and Escale sends nothing to a source that is off.

| Source | What it does | What is sent | To whom |
|---|---|---|---|
| Places from OpenStreetMap | Completes a stay's address and contact; finds places to stay nearby | The hotel's name and town, or the place searched | Nominatim (nominatim.openstreetmap.org), Overpass (overpass-api.de) |
| Weather from MET Norway | Shows the forecast of your trips' places for the next days | The places' coordinates (4 decimals) | MET Norway (api.met.no) |

## Not sources

- **Your Nextcloud** is the account you set up yourself (Preferences › Account). Escale
  reaches it to sync your trips and documents. It is not a switch here: remove the
  account to stop it.
- **Links** to a map or to a booking's "manage" page open in your browser or map app
  when you choose them. That app sends the request, not Escale.

## For developers

Sources are declared in `escale_core.sources` with their key, title, what they send and
the hosts they call. An adapter raises `SourceOff` before any request when its source
is off. A test fails when a core module that can reach the network is not declared there.
