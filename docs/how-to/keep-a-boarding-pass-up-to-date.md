# Keep a boarding pass up to date

Some airlines and rail operators update the boarding pass they gave you: a new gate, a
new seat, a new time. When the pass allows it, Escale can fetch the newer version and
update the booking.

## Before you start

- The booking was imported from an Apple Wallet pass (`.pkpass`) whose issuer offers
  updates. Not every pass does; the booking's detail tells you (below).
- Escale on Linux. On a phone, the updated booking arrives through your Nextcloud.

## Turn pass updates on

1. Open **Preferences › Online services**.
2. Turn on **Pass updates**.

Escale then asks the issuer of each updatable pass of the trip for a newer version. The
issuer learns that the pass is still in use: that is why the switch is off until you
turn it on.

## Get the newer version

- Press **Refresh** in the header bar of the trip, or
- leave Escale open during the trip: it asks every 15 minutes.

A newer version replaces the old pass and updates the booking. What you changed in the
booking yourself is kept. The next sync sends the new times to your calendar and your
other devices.

## Check that a pass is followed

Open the booking. Under **Live data**:

- "Pass updates: newer versions come from the issuer": the pass is followed.
- "Pass not updated: …": the last ask failed, and why (no network, the issuer refused
  the pass's token). The booking keeps its last version.
