"""Test released KING Music JARs with the user's current Fabric dependencies.
All game state stays in an isolated workspace; launcher profiles are read-only.
"""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,urllib.request,zipfile

root=Path(__file__).resolve().parents[1]
profile=Path(os.environ['APPDATA'])/'ModrinthApp/profiles/King Pack'
full='--pack' in sys.argv
candidate='--candidate' in sys.argv
online=not candidate or '--online-candidate' in sys.argv
candidate_jar=root/'build/libs/King-Music-0.5.17-Fabric-26.3.jar'
work=root/'build'/('check-king-pack-no-fastquit' if '--without-fastquit' in sys.argv else 'check-king-pack-no-ixeris' if '--without-ixeris' in sys.argv else 'check-king-pack-263' if full else 'check-api170-263')
if candidate:work=work.with_name(work.name+'-candidate-0.5.17')
game=work/'game';(game/'mods').mkdir(parents=True,exist_ok=True)
baseline=root/'build/together-matrix/26.3'
expected_mods=set()
def copy_mod(path):
    shutil.copy2(path,game/'mods'/path.name)
    expected_mods.add(path.name)
for f in (baseline/'game/mods').glob('*.jar'):
    if not f.name.startswith('fabric-api-') and not (candidate and f.name.startswith('King-Music-0.5.16-')):copy_mod(f)
if candidate:copy_mod(candidate_jar)
api=profile/'mods/fabric-api-0.170.0+26.3.jar'
expected=urllib.request.urlopen('https://maven.fabricmc.net/net/fabricmc/fabric-api/fabric-api/0.170.0+26.3/fabric-api-0.170.0+26.3.jar.sha1',timeout=20).read().decode().strip().split()[0]
assert hashlib.sha1(api.read_bytes()).hexdigest()==expected
copy_mod(api)
if full:
    for f in (profile/'mods').glob('*.jar'):
        with zipfile.ZipFile(f) as jar:
            try:mod=json.loads(jar.read('fabric.mod.json'))['id']
            except (KeyError,ValueError):mod=''
        if mod == 'ixeris' and '--without-ixeris' in sys.argv:continue
        if mod == 'fastquit' and '--without-fastquit' in sys.argv:continue
        if mod in ['yamusic','king_music_lyrics','king_music_together','king_music_together_server','fabric-api']:continue
        copy_mod(f)
# Remove only stale JAR copies owned by this isolated test.
assert (game/'mods').resolve().is_relative_to((root/'build').resolve())
for stale in (game/'mods').glob('*.jar'):
    if stale.name not in expected_mods:stale.unlink()
# Add context to the HUD assertion for third-party screen/audio interference.
if full:
    source=work/'PortSmokeTest.java'
    text=(baseline/'sources/PortSmokeTest.java').read_text(encoding='utf-8')
    text=text.replace('"Track HUD and Lyrics HUD render during world playback"', '"Track HUD and Lyrics HUD render during world playback; screen=" + (client.gui.screen()==null ? "none" : client.gui.screen().getClass().getName()) + "; audioError=" + mod.player.error()')
    text=text.replace('        tick++;', '        tick++;\n        if (client.gui.screen() != null && client.gui.screen().getClass().getName().equals("punchymoves.client.tutorial.TutorialScreen")) {\n            MusicMod.LOG.info("COMPAT: skipping Punchy Moves first-run tutorial in the isolated test only");\n            client.gui.screen().onClose();\n            return;\n        }')
    text=text.replace('} else if (stage == 17 && ready()) {', '} else if (stage == 17 && ready()) {\n                if (client.gui.screen() != null && client.gui.screen().getClass().getName().equals("punchymoves.client.ui.ConflictingAnimationsScreen")) {\n                    MusicMod.LOG.info("COMPAT: closing Punchy Moves informational animation-conflict screen in the isolated test only");\n                    client.gui.screen().onClose();\n                    return;\n                }')
    if candidate:
        text=text.replace('    private Screen title;', '    private Screen title;\n    private net.minecraft.client.server.IntegratedServer shutdownServer;')
        needle='if (!TogetherChecks.network(client, mod)) return;\n                finish(client);'
        replacement='if (!TogetherChecks.network(client, mod)) return;\n                shutdownServer = client.getSingleplayerServer();\n                client.disconnectWithProgressScreen();\n                client.gui.setScreen(new TitleScreen());\n                next();\n            } else if (stage == 23 && ready()) {\n                if (!shutdownServer.isShutdown()) return;\n                shutdownServer.halt(true);\n                check(shutdownServer.isStopped() && shutdownServer.isShutdown(), "Repeated halt after world saving returns without a dead event-loop wait");\n                finish(client);'
        assert needle in text
        text=text.replace(needle,replacement)
    source.write_text(text,encoding='utf-8')
    classes=work/'diagnostic-classes';classes.mkdir(exist_ok=True)
    compile_args=[json.loads(line) for line in (baseline/'compile.args').read_text(encoding='utf-8').splitlines()]
    compile_args[compile_args.index('-d')+1]=str(classes)
    compile_args=[str(source) if arg.endswith('/sources/PortSmokeTest.java') else arg for arg in compile_args]
    compile_file=work/'compile.args';compile_file.write_text('\n'.join(json.dumps(arg.replace('\\','/')) for arg in compile_args),encoding='utf-8')
    subprocess.run([str(Path(os.environ['JAVA_HOME'])/'bin/javac.exe'),'@'+str(compile_file)],check=True)
    with zipfile.ZipFile(baseline/'game/mods/King-Music-Together-Test.jar') as original, zipfile.ZipFile(game/'mods/King-Music-Together-Test.jar','w',zipfile.ZIP_DEFLATED) as output:
        for name in original.namelist():
            updated=classes/name
            output.writestr(name,updated.read_bytes() if updated.is_file() else original.read(name))
