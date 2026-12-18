package studio.king220l.yamusic;

import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.Screen;

/** Small bridge for the screen move in 26.2 and SDL scancodes in 26.3. */
final class TogetherCompat {
    private static final boolean SDL = FabricLoader.getInstance().getModContainer("minecraft")
        .orElseThrow().getMetadata().getVersion().getFriendlyString().equals("26.3");

    static boolean enterKey(int key) {
        return SDL ? key == 40 || key == 88 : key == 257 || key == 335;
    }

    static void setScreen(Screen screen) {
        Minecraft client = Minecraft.getInstance();
        try {
            try {
                Minecraft.class.getMethod("setScreen", Screen.class).invoke(client, screen);
            } catch (NoSuchMethodException moved) {
                Object gui = Minecraft.class.getField("gui").get(client);
                gui.getClass().getMethod("setScreen", Screen.class).invoke(gui, screen);
            }
        } catch (ReflectiveOperationException error) {
            throw new IllegalStateException("Cannot open Together on this Minecraft version", error);
        }
    }
}
