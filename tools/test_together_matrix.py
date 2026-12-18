"""Run one universal pair of Together JARs against released Core/Lyrics versions.

Uses the isolated, version-specific test harnesses retained beside these worktrees.
No launcher profile or user account is used; no artifacts are published here.
"""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys, zipfile

ROOT = Path(__file__).resolve().parents[1]
PORTS = ROOT.parent
VERSIONS = ['26.1', '26.1.1', '26.1.2', '26.2', '26.3']
JAVA = Path(os.environ['JAVA_HOME'])/'bin'
CLIENT = ROOT/'addon/build/libs/King-Music-Together-0.2.2-Fabric-26.1-26.3.jar'
SERVER = ROOT/'together-server/build/libs/King-Music-Together-Server-0.1.2-Fabric-26.1-26.3.jar'

def verify():
    for path, mod_id in [(CLIENT, 'king_music_together'), (SERVER, 'king_music_together_server')]:
        with zipfile.ZipFile(path) as jar:
            assert jar.testzip() is None
            meta = json.loads(jar.read('fabric.mod.json'))
            assert meta['id'] == mod_id
            assert meta['depends']['minecraft'] == ['='+v for v in VERSIONS]
            assert meta['icon'] in jar.namelist()
            assert not any(n.endswith(('MusicMod.class','MusicApi.class','TogetherChecks.class','RoomRegression.class')) for n in jar.namelist())
            for name in jar.namelist():
                if name.endswith('.class'):
                    data = jar.read(name)
                    assert int.from_bytes(data[6:8], 'big') == 69
                    assert b'org/lwjgl/glfw' not in data
            if path == SERVER:
                assert not any('/yamusic/mixin/' in n or '/yamusic/TogetherScreen' in n for n in jar.namelist())
        print('PASS universal artifact', path.name, hashlib.sha256(path.read_bytes()).hexdigest(), flush=True)

