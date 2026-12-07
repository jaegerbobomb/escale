# Share to Escale on Android

Escale is in Android's share sheet: share a place, a KDE Itinerary export or a wallet
pass to it from another app.

| Shared from | What Escale does |
|---|---|
| Google Maps, CoMaps (a place) | Shows the place; **Add as a stay** opens the stay editor ([Add a shared place](add-a-shared-place.md)) |
| Files (an `.itinerary` export) | Shows its reservations to import, as **Import a file…** does |
| Files, mail (a `.pkpass` that is no trip: a museum pass, a loyalty card) | Shows the card, to keep in **Passes & programs** |
| Mail (a PDF ticket, an e-mail) | Keeps it in the **Inbox** for Escale on your Linux computer, which reads tickets ([below](#tickets-the-phone-cannot-read)) |

A Google Maps place is shared as a short link: turn on **Google Maps links** in
Preferences › Online services so that Escale can read it.

Only the Android app (the APK) is in the share sheet; on Linux, use **Open with
Escale** from your file manager, or **Add › Scan or paste…** for a place.

## Tickets the phone cannot read

Escale reads PDF tickets and e-mails on Linux only. On a phone, a shared one, or one
chosen with **Import a file…**, waits in the **Inbox**:

1. Share the ticket to Escale. Escale says it keeps the file for your computer.
2. With a Nextcloud connected, the file goes to `Escale/inbox/` in your Nextcloud files
   at the next sync. Its name is kept; a name already there gets " (2)".
3. On your Linux computer, open **My trips**: the **Inbox** card at the top lists the
   files. Choose **Import** on one: Escale shows what it found, as for any file. Once
   you add it, the file leaves the Inbox, on the computer, the phone and the Nextcloud.

A file Escale cannot read stays in the Inbox and in `Escale/inbox/`, so that you can
open it there and enter the booking by hand. The bin button removes a file from the
Inbox and from your Nextcloud, once you confirm with **Remove**.
