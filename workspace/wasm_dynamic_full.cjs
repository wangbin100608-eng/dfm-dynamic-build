'use strict';
// 完整动态反编译：正确初始化 wasm-bindgen 运行时，调用真实导出读取运行时数据
const fs = require('fs');
const path = '/root/工作区/df-browse-decompiled/playable/assets/BBjP65vW.wasm';
const bytes = fs.readFileSync(path);

let logBuf = [];
const imports = {};
const waMod = new WebAssembly.Module(bytes);
WebAssembly.Module.imports(waMod).forEach(im => {
  imports[im.module] = imports[im.module] || {};
  imports[im.module][im.name] = function (a, b, c) {
    // 捕获 wasm 发往 JS 的日志/错误字符串
    if (im.name.indexOf('log') !== -1 || im.name.indexOf('error') !== -1) {
      try { logBuf.push(decodeStr(a, b)); } catch (e) {}
    }
    return 0;
  };
});

const inst = new WebAssembly.Instance(waMod, imports);
const ex = inst.exports;
function mem() { return new Uint8Array(ex.memory.buffer); }
function decodeStr(ptr, len) {
  if (!ptr || !len) return '';
  return new TextDecoder('utf-8').decode(mem().subarray(ptr >>> 0, (ptr >>> 0) + (len >>> 0)));
}
// wasm-bindgen 返回四元组 [ptr, len, exnidx, _]
function readRet(r) {
  if (!r) return null;
  if (r[2]) return { error: 'exn#' + r[2] };
  return decodeStr(r[0], r[1]);
}

// 必须调用启动函数，否则数据段/堆未初始化
try { ex.__wbindgen_start(); } catch (e) {}
try { ex.wasm_module_init(); } catch (e) {}

const out = {
  file: path,
  bytes: bytes.length,
  exports: WebAssembly.Module.exports(waMod).map(e => e.name),
  imports: WebAssembly.Module.imports(waMod).map(i => i.module + ':' + i.name),
  data: {}
};
function grab(name, fn) {
  try { out.data[name] = fn(); } catch (e) { out.data[name] = { error: String(e) }; }
}
grab('core_data_version', () => readRet(ex.core_data_version()));
grab('dataVersion', () => readRet(ex.dataVersion()));
grab('dataModes', () => readRet(ex.dataModes()));
grab('i18nLocales', () => readRet(ex.i18nLocales()));
grab('game_modes', () => readRet(ex.wasm_get_game_modes()));
grab('safe_box_sizes', () => readRet(ex.wasm_get_safe_box_sizes()));
grab('melee_weapons', () => readRet(ex.wasm_get_melee_weapons()));
grab('bundled_price_version', () => ex.wasm_bundled_price_version() >>> 0);
grab('active_price_version', () => ex.wasm_active_price_version() >>> 0);

// 物品库：JSON 数组，运行时真实数据
grab('all_items', () => {
  const s = readRet(ex.wasm_get_all_items());
  if (!s || s.error) return s;
  try {
    const arr = JSON.parse(s);
    const byClass = {};
    for (const it of arr) {
      const k = it.primaryClass || it.class || 'unknown';
      byClass[k] = (byClass[k] || 0) + 1;
    }
    return { count: arr.length, jsonBytes: s.length, byClass, sample: arr.slice(0, 3) };
  } catch (e) { return { parseError: String(e), head: String(s).slice(0, 400) }; }
});

// 沙箱初始化后读取初始游戏状态
grab('initialize_sandbox', () => {
  const s = readRet(ex.wasm_initialize_sandbox());
  if (!s || s.error) return s;
  try { const o = JSON.parse(s); return { keys: Object.keys(o), brief: JSON.stringify(o).slice(0, 500) }; }
  catch (e) { return { head: String(s).slice(0, 500) }; }
});

fs.writeFileSync('/root/三角洲/wasm-dynamic-full.json', JSON.stringify(out, null, 2));
console.log('=== DATA ===');
for (const [k, v] of Object.entries(out.data)) {
  let s = typeof v === 'string' ? v : JSON.stringify(v);
  console.log(k + ':', s.length > 300 ? s.slice(0, 300) + '…' : s);
}
console.log('\nimports:', out.imports.length, 'exports:', out.exports.length, 'logs:', logBuf.length);
