package studio.king220l.yamusic.mixin;

import net.minecraft.client.server.IntegratedServer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.slf4j.LoggerFactory;

/** Keep repeated client shutdown from waiting on an already-terminated server. */
@Mixin(IntegratedServer.class)
public abstract class IntegratedServerShutdownMixin {
    @Redirect(method = "halt(Z)V", at = @At(value = "INVOKE",
        target = "Lnet/minecraft/client/server/IntegratedServer;executeBlocking(Ljava/lang/Runnable;)V"))
    private void kingMusic$dispatchOnlyToLiveServer(IntegratedServer server, Runnable task) {
        if (server.isRunning() && !server.isStopped() && !server.isShutdown()) {
            server.executeBlocking(task);
        } else {
            // The worker cannot consume another queued task. The rest of halt(),
            // including the superclass shutdown and LAN-pinger cleanup, still runs.
            LoggerFactory.getLogger("yamusic").info("KING Music: skipped queue wait for a stopping or already-stopped integrated server");
        }
    }
}
