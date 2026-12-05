# Add a place shared from a maps app

Found where to sleep in Google Maps or CoMaps? Make it a stay without typing its
address. Or give its point on the map to a booking you already have.

1. On Android, share the place to Escale and skip to step 3 ([Share to Escale on
   Android](share-to-escale-on-android.md)). On Linux, share it and copy what it shares.
2. In Escale, **Add** ▾ → **Scan or paste…**, paste, then **Continue**.
3. Escale shows the place it understood. Choose **Add as a stay**: the stay editor opens
   with its name and address; set the dates and save.

## Give the place to a booking you already have

An event or a restaurant typed by hand often has a name but no point on the map. Share
the place as above, then choose **Use for a booking…** instead of **Add as a stay**,
and pick the booking. It is offered when the trip on screen (else the current trip) has
an event, a restaurant table or a stay without coordinates.

The booking gets the shared place's coordinates, and its name, street and town where it
had none; what you typed stays. Its detail then offers **Open in a map app**.

## What Escale reads

Without the network:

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
