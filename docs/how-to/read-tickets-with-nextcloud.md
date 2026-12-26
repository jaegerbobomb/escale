# Read tickets with your Nextcloud

Escale reads PDF tickets with KDE's `kitinerary-extractor`, which runs on Linux only.
On a phone, your Nextcloud can read them instead, with the app **Automated kitinerary
parsing** (Nextcloud 32 to 35).

## Set it up once, on your Nextcloud

1. Install the app: **Apps › Tools › Automated kitinerary parsing** (an administrator
   does this).
2. In **Files**, open the `Escale` folder and create a `Reader` folder in it, if Escale
   has not made it yet.
3. Give the `Reader` folder a tag: open its details, **Tags**, and type a name such as
   `Escale reader`.
4. In **Personal settings › Flow**, add a **Kitinerary** flow:
   - **When**: *File created*;
   - **and**: *File system tag* *is tagged* `Escale reader`;
   - the calendar: any of yours (Escale removes what the app writes there).

Choose only *File created*: with *File updated* too, the app reads each file twice.

## Read a ticket from the phone

Share the PDF to Escale, or open it with Escale. The sheet that says Escale cannot read
it offers **Read with my Nextcloud**: Escale puts the file in `Escale/Reader`, takes the
booking the app found, and removes the file and the app's events. You then see the usual
sheet to add the booking.

If the app found nothing (it is not set up, or the file holds no ticket it knows),
Escale says so. The file stays in the Inbox: add the booking by hand, or import it from
Escale on your computer.

You can also read a file waiting in the Inbox: **My trips › Inbox › Read**.

## What leaves your phone

The ticket goes to your own Nextcloud only, as the files Escale syncs already do. It is
deleted from there once it has been read.
