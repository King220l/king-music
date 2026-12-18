"""Boot the actual 26.3 dedicated server with only Fabric API and Together Server."""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, zipfile
from test_together_matrix import ROOT, PORTS, JAVA, SERVER

work=ROOT/'build/together-dedicated';work.mkdir(parents=True,exist_ok=True)
game=work/'game';(game/'mods').mkdir(parents=True,exist_ok=True)
cache=Path.home()/'.gradle/caches/fabric-loom/26.3'
metadata=json.loads((cache/'mojang_minecraft_info.json').read_text(encoding='utf-8'))
bundler=cache/'minecraft-server.jar'
assert hashlib.sha1(bundler.read_bytes()).hexdigest()==metadata['downloads']['server']['sha1']
libraries=[]
with zipfile.ZipFile(bundler) as jar:
    for line in jar.read('META-INF/libraries.list').decode().splitlines():
        sha,coordinate,path=line.split('\t')
        data=jar.read('META-INF/libraries/'+path)
        assert hashlib.sha256(data).hexdigest()==sha
        target=work/'libraries'/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);libraries.append(target)
    sha,version,path=jar.read('META-INF/versions.list').decode().strip().split('\t')
    data=jar.read('META-INF/versions/'+path);assert hashlib.sha256(data).hexdigest()==sha
    minecraft=work/'minecraft-server.jar';minecraft.write_bytes(data)
args=[json.loads(line) for line in (PORTS/'26.3/build/production.args').read_text(encoding='utf-8').splitlines()]
cp=args[args.index('-cp')+1].split(os.pathsep)
loader=[p for p in cp if any('/'+part+'/' in p.replace('\\','/') for part in ['net.fabricmc','org.ow2.asm','io.github.llamalad7'])]
classpath=os.pathsep.join([*map(str,libraries),str(minecraft),*loader])
api=next((PORTS/'26.3/run-production-core-lyrics/mods').glob('fabric-api-*.jar'))
for path in [api,SERVER]:shutil.copy2(path,game/'mods'/path.name)
# A test-only mod stops the isolated server immediately after successful startup.
source=work/'DedicatedCheck.java'
source.write_text('''import net.fabricmc.api.ModInitializer;
import net.fabricmc.loader.api.FabricLoader;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import java.nio.file.*;
public class DedicatedCheck implements ModInitializer {
 public void onInitialize() {
  ServerLifecycleEvents.SERVER_STARTED.register(server -> {
   try {
    if (FabricLoader.getInstance().isModLoaded("yamusic") || FabricLoader.getInstance().isModLoaded("king_music_together")) throw new AssertionError("Client mod present");
    if (!FabricLoader.getInstance().isModLoaded("king_music_together_server")) throw new AssertionError("Server mod absent");
    Files.writeString(Path.of("dedicated-result.txt"), "PASS: actual dedicated server started with Together Server and no Core/client Together\\n");
    server.halt(false);
   } catch (Exception error) { throw new RuntimeException(error); }
  });
 }
}''',encoding='utf-8')
classes=work/'classes';classes.mkdir(exist_ok=True)
api_libs=list((ROOT/'build/together-matrix/26.3/api').glob('*.jar'))
compile_args=['--release','25','-encoding','UTF-8','-proc:none','-classpath',classpath+os.pathsep+os.pathsep.join(map(str,api_libs)),'-d',str(classes),str(source)]
argfile=work/'compile.args';argfile.write_text('\n'.join(json.dumps(a.replace('\\','/')) for a in compile_args),encoding='utf-8')
subprocess.run([str(JAVA/'javac.exe'),'@'+str(argfile)],check=True)
with zipfile.ZipFile(game/'mods/dedicated-test.jar','w',zipfile.ZIP_DEFLATED) as jar:
    jar.writestr('fabric.mod.json',json.dumps(dict(schemaVersion=1,id='king_together_dedicated_test',version='0.0.0',environment='server',entrypoints={'main':['DedicatedCheck']})))
    jar.write(classes/'DedicatedCheck.class','DedicatedCheck.class')
(game/'eula.txt').write_text('eula=true\n',encoding='utf-8')
(game/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=0\nonline-mode=false\nview-distance=2\nsimulation-distance=2\nlevel-type=minecraft:flat\ngenerate-structures=false\nmax-players=1\n',encoding='utf-8')
args=['-Xmx1G','-cp',classpath,'net.fabricmc.loader.impl.launch.knot.KnotServer','nogui']
argfile=work/'launch.args';argfile.write_text('\n'.join(json.dumps(a.replace('\\','/')) for a in args),encoding='utf-8')
report=game/'dedicated-result.txt';report.unlink(missing_ok=True)
with (work/'server.log').open('w',encoding='utf-8') as log:
    result=subprocess.run([str(JAVA/'java.exe'),'@'+str(argfile)],cwd=game,stdout=log,stderr=subprocess.STDOUT,timeout=180)
assert result.returncode==0 and report.read_text(encoding='utf-8').startswith('PASS:')
print(report.read_text(encoding='utf-8').strip())
