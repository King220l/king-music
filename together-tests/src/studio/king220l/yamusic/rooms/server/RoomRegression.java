package studio.king220l.yamusic.rooms.server;

import java.util.UUID;
import static studio.king220l.yamusic.rooms.RoomWire.*;

/** Real room state machine and JSON schema, without accounts or remote services. */
public final class RoomRegression {
    private static int checks;
    private static void check(boolean value, String name) {
        if (!value) throw new AssertionError(name);
        checks++;
        System.out.println("TOGETHER PASS " + name);
    }
    private static Request request(String op, String code, String target, boolean signed, boolean publish, Integer epoch, Track track) {
        return new Request("", op, code, target, "test", "", "", true, publish, epoch, track, signed, 2);
    }
    public static void main(String[] args) {
        var rooms = new RoomDirectory();
        UUID host = UUID.randomUUID(), guest = UUID.randomUUID();
        long now = 1000;
        var track = new Track("YANDEX", "123:456", "Тест", "Test", 60000, 12000, false, 1, 1);
        var denied = rooms.update(host, "26.3", request("create", "", "", false, true, null, track), now++);
        check("account_required".equals(denied.error()), "account requirement preserved");
        var created = rooms.update(host, "26.3", request("create", "", "", true, true, null, track), now++).room();
        check(created != null && created.host() && validCode(created.code()), "26.3 host creates room");
        String serialized = JSON.toJson(request("join", created.code(), "", true, false, null, null));
        var joined = rooms.update(guest, "26.1", JSON.fromJson(serialized, Request.class), now++).room();
        check(joined != null && !joined.host() && joined.count() == 2, "26.1 peer joins same protocol room");
        var wireRoom = JSON.fromJson(JSON.toJson(joined), Room.class);
        check(track.equals(wireRoom.track()), "cross-version JSON keeps track identity and position");
        var paused = new Track("YANDEX", "123:456", "Тест", "Test", 60000, 30000, true, 1, 2);
        rooms.update(host, "26.3", request("poll", "", "", true, true, created.epoch(), paused), now++);
        var received = rooms.update(guest, "26.1", request("poll", "", "", true, false, null, null), now++);
        check(paused.equals(received.room().track()), "pause and seek revision reach follower");
        check(received.badges().contains(badge(host)), "presence badge reaches other version");
        var forged = rooms.update(guest, "26.1", request("poll", "", "", true, true, created.epoch(), track), now++);
        check(paused.equals(forged.room().track()), "follower cannot overwrite host playback");
        var transfer = rooms.update(host, "26.3", request("transfer", "", joined.own(), true, false, null, null), now++).room();
        check(!transfer.host() && transfer.epoch() == 1 && transfer.track() == null, "host transfer increments epoch and resets track");
        var newHost = rooms.update(guest, "26.1", request("poll", "", "", true, true, 1, track), now++).room();
        check(newHost.host() && track.equals(newHost.track()), "26.1 can become host");
        rooms.disconnect(guest, now);
        var offline = rooms.update(host, "26.3", request("poll", "", "", true, false, null, null), now++).room();
        check(!offline.leaderConnected() && offline.connectedCount() == 1, "disconnect preserves room during grace period");
        rooms.expireOffline(now + RoomDirectory.OWNER_GRACE_MS);
        var recovered = rooms.update(host, "26.3", request("poll", "", "", true, false, null, null), now + RoomDirectory.OWNER_GRACE_MS + 1).room();
        check(recovered.host() && recovered.count() == 1, "offline host expires and role returns to connected peer");
        var sanitized = cleanTrack(new Track("YANDEX", "12", "bad\u202e\ntext", null, -1, MAX_TIME + 1, false, -1, -1));
        check(sanitized.duration() == 0 && sanitized.position() == MAX_TIME && sanitized.instance() == 0 && !sanitized.title().contains("\n"), "track limits and display sanitization preserved");
        check(cleanTrack(new Track("FILE", "file:///test", "", "", 0, 0, true, 0, 0)) == null, "local files are not advertised as shared tracks");
        var invalid = rooms.update(UUID.randomUUID(), "bad", null, now);
        check("bad_request".equals(invalid.error()), "invalid request rejected");
        var limited = new RoomDirectory();
        UUID spam = UUID.randomUUID();
        Reply reply = null;
        for (int i = 0; i < 41; i++) reply = limited.update(spam, "spam", request("poll", "", "", false, false, null, null), 1000);
        check("busy".equals(reply.error()), "request rate limit preserved");
        rooms.update(host, "26.3", request("leave", "", "", true, false, null, null), now + RoomDirectory.OWNER_GRACE_MS + 2);
        check(rooms.update(guest, "26.1", request("join", created.code(), "", true, false, null, null), now + RoomDirectory.OWNER_GRACE_MS + 3).room() == null, "empty room closes");
        System.out.println("TOGETHER COMPLETE " + checks);
    }
}
