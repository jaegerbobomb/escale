# Crossing a border

When a trip enters another country, the timeline shows a card where it happens, for
example "Entering United Kingdom" after a train from Paris ("Entrée au Royaume-Uni" in
French). The card lists only what is different from the country you left:

- **the currency**, when it is another one, with an approximate rate from the one you
  left: "Currency: XOF · 1 EUR ≈ 656 XOF";
- **the plugs**, when some of yours will not fit the sockets there. The card names the
  country's plug types and which of yours need an adapter;
- **the side traffic drives on**, when it changes.

When nothing differs, there is no card: Paris to Brussels keeps the euro, the same
plugs and the same side of the road. The time difference is not on the card: it is the
clock line next to it (see [Time zones and clock changes](time-zones-and-clock-changes.md)).

## From home

With a home country (see [Set your home country](../how-to/set-your-home-country.md)),
a trip that starts abroad starts with a card too: a flight from Paris to London shows
"Entering United Kingdom" from home, though no booking says where you left from. Without
one, the first country of a trip has no card, since Escale cannot tell what you came from.

The plugs are then always compared with home's: your chargers come from home, not from
the last country. France, then Switzerland, then Italy: the card for Italy says nothing
of plugs, as French plugs fit Italian sockets, even though Swiss ones would not. The
currency and the driving side are still compared with the country you left.

## Where the countries come from

Escale reads the country of each place of your bookings: the stations or airports of a
journey, a hotel, an event's venue, a rental car's pick-up and drop-off. KDE Itinerary's
extractor usually gives it. A place without a country is skipped, so a booking without
any gives no card rather than a guess.

## Where the facts come from

The currency, plugs and driving side of each country are in a table that ships with
Escale, made from [Wikidata](https://www.wikidata.org) (public domain, CC0). Nothing is
asked online when the card is shown. The table is rebuilt from time to time with
`tools/countries_from_wikidata.py`; a fact Wikidata is unsure about is left out.

## Which plugs fit

Plug types do not need to be the same letter to fit. A flat two-pin Europlug (type C)
fits most European sockets; the round French and German plugs (types E and F) are
almost always made to fit both countries' sockets. So France to Germany or Italy needs
no adapter, but France to Switzerland does for the larger French plugs, and France to
the United Kingdom does for all of them.

## Where the exchange rates come from

The rates ship with Escale too; nothing is asked online. They are:

- the euro's fixed parities, which never move: the CFA francs (XOF, XAF: 655.957 for
  one euro), the CFP franc, the Comorian franc, the Cape Verdean escudo and the
  convertible mark;
- the European Central Bank's reference rates (about thirty currencies), as they were
  the day your version of Escale was built. They are a few days or weeks old when you
  travel: enough to know roughly what a price is, not to change money.

A currency missing from both shows without a rate. Between two currencies other than
the euro, the rate goes through the euro.
