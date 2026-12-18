"""After successful game tests, sign the universal manifest; no uploads."""
from pathlib import Path
import hashlib, os, re, subprocess
from test_together_matrix import ROOT, PORTS, VERSIONS, CLIENT, SERVER, verify

verify()
public = (Path.home()/'.kingmusic/release-signing.pub').read_text(encoding='utf-8').strip()
pinned = re.search(r'PUBLIC_KEY\s*=\s*"([^"]+)"', (ROOT/'src/studio/king220l/yamusic/BuildTrust.java').read_text(encoding='utf-8')).group(1)
assert public == pinned
artifacts = [CLIENT,SERVER]
for version in VERSIONS:
    work = ROOT/'build/together-matrix'/version
    assert (work/'game/smoke-result.txt').read_text(encoding='utf-8').startswith('PASS:')
    assert 'TOGETHER GAME COMPLETE 16' in (work/'production.log').read_text(encoding='utf-8')
    for path in [CLIENT,SERVER]:
        assert (work/'game/mods'/path.name).read_bytes() == path.read_bytes()
    assets = PORTS/'tools/release-checks'/version/'assets'
    artifacts += [assets/f'King-Music-0.5.16-Fabric-{version}.jar',assets/f'King-Music-Lyrics-0.1.5-Fabric-{version}.jar']
manifest = ROOT/'official/together/manifest.txt'
manifest.parent.mkdir(parents=True,exist_ok=True)
manifest.write_text('# KING Music Together 0.2.2 / Fabric 26.1-26.3\n'+''.join(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name+'\n' for path in artifacts),encoding='utf-8',newline='\n')
java = str(Path(os.environ['JAVA_HOME'])/'bin/java.exe')
signer = str(ROOT/'tools/ReleaseSigner.java')
subprocess.run([java,signer,'sign',str(manifest),str(manifest.with_suffix('.sig'))],check=True)
subprocess.run([java,signer,'verify',str(manifest),str(manifest.with_suffix('.sig'))],check=True)
print('PASS signed universal manifest: twelve verified JAR hashes')
