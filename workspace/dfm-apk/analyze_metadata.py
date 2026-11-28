#!/usr/bin/env python3
"""游戏本体 APK 静态元数据速析（关闭 androguard DEBUG 日志）。"""
import sys, json, os, zipfile, hashlib
try:
    from loguru import logger; logger.remove()
except Exception:
    pass
APK = sys.argv[1] if len(sys.argv) > 1 else '/root/三角洲/dfm-apk/dfm-official-1.201.37119.49.apk'
OUT = '/root/三角洲/dfm-apk/apk-metadata.json'

rep = {'file': APK, 'size': os.path.getsize(APK)}
h = hashlib.sha256()
with open(APK, 'rb') as f:
    for chunk in iter(lambda: f.read(1 << 20), b''): h.update(chunk)
rep['sha256'] = h.hexdigest()

with zipfile.ZipFile(APK) as z:
    names = z.namelist()
    rep['entry_count'] = len(names)
    dirs = {}
    for n in names: dirs[n.split('/')[0]] = dirs.get(n.split('/')[0], 0) + 1
    rep['top_level'] = dict(sorted(dirs.items(), key=lambda x: -x[1]))
    rep['dex'] = [{'name': n, 'size': z.getinfo(n).file_size} for n in names if n.endswith('.dex')]
    rep['native_libs'] = [{'name': n, 'size': z.getinfo(n).file_size} for n in names if n.startswith('lib/') and n.endswith('.so')]
    rep['assets'] = [{'name': n, 'size': z.getinfo(n).file_size} for n in names if n.startswith('assets/') and not n.endswith('/')]
    rep['signature_files'] = [n for n in names if n.startswith('META-INF/') and n.endswith(('.RSA','.DSA','.EC','.SF'))]

try:
    from androguard.core.apk import APK as AAPK
    a = AAPK(APK)
    for key, fn in [
        ('package', a.get_package), ('version_name', a.get_androidversion_name),
        ('version_code', a.get_androidversion_code), ('min_sdk', a.get_min_sdk_version),
        ('target_sdk', a.get_target_sdk_version), ('permissions', a.get_permissions),
        ('activities', a.get_activities), ('services', a.get_services),
        ('receivers', a.get_receivers), ('providers', a.get_providers),
        ('main_activity', a.get_main_activity), ('main_activities', a.get_main_activities),
    ]:
        try: rep[key] = fn()
        except Exception as e: rep[key] = 'ERR:' + str(e)
    try: rep['certificates'] = [str(x)[:200] for x in a.get_certificates()]
    except Exception as e: rep['certificates'] = 'ERR:' + str(e)
except Exception as e:
    rep['androguard_error'] = str(e)

with open(OUT, 'w', encoding='utf-8') as f: json.dump(rep, f, ensure_ascii=False, indent=2, default=str)
print('saved', OUT)
for k in ['package','version_name','version_code','min_sdk','target_sdk']:
    print(k, ':', rep.get(k))
for k in ['permissions','activities','services','receivers','providers','main_activity']:
    v = rep.get(k); print(k, ':', len(v) if isinstance(v,list) else v)
