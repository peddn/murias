# Wilderness contrib: two bugs in moving objects (for an upstream PR)

Handover notes for a later session. Everything needed to submit the fix to
`evennia/evennia` is in this file. Written in English because the upstream
pull request has to be in English.

Status as of 2026-12-06:

- Found while enabling the German contrib in *murias*. Both bugs are in
  Evennia's `evennia/contrib/grid/wilderness/wilderness.py`, not in *murias*
  and not in the German contrib.
- Fixed on branch **`fix/wilderness-move-hooks`** of the fork `peddn/evennia`,
  one commit (`d03eca5`) on top of `main` (`98b9df2`). On that day the fork's
  `main` was identical to `evennia/evennia` `main`.
- The branch contains nothing of the German contrib, so it can go upstream
  as it is.
- Inside the fork it is merged into `feature/german` through
  `peddn/evennia#3`, because *murias* runs on that branch.
- 2026-12-07: the fork's `main` had drifted (an old version of the German
  contrib was merged into it) and was reset to `98b9df2`, so it is identical
  to `evennia/evennia` `main` again. The fix branch was never affected.
- **Not done yet:** the upstream pull request and the changelog entry.

## Bug 1: `WildernessRoom.at_object_receive` rejects `move_type`

### Symptom

Anything that moves an object *into a wilderness room* with `move_to` reports
a failure, although the object does arrive. Seen with default commands, as a
builder standing in a wilderness room:

```
> @create stone
> drop stone
That can't be dropped.
> inventory
You are not carrying anything.
> look
You see: stone
```

Walk to another coordinate and back: the stone is gone. It still exists, but
its `location` is `None`.

