# Follow your trains live

Escale can ask Transitous, a free and open public transport service, whether your
trains and buses run on time. It is off until you turn it on.

1. Open the main menu (☰), then **Preferences**.
2. Under **Online services**, turn on **Live trains from Transitous**.
3. Open your trip. Escale looks each train and bus up, and the **Refresh** button
   (↻, at the top) asks again.

A train's or bus's detail says, under **Live data**:

- **Live**: Transitous found it and follows it;
- **Not tracked**, and why: flights are not followed yet; live trains are off; Transitous
  does not know this train (the line or the time is not in its data); or there was no
  network at the last refresh.

On the timeline, a late train shows its booked time struck through and the expected
one in red, and the NEXT band counts down to the expected departure. A platform that
changed is shown in red. A train the operator cancelled becomes a red **Cancelled**
card. While the app is open, Escale asks again every two minutes for a train that leaves
within the next three hours or is under way; nothing is asked in the background.

**Refresh** is greyed out when there is nothing to ask: the service is off, or the
trip has no train or bus still to come. Its tooltip says which.

What is sent: the stations' coordinates (or their names), the day and time of your
trains, then the trip Transitous found. Nothing else about you or your bookings.
Coverage is best for SNCF trains, RER and Transilien, and NS; see
[Online services](../reference/online-services.md).
