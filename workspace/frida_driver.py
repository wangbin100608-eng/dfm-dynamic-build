#!/usr/bin/env python3
"""Frida 动态反编译驱动：优先 spawn，失败则 attach 已运行应用，采集事件。"""
import frida, json, sys, time

DEV = sys.argv[1] if len(sys.argv) > 1 else 'emulator-5554'
TARGET = sys.argv[2] if len(sys.argv) > 2 else 'com.deltainventory.app'
HOOK = '/root/三角洲/frida_hook.js'
OUT = '/root/三角洲/frida-events.json'
WAIT = int(sys.argv[3]) if len(sys.argv) > 3 else 15

events = []

def on_message(msg, data):
    if msg.get('type') == 'send':
        p = msg.get('payload')
        events.append(p)
        print(json.dumps(p, ensure_ascii=False), flush=True)
    elif msg.get('type') == 'error':
        print('FRIDA_ERROR:', json.dumps(msg, ensure_ascii=False), flush=True)

dev = frida.get_device(DEV, timeout=15)
print('device:', dev, flush=True)

pid = None
resumed = True
try:
    pid = dev.spawn([TARGET])
    print('spawned pid:', pid, flush=True)
    session = dev.attach(pid)
    resumed = False
except (frida.NotSupportedError, frida.ExecutableNotFoundError) as e:
    print('spawn unavailable (%s), fallback to attach running app' % type(e).__name__, flush=True)
    proc = next((p for p in dev.enumerate_processes() if p.name in (TARGET, 'DeltaInventory')), None)
    if proc is None:
        print('target process not running; start it first', flush=True)
        sys.exit(2)
    pid = proc.pid
    print('attached pid:', pid, 'name:', proc.name, flush=True)
    session = dev.attach(pid)

script = session.create_script(open(HOOK, encoding='utf-8').read())
script.on('message', on_message)
script.load()
if not resumed:
    dev.resume(pid)
    print('resumed, collecting %ds...' % WAIT, flush=True)
else:
    print('collecting %ds from running process...' % WAIT, flush=True)
time.sleep(WAIT)
try:
    session.detach()
except Exception:
    pass
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(events, f, ensure_ascii=False, indent=2)
print('saved:', OUT, 'events:', len(events), flush=True)
