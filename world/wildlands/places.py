"""
Orte: Gebiete aus normalen Räumen (Städte, Höhlen, Dungeons), die an die
Wildnis angeschlossen sind.

Die Räume liegen auf einer Karte des Contribs `grid/xyzgrid` und benutzen
zugleich `grid/extended_room` für Zustände, Details und jahreszeitliche
Beschreibungen.

Einstellungen eines Gebiets stehen in den `options` seiner XYZ-Karte unter
dem Schlüssel "wildlands":

    "options": {
        "wildlands": {
            "world": "world.nereid",   # Welt, deren Wetter und Sätze gelten
            "weather_at": (18, 5),     # Stelle im Wetterfeld (Wildniskoordinate)
            "biome": "grass",          # Biom, dessen Klima gilt
            "height": 2,               # Höhenlevel 0-9
            "outdoor": True,           # Standard für alle Räume des Gebiets
            "kind": "strasse",         # Standard-Art der Außenräume
        }
    }

Alle Außenräume eines Gebiets haben dasselbe Wetter. Ohne "weather_at" hat
das Gebiet kein Wetter.

Einzelne Räume können im Prototyp abweichen, über die Attribute `outdoor`
(drinnen oder draußen), `place_kind` (Art für die Satzauswahl, z.B. "platz"),
`shelter` (Windschutz in Stufen) und `weather_auto` (False = keine
automatischen Wettersätze, nur `$state(...)` in der Beschreibung).

Ein Raum kann zu einem Revier gehören (Attribut `territory` im Prototyp):
einer Gruppe von Räumen, in denen Gegner eines Bestands leben (siehe
`world/bestaende.py`). Nach jedem `spawn` trägt er es als Marke in der
Gruppe `revier`. Ein Revier ist etwas anderes als das Gebiet oben.

"""

import re

from evennia import DefaultExit
from evennia.contrib.base_systems.german import GermanObjectMixin
from evennia.contrib.grid import wilderness
from evennia.contrib.grid.extended_room.extended_room import ExtendedRoom
from evennia.contrib.grid.xyzgrid.xyzroom import (
    MAP_X_TAG_CATEGORY,
    MAP_Y_TAG_CATEGORY,
    MAP_Z_TAG_CATEGORY,
    XYZExit,
    XYZRoom,
)
from evennia.objects.models import ObjectDB
from evennia.prototypes.spawner import spawn
from evennia.utils import create, logger

from .rooms import DIRECTIONS, exits_line, portal_phrase
from .weather import season, time_of_day
from .world import STEPS, Site, get_world

# unsere Namen -> Namen, die Extended Room erwartet (für desc_<jahreszeit> usw.)
_SEASON_NAMES = {
    "winter": "winter",
    "fruehling": "spring",
    "sommer": "summer",
    "herbst": "autumn",
}
_TIME_NAMES = {"nacht": "night", "morgen": "morning", "tag": "afternoon", "abend": "evening"}

OPPOSITE = {
    "north": "south",
    "northeast": "southwest",
    "east": "west",
    "southeast": "northwest",
    "south": "north",
    "southwest": "northeast",
    "west": "east",
    "northwest": "southeast",
}

# zusätzliche Richtungen, die es nur in Orten gibt
PLACE_DIRECTIONS = dict(DIRECTIONS)
PLACE_DIRECTIONS.update(
    {
        "up": (("hoch", "rauf", "oben"), "Oben", "Unten"),
        "down": (("runter", "unten"), "Unten", "Oben"),
    }
)


def prepare_prototypes(prototypes, room_parent, exit_parent):
    """
    Bereitet die Prototypen einer XYZ-Karte vor.

    Setzt die Eltern-Prototypen für Räume und Ausgänge und schützt
    `$state(...)` in Texten. Ohne den Schutz würde Evennia die Funktion schon
    beim Erzeugen des Raumes auswerten wollen und daran scheitern; sie soll
    aber erst beim Ansehen des Raumes ausgewertet werden.

    Args:
        prototypes (dict): `{(x, y): {...}, (x, y, richtung): {...}}`.
        room_parent, exit_parent (dict): Eltern-Prototypen mit `typeclass`.

    Returns:
        dict: Dieselben Prototypen, verändert.

    """
    for key, prototype in prototypes.items():
        prototype["prototype_parent"] = room_parent if len(key) == 2 else exit_parent
        for name, value in prototype.items():
            if isinstance(value, str):
                prototype[name] = value.replace("$$state(", "$state(").replace(
                    "$state(", "$$state("
                )
    prototypes.setdefault(("*", "*", "*"), {"prototype_parent": exit_parent})
    return prototypes


