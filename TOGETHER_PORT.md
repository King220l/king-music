# Universal Together for Fabric 26.1–26.3

This report describes the original 0.2.2 validation with Core 0.5.16. The current
26.3 Core 0.5.17 shutdown patch is documented in [FABRIC_26.3_FIX.md](FABRIC_26.3_FIX.md).

Together 0.2.2 and Together Server 0.1.2 target exactly 26.1, 26.1.1, 26.1.2,
26.2 and 26.3 with Java 25. Use the existing Core 0.5.16 release for the player's
Minecraft version from the `v0.5.16-fabric-<version>` port releases, matching Fabric API and Loader 0.18.4 or newer (26.3 requires
its version's newer loader). Lyrics remains optional. Visualizer is excluded.

The same client JAR and the same server JAR serve all five targets. Core source
is unchanged. Existing releases and JARs are not replaced.

## Implementation

TogetherCompat bridges the screen switch moved from Minecraft to Gui in 26.2.
The Enter shortcut distinguishes GLFW key codes in 26.1–26.2 from SDL scancodes
in 26.3. Normal screen input and rendering use the version-specific Core.
The TAB mixin uses the official getNameForDisplay method without remapping.

RoomWire protocol 2 is unchanged. JSON track identity, position, paused state,
instance, seek revision and room epoch do not depend on Minecraft version.
Native Poll/Snapshot packets use the same identifiers and string codecs.
Neither Yandex tokens nor audio files are sent to the room service.

## Playing across versions

For example, a 26.1 player and a 26.3 player install their own Core/Fabric API and
the same Together JAR. Each signs into their own Yandex account. Enable
“Связь без серверного мода · Бета” on both clients, create a room and share its
ten-character code. Both accounts must have access to the selected track.

The native Minecraft transport requires both clients to connect to the same
server. Together does not translate Minecraft network protocols. Supporting
different game versions on one server requires separate server compatibility.

Together Server is installed with Fabric API on the server. It does not require
Core or the client Together JAR on a dedicated server. Integrated-server loading
is exercised by the game tests below. The actual 26.3 dedicated server also
started and shut down successfully with Fabric API and Together Server, without
Core or client Together. The test bound only to localhost on an ephemeral port.

## Verification

The build passes 25 existing Core checks and 16 room-state checks. The actual
beta relay passed six synthetic protocol checks: room creation/join, track and
position, pause/seek revision, host transfer and publication by the new host.
Both generated test identities left their test room.

26.3 passed 43 existing production checks and 16 Together game checks with the
same candidate client/server JARs. The Together screenshot was visually inspected.
The same final JAR bytes passed all five targets:

| Minecraft | Existing production assertions | Together assertions |
|---|---:|---:|
| 26.1 | 36 | 16 |
| 26.1.1 | 36 | 16 |
| 26.1.2 | 36 | 16 |
| 26.2 | 36 | 16 |
| 26.3 | 43 | 16 |

The endpoint versions 26.1 and 26.3 Together screenshots were visually checked.
These runs verified local signed-candidate authenticity. The twelve-row universal
manifest preserves all ten previously released Core/Lyrics hashes and adds the two
Together hashes. It is signed by the existing Ed25519 identity without exporting
the private key, and registered at all five embedded manifest URLs. A fresh-online
26.3 run passed all 43 Core/Lyrics checks and all 16 Together checks, including
VERIFIED authenticity with no cached manifest.

The test-only TogetherChecks uses an in-memory synthetic session and peer UUID.
It never writes a real token or invokes Yandex login/audio endpoints. It exercises
real Poll/Snapshot packets, roster/badge updates, disconnect/expiry and leaving.
The test code is excluded from release JARs. Live Yandex authorization and two
real accounts playing a protected track simultaneously remain untested.

An initial test hit an old shared LWJGL native extraction directory; the harness
now isolates extracted DLLs per version. A frame-readback trial also stopped
before completing; failed runs were not counted as passes.

## Reproduce

Use JDK 25 and `gradlew.bat build`. This runs the Core and room regressions.
`python -c "from tools.test_together_matrix import verify; verify()"` validates
the two universal JARs. `tools/test_together_matrix.py` runs isolated production
clients using the retained sibling version worktrees and their version-specific
test harnesses, official launcher classpaths and downloaded release Core/Lyrics.
`tools/test_together_relay.py` performs the explicit synthetic beta service test
and always leaves both identities. Signing/publication are separate gated tools.
