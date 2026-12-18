"""Package only the final, tested universal client and server artifacts."""
import hashlib, shutil, zipfile
from test_together_matrix import ROOT, PORTS, VERSIONS, CLIENT, SERVER, verify

verify()
for version in VERSIONS:
    work=ROOT/'build/together-matrix'/version
    assert (work/'game/smoke-result.txt').read_text(encoding='utf-8').startswith('PASS:')
    assert 'TOGETHER GAME COMPLETE 16' in (work/'production.log').read_text(encoding='utf-8')
    for path in [CLIENT,SERVER]:assert (work/'game/mods'/path.name).read_bytes()==path.read_bytes()
manifest=ROOT/'official/together/manifest.txt'
hashes={line.split()[1]:line.split()[0] for line in manifest.read_text(encoding='utf-8').splitlines() if line and not line.startswith('#')}
for path in [CLIENT,SERVER]:assert hashlib.sha256(path.read_bytes()).hexdigest()==hashes[path.name]
readme='''KING Music Together 0.2.2 — универсальный клиент для Fabric
Поддерживаются: 26.1, 26.1.1, 26.1.2, 26.2, 26.3. Нужна Java 25.

Игроку: положите JAR из client в mods. Установите Core 0.5.16 из нашего
релиза v0.5.16-fabric-ВАША_ВЕРСИЯ и Fabric API для своей версии игры.
У друзей одинаковый Together, но Core и Fabric API каждый выбирает под свою игру.

Для друга на другой версии: у обоих в Together включите
«Связь без серверного мода · Бета», войдите каждый в свой аккаунт Яндекса,
создайте комнату и введите её код у друга. Доступ к треку нужен каждому аккаунту.

JAR из server нужен администратору сервера Fabric с Fabric API для связи
через Minecraft. Core на выделенном сервере не нужен. Этот серверный JAR
также универсален для пяти перечисленных версий.
Together не меняет сетевую совместимость разных версий самого Minecraft.

Готовые JAR проверены в пяти версиях игры и на выделенном сервере 26.3.
Обмен состоянием через действующий бета-сервис проверен синтетическими данными.
Реальный вход Яндекса и воспроизведение защищённого трека двумя аккаунтами
одновременно не проверялись.

Релиз и подробности:
https://github.com/King220l/king-music/releases/tag/v0.2.2-together-fabric-26.1-26.3
'''
out=PORTS/'downloads';out.mkdir(exist_ok=True)
target=out/'KING-Music-Together-0.2.2-Universal-26.1-26.3.zip'
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as jar:
    jar.write(CLIENT,'client/'+CLIENT.name)
    jar.write(SERVER,'server/'+SERVER.name)
    jar.write(manifest,'manifest.txt');jar.write(manifest.with_suffix('.sig'),'manifest.sig')
    jar.writestr('README.txt',readme.encode('utf-8'))
with zipfile.ZipFile(target) as jar:assert jar.testzip() is None and len(jar.namelist())==5
for path in [CLIENT,SERVER]:shutil.copy2(path,out/path.name)
print('PASS package:',target,target.stat().st_size,'bytes')
