'use strict';
// 深度动态反编译：函数级调用 + 运行时内存 dump
const fs = require('fs');
const ASSETS = '/root/工作区/df-browse-decompiled/playable/assets/';
const bytes = fs.readFileSync(ASSETS + 'BBjP65vW.wasm');

const imports = {};
const waMod = new WebAssembly.Module(bytes);
WebAssembly.Module.imports(waMod).forEach(im => {
  imports[im.module] = imports[im.module] || {};
  imports[im.module][im.name] = () => 0;
});
const inst = new WebAssembly.Instance(waMod, imports);
const ex = inst.exports;
try { ex.__wbindgen_start(); } catch (e) {}
try { ex.wasm_module_init(); } catch (e) {}

function mem() { return new Uint8Array(ex.memory.buffer); }
function dec(ptr, len) {
  if (!ptr || !len) return '';
  return new TextDecoder('utf-8').decode(mem().subarray(ptr >>> 0, (ptr >>> 0) + (len >>> 0)));
}
function ret(r) { return r && !r[2] ? dec(r[0], r[1]) : null; }

const report = { timestamp: new Date().toISOString(), calls: {}, artifacts: {} };

// 全量物品库落盘
const allJson = ret(ex.wasm_get_all_items());
if (allJson) {
  const items = JSON.parse(allJson);
  fs.writeFileSync('/root/三角洲/game-items-runtime.json', JSON.stringify(items, null, 2));
  report.artifacts.items = { count: items.length, file: '/root/三角洲/game-items-runtime.json', bytes: allJson.length };
  // 动态调用单价计算：取前 3 件物品 ID
  for (const it of items.slice(0, 3)) {
    try {
      const price = ret(ex.wasm_calculate_item_price(JSON.stringify(it.objectID)));
      report.calls['price_' + it.objectID] = { name: it.objectName, price: price };
    } catch (e) { report.calls['price_' + it.objectID] = { error: String(e) }; }
  }
}

// 初始化沙箱并读取完整运行时状态
const sandboxJson = ret(ex.wasm_initialize_sandbox());
if (sandboxJson) {
  fs.writeFileSync('/root/三角洲/game-sandbox-initial.json', JSON.stringify(JSON.parse(sandboxJson), null, 2));
  report.artifacts.sandbox = { file: '/root/三角洲/game-sandbox-initial.json', bytes: sandboxJson.length };
  const st = JSON.parse(sandboxJson);
  report.calls.sandbox_keys = Object.keys(st);
  // 序列化/反序列化往返验证
  try {
    const ser = ret(ex.wasm_serialize_game_state(sandboxJson));
    report.calls.serialize_roundtrip = ser ? { ok: true, bytes: ser.length } : { ok: false };
  } catch (e) { report.calls.serialize_roundtrip = { error: String(e) }; }
}

// 各模式初始化
for (const mode of ['standard']) {
  try {
    const r = ret(ex.wasm_initialize_game_from_mode(mode));
    report.calls['init_mode_' + mode] = r ? { ok: true, bytes: r.length, head: r.slice(0, 200) } : { ok: false };
  } catch (e) { report.calls['init_mode_' + mode] = { error: String(e) }; }
}

// 容器占用 / 校验类函数动态探针
for (const [name, args] of [
  ['wasm_get_safe_box_sizes', []],
  ['wasm_get_game_modes', []],
  ['wasm_get_melee_weapons', []],
  ['core_data_version', []],
  ['dataVersion', []]
]) {
  try { report.calls[name] = ret(ex[name](...args)); }
  catch (e) { report.calls[name] = { error: String(e) }; }
}

fs.writeFileSync('/root/三角洲/wasm-deep-report.json', JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, null, 2).slice(0, 3000));
