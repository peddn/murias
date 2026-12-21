"""
Provider, Raum und Ausgang für die Wildnis.

- `WildlandsMapProvider` verbindet das Wilderness-Contrib mit einer
  Weltdefinition. Er wird vom Contrib in der Datenbank gespeichert und hält
  deshalb nur den Python-Pfad der Welt.
- `WildlandsRoom` berechnet Beschreibung und Details bei jedem `look` neu.
- `WildlandsExit` prüft, ob ein Schritt Klettern oder Schwimmen verlangt.

"""

from evennia.contrib.base_systems.german import GermanObjectMixin, noun_phrase
from evennia.contrib.grid.wilderness.wilderness import (
    WildernessExit,
    WildernessMapProvider,
    WildernessRoom,
    get_new_coordinates,
)
from evennia.utils.utils import iter_to_str

from .world import CLIMB, SWIM, WALK, get_world

# Schlüssel des Ausgangs -> (Kürzel und Namen zum Eingeben, Anzeigename, Gegenrichtung)
DIRECTIONS = {
    "north": (("norden",), "Norden", "Süden"),
    "northeast": (("no", "nordosten"), "Nordosten", "Südwesten"),
    "east": (("o", "osten"), "Osten", "Westen"),
    "southeast": (("so", "südosten"), "Südosten", "Nordwesten"),
    "south": (("süden",), "Süden", "Norden"),
    "southwest": (("südwesten",), "Südwesten", "Nordosten"),
    "west": (("westen",), "Westen", "Osten"),
    "northwest": (("nordwesten",), "Nordwesten", "Südosten"),
}

# Fortbewegungsart -> (Verb für andere im Raum, Hinweis wenn man nur geht, Zusatz am Ausgang)
MOVEMENT_TEXT = {
    WALK: ("geht", "", ""),
    CLIMB: (
        "klettert",
        "Dort ist es zu steil zum Gehen. Du müsstest klettern (|wklettere <richtung>|n).",
        "klettern",
    ),
    SWIM: (
        "schwimmt",
        "Dort ist das Wasser zu tief zum Gehen. Du müsstest schwimmen (|wschwimme <richtung>|n).",
        "schwimmen",
    ),
}


BLOCKED_TEXT = "In diese Richtung geht es nicht weiter."


def portal_phrase(name, gender="n"):
    """
    Name eines Zugangs mit bestimmtem Artikel im Akkusativ, für Meldungen wie
    "geht durch das Nordtor".

    Args:
        name (str): Name des Zugangs, z.B. "Nordtor".
        gender (str): Geschlecht des Namens, "m", "f" oder "n".

    Returns:
        str: Zum Beispiel "das Nordtor", "die Pforte", "den Durchgang".

    """
    return noun_phrase(name, gender or "n", case="akk", definite=True)


def exits_line(room, looker, order, **kwargs):
    """
    Die Zeile "Ausgänge: ..." eines Raumes, für Wildnis und Orte gleich.

    Args:
        room (DefaultRoom): Der Raum.
        looker (DefaultObject): Wer hinsieht.
        order (iterable): Schlüssel der Ausgänge in der gewünschten
            Reihenfolge. Andere Ausgänge stehen am Ende.
        **kwargs: Wie bei `get_display_exits`.

    Returns:
        str: Die Zeile, oder "" ohne sichtbare Ausgänge.

    """
    order = list(order)
    exits = room.filter_visible(room.contents_get(content_type="exit"), looker, **kwargs)
    # ein Ausgang, der nur über eigene Eingaben zu benutzen ist (ein Durchgang),
    # steht nicht in der Zeile, auch nicht für Superuser
    exits = [exit_obj for exit_obj in exits if not getattr(exit_obj, "hidden", False)]
    exits = sorted(exits, key=lambda ex: order.index(ex.key) if ex.key in order else len(order))
    names = iter_to_str(
        (exit_obj.get_display_name(looker, **kwargs) for exit_obj in exits), endsep=" und"
    )
    return f"|wAusgänge:|n {names}" if names else ""


