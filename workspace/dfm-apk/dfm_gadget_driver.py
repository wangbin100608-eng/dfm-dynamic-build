#!/usr/bin/env python3
"""游戏本体动态反编译驱动：连接 Gadget listen，注入 hook，采集事件并落盘。"""
import frida, json, sys, time

HOST = sys.argv[1] if len(sys.argv) > 1 else '127.0.0.1:27042'
HOOK = sys.argv[2] if len(sys.argv) > 2 else '/root/三角洲/dfm-apk/dfm_hook.js'
OUT = sys.argv[3] if len(sys.argv) > 3 else '/root/三角洲/dfm-apk/dfm-dynamic-events.json'
WAIT = int(sys.argv[4]) if len(sys.argv) > 4 else 20

events = []
def on_message(msg, data):
    if msg.get('type') == 'send':
        p = msg.get('payload')
        events.append(p)
        t = p.get('type', '?')
        if t in ('start','modules_total','dlopen','hooked','call','rot5','classes_done','module','err','warn'):
            print(json.dumps(p, ensure_ascii=False)[:220], flush=True)
    elif msg.get('type') == 'error':
        print('FRIDA_ERR:', msg.get('description', '')[:300], flush=True)

m = frida.get_device_manager()
d = m.add_remote_device(HOST)
print('device:', d, flush=True)
ps = d.enumerate_processes()
print('procs:', [(p.pid, p.name) for p in ps], flush=True)
if not ps:
    print('NO_PROCESS', flush=True); sys.exit(2)

s = d.attach(ps[0].pid)
print('attached:', ps[0], flush=True)
sc = s.create_script(open(HOOK, encoding='utf-8').read())
sc.on('message', on_message)
sc.load()
print('script loaded, collecting %ds...' % WAIT, flush=True)
time.sleep(WAIT)
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(events, f, ensure_ascii=False, indent=2)
print('saved:', OUT, 'events:', len(events), flush=True)
s.detach()