def weather_states(state):
    """
    Raumzustände aus einem Wetterzustand, für `$state(...)` in Beschreibungen.

    Beispiele: "regen" bei jeder Art Regen, "schnee" bei jedem Schneefall,
    dazu die genaue Stufe ("niesel", "wolkenbruch"), "boeig", "sturm",
    "nebel", "gewitter", "nass", "verschneit", die Temperaturstufe ("frost"),
    die Bewölkung ("klar"), Tageszeit ("nacht") und Jahreszeit ("winter").

    """
    states = {state["tageszeit"], state["jahreszeit"]}
    if "niederschlag" not in state:
        return states
    precipitation = state["niederschlag"]
    if precipitation in ("niesel", "regen", "wolkenbruch"):
        states.update(("regen", precipitation))
    elif precipitation in ("schnee", "starkschnee"):
        states.update(("schnee", precipitation))
    if state["wind"] != "still":
        states.add(state["wind"])
    if state["nebel"] == "ja":
        states.add("nebel")
    if state["gewitter"] == "ja":
        states.add("gewitter")
    if state["boden"] == "nass":
        states.add("nass")
    elif state["boden"] == "schnee":
        states.add("verschneit")
    states.add(state["temperatur"])
    states.add(state["himmel"])
    return states


# Das Attribut, aus dem ein Raum sein Revier liest, und die Gruppe seiner Marke.
TERRITORY_ATTRIBUTE = "territory"
TERRITORY_TAG_CATEGORY = "revier"


