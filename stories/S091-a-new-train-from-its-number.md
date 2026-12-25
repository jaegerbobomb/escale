---
id: S091
title: "A new train or bus from its number"
epic: import
depends_on: [S012, S030, S089]
status: done
bdd: true
updated: "2026-12-24"
---

## User story

> **As a** traveller adding a train by hand, **I want** to type its number, its day and
> where I board, and have Escale fill the rest, **so that** I do not copy the times and
> the stations from a timetable.

## Technical description

- In the editor of a new train or bus (S012, S030), **Look Up** next to the number, once
  the number, the date and the departure station are given: Escale asks Transitous for
  that number leaving that station that day (as S089 finds a train), then fills the
  departure time and platform, and offers the trip's later stops as the arrival to
  pick; picking one fills its station (name, coordinates) and its arrival time.
- Nothing is saved until the user saves the editor; a field the user typed is not
  overwritten without asking. Gated by "Live trains from Transitous": off, **Look Up**
  says so.
- Other kinds of booking, by what Escale can reach (checked 2026-12-24):
  - **Buses and coaches**: the same, in Transitous's data where an operator publishes it.
  - **Ferries**: only where an operator's timetable is in Transitous (some are; to check
    per crossing): the same editor action, shown only when found.
  - **Flights**: Escale has no flight schedule source (its airport table names
    airports, not flights); no look-up. A source would be an investigation of its own.
- Not in this story: looking a train up without knowing where one boards (MOTIS answers
  by stop, not by number alone).

## Acceptance Criteria

### Scenario: A TGV by its number

* **Given** a new train with number 8905, on 23 December, from Paris Montparnasse
* **When** the user chooses "Look Up"
* **Then** the departure is 17:34, and Saint-Nazaire at 20:34 is offered as the arrival

### Scenario: Live trains off

* **Given** the "Live trains from Transitous" source is off
* **When** the user chooses "Look Up"
* **Then** the editor says live trains are off, and nothing is asked

## Notes

- 2026-12-24 (proposed): from the maintainer ("à partir de son numéro que ses infos
  soient remplies automatiquement ... quelque soit le moyen de transport en fonction des
  infos accessibles à escale"). Flights are out for want of a source: said so rather
  than promised. To validate.
- 2026-12-24 (todo): validated by the maintainer ("je valide S090 et S091").
- 2026-12-24 (done): **Look Up** is the train's or bus's number field's button, in a new
  booking's editor and in an existing one's. It fills only fields left empty (a typed
  departure time stays); the stop the user picks is their answer, so it replaces the
  arrival. The stops are listed in the editor, under the number ("Where do you get
  off?"), not in a dialog above it: the maintainer turned down a dialog on a dialog.
  They stay listed when the editor is rebuilt for another width. Ferries
  get no **Look Up** yet: whether their operators' timetables are in Transitous was not
  checked crossing by crossing; buses ask Transitous for buses and coaches only.
