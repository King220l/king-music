"""Publish a new universal Together release only after game, trust and CI checks."""
from pathlib import Path
import hashlib, json, subprocess, urllib.request
from test_together_matrix import ROOT, PORTS, VERSIONS, CLIENT, SERVER, verify

REPO = 'King220l/king-music'
TAG = 'v0.2.2-together-fabric-26.1-26.3'
def gh(*args):
    return subprocess.check_output(['gh',*map(str,args),'--repo',REPO],cwd=ROOT,encoding='utf-8').strip()
verify()
sha = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
assert not subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip()
runs = json.loads(gh('run','list','--branch','port/together-fabric-26.1-26.3','--limit','5','--json','headSha,status,conclusion'))
assert any(r['headSha']==sha and r['conclusion']=='success' for r in runs),'Wait for current commit CI'
manifest = ROOT/'official/together/manifest.txt'
signature = manifest.with_suffix('.sig')
hashes = {line.split()[1]:line.split()[0] for line in manifest.read_text(encoding='utf-8').splitlines() if line and not line.startswith('#')}
for path in [CLIENT,SERVER]: assert hashlib.sha256(path.read_bytes()).hexdigest()==hashes[path.name]
for version in VERSIONS:
    work = ROOT/'build/together-matrix'/version
    assert (work/'game/smoke-result.txt').read_text(encoding='utf-8').startswith('PASS:')
    assert 'TOGETHER GAME COMPLETE 16' in (work/'production.log').read_text(encoding='utf-8')
    assert (work/'game/mods'/CLIENT.name).read_bytes()==CLIENT.read_bytes()
    for name,original in [('manifest.txt',manifest),('manifest.sig',signature)]:
        url=f'https://raw.githubusercontent.com/{REPO}/port/fabric-{version}/official/{version}/{name}'
        assert urllib.request.urlopen(url,timeout=30).read()==original.read_bytes(),('remote manifest',version)
trust = ROOT/'build/together-matrix/26.3/fresh-trust.txt'
assert trust.exists() and trust.read_text(encoding='utf-8').startswith('PASS:')
assert json.loads((ROOT/'build/together-relay-result.json').read_text())['testRoomsLeft']
assert (ROOT/'build/together-dedicated/game/dedicated-result.txt').read_text(encoding='utf-8').startswith('PASS:')
notes='''KING Music Together **0.2.2** и Together Server **0.1.2** — один комплект для Fabric **26.1, 26.1.1, 26.1.2, 26.2 и 26.3**.

- Клиенту нужны Java 25, Core 0.5.16 из релиза `v0.5.16-fabric-<ваша версия>` и соответствующий Fabric API. Lyrics — по желанию.
- Клиентский JAR Together одинаковый для всех пяти версий.
- Для игры с другом на другой версии включите в Together «Связь без серверного мода · Бета» у обоих, войдите каждый в свой аккаунт Яндекса и используйте один код комнаты.
- Together Server устанавливается на сервер с Fabric API. Core на выделенном сервере не требуется. Этот JAR также одинаковый для всех пяти версий.
- Связь через Minecraft работает, когда оба игрока могут подключиться к одному серверу. Together не меняет совместимость сетевых версий Minecraft.

Проверены одинаковые готовые JAR во всех пяти версиях: меню и Enter, сетевые пакеты комнат, участники, отключение и значки, совместная загрузка с Core и Lyrics. Пройдены 16 проверок логики комнат и 6 проверок обмена через действующий бета-сервис: трек, позиция, пауза, перемотка и передача роли. Тестовые комнаты закрыты.

Реальная авторизация Яндекса и одновременное воспроизведение защищённого трека на двух аккаунтах не проверялись. Игровые тесты используют синтетические данные; для прослушивания нужен доступ к треку в каждом аккаунте.

Universal Together client/server for Fabric 26.1–26.3. Use a matching version-specific Core and Fabric API. Cross-version rooms use the beta link; the mod does not bridge Minecraft network protocols. Real Yandex account playback remains untested.
'''
notes += f'\n[Исходники](https://github.com/{REPO}/tree/{sha}) · [Проверки](https://github.com/{REPO}/blob/{sha}/TOGETHER_PORT.md)\n'
folder = PORTS/'tools/release-checks/together-universal'; folder.mkdir(parents=True,exist_ok=True)
body=folder/'notes.md';body.write_text(notes,encoding='utf-8',newline='\n')
existing=subprocess.run(['gh','release','view',TAG,'--repo',REPO],capture_output=True)
assert existing.returncode!=0,'Release already exists; inspect before retrying'
files=[CLIENT,SERVER,manifest,signature]
print(gh('release','create',TAG,*files,'--target',sha,'--title','KING Music Together — Fabric 26.1–26.3','--notes-file',body,'--draft','--latest=false'),flush=True)
download=folder/'assets';download.mkdir(exist_ok=True)
gh('release','download',TAG,'--dir',download)
for original in files: assert (download/original.name).read_bytes()==original.read_bytes()
print('PASS downloaded assets match local verified files',flush=True)
gh('release','edit',TAG,'--draft=false','--latest=false')
print('PUBLISHED '+gh('release','view',TAG,'--json','url','--jq','.url'),flush=True)