def prepare(version):
    work = ROOT/'build/together-matrix'/version
    game = work/'game'
    game.mkdir(parents=True, exist_ok=True)
    assets = PORTS/'tools/release-checks'/version/'assets'
    originals = [assets/f'King-Music-0.5.16-Fabric-{version}.jar', assets/f'King-Music-Lyrics-0.1.5-Fabric-{version}.jar']
    (game/'mods').mkdir(exist_ok=True)
    for path in originals+[CLIENT, SERVER]: shutil.copy2(path, game/'mods'/path.name)
    args = [json.loads(line) for line in (PORTS/version/'build/production.args').read_text(encoding='utf-8').splitlines()]
    args = [arg for arg in args if arg != '-Dkingmusic.smoke.onlineTrust=true']
    args.insert(0, '-Dorg.lwjgl.system.SharedLibraryExtractPath='+str(work/'natives'))
    cp = args[args.index('-cp')+1]
    cp_paths = cp.split(os.pathsep)
    api = next((PORTS/version/'run-production-core-lyrics/mods').glob('fabric-api-*.jar'))
    shutil.copy2(api, game/'mods'/api.name)
    # javac needs the individual nested API modules too.
    api_modules = work/'api'; api_modules.mkdir(exist_ok=True)
    with zipfile.ZipFile(api) as jar:
        for name in jar.namelist():
            if name.startswith('META-INF/jars/') and name.endswith('.jar'):
                path = api_modules/Path(name).name; path.write_bytes(jar.read(name)); cp_paths.append(str(path))
    cp_paths += list(map(str, originals+[CLIENT,SERVER]))
    sources = work/'sources'; sources.mkdir(exist_ok=True)
    base = (PORTS/version/'smoke-tests/src/studio/king220l/yamusic/PortSmokeTest.java').read_text(encoding='utf-8')
    marker = '"MP3 seek reaches the requested position");\n                finish(client);'
    assert marker in base
    base = base.replace('try (image) {', '''try (image) {
                Path debug = client.gameDirectory.toPath().resolve("last-frame.png");
                image.writeToFile(debug);''')
    base = base.replace(marker, '''"MP3 seek reaches the requested position");
                TogetherChecks.start(client, mod);
                next();
            } else if (stage == 21 && ready()) {
                TogetherChecks.menu(client);
                shot(client, "together", this::next);
            } else if (stage == 22 && ready()) {
                if (!TogetherChecks.network(client, mod)) return;
                finish(client);''')
    base = base.replace('MusicMod.LOG.info("SMOKE COMPLETE");', 'MusicMod.LOG.info("SMOKE COMPLETE WITH TOGETHER {}", TogetherChecks.checks);')
    (sources/'PortSmokeTest.java').write_text(base, encoding='utf-8')
    helper = ROOT/'together-tests/integration/studio/king220l/yamusic/TogetherChecks.java'
    mixins = list((PORTS/version/'smoke-tests/src/studio/king220l/yamusic/smoke').rglob('*.java'))
    classes = work/'classes'; classes.mkdir(exist_ok=True)
    classpath_file = work/'compile.args'
    compile_args = ['-encoding','UTF-8','--release','25','-proc:none','-classpath',os.pathsep.join(cp_paths),'-d',str(classes),str(sources/'PortSmokeTest.java'),str(helper),*map(str,mixins)]
    classpath_file.write_text('\n'.join(json.dumps(arg.replace('\\','/'),ensure_ascii=False) for arg in compile_args),encoding='utf-8')
    subprocess.run([str(JAVA/'javac.exe'),'@'+str(classpath_file)],check=True)
    smoke = game/'mods/King-Music-Together-Test.jar'
    with zipfile.ZipFile(smoke,'w',zipfile.ZIP_DEFLATED) as jar:
        for folder in [classes,PORTS/version/'smoke-tests/resources']:
            for path in folder.rglob('*'):
                if path.is_file(): jar.write(path,path.relative_to(folder).as_posix())
    config = game/'config/yamusic'; config.mkdir(parents=True,exist_ok=True)
    settings = json.loads((PORTS/version/'run/config/yamusic/settings.json').read_text(encoding='utf-8'))
    (config/'settings.json').write_text(json.dumps(settings,ensure_ascii=False),encoding='utf-8')
    (config/'together.json').write_text('{"betaLink":false,"showBadges":true}',encoding='utf-8')
    shutil.copy2(PORTS/version/'run/options.txt',game/'options.txt')
    # Sign only local test candidates; publication is a separate, gated step.
    manifest = ROOT/'official/together'/version/'manifest.txt'; manifest.parent.mkdir(parents=True,exist_ok=True)
    manifest.write_text('# KING Music Together universal / '+version+'\n'+''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in originals+[CLIENT,SERVER]),encoding='utf-8',newline='\n')
    sig = manifest.with_suffix('.sig')
    subprocess.run([str(JAVA/'java.exe'),str(ROOT/'tools/ReleaseSigner.java'),'sign',str(manifest),str(sig)],check=True)
    subprocess.run([str(JAVA/'java.exe'),str(ROOT/'tools/ReleaseSigner.java'),'verify',str(manifest),str(sig)],check=True)
    shutil.copy2(manifest,config/'official-manifest.txt'); shutil.copy2(sig,config/'official-manifest.sig')
    args[args.index('--gameDir')+1] = str(game)
    argfile = work/'launch.args'; argfile.write_text('\n'.join(json.dumps(arg.replace('\\','/'),ensure_ascii=False) for arg in args),encoding='utf-8')
    report = game/'smoke-result.txt'; report.unlink(missing_ok=True)
    return work, game, argfile, report

def run(version):
    work,game,argfile,report = prepare(version)
    online = os.environ.get('TOGETHER_ONLINE_TRUST') == '1'
    if online:
        for name in ['official-manifest.txt','official-manifest.sig']:
            (game/'config/yamusic'/name).unlink(missing_ok=True)
        args = [json.loads(line) for line in argfile.read_text(encoding='utf-8').splitlines()]
        args.insert(0, '-Dkingmusic.smoke.onlineTrust=true')
        argfile.write_text('\n'.join(json.dumps(arg.replace('\\','/'),ensure_ascii=False) for arg in args),encoding='utf-8')
    log = work/'production.log'
    with log.open('w',encoding='utf-8') as output:
        result = subprocess.run([str(JAVA/'java.exe'),'@'+str(argfile)],cwd=game,stdout=output,stderr=subprocess.STDOUT,timeout=300)
    text = log.read_text(encoding='utf-8')
    assert result.returncode == 0, (version,'game exit',result.returncode,log)
    assert report.exists() and report.read_text(encoding='utf-8').startswith('PASS:'), (version,'missing PASS report',log)
    assert 'TOGETHER GAME COMPLETE 16' in text, (version,'incomplete Together checks',log)
    if online:
        assert 'Fresh production trust verified online without cached signature' in text
        (work/'fresh-trust.txt').write_text('PASS: online signature verified without cached manifest\n',encoding='utf-8')
    print('PASS universal Together on',version,'core checks',text.count('SMOKE PASS'),'Together checks',text.count('TOGETHER GAME PASS'),flush=True)

if __name__ == '__main__':
    verify()
    for version in (sys.argv[1:] or VERSIONS):
        assert version in VERSIONS
        run(version)
