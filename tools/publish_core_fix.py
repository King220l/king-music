"""Publish a new, verified 26.3 Core release without changing old release assets."""
from pathlib import Path
import hashlib,json,os,subprocess,urllib.request

root=Path(__file__).resolve().parents[1]
repo='King220l/king-music';tag='v0.5.17-fabric-26.3'
core=root/'build/libs/King-Music-0.5.17-Fabric-26.3.jar'
manifest=root/'official/26.3/manifest.txt';signature=manifest.with_suffix('.sig')
def gh(*args):return subprocess.check_output(['gh',*map(str,args),'--repo',repo],cwd=root,encoding='utf-8').strip()
sha=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
assert not subprocess.check_output(['git','status','--porcelain'],cwd=root,text=True).strip()
for name,full in [('check-king-pack-no-ixeris-candidate-0.5.17',True),('check-king-pack-263-candidate-0.5.17',False)]:
    work=root/'build'/name
    result=json.loads((work/'exit-result.json').read_text(encoding='utf-8'))
    assert result['exitCode']==0 and result['coreVersion']=='0.5.17' and result['togetherChecks']==16
    assert (work/'game/smoke-result.txt').read_text(encoding='utf-8').startswith('PASS:')
    assert (work/'game/mods'/core.name).read_bytes()==core.read_bytes()
    if full:assert result['shutdownGuardTriggered']
    else:assert result['onlineTrust'] and result['shutdownGuardTriggered']
assert any(r['headSha']==sha and r['conclusion']=='success' for r in json.loads(gh('run','list','--branch','fix/fabric-26.3-shutdown','--limit','5','--json','headSha,conclusion')))
for p in [manifest,signature]:
    url=f'https://raw.githubusercontent.com/{repo}/port/fabric-26.3/official/26.3/{p.name}'
    assert urllib.request.urlopen(url,timeout=30).read()==p.read_bytes()
subprocess.run([str(Path(os.environ['JAVA_HOME'])/'bin/java.exe'),str(root/'tools/ReleaseSigner.java'),'verify',str(manifest),str(signature)],check=True)
lyrics=root.parent/'tools/release-checks/26.3/assets/King-Music-Lyrics-0.1.5-Fabric-26.3.jar'
together=root.parent/'tools/release-checks/together-universal/assets/King-Music-Together-0.2.2-Fabric-26.1-26.3.jar'
files=[core,lyrics,together,manifest,signature]
hashes={line.split()[1]:line.split()[0] for line in manifest.read_text(encoding='utf-8').splitlines() if line and not line.startswith('#')}
for p in [core,lyrics,together]:assert hashlib.sha256(p.read_bytes()).hexdigest()==hashes[p.name]
notes='''KING Music Core **0.5.17 для Minecraft 26.3 / Fabric / Java 25**.

Исправлено зависание при повторной остановке уже завершившегося встроенного сервера: клиент больше не ждёт задачу в потоке, который уже не работает. Сохранение мира и обычная остановка активного сервера остаются штатными.

Проверено с Fabric Loader **0.20.1** и Fabric API **0.170.0+26.3**: запуск, F8, WAV/MP3, пауза и перемотка, Lyrics, HUD и Together, сохранение мира и завершение процесса. Проверка сборки на GitHub пройдена.

В комплекте также совместимые Lyrics 0.1.5 и универсальный Together 0.2.2. Их JAR остаются прежними. Улучшения «Моей волны» из GitHub 0.5.16 сохранены. Visualizer в комплект не входит.

В финальной проверке полной сборки прошли 60 игровых проверок, включая повторную остановку сохранённого мира и получение подписи с GitHub без кэша. Ixeris и FastQuit оставлены включёнными.

Удалите старый Core из mods перед установкой нового. Нужны Java 25, Fabric Loader и Fabric API для 26.3. Открытие — F8. Реальная авторизация Яндекса и воспроизведение на двух настоящих аккаунтах не проверялись.
'''
notes+=f'\n[Исходники](https://github.com/{repo}/tree/{sha}) · [Результаты проверок](https://github.com/{repo}/blob/{sha}/FABRIC_26.3_FIX.md)\n'
folder=root.parent/'tools/release-checks/core-0.5.17-26.3';folder.mkdir(parents=True,exist_ok=True)
body=folder/'notes.md';body.write_text(notes,encoding='utf-8',newline='\n')
assert subprocess.run(['gh','release','view',tag,'--repo',repo],capture_output=True).returncode!=0,'Existing release: inspect before retrying'
print(gh('release','create',tag,*files,'--target',sha,'--title','KING Music 0.5.17 — Fabric 26.3','--notes-file',body,'--draft','--latest=false'),flush=True)
assets=folder/'assets';assets.mkdir(exist_ok=True)
gh('release','download',tag,'--dir',assets)
for p in files:assert (assets/p.name).read_bytes()==p.read_bytes()
print('PASS uploaded files match verified local JARs',flush=True)
gh('release','edit',tag,'--draft=false','--latest=false')
info=json.loads(gh('release','view',tag,'--json','url,isDraft,assets'))
assert not info['isDraft'] and len(info['assets'])==5
print('PUBLISHED '+info['url'],flush=True)
