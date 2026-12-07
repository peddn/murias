from evennia.utils.create import create_object

from typeclasses.scripts import Script
from typeclasses.objects import Object


class CombatManager(Script):
    """
    Ein globaler, persistenter Tick-Kampfmanager.
    """

    def at_script_creation(self):
        self.key = "combat_manager"
        self.interval = 5
        self.start_delay = False
        self.persistent = True
        self.db.attacks = {}

    # --- API ---
    def register_attack(self, attacker, victim, is_retaliation=False):
        self.start()
        self.db.attacks[attacker] = victim
        victim.at_attacked(attacker, is_retaliation=is_retaliation)

        attacker.msg(f"Du beginnst {victim.key} anzugreifen.")
        victim.msg(f"{attacker.key} beginnt dich anzugreifen.")
        self.obj.msg_contents(
            f"{attacker.key} beginnt {victim.key} anzugreifen.",
            exclude=[attacker, victim],
        )

    def unregister_attack(self, attacker):
        self.db.attacks.pop(attacker)
        # TODO: bei null Kämpfen, das script stoppen

    # --- Tick ---
    def at_repeat(self, **_):
        room = self.obj
        for attacker, victim in self.db.attacks.items():
            if attacker.location != victim.location:
                self.unregister_attack(attacker)
                attacker.msg(f"{victim} nicht gefunden. Breche Attacke ab.")
                victim.msg(f"{attacker} hat aufgehört, dich zu attackieren.")
                return

            attacker.msg(f"Du attackierst {victim}.")
            victim.msg(f"{attacker} attackiert dich.")
            room.msg_contents(
                f"{attacker} attackiert {victim}.", exclude=[attacker, victim]
            )

            # TODO: hier die Logik
            # damage = attacker.roll_damage()
            # victim.at_damage(damage, attacker)

            # attacker.msg(f"Du verursachst {damage} Schaden an {victim}")
            # victim.msg(f"{attacker} verusacht {damage} an dir.")
            # attacker.location.msg_contents(f"{attacker} verursacht {damage} Schaden an {victim}.", exclude=[attacker, victim])

            if victim.traits.hp.current < 0:
                attacker.msg(f"Du hast {victim} getötet.")
                room.msg_contents(
                    f"{attacker} hat {victim} getötet.", exclude=[attacker, victim]
                )
                victim.at_defeat()
                self.unregister_attack(attacker)
                if not victim.is_pc:
                    body = create_object(
                        Object, key=f"Die Leiche von {victim}.", location=room
                    )
                    body.desc = "Eine übel zugerichtete Leiche."
                    victim.delete()


class CombatMessenger(Script):
    """ """

    def at_script_creation(self):
        self.key = "combat_messenger"
        self.interval = 1
        self.start_delay = False
        self.persistent = True

    # --- Tick ---
    def at_repeat(self, **_):
        pass
        # room = self.obj
        # TODO jede sekunde ein paar nachrichten holen und ausgeben...
