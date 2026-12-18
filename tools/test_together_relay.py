"""Synthetic protocol-v2 exchange against the existing beta relay; always leaves.

No Yandex token, account login, audio request or personal player information.
The server receives two random test identities and synthetic track metadata.
"""
from pathlib import Path
import json, uuid, urllib.request

ENDPOINT = 'https://king220l.com/king-music-link/v1/poll'
host, peer = uuid.uuid4().hex, uuid.uuid4().hex
checks = []

def call(client, op='poll', **kwargs):
    payload = dict(client=client,op=op,code='',target='',name='KING compatibility test',world='',badge='',see=False,publish=False,epoch=None,state=None,signedIn=True,protocol=2)
    payload.update(kwargs)
    request = urllib.request.Request(ENDPOINT,data=json.dumps(payload).encode('utf-8'),headers={'Content-Type':'application/json','User-Agent':'KingMusicTogether/0.2 compatibility test'})
    with urllib.request.urlopen(request,timeout=15) as response:
        assert response.status == 200
        result = json.load(response)
    assert not result.get('error'), result.get('error')
    return result

def check(value, message):
    assert value, message
    checks.append(message)
    print('RELAY PASS',message,flush=True)

try:
    track = dict(source='YANDEX',id='123:456',title='Synthetic compatibility test',artist='KING test',duration=60000,position=12000,paused=False,instance=1,revision=1)
    created = call(host,'create',publish=True,state=track)['room']
    check(created['host'] and len(created['code']) == 10,'host creates isolated protocol-v2 room')
    joined = call(peer,'join',code=created['code'])['room']
    check(not joined['host'] and joined['count'] == 2,'other version uses same room protocol')
    check(joined['track']['id'] == track['id'] and joined['track']['position'] == 12000,'track and position cross beta relay')
    paused = dict(track,position=30000,paused=True,revision=2)
    call(host,publish=True,epoch=created['epoch'],state=paused)
    received = call(peer)['room']
    check(received['track']['paused'] and received['track']['position'] == 30000 and received['track']['revision'] == 2,'pause and seek revision cross beta relay')
    transferred = call(host,'transfer',target=joined['own'])['room']
    check(not transferred['host'] and transferred['epoch'] > created['epoch'],'host transfer crosses beta relay')
    new_host = call(peer,publish=True,epoch=transferred['epoch'],state=track)['room']
    check(new_host['host'],'other version can become host')
finally:
    for client in [host,peer]:
        call(client,'leave')
print('RELAY COMPLETE',len(checks),flush=True)
root = Path(__file__).resolve().parents[1]
report = root/'build/together-relay-result.json'
report.parent.mkdir(exist_ok=True)
report.write_text(json.dumps({'endpoint':ENDPOINT,'checks':checks,'accountLoginTested':False,'audioPlaybackTested':False,'testRoomsLeft':True},indent=2),encoding='utf-8')
