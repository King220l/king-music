"""Build a client download from byte-identical tested and signed artifacts."""
from pathlib import Path
import hashlib,json,shutil,zipfile

root=Path(__file__).resolve().parents[1]
core=root/'build/libs/King-Music-0.5.17-Fabric-26.3.jar'
lyrics=root.parent/'tools/release-checks/26.3/assets/King-Music-Lyrics-0.1.5-Fabric-26.3.jar'
together=root.parent/'tools/release-checks/together-universal/assets/King-Music-Together-0.2.2-Fabric-26.1-26.3.jar'
for name in ['check-king-pack-no-ixeris-candidate-0.5.17','check-king-pack-263-candidate-0.5.17']:
    work=root/'build'/name
    status=json.loads((work/'exit-result.json').read_text(encoding='utf-8'))
    assert status['exitCode']==0 and status['coreVersion']=='0.5.17' and status['togetherChecks']==16
    assert (work/'game/mods'/core.name).read_bytes()==core.read_bytes()
manifest=root/'official/26.3/manifest.txt';sig=manifest.with_suffix('.sig')
hashes={line.split()[1]:line.split()[0] for line in manifest.read_text(encoding='utf-8').splitlines() if line and not line.startswith('#')}
for path in [core,lyrics,together]:assert hashlib.sha256(path.read_bytes()).hexdigest()==hashes[path.name]
readme='''KING Music Core 0.5.17 — Minecraft 26.3 / Fabric / Java 25

Положите JAR из папки mods в mods своего профиля. Перед установкой уберите
старый Core: одновременно должна быть включена только одна версия KING Music.
Установите Fabric API для 26.3. Проверены Loader 0.20.1 и API 0.170.0+26.3.
Открытие плеера — F8.

В optional лежат Lyrics 0.1.5 и универсальный Together 0.2.2. Их можно добавить
по желанию. Для связи с другом на другой версии нужен одинаковый Together,
свой Core/Fabric API под свою игру и включённая «Связь без серверного мода · Бета».

Core 0.5.17 исправляет ожидание остановленного встроенного сервера при выходе.
Сохранение мира проверено. Финальный запуск всей сборки прошёл 60 проверок
и завершился штатно. Ixeris, FastQuit и остальные моды оставлены включёнными.
Настройки игрока, токены и сохранения в этот архив не входят.

Реальный вход Яндекса и воспроизведение двумя настоящими аккаунтами не проверялись.
Релиз: https://github.com/King220l/king-music/releases/tag/v0.5.17-fabric-26.3
'''
out=root.parent/'downloads';out.mkdir(exist_ok=True)
archive=out/'KING-Music-0.5.17-Fabric-26.3-Checked.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    z.write(core,'mods/'+core.name)
    for path in [lyrics,together]:z.write(path,'optional/'+path.name)
    z.write(manifest,'manifest.txt');z.write(sig,'manifest.sig')
    z.writestr('README.txt',readme.encode('utf-8'))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None and len(z.namelist())==6
shutil.copy2(core,out/core.name)
print('PASS checked package',archive,archive.stat().st_size,'bytes')
