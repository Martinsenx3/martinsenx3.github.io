# GolfAmigos course directory

Golf courses for the course search in the GolfAmigos app: one JSON file per
country in `v1/`, and `v1/index.json` with the number of courses and the
country names.

**Data © OpenStreetMap contributors.** This directory is built from
[OpenStreetMap](https://www.openstreetmap.org/copyright) and is available
under the [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
You may copy, share and adapt it if you credit OpenStreetMap contributors and
share what you build from it under the same licence.

Each course is `[osmId, name, town, lat, lon, holes, englishName?]`, where
`osmId` is the OpenStreetMap object (`w123` = way 123, `r45` = relation 45),
`town` is the nearest town in OpenStreetMap, and `holes` is `0` or a list of
`[par, strokeIndex]` per hole (stroke index `0` when the map has none).
Course Rating and Slope are not part of OpenStreetMap and not in these files.

The greens for GPS distances are in `v1/g/<country>.json`, apart from the
course list so a search does not download them: `g` maps each `osmId` to
`[lat, lon, greens]`, where `greens` is a list of
`[hole, frontLat, frontLon, backLat, backLon]`: where the hole's line of play,
as mapped from tee to green, enters and leaves the green, as offsets from
`lat, lon` in units of 0.00001°. A course has greens only where mappers have drawn
the holes and greens, and only for hole numbers 1–18 used once on that course.
A hole belongs to the course whose area it lies in. Where course areas overlap, it
goes with the holes it follows on from (each green next to the following tee), or
to the course its `golf:course:name` names.

Found a mistake? Fix it in OpenStreetMap; the next build picks it up.
