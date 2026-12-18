package studio.king220l.yamusic;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.input.KeyEvent;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.loader.api.FabricLoader;
import java.lang.reflect.*;
import java.util.*;
import java.util.concurrent.CompletableFuture;
import static studio.king220l.yamusic.rooms.RoomWire.*;

/** Test-only synthetic account and peer; never packaged in either Together JAR. */
final class TogetherChecks {
    static int checks;
    private static int phase;
    private static TogetherAddon addon;
    private static Screen parent;
    private static Object savedSession;
    private static final UUID PEER = UUID.fromString("00000000-0000-0000-0000-000000002613");
    private static CompletableFuture<Void> action;

    private static void check(boolean value, String name) {
        if (!value) throw new AssertionError(name);
        checks++;
        MusicMod.LOG.info("TOGETHER GAME PASS {}", name);
    }
    static void start(Minecraft client, MusicMod mod) throws Exception {
        check(mod.extension instanceof TogetherAddon, "universal Together initialized with the version-specific Core");
        addon = (TogetherAddon) mod.extension;
        check(addon.social.link() == MusicSocial.Link.MINECRAFT, "actual Fabric server channel negotiated");
        check(!addon.settings.betaLink, "external beta service is not contacted by the test");
        Field session = MusicApi.class.getDeclaredField("session");
        session.setAccessible(true);
        savedSession = session.get(mod.api);
        var ctor = Class.forName("studio.king220l.yamusic.MusicApi$Session").getDeclaredConstructors()[0];
        ctor.setAccessible(true);
        session.set(mod.api, ctor.newInstance(new MusicApi.Token("synthetic-test-only", "", Long.MAX_VALUE), new Object()));
        parent = current(client);
        addon.openSettings(parent);
    }
    static void menu(Minecraft client) throws Exception {
        check(current(client) instanceof TogetherScreen, "Together settings screen opens and renders");
        TogetherScreen screen = (TogetherScreen) current(client);
        Field field = TogetherScreen.class.getDeclaredField("input"); field.setAccessible(true);
        EditBox input = (EditBox) field.get(screen);
        check(input != null, "signed-in room code field is present");
        input.setValue("bad"); screen.setFocused(input); input.setFocused(true);
        boolean sdl = FabricLoader.getInstance().getModContainer("minecraft").orElseThrow().getMetadata().getVersion().getFriendlyString().equals("26.3");
        check(screen.keyPressed(new KeyEvent(sdl ? 40 : 257, 0, 0)), "native Enter key reaches room action on this version");
        check(addon.social.room() == null && !addon.social.busy(), "invalid room code is rejected without a network request");
        check(!TogetherCompat.enterKey(sdl ? 257 : 40), "other input backend's key is not interpreted as Enter");
    }
    static boolean network(Minecraft client, MusicMod mod) throws Exception {
        if (action != null) {
            if (!action.isDone()) return false;
            action.join(); action = null;
        }
        Room room = addon.social.room();
        switch (phase) {
            case 0 -> { TogetherCompat.setScreen(null); addon.social.create(); phase++; }
            case 1 -> {
                if (room == null || addon.social.busy()) return false;
                check(room.host() && validCode(room.code()), "client creates room through real Poll/Snapshot packets");
                check(room.track() == null, "local MP3 is not published as a Yandex track");
                String code = room.code();
                onServer(client, directory -> invoke(directory, "update", new Class<?>[]{UUID.class,String.class,Request.class,long.class}, PEER, "Other version peer", new Request("","join",code,"","","","",true,false,null,null,true,2), net.minecraft.util.Util.getMillis()));
                phase++;
            }
            case 2 -> {
                if (room == null || room.count() != 2) return false;
                check(room.peers().stream().anyMatch(p -> p.name().equals("Other version peer")), "synthetic peer roster returns over the network");
                check(TogetherAddon.musicBadge(PEER), "peer presence enables TAB music badge");
                onServer(client, directory -> invoke(directory, "disconnect", new Class<?>[]{UUID.class,long.class}, PEER, net.minecraft.util.Util.getMillis()));
                phase++;
            }
            case 3 -> {
                if (room == null || room.connectedCount() != 1) return false;
                check(room.count() == 2 && !room.peers().stream().filter(p -> !p.host()).findFirst().orElseThrow().connected(), "disconnect is reflected in the actual client room");
                check(!TogetherAddon.musicBadge(PEER), "offline peer badge is removed");
                onServer(client, directory -> invoke(directory, "expireOffline", new Class<?>[]{long.class}, net.minecraft.util.Util.getMillis()+120001));
                phase++;
            }
            case 4 -> {
                if (room == null || room.count() != 1) return false;
                check(true, "expired peer is removed from room snapshots");
                addon.social.leave(); phase++;
            }
            case 5 -> {
                if (room != null || addon.social.busy()) return false;
                check(!mod.extension.inRoom() && !mod.extension.follows(), "leaving room resets extension playback mode");
                Field session = MusicApi.class.getDeclaredField("session"); session.setAccessible(true); session.set(mod.api, savedSession);
                TogetherCompat.setScreen(parent);
                MusicMod.LOG.info("TOGETHER GAME COMPLETE {}", checks);
                return true;
            }
        }
        return false;
    }
    private interface ServerAction { void run(Object directory) throws Exception; }
    private static void onServer(Minecraft client, ServerAction body) {
        action = new CompletableFuture<>();
        client.getSingleplayerServer().execute(() -> {
            try {
                Object initializer = FabricLoader.getInstance().getEntrypoints("main", ModInitializer.class).stream()
                    .filter(x -> x.getClass().getName().endsWith(".TogetherServer")).findFirst().orElseThrow();
                Field field = initializer.getClass().getDeclaredField("servers"); field.setAccessible(true);
                Object directory = ((Map<?,?>)field.get(initializer)).get(client.getSingleplayerServer());
                if (directory == null) throw new AssertionError("No actual server room directory");
                body.run(directory); action.complete(null);
            } catch (Throwable error) { action.completeExceptionally(error); }
        });
    }
    private static Object invoke(Object target, String name, Class<?>[] types, Object... args) throws Exception {
        Method method = target.getClass().getDeclaredMethod(name, types); method.setAccessible(true); return method.invoke(target, args);
    }
    private static Screen current(Minecraft client) throws Exception {
        try { return (Screen)Minecraft.class.getField("screen").get(client); }
        catch (NoSuchFieldException moved) { Object gui = Minecraft.class.getField("gui").get(client); return (Screen)gui.getClass().getMethod("screen").invoke(gui); }
    }
}
