#!/usr/bin/env bash
set -u
D="${1:-emulator-5554}"
adb -s "$D" shell 'kill -9 $(pidof ld-musl-x86_64.so.1) 2>/dev/null; for i in $(seq 1 60); do p=$(netstat -tlnp 2>/dev/null | grep 27042 | awk "{print \$NF}" | cut -d/ -f1); [ -z "$p" ] && break; kill -9 "$p" 2>/dev/null; done; nohup /data/local/tmp/ld-musl-x86_64.so.1 /data/local/tmp/frida-server -D > /data/local/tmp/frida-run.log 2>&1 &'
for i in $(seq 1 10); do
  sleep 1
  if adb -s "$D" shell 'netstat -tlnp 2>/dev/null | grep -q 27042'; then
    echo "frida-server up on $D"
    exit 0
  fi
done
echo "frida-server failed"; adb -s "$D" shell 'cat /data/local/tmp/frida-run.log 2>/dev/null | head'; exit 1
