"""
Befehle des Kontos rund um die eigenen Figuren, soweit *murias* sie anders
braucht als das Contrib `german`: Eine Figur entsteht hier in einem Menü
(`world/chargen.py`) statt aus einer einzigen Befehlszeile.

"""

from evennia.contrib.base_systems.german import CmdSpiele as GermanCmdSpiele
from evennia.contrib.rpg.character_creator.character_creator import ContribCmdCharCreate


class CmdErschaffe(ContribCmdCharCreate):
    """
    Eine neue Figur erstellen

    Verwendung:
      erschaffe

    Beginnt die Erstellung einer neuen Figur oder setzt eine unterbrochene
    fort. Du kannst jederzeit mit "abbrechen" unterbrechen und später an
    derselben Stelle weitermachen.
    """

    key = "erschaffe"
    aliases = []
    help_category = "Allgemein"


class CmdSpiele(GermanCmdSpiele):
    """
    Das Spiel als eine deiner Figuren betreten

    Verwendung:
      spiele <Figur>
      spiele

    Ohne Namen betrittst du das Spiel als die Figur, die du zuletzt gespielt
    hast. Eine Figur, deren Erstellung noch nicht abgeschlossen ist, wird
    erst fertig erstellt.
    """

    def func(self):
        """Mit einer unfertigen Figur geht es ins Menü statt ins Spiel."""
        wanted = self.args.strip().lower()
        unfinished = [
            character.key.lower()
            for character in self.account.characters
            if character.db.chargen_step
        ]
        if wanted and wanted in unfinished:
            self.execute_cmd("erschaffe")
        else:
            super().func()