class PlaceRoom(GermanObjectMixin, XYZRoom, ExtendedRoom):
    """
    Raum in einem Ort. Verbindet XYZRoom (Koordinaten, Kartenanzeige) mit
    ExtendedRoom (Zustände, Details, Beschreibungen je Jahreszeit) und
    ergänzt für Außenräume das Wetter. Das Mixin aus dem Contrib `german`
    steht vorn und zählt Dinge im Raum mit Artikel und im richtigen Fall auf.

    """

    def at_object_post_spawn(self, prototype=None):
        """
        Evennia ruft das nach jedem `spawn`, der den Raum anlegt oder ändert.
        Hat der Prototyp ihm eine andere Klasse gegeben (ein Verhalten aus
        dem Karteneditor, oder keins mehr), tauscht er sie sofort aus, wie
        `PlaceExit`, und die neue Klasse macht hier weiter. Dabei laufen ihre
        Erstellungs-Hooks (`at_object_creation`), und die Befehlssätze der
        alten Klasse fallen weg; Attribute und Marken bleiben.
        Der Raum macht aus seinem Revier (Attribut `territory`) die Marke in
        der Gruppe `revier`; ohne Revier hat er keine. In den Prototyp
        gehört deshalb nur das Attribut, keine Marke: Marken im Prototyp
        ersetzten beim Aktualisieren alle Marken des Raums, auch die seiner
        Koordinaten.

        Args:
            prototype (dict, optional): Der Prototyp, wenn ein vorhandener
                Raum aktualisiert wurde.

        """
        if self.typeclass_path != self.__class__.path:
            self.swap_typeclass(
                self.typeclass_path,
                clean_attributes=False,
                run_start_hooks="all",
                clean_cmdsets=True,
            )
            return self.at_object_post_spawn(prototype=prototype)
        super().at_object_post_spawn(prototype=prototype)
        territory = self.attributes.get(TERRITORY_ATTRIBUTE) or ""
        if self.tags.get(category=TERRITORY_TAG_CATEGORY, return_list=True) != (
            [territory] if territory else []
        ):
            self.tags.clear(category=TERRITORY_TAG_CATEGORY)
            if territory:
                self.tags.add(territory, category=TERRITORY_TAG_CATEGORY)
        self.restock()

    def restock(self):
        """
        Legt die festen Dinge des Raums (Attribut `fixed_items`, je Ding der
        Name seines Prototyps) neu hinein, soweit nicht genug Dinge dieses
        Prototyps im Raum liegen. Was jemand mitgenommen hat, behält er.
        Ein Prototyp, den es nicht gibt, kommt ins Log und hält nichts auf.

        Returns:
            list: Die Dinge, die neu entstanden sind.

        """
        wanted = {}
        for key in self.attributes.get("fixed_items") or []:
            wanted[key] = wanted.get(key, 0) + 1
        created = []
        for key, count in wanted.items():
            there = sum(
                1 for obj in self.contents if obj.tags.has(key.lower(), category="from_prototype")
            )
            for _ in range(count - there):
                try:
                    obj = spawn(key)[0]
                except Exception as error:  # noqa: BLE001 – ein falscher Prototyp hält nichts auf
                    logger.log_err(f"Raum {self.key} (#{self.id}): festes Ding {key}: {error}")
                    break
                obj.location = self
                created.append(obj)
        return created

    def at_revier_reset(self, territory):
        """
        Hook für den Reset eines Reviers (`world/reset.py`): Die festen
        Dinge kommen zurück, soweit sie fehlen.

        Args:
            territory (str): Das Revier, das zurückgesetzt wird.

        """
        self.restock()

    @property
    def area(self):
        """Einstellungen des Gebiets, siehe Modulbeschreibung."""
        try:
            xymap = self.xyzgrid.get_map(self.xyz[2])
        except Exception:
            return {}
        return (xymap.options or {}).get("wildlands", {}) if xymap else {}

    @property
    def world(self):
        path = self.area.get("world")
        return get_world(path) if path else None

    @property
    def is_outdoor(self):
        outdoor = self.db.outdoor
        return bool(self.area.get("outdoor", False) if outdoor is None else outdoor)

    def get_site(self):
        """
        Standort für das Wetter, oder None für Innenräume und Gebiete ohne
        Wetter.

        """
        area = self.area
        world = self.world
        if not world or not self.is_outdoor or not area.get("weather_at"):
            return None
        climate = next(
            (biome for biome in world.biomes.values() if biome.key == area.get("biome")), None
        )
        return Site(
            coordinates=tuple(area["weather_at"]),
            biom=self.db.place_kind or area.get("kind", "strasse"),
            height=area.get("height", climate.height if climate else 2),
            moisture=climate.moisture if climate else 0.0,
            warmth=climate.warmth if climate else 0.0,
            shelter=self.db.shelter or 0,
        )

    def get_weather_site(self):
        """`(welt, standort)` für Wetterbefehle und -meldungen, oder None."""
        site = self.get_site()
        return (self.world, site) if site else None

    # Kalender: derselbe wie in der Wildnis

    def _now(self):
        world = self.world
        if world:
            return world.now()
        from evennia.utils import gametime

        return gametime.gametime(absolute=True)

    def get_time_of_day(self):
        return _TIME_NAMES[time_of_day(self._now())]

    def get_season(self):
        return _SEASON_NAMES[season(self._now())]

    # Zustände: gespeicherte und berechnete

    @property
    def room_states(self):
        states = set(super().room_states)
        t = self._now()
        site = self.get_site()
        if site:
            states.update(weather_states(self.world.site_state(site, t)))
        else:
            states.update((time_of_day(t), season(t)))
        return sorted(states)

    def get_display_desc(self, looker, **kwargs):
        desc = super().get_display_desc(looker, **kwargs)
        # ein $state(...), das gerade nicht zutrifft, hinterlässt eine Lücke
        desc = re.sub(r" {2,}", " ", desc).strip()
        site = self.get_site()
        if site and self.db.weather_auto is not False:
            world = self.world
            t = world.now()
            sentences = world.describe_weather(site.coordinates, t, site=site)
            sentences += world.describe_weather(site.coordinates, t, topics=("nebel",), site=site)
            if sentences:
                desc = f"{desc} {' '.join(sentences)}"
        return desc

    def get_detail(self, key, looker=None):
        detail = super().get_detail(key, looker=looker)
        if detail:
            return detail
        site = self.get_site()
        if site:
            return self.world.weather_details(site, self.world.now()).get(key.strip().lower())
        return None

    def get_display_exits(self, looker, **kwargs):
        return exits_line(self, looker, PLACE_DIRECTIONS, **kwargs)

    def filter_visible(self, obj_list, looker, **kwargs):
        """
        Evennia-Hook: was ein Betrachter sieht. Wie bei Evennia, nur ohne
        Vorkommen; die zeigt `get_display_things` als Sätze je Art.
        """
        from typeclasses.deposits import Deposit

        return [
            obj
            for obj in super().filter_visible(obj_list, looker, **kwargs)
            if not isinstance(obj, Deposit)
        ]

    def get_display_things(self, looker, **kwargs):
        """
        Evennia-Hook für die Dinge im Raum: erst die Sätze zu den Vorkommen
        (`typeclasses.deposits.deposit_sentences`), dann wie gewohnt
        „Du siehst: …“.
        """
        from typeclasses.deposits import deposit_sentences

        things = super().get_display_things(looker, **kwargs)
        return "\n".join([*deposit_sentences(self, looker), *([things] if things else [])])


