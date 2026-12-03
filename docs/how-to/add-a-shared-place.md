# Add a place shared from a maps app

Found where to sleep in Google Maps or CoMaps? Make it a stay without typing its
address.

1. On Android, share the place to Escale and skip to step 3 ([Share to Escale on
   Android](share-to-escale-on-android.md)). On Linux, share it and copy what it shares.
2. In Escale, **Add** ▾ → **Scan or paste…**, paste, then **Continue**.
3. Escale shows the place it understood. Choose **Add as a stay**: the stay editor opens
   with its name and address; set the dates and save.

What Escale reads, without the network:

- a CoMaps or OsmAnd place (`geo:` link): its coordinates and its name;
- a full Google Maps link (`google.com/maps/place/…`): the name and address in it, and
  the coordinates when the link has them;
- a name on the first line and the address on the next ones.

The Google Maps app on Android shares only a short link (`maps.app.goo.gl/…`): the
place is in the page it leads to. Turn on **Google Maps links** in Preferences ›
Online services to let Escale ask Google once per link, without following it any
further: no cookie, no page read. Otherwise share the name and address as text.

With **Places from OpenStreetMap** on too, a place without coordinates gets them from
its name and town, so that its times are in the right time zone.
