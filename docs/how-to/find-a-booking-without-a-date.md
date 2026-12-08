# Find a booking without a date

Every booking Escale keeps shows somewhere: in a trip, in an outing, or in the list of
bookings without a date.

## A booking known only by its day

A boarding pass that KDE Itinerary scanned on its own often has the flight's day but no
time. Escale puts it on that day, in its trip, after what has a time that day. Its card
shows `--:--` instead of an hour, and its detail says **Day: … · time not known**. Its
ticket opens as any other. In your calendar it is an all-day event.

To give it its time, open it and click **Edit**.

## A booking with no date at all

When Escale could read no date at all for a booking, it cannot put it on a day, so it is
in no trip. **My trips** then ends with a **Without a date** card:

1. Open **My trips**, and click **Without a date** at the end of the list.
2. Click the booking.
3. Click **Edit** to give it a date: it then joins its trip. Or open the booking's menu
   (⋮) and choose **Delete Booking…**.
