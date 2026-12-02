# See the weather of your trips

Escale can show the forecast on the cards of your trip: the day's lowest and highest
temperature, and an icon for the weather around the time of the booking.

1. Open the main menu (☰) and choose **Preferences**.
2. Under **Online services**, turn on **Weather from MET Norway**.
3. Close the preferences.

The cards of the trip on screen gain a small chip, such as **14–22 °C**, for:

- the arrival of a train, flight, bus or ferry;
- a stay, an event or a table;
- a rental car's pick-up.

Good to know:

- The forecast reaches about nine days ahead. A booking further away has no chip yet.
- Only places whose coordinates Escale knows get a forecast. KDE Itinerary's extractor
  usually gives them for stations and airports.
- Only the places' coordinates are sent, to MET Norway (`api.met.no`), and only while
  the switch is on. A forecast is kept for an hour (longer when MET Norway says so),
  then checked again: when it has not changed, nothing is downloaded.
- The forecast is from MET Norway, under the CC BY 4.0 licence.