class PlaceExit(XYZExit):
    """Ausgang innerhalb eines Ortes, mit deutschen Richtungsnamen."""

    def at_object_creation(self):
        super().at_object_creation()
        self.add_german_aliases()

    def feature_words(self):
        """
        Stichwörter, unter denen man den Ausgang außer seiner Richtung
        findet; Unterklassen geben welche, etwa eine Tür ihr Wort.

        Returns:
            list: Die Wörter, klein.

        """
        return []

    def sync_feature_words(self):
        """
        Gleicht die Stichwörter mit `feature_words` ab: Neue kommen dazu, die
        einer früheren Klasse oder eines früheren Worts verschwinden. Welche
        es waren, steht in `db.feature_words`.
        """
        old = self.db.feature_words or []
        new = list(self.feature_words())
        aliases = self.aliases.all()
        for word in old:
            if word not in new and word in aliases:
                self.aliases.remove(word)
        missing = [word for word in new if word not in self.aliases.all()]
        if missing:
            self.aliases.add(missing)
        self.db.feature_words = new

    def at_object_post_spawn(self, prototype=None):
        """
        Nach einem `spawn`, der den Ausgang anlegt oder ändert. Hat der
        Prototyp ihm eine andere Klasse gegeben (aus einem Weg wird eine
        Tür), tauscht er sie sofort aus: Evennias `spawn` schreibt nur den
        Namen der Klasse, das Objekt bliebe bis zum Neuladen das alte. Danach
        gleicht er seine Stichwörter ab.

        Args:
            prototype (dict, optional): Der Prototyp, wenn ein vorhandener
                Ausgang aktualisiert wurde.

        """
        super().at_object_post_spawn(prototype=prototype)
        if self.typeclass_path != self.__class__.path:
            self.swap_typeclass(self.typeclass_path, clean_attributes=False, run_start_hooks="all")
        self.sync_feature_words()

    def add_german_aliases(self):
        aliases = PLACE_DIRECTIONS.get(self.key, ((),))[0]
        if aliases:
            self.aliases.add(list(aliases))

    def get_display_name(self, looker=None, **kwargs):
        return PLACE_DIRECTIONS.get(self.key, ((), self.key))[1]


class GateExit(DefaultExit):
    """
    Ausgang aus einem Ort in die Wildnis. Wird von `sync_portals` aus den
    Zugängen der Welt angelegt, nicht von Hand.

    Attributes (db):
        wild_name (str): Name der Wildnis.
        wild_coordinates (tuple): Feld vor dem Tor.
        gate_name (str): Name des Zugangs, z.B. "Nordtor".
        gate_gender (str): Geschlecht des Namens, "m", "f" oder "n".

    """

    def get_display_name(self, looker=None, **kwargs):
        name = PLACE_DIRECTIONS.get(self.key, ((), self.key))[1]
        return f"{name} (hinaus)"

    def at_traverse(self, traversing_object, target_location):
        if not traversing_object.at_pre_move(None):
            return False
        name = traversing_object.get_display_name(None)
        origin = traversing_object.location
        gate = portal_phrase(self.db.gate_name or "Tor", self.db.gate_gender)
        if not wilderness.enter_wilderness(
            traversing_object, coordinates=tuple(self.db.wild_coordinates), name=self.db.wild_name
        ):
            traversing_object.msg("Der Weg hinaus ist versperrt.")
            return False
        if origin:
            origin.msg_contents(f"{name} verlässt den Ort durch {gate}.")
        traversing_object.location.msg_contents(
            f"{name} kommt durch {gate} heraus.", exclude=[traversing_object]
        )
        traversing_object.at_post_move(origin)
        return True


AREA_SETTINGS = ("world", "weather_at", "biome", "height", "outdoor", "kind")


def area_problems(name, area):
    """
    Sucht Fehler in den Einstellungen eines Ortes (dem Eintrag "wildlands" in
    den `options` seiner Karte). Ein Tippfehler dort fiele sonst nicht auf:
    der Ort hätte einfach kein Wetter.

    Args:
        name (str): Name des Ortes, für die Meldungen.
        area (dict): Die Einstellungen.

    Returns:
        list: Meldungen als Text. Leer, wenn alles passt.

    """
    problems = [
        f"Ort '{name}': unbekannte Einstellung '{key}'." for key in area if key not in AREA_SETTINGS
    ]
    path = area.get("world")
    if not path:
        if area.get("weather_at"):
            problems.append(f"Ort '{name}': 'weather_at' ohne 'world'.")
        return problems
    try:
        world = get_world(path)
    except (ImportError, AttributeError):
        problems.append(f"Ort '{name}': Welt '{path}' lässt sich nicht laden.")
        return problems
    # Die Stelle muss kein betretbares Feld sein (eine Stadt liegt innerhalb
    # ihrer Mauern), aber auf der Karte liegen.
    weather_at = area.get("weather_at")
    if weather_at:
        x, y = weather_at
        if not (0 <= x < world.maps.width and 0 <= y < world.maps.height):
            problems.append(
                f"Ort '{name}': 'weather_at' {tuple(weather_at)} liegt außerhalb der Karte"
                f" von {path}."
            )
    biome = area.get("biome")
    if biome and biome not in (entry.key for entry in world.biomes.values()):
        problems.append(f"Ort '{name}': Biom '{biome}' gibt es in {path} nicht.")
    height = area.get("height", 0)
    if not isinstance(height, int) or not 0 <= height <= 9:
        problems.append(f"Ort '{name}': Höhe {height} liegt nicht zwischen 0 und 9.")
    return problems


