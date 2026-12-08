# Add a ticket's barcode from a picture, a PDF or the camera

For a booking whose code Escale did not get: a ticket kept as a screenshot, a boarding
pass PDF that the extractor could not read, a code sent as an image.

1. Open the booking (a train, bus, ferry, flight or event; stays have no ticket).
2. Click **Add barcode…** below **Show Ticket**. It is there only while the booking has
   no code.
3. Choose the picture (PNG, JPEG…) or the PDF.
4. If the file holds one code, Escale adds it and says **Barcode added.** If it holds
   several, pick the ticket's code in the list. **Show Ticket** now draws it.

The file is read on your computer, without network, and is not kept: only the code is,
in the booking, as KDE Itinerary keeps it.

## What can be read

QR, Aztec, PDF417 and Code 128 codes: what the full-screen ticket can draw. A Data
Matrix code, or another 1D code, is left out; if nothing else is in the file, Escale
says **No barcode found** and changes nothing.

## What it needs (Linux)

- The `barcodes` extra of `escale-core` (`zxing-cpp` and Pillow). From a source
  checkout: `uv sync --all-packages --extra barcodes`.
- For a PDF, `pdftoppm`: `sudo apt install poppler-utils` on Debian or Ubuntu.

Without the extra, **Add barcode…** is not shown.

## On a phone

- **Scan barcode** opens the camera. Fill the frame with the ticket's code and tap
  **Take picture**. The first time, Android asks whether Escale may use the camera. If
  you refuse, Escale says why it needs it and offers **Pick a picture…** instead. You
  can allow it later in the phone's settings.
- **Add barcode…** reads a picture, such as a screenshot.

A phone reads **QR codes and Code 128** only. When a picture holds no such code (it may
be an Aztec or PDF417 code, as on most rail tickets and boarding passes), or when it is a
PDF, the file waits in the **Inbox**. Open Escale on Linux to add its code there; the
booking reaches the phone through the sync. A scan that finds nothing keeps no picture:
take it again closer, or use a screenshot.

## While adding a booking

In the form of a new booking (**Add** → an event, a train…), the line above the fields
says **No barcode**. **Picture…** reads a file, and **Scan** (on a phone) opens the
camera. Once a code is found, the line says **Barcode: QR code**, and the code is saved
with the booking. For a museum ticket just bought, for instance: type its name and time,
scan its code, and save.