class WildlandsMapProvider(WildernessMapProvider):
    """
    Map-Provider, der seine Daten aus einer Weltdefinition holt.

    Args:
        world_path (str): Python-Pfad des Welt-Pakets, z.B. "world.nereid".

    """

    def __init__(self, world_path):
        self.world_path = world_path

    @property
    def room_typeclass(self):
        return WildlandsRoom

    @property
    def exit_typeclass(self):
        return WildlandsExit

    @property
    def world(self):
        return get_world(self.world_path)

    def is_valid_coordinates(self, wilderness, coordinates):
        return self.world.is_valid(coordinates)

    def get_location_name(self, coordinates):
        return self.world.get_location_name(coordinates)

    def at_prepare_room(self, coordinates, caller, room):
        # Die Beschreibung wird nicht hier eingefroren, sondern beim Ansehen
        # berechnet (siehe WildlandsRoom.get_display_desc).
        room.ndb.active_desc = None


class WildlandsRoom(GermanObjectMixin, WildernessRoom):
    """
    Ein Sichtfenster in die Wildnis.

    Der Raum speichert nichts über das Feld, auf das er gerade zeigt. Alles
    wird aus den Koordinaten berechnet.

    Das Mixin aus dem Contrib `german` steht vorn, damit Dinge auf dem Feld
    mit Artikel und im richtigen Fall aufgezählt werden.

    """

    @property
    def world(self):
        return self.wilderness.mapprovider.world

    def get_display_name(self, looker=None, **kwargs):
        name = self.location_name
        if looker and self.locks.check_lockstring(looker, "perm(Builder)"):
            x, y = self.coordinates
            height = self.world.get_height(self.coordinates)
            name += f" |x({x},{y} h{height})|n"
        return name

    def get_display_desc(self, looker, **kwargs):
        return self.world.describe(self.coordinates, looker=looker)

    def get_weather_site(self):
        """`(welt, standort)` für Wetterbefehle und -meldungen, oder None."""
        world = self.world
        site = world.site_at(self.coordinates)
        return (world, site) if site and world.weather_model else None

    def get_display_exits(self, looker, **kwargs):
        return exits_line(self, looker, DIRECTIONS, **kwargs)

    def has_drinking_water(self):
        """
        Sagt, ob man hier trinken kann: auf diesem Feld oder daneben liegt
        trinkbares Wasser (der Befehl `trink wasser` fragt das).

        Returns:
            bool: Ob Wasser in Reichweite ist.

        """
        return self.world.has_water(self.coordinates)

    def filter_visible(self, obj_list, looker, **kwargs):
        """
        Evennia-Hook: was ein Betrachter sieht. Wie bei Evennia, nur ohne
        Vorkommen; die zeigt `get_display_things` als Sätze je Art, wie in
        den Orten.
        """
        from typeclasses.deposits import Deposit

        return [
            obj
            for obj in super().filter_visible(obj_list, looker, **kwargs)
            if not isinstance(obj, Deposit)
        ]

    def get_display_things(self, looker, **kwargs):
        """
        Evennia-Hook für die Dinge auf dem Feld: erst die Sätze zu den
        Vorkommen (Beerenbüsche, Pilze), dann wie gewohnt „Du siehst: …“.
        """
        from typeclasses.deposits import deposit_sentences

        things = super().get_display_things(looker, **kwargs)
        return "\n".join([*deposit_sentences(self, looker), *([things] if things else [])])

    def get_detail(self, key, looker=None):
        """
        Sucht ein Detail dieses Feldes. Wird vom `look`-Befehl aufgerufen, wenn
        kein Objekt mit diesem Namen gefunden wurde.

        Returns:
            str or None: Der Text des Details.

        """
        key = key.strip().lower()
        details = self.world.get_details(self.coordinates)
        if key in details:
            return details[key]
        # sonst das kürzeste Detail, das mit der Eingabe beginnt
        matches = sorted((name for name in details if name.startswith(key)), key=len)
        return details[matches[0]] if matches else None


