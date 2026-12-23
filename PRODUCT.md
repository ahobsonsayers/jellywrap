# Product

## Platform

web

## Stack

delegated: pylerplate base (uv, hatchling, typer CLI, FastAPI), serving a plain
HTML/CSS/JS page with no build step. SQLite cache for plays and metadata. Cards
are built in the browser and exported there as PNGs. Chosen because the output
is images, not a site, and a framework would only stand between the operator and
the layout.

## Users

One operator: the admin of a home Jellyfin server. He runs the app on
his own machine, picks a person from a dropdown, reads their cards, and exports
the pack. People who watched something this year only ever see the
images — they never open the app.

## Product Purpose

Turn a year of Jellyfin playback history into a recap worth sharing: a vertical
run of cards about one person, set honestly against everyone else on the server.
Success is a pack its subject wants to post, whose numbers survive being checked
by the person who knows the server.

## Positioning

Built from the Playback Reporting table, which is the only record of what was
actually played and for how long — and repaired before it is counted: wall-clock
durations capped at the item's runtime, rewinds merged, repeat plays of the same
item inside 30 days treated as one viewing. Every other recap reports inflated
hours because it trusts the raw duration column.

## Operating Context

Runs annually or per period, on the operator's machine, bound to localhost. Data
comes from the Jellyfin admin API; posters are downloaded and cached beside the
app; TMDB supplies actor portraits, which Jellyfin does not store. Configuration
is environment only. Recaps leave the app only as 2160×2700 PNGs, posted by the
person they describe.

## Capabilities and Constraints

Sixteen cards per pack: hours and a year curve, film and TV counts, top shows,
viewing streak, peak hour, sitting lengths, longest binge, genres, favourite cast
member, server total, most-watched films, most-watched shows, viewing twin, first
film and show, viewing age and character, and a roundup. Every card stands alone,
because any one may be posted alone.

Constraints: read-only against Jellyfin. No accounts, no hosting, no auth. No
music, books, or podcasts — the data contains only films and episodes. The
period dropdown defaults to the current year. `JELLYWRAP_CAN_SEE_OTHERS` controls
which users see other users in stats and the picker; unlisted users see only
themselves. A pack for someone else swaps the displayed username and leaves
`You` alone.

## Brand Commitments

Name: jellywrap. Voice: plain, factual, British spelling, no hype and no
superlatives the data cannot support. Only the operator and the pack's own owner are
ever named; every other account appears as its first and last character with
three asterisks between them.

## Evidence on Hand

Measured on 3 December 2026 against a home Jellyfin server (Jellyfin 12.4.0):
thousands of playback rows from May 2022 to December 2026, dozens of accounts,
thousands of distinct items, some no longer in the library. Playback durations
overstate media time by about 35% before capping.

## Product Principles

1. A number must survive being checked. Where the source data is wrong, repair it
   and say so on the card, rather than shipping the inflated figure.
2. The pack is the product. Any card may be posted alone, so each one carries its
   own period, its own subject, and enough context to read without the others.
3. Anonymity is a rendering rule, not a promise: the API never receives another
   account's real name, so no card can leak one by accident.
4. Copy is computed, never written. A sentence that is true in a draft and false
   in the data is worse than a plain one.