def check_areas():
    """
    Prüft die Einstellungen aller Orte, die im XYZ-Gitter registriert sind.
    Läuft beim Serverstart; Meldungen stehen dann im Protokoll.

    Returns:
        list: Meldungen als Text.

    """
    from evennia.contrib.grid.xyzgrid.xyzgrid import get_xyzgrid

    problems = []
    for xymap in get_xyzgrid().all_maps():
        area = (xymap.options or {}).get("wildlands")
        if area is not None:
            problems.extend(area_problems(xymap.Z, area))
    for problem in problems:
        logger.log_warn(f"wildlands: {problem}")
    return problems


def find_place_room(xyz):
    """
    Raum an einer XYZ-Koordinate, oder None, wenn er nicht gespawnt ist.

    Gesucht wird über die Marken der Koordinate, nicht über die Klasse des
    Raums. `XYZRoom.objects.get_xyz` findet nur Klassen, deren Modul schon
    geladen ist; ein Raum mit eigenem Verhalten (etwa aus
    `world/nereid/raeume/`) fehlte deshalb beim Serverstart, und sein
    Zugang aus der Wildnis bekam keinen Ausgang zurück.

    Args:
        xyz (tuple): X, Y und der Name der Karte.

    Returns:
        Object or None: Der Raum.

    """
    x, y, z = xyz
    found = ObjectDB.objects.all()
    for key, category in (
        (x, MAP_X_TAG_CATEGORY),
        (y, MAP_Y_TAG_CATEGORY),
        (z, MAP_Z_TAG_CATEGORY),
    ):
        found = found.filter(db_tags__db_key__iexact=str(key), db_tags__db_category=category)
    rooms = [obj for obj in found.distinct()[:2] if isinstance(obj, XYZRoom)]
    return rooms[0] if len(rooms) == 1 else None


def sync_portals(world_path, wilderness_name):
    """
    Legt für jeden Zugang einer Welt den Ausgang zurück in die Wildnis an.

    Kommt man nach Süden gehend durch das Nordtor herein, führt im Torraum
    der Ausgang "north" auf das Feld nördlich des Tores. Vorhandene Ausgänge
    werden aktualisiert, die Funktion kann beliebig oft laufen.

    Returns:
        list: Meldungen über fehlende Zielräume.

    """
    world = get_world(world_path)
    problems = []
    for coordinates, portal in world.portals.items():
        for direction, xyz in portal.targets.items():
            room = find_place_room(xyz)
            if not room:
                problems.append(f"Zugang '{portal.name}': Raum {xyz} gibt es (noch) nicht.")
                continue
            key = OPPOSITE[direction]
            dx, dy = STEPS[direction]
            outside = (coordinates[0] - dx, coordinates[1] - dy)
            exit_obj = next(
                (obj for obj in room.contents if isinstance(obj, GateExit) and obj.key == key),
                None,
            )
            if not exit_obj:
                exit_obj = create.create_object(
                    GateExit,
                    key=key,
                    location=room,
                    destination=room,
                    aliases=[alias for alias in PLACE_DIRECTIONS[key][0]] + [_short(key)],
                    report_to=None,
                )
            exit_obj.db.wild_name = wilderness_name
            exit_obj.db.wild_coordinates = outside
            exit_obj.db.gate_name = portal.name
            exit_obj.db.gate_gender = portal.gender
    for problem in problems:
        logger.log_warn(f"wildlands: {problem}")
    return problems


def _short(key):
    """Übliches Kürzel einer Richtung ("north" -> "n")."""
    return {
        "north": "n",
        "northeast": "ne",
        "east": "e",
        "southeast": "se",
        "south": "s",
        "southwest": "sw",
        "west": "w",
        "northwest": "nw",
    }[key]
