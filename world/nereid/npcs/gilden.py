"""
Die Gildenmeister von Nereid: je Gilde einer. Sie stehen an festen Feldern
der Wildnis (`world/nereid/bestaende.py`).

Jeder hat die Vorlage der Auslöser aus `typeclasses.npcs.guild_master_triggers`
mit einfachen, sachlichen Sätzen. Eigene Sätze bekommt ein Gildenmeister,
indem seine Klasse `triggers` selbst setzt (wie das geht, steht in
`world/npcs.py`); eine Beschreibung mit `desc`.

"""

from typeclasses.npcs import GuildMaster
from world import regeln


class JaegerMeister(GuildMaster):
    """Der Gildenmeister der Jägergilde."""

    guild = regeln.HUNTERS


class SchneiderMeister(GuildMaster):
    """Der Gildenmeister der Schneider."""

    guild = regeln.TAILORS


class SchmiedeMeister(GuildMaster):
    """Der Gildenmeister der Schmiede."""

    guild = regeln.SMITHS


class KoecheMeister(GuildMaster):
    """Der Gildenmeister der Köche."""

    guild = regeln.COOKS


class AlchemistenMeister(GuildMaster):
    """Der Gildenmeister der Alchemisten."""

    guild = regeln.ALCHEMISTS
