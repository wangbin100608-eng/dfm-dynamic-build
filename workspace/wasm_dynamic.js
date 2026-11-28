'use strict';
// 动态执行 WASM 并反射其导出接口：读取游戏数据、版本、物品库等
const fs = require('fs');
const path = '/root/工作区/df-browse-decompiled/playable/assets/BBjP65vW.wasm';
const bytes = fs.readFileSync(path);

function readCStr(mem, ptr, max) {
  if (!ptr) return '';
  const u8 = new Uint8Array(mem.buffer);
  let s = '';
  for (let i = 0; i < (max || 200); i++) {
    const c = u8[ptr + i];
    if (c === 0) break;
    s += String.fromCharCode(c);
  }
  return s;
}

// 提供最小导入桩，让 WASM 能实例化
const imports = {};
const module = new WebAssembly.Module(bytes);
WebAssembly.Module.imports(module).forEach(im => {
  imports[im.module] = imports[im.module] || {};
  imports[im.module][im.name] = function () {
    // 视作 no-op；返回值按常见类别给 0
    return 0;
  };
});
const inst = new WebAssembly.Instance(module, imports);
const ex = inst.exports;
const mem = ex.memory;

function call0(name) {
  try {
    const r = ex[name]();
    if (typeof r === 'number') return { name, type: typeof r, value: r, str: r ? readCStr(mem, r) : '' };
    return { name, type: typeof r, value: String(r) };
  } catch (e) { return { name, error: String(e) }; }
}

const report = { file: path, bytes: bytes.length, exports: WebAssembly.Module.exports(module).map(e => e.name) };
report.probes = [
  'core_data_version', 'dataVersion', 'dataModes', 'i18nLocales',
  'wasm_bundled_price_version', 'wasm_active_price_version', 'wasm_get_game_modes',
  'wasm_get_safe_box_sizes', 'wasm_get_all_items', 'wasm_get_melee_weapons',
  'warmup', 'gunsmithWeapons'
].map(call0);

// 尝试读取物品库（导出返回指针，通常配合长度函数）
try {
  const p = ex.wasm_get_all_items();
  report.all_items_ptr = p;
  report.all_items_head = p ? readCStr(mem, p, 500) : '';
} catch (e) { report.all_items_error = String(e); }

console.log(JSON.stringify(report, null, 2));
fs.writeFileSync('/root/三角洲/wasm-dynamic-report.json', JSON.stringify(report, null, 2));