Also affected (tried): `@tel <obj> = <wilderness room>` ("Teleportation
failed."), `@tel <wilderness room>` from outside, `@create/drop`. Not
affected: `give`, because the object moves into an inventory and not into
the room. Walking through wilderness exits and `enter_wilderness` are not
affected either; they use `WildernessScript.move_obj` and never call
`move_to`.

The server log shows, once per move:

```
TypeError: WildernessRoom.at_object_receive() got an unexpected keyword argument 'move_type'
```

### Cause

`DefaultObject.move_to` (in `evennia/objects/objects.py`) sets the new
location first and then calls the hook with the type of move:

```python
destination.at_object_receive(self, source_location, move_type=move_type, **kwargs)
```

`DefaultObject.at_object_receive` accepts `move_type="move", **kwargs`. The
override in the wilderness contrib did not:

```python
def at_object_receive(self, moved_obj, source_location):
```

So the call raises `TypeError`. `move_to` catches it, logs it and returns
`False`, hence the wrong message. The real damage is that the body of the
hook never runs: it is the place where the object is entered into
`WildernessScript.itemcoordinates`. An object without coordinates gets
`location = None` as soon as its room is reused for other coordinates
(`WildernessRoom.set_active_coordinates`) and is never put back.

### Fix

```diff
-    def at_object_receive(self, moved_obj, source_location):
+    def at_object_receive(self, moved_obj, source_location, move_type="move", **kwargs):
```

plus the two new arguments in the docstring. The body is unchanged.

## Bug 2: `WildernessScript.move_obj` to the coordinates the object is already at

### Symptom

Move an object that is alone in its wilderness room to the coordinates it
already has, for example by calling `enter_wilderness` twice with the same
coordinates. The object ends up in a room whose `coordinates` are `None`.
Every map provider that looks something up by coordinates then fails; in
*murias* `look` raised

```
TypeError: cannot unpack non-iterable NoneType object
```

It does not happen through `@tel` to the same room; Evennia refuses that
before any move ("... is already at ...").

### Cause

In `move_obj` the room for the new coordinates was looked up *before* the old
room was freed:

```python
room = self.db.rooms.get(new_coordinates)   # the room obj is standing in
if not from_outside:
    self._destroy_room(old_room)            # ... is put away here
if not room:                                # still truthy, no new room
    room = self._create_room(new_coordinates, obj)
obj.location = room                         # a room without coordinates
```

`_destroy_room` deletes the room's entry in `self.db.rooms` and its
`ndb.active_coordinates` and appends it to `self.db.unused_rooms`.

### Fix

Free the old room first, then look up the room for the new coordinates:

```diff
-        # check if we have a room at the new coordinates already
-        room = self.db.rooms.get(new_coordinates)
-
         if not from_outside:
             # the old room is in the same wilderness
             # free up the old room if it's no longer needed
             self._destroy_room(old_room)
 
+        # check if we have a room at the new coordinates already. This must come
+        # after freeing the old room: if obj moves to the coordinates it is
+        # already at, that room may just have been put away
+        room = self.db.rooms.get(new_coordinates)
+
```

If the room was put away, the lookup now finds nothing and `_create_room`
takes it out of `unused_rooms` again and sets its coordinates.

## Tests

Two tests were added to `evennia/contrib/grid/wilderness/tests.py`. Both fail
on `main` and pass with the fix.

- `test_move_to_registers_object`: `obj.move_to(room, move_type="drop")`
  returns `True`, the object has coordinates, and it is back in the room
  after the character walked away and returned.
- `test_move_to_same_coordinates`: after `move_obj` and `enter_wilderness`
  to the same coordinates the room still has its coordinates and is listed
  in `db.rooms`.

### Running them

Evennia runs tests from a game directory. With the fork installed in
editable mode (`pip install -e`) and the branch checked out:

```bash
evennia --init testgame
```

```bash
cd testgame
```

```bash
evennia migrate
```

```bash
evennia test evennia.contrib.grid.wilderness
```

Expected: `Ran 11 tests`, `OK`. On `main` without the fix: `Ran 11 tests`,
`FAILED (failures=2)`.

Use a plain game directory for this. *murias* and the "spielwiese" import the
German contrib, which does not exist on `main` or on the fix branch.

### Checking in a running game

In a game that uses the wilderness contrib, as a builder inside the
wilderness:

1. `@create stone`, `drop stone` - the usual drop message, no "can't be
   dropped".
2. Walk to a neighbouring coordinate and back, `look` - the stone is there.
3. Enter the coordinates you are standing on once more (in *murias*:
   `@wildnis nereid = 16,17` twice) - no error, `look` works.
4. `server/logs/server.log` contains no `TypeError`.

Done on 2026-12-06 in *murias* with the fix merged into `feature/german`:
all four as described, and the 56 tests of `world.wildlands` passed. Two of
those (`test_dropped_things_stay_on_their_field`,
`test_entering_the_same_field_twice`) cover the same bugs from the game's
side.

## What was and was not checked

- Checked: the wilderness tests; *murias* tests and a manual session with
  both branches combined.
- **Not checked:** the rest of Evennia's test suite. Run it before
  submitting (`evennia test evennia`, takes long), or at least the tests of
  the other grid contribs.
- Searched `evennia/evennia` issues and pull requests for "wilderness"
  together with `move_type`, `at_object_receive` and `drop`: nothing
  matching, only two closed issues from 2017 on other subjects (#1362,
  #1364). No open pull request touched the wilderness contrib. Search again
  before submitting.
- Before submitting, also check that `evennia/evennia` `main` has not
  changed `wilderness.py` since `98b9df2`; rebase the branch if it has.

## Submitting upstream

1. Pull request from `peddn/evennia`, branch `fix/wilderness-move-hooks`,
   to `evennia/evennia`, branch `main`.
2. Add a changelog line to `CHANGELOG.md` under "Evennia Main branch", in
   the style used there, with the number of the new pull request:

   ```
   - [Fix][pullNNNN]: Wilderness contrib: objects moved into a wilderness room with
     `move_to` (drop, teleport) were reported as failed and lost their coordinates;
     moving to one's own coordinates left a room without coordinates (peddn)
   ```

   and the link line `[pullNNNN]: https://github.com/evennia/evennia/pull/NNNN`
   in the list below it.
3. Evennia's pull request template has three headings. Draft:

   **Brief overview of PR changes/additions**

   Two fixes in `contrib/grid/wilderness`:
   `WildernessRoom.at_object_receive` now accepts the `move_type` and
   `**kwargs` that `DefaultObject.move_to` passes, and
   `WildernessScript.move_obj` frees the old room before it looks up the
   room for the new coordinates. Two unit tests.

   **Motivation for adding to Evennia**

   Dropping or teleporting an object into a wilderness room raised a
   `TypeError` inside `move_to` after the location was already set. The
   command reported a failure, and the object never got coordinates, so it
   ended up with `location=None` once the room was reused. Separately,
   moving an object to the coordinates it was already at, alone in its
   room, left it in a room without coordinates.

   **Other info (issues closed, discussion etc)**

   No existing issue found. Found while building a game on top of the
   contrib.

4. Evennia formats with `black` (line length 100) and `isort`; the commit is
   formatted that way.
