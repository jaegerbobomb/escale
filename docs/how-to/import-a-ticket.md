# Import a ticket

On Linux, with the ticket extractor installed
([how-to](install-the-ticket-extractor.md)):

1. Click **Add**, or open the menu next to it and choose **Import a file…**. On a narrow
   window, use the **+** button.
2. Choose the file: a PDF ticket, an Apple Wallet pass (`.pkpass`), a calendar file
   (`.ics`), a KDE Itinerary export (`.itinerary`), a booking e-mail (`.eml`, `.html`) or
   a picture of the ticket's code.
3. Check what Escale found: number, route, date, travellers.
4. Click **Add to trip** to save it, or **Cancel** to leave without saving anything. A
   booking with no stay and no journey, such as a concert, makes an outing: the sheet
   says **Add to: New outing** and the button **Add to outing**.

Nothing is saved before step 4.

If Escale finds nothing in the file, or cannot read it, the sheet says so. Click
**Add a booking** and choose the kind of booking: its editor opens empty, and says which
file it keeps ("Attached: coach.pdf"). When you save, the booking keeps that file as an
imported one does: for a train, a coach or a ferry, **Show Ticket** opens it; for a stay,
**Booking document**. Cancel, and nothing is kept.

On a phone, importing is not available: import the file on your Linux computer, and the
reservation reaches the phone through the sync.

## Import a newer file for a booking Escale has

A newer file for a booking already in Escale (the same reference, time and travellers)
updates it instead of adding it twice: for example a KDE Itinerary export made after you
scanned your boarding pass there. The file's values win over Escale's; a value the file
leaves empty keeps Escale's, so a seat corrected by hand stays unless the file gives
another one.

A boarding pass that KDE Itinerary scanned on its own often has only the flight's day,
no time, and the name in capitals. It still updates the flight Escale has when the
reference, the flight number, the traveller and the day match (a day apart at most);
the flight keeps its time. A copy of it that an import before 0.84.1 saved separately,
with no time and so in no trip, is removed then: the message says
**1 duplicate removed**.

Before you confirm, the booking's card says what will happen, under **In Escale**:
**Gets its ticket**, **Updated** or **Nothing new**. When nothing in the file is new,
the button says **Update**. Once confirmed, a message at the bottom says how many
bookings were added or updated, or that nothing was new.

## Move from KDE Itinerary

In KDE Itinerary, export your data to an `.itinerary` file (its export function),
then import that file in Escale as above. Escale reads it itself, without the ticket
extractor. The sheet lists the reservations it found, says how many documents (PDFs,
pictures) come with them, and the rail cards and other program memberships it holds
(kept in Passes & programs: see [Keep your rail cards](keep-your-rail-cards.md)). A
booking's Apple Wallet pass (a boarding pass) comes with its booking. It names what it
leaves out: the Apple Wallet passes no booking names, health certificates and KDE
Itinerary's settings. Escale groups the reservations into trips by itself; a file imported twice
adds nothing the second time.

Imported reservations, and a copy of each ticket file, are kept on this device under
`~/.local/share/escale`. Importing the same booking again does not duplicate it.

## Import a newer boarding pass

When the airline sends a newer version of an Apple Wallet pass (a new gate, a new
time), import it as above. It replaces the pass you had, and the booking takes the new
values. What you corrected yourself in the booking stays as you left it.
