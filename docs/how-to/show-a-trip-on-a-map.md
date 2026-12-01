# Show a trip on a map

Escale does not draw maps itself: it hands the trip's places to the maps app you already
use, with the maps you already downloaded. The file is a KML file, which maps apps such
as Organic Maps or Google Earth open.

1. Open the trip, then the main menu (☰, top right).
2. Choose **Show on a map…**.
3. On a phone, pick your maps app in the share sheet. On a computer, choose where to save
   the `.kml` file, then open it with your maps app.

The map shows a pin for each place of the trip that has coordinates (stations, airports,
the stay, an event's venue, a table, a car's pick-up and drop-off), named with its
booking and time, and a line through them in the trip's order. A place you pass twice
has one pin.

Places without coordinates are left out. If none of the trip's places has any, Escale
says so and sends nothing; [complete a stay from OpenStreetMap](complete-a-stay-from-openstreetmap.md)
to give a stay its coordinates.

Nothing goes online: the maps app draws the places with its own maps, offline when they
are downloaded.