args=[json.loads(line) for line in (baseline/'launch.args').read_text(encoding='utf-8').splitlines()]
cp=args[args.index('-cp')+1].split(os.pathsep)
cp=[p for p in cp if not any('/'+name+'/' in p.replace('\\','/') for name in ['net.fabricmc','org.ow2.asm','io.github.llamalad7'])]
meta=json.load(urllib.request.urlopen('https://meta.fabricmc.net/v2/versions/loader/26.3/0.20.1/profile/json',timeout=25))
libs=work/'loader-libraries';libs.mkdir(exist_ok=True)
for lib in meta['libraries']:
    group,artifact,version=lib['name'].split(':')
    name=f'{artifact}-{version}.jar';path=libs/name
    if not path.exists():
        url=lib['url']+f'{group.replace(".","/")}/{artifact}/{version}/{name}'
        path.write_bytes(urllib.request.urlopen(url,timeout=40).read())
    cp.append(str(path))
args[args.index('-cp')+1]=os.pathsep.join(cp)
args[args.index('--gameDir')+1]=str(game)
args=[arg for arg in args if not arg.startswith('-Dorg.lwjgl.system.SharedLibraryExtractPath=')]
args.insert(0,'-Dorg.lwjgl.system.SharedLibraryExtractPath='+str(work/'natives'))
config=game/'config/yamusic';config.mkdir(parents=True,exist_ok=True)
for name in ['settings.json','together.json']:
    shutil.copy2(baseline/'game/config/yamusic'/name,config/name)
for name in ['official-manifest.txt','official-manifest.sig']:(config/name).unlink(missing_ok=True)
if candidate and not online:
    args=[arg for arg in args if arg != '-Dkingmusic.smoke.onlineTrust=true']
    manifest=work/'manifest.txt'
    manifest.write_bytes((root/'official/together/manifest.txt').read_bytes()+ (hashlib.sha256(candidate_jar.read_bytes()).hexdigest()+'  '+candidate_jar.name+'\n').encode('utf-8'))
    java=str(Path(os.environ['JAVA_HOME'])/'bin/java.exe')
    signer=str(root/'tools/ReleaseSigner.java')
    subprocess.run([java,signer,'sign',str(manifest),str(manifest.with_suffix('.sig'))],check=True)
    subprocess.run([java,signer,'verify',str(manifest),str(manifest.with_suffix('.sig'))],check=True)
    shutil.copy2(manifest,config/'official-manifest.txt');shutil.copy2(manifest.with_suffix('.sig'),config/'official-manifest.sig')
options=(baseline/'game/options.txt').read_text(encoding='utf-8')
options='\n'.join(line for line in options.splitlines() if not line.startswith('pauseOnLostFocus:'))+'\npauseOnLostFocus:false\n'
(game/'options.txt').write_text(options,encoding='utf-8')
if full:
    (game/'config/dynamic_fps.json').write_text('{"enabled":false}',encoding='utf-8')
report=game/'smoke-result.txt';report.unlink(missing_ok=True)
argfile=work/'launch.args';argfile.write_text('\n'.join(json.dumps(a.replace('\\','/')) for a in args),encoding='utf-8')
(work/'environment.json').write_text(json.dumps({'minecraft':'26.3','loader':'0.20.1','fabricApi':'0.170.0+26.3','copiedUserMods':full,'excludedIxeris':'--without-ixeris' in sys.argv,'excludedFastQuit':'--without-fastquit' in sys.argv,'jars':[p.name for p in (game/'mods').glob('*.jar')]},indent=2),encoding='utf-8')
print('Testing',game,'mods:',len(list((game/'mods').glob('*.jar'))),flush=True)
if '--prepare' in sys.argv: raise SystemExit(0)
with (work/'production.log').open('w',encoding='utf-8') as log:
    result=subprocess.run([str(Path(os.environ['JAVA_HOME'])/'bin/java.exe'),'@'+str(argfile)],cwd=game,stdout=log,stderr=subprocess.STDOUT,timeout=360)
text=(work/'production.log').read_text(encoding='utf-8')
assert result.returncode==0,(result.returncode,work/'production.log')
assert report.exists() and report.read_text(encoding='utf-8').startswith('PASS:'),work/'production.log'
assert 'TOGETHER GAME COMPLETE 16' in text,work/'production.log'
if online:assert 'Fresh production trust verified online without cached signature' in text
if candidate and full:assert 'skipped queue wait for a stopping or already-stopped integrated server' in text
(work/'exit-result.json').write_text(json.dumps({'exitCode':result.returncode,'coreVersion':'0.5.17' if candidate else '0.5.16','onlineTrust':online,'coreChecks':text.count('SMOKE PASS'),'togetherChecks':text.count('TOGETHER GAME PASS'),'shutdownGuardTriggered':'skipped queue wait for a stopping or already-stopped integrated server' in text},indent=2),encoding='utf-8')
print('PASS Fabric 26.3 / Loader 0.20.1 / API 0.170.0 /',text.count('SMOKE PASS'),'Core/Lyrics checks /',text.count('TOGETHER GAME PASS'),'Together checks / full pack:',full,flush=True)
