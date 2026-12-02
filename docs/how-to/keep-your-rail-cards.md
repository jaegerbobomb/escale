# Keep your rail cards

Escale keeps your discount cards and passes (a rail card, an Interrail pass, a loyalty
programme, a museum's annual pass in Apple Wallet's `.pkpass` format) with their
barcode, so you can show them at a ticket check, offline.

## Add a card

1. Import the card's file as you would a ticket (**Add**, or **Open with Escale**): the
   PDF or pass your operator sent. KDE Itinerary exports (`.itinerary`) bring their
   cards too.
2. The sheet says **Card found**, with its member, number and validity. Choose **Add**.

A `.pkpass` that is a booking (a boarding pass, a train ticket) goes to your trips as
before; one that belongs to no trip becomes a card. Importing the same card again
(same programme and number, or the same pass), a renewal for instance, replaces the
old one.

## Show a card

1. Open the main menu (☰, top right) and choose **Passes & programs**.
2. Choose the card: its barcode is shown large, on white, with its number. Without a
   barcode, the number is shown large instead.

Valid cards come first; an expired one is dimmed and says when it expired.

## Remove a card

Open the card, choose **Remove this card…**, then **Remove**.

## On your other devices

With your Nextcloud connected ([Connect your Nextcloud](connect-your-nextcloud.md)),
each sync puts your cards in the `Escale/programs` folder of your files and brings in
those added on your other devices. A card removed on one device is removed everywhere.
If the same card was changed on two devices before they synced, the version that
reached Nextcloud first is kept.