class WildlandsExit(WildernessExit):
    """
    Ausgang in der Wildnis mit deutschen Richtungsnamen und Fortbewegungsarten.

    Klettern und Schwimmen werden von den Befehlen in `commands.py` ausgelöst.
    Sie setzen `traversing_object.ndb.wild_move_mode`, bevor sie den Ausgang
    benutzen.

    """

    def at_object_creation(self):
        super().at_object_creation()
        aliases = DIRECTIONS.get(self.key, ((),))[0]
        if aliases:
            self.aliases.add(list(aliases))

    def get_display_name(self, looker=None, **kwargs):
        name = DIRECTIONS.get(self.key, ((), self.key))[1]
        # Der Hinweis hängt davon ab, wo der Betrachter steht. Ohne Betrachter
        # oder für jemanden außerhalb dieser Wildnis gibt es keinen.
        room = self.location
        wilderness = room.wilderness if room else None
        if not looker or not wilderness or looker not in wilderness.db.itemcoordinates:
            return name
        # Hinweis, wenn dort ein Zugang liegt oder der Schritt Klettern oder
        # Schwimmen verlangt
        portal = self.get_portal(looker)
        if portal:
            # den Namen nur zeigen, wenn man von hier aus hineinkommt
            hint = portal.name if self.key in portal.targets else ""
        else:
            hint = MOVEMENT_TEXT.get(self.required_movement(looker), ("", "", ""))[2]
        return f"{name} ({hint})" if hint else name

    def get_portal(self, traversing_object):
        """Zugang auf dem Feld, zu dem dieser Ausgang führt, oder None."""
        wilderness = self.wilderness
        start = wilderness.db.itemcoordinates[traversing_object]
        return wilderness.mapprovider.world.get_portal(get_new_coordinates(start, self.key))

    def enter_portal(self, traversing_object, portal):
        """
        Führt das Objekt durch einen Zugang aus der Wildnis in den Zielraum.

        Returns:
            bool: True, wenn es hindurchgegangen ist.

        """
        from .places import find_place_room

        target = portal.targets.get(self.key)
        if not target or (traversing_object.ndb.wild_move_mode or WALK) != WALK:
            traversing_object.msg(portal.refuse)
            return False
        room = find_place_room(target)
        if not room:
            traversing_object.msg("Der Zugang ist versperrt.")
            return False
        if not traversing_object.at_pre_move(room):
            return False
        name = traversing_object.get_display_name(None)
        gate = portal_phrase(portal.name, portal.gender)
        origin = traversing_object.location
        origin.msg_contents(
            f"{name} geht nach {DIRECTIONS[self.key][1]} durch {gate}.",
            exclude=[traversing_object],
        )
        if not traversing_object.move_to(room, quiet=True, move_type="traverse"):
            return False
        room.msg_contents(f"{name} kommt durch {gate} herein.", exclude=[traversing_object])
        return True

    def required_movement(self, traversing_object):
        """Fortbewegungsart, die dieser Ausgang für das Objekt verlangt."""
        wilderness = self.wilderness
        start = wilderness.db.itemcoordinates[traversing_object]
        target = get_new_coordinates(start, self.key)
        return wilderness.mapprovider.world.required_movement(start, target)

    def at_traverse_coordinates(self, traversing_object, current_coordinates, new_coordinates):
        wilderness = self.wilderness
        if not wilderness.is_valid_coordinates(new_coordinates):
            # Für Spieler ist dieser Ausgang gesperrt und unsichtbar. Hierher
            # kommt nur, für wen keine Sperren gelten (Superuser).
            self.at_failed_traverse(traversing_object)
            return False
        required = wilderness.mapprovider.world.required_movement(
            current_coordinates, new_coordinates
        )
        mode = traversing_object.ndb.wild_move_mode or WALK
        if required != mode:
            if mode == WALK:
                traversing_object.msg(MOVEMENT_TEXT[required][1])
            else:
                traversing_object.msg("Das geht hier nicht.")
            return False
        return True

    def at_failed_traverse(self, traversing_object, **kwargs):
        """
        Evennia-Hook: der Ausgang ist für das Objekt gesperrt, weil er auf ein
        Feld führt, das es nicht gibt oder das man nicht betreten kann.

        """
        traversing_object.msg(BLOCKED_TEXT)

    def at_traverse(self, traversing_object, target_location):
        wilderness = self.wilderness
        current_coordinates = wilderness.db.itemcoordinates[traversing_object]
        new_coordinates = get_new_coordinates(current_coordinates, self.key)

        portal = wilderness.mapprovider.world.get_portal(new_coordinates)
        if portal:
            return self.enter_portal(traversing_object, portal)

        if not self.at_traverse_coordinates(
            traversing_object, current_coordinates, new_coordinates
        ):
            return False
        if not traversing_object.at_pre_move(None):
            return False

        _, direction, opposite = DIRECTIONS[self.key]
        verb = MOVEMENT_TEXT[traversing_object.ndb.wild_move_mode or WALK][0]
        name = traversing_object.get_display_name(None)
        traversing_object.location.msg_contents(
            f"{name} {verb} nach {direction}.", exclude=[traversing_object]
        )
        wilderness.move_obj(traversing_object, new_coordinates)
        traversing_object.location.msg_contents(
            f"{name} kommt aus dem {opposite}.", exclude=[traversing_object]
        )
        traversing_object.at_post_move(None)
        return True
