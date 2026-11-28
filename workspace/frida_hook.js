'use strict';
// 动态反编译 hook：类加载、native 库加载、关键 Java 方法调用
var TAG = 'DYNDEC';
function log(o) { try { send(Object.assign({ tag: TAG }, o)); } catch (e) {} }

// 1) native so 动态加载记录
try {
  var dlopen = Module.findExportByName(null, 'dlopen');
  if (dlopen) {
    Interceptor.attach(dlopen, {
      onEnter: function (a) { try { this.path = a[0].readCString(); } catch (e) { this.path = null; } },
      onLeave: function (r) {
        if (this.path && /(deltainventory|di_core|opencv|frida|libc\.so|libart\.so)/.test(this.path))
          log({ type: 'dlopen', path: this.path, result: r.toString() });
      }
    });
  } else log({ type: 'warn', msg: 'dlopen not found' });
} catch (e) { log({ type: 'err', where: 'dlopen', msg: String(e) }); }

// 2) Java 层：枚举业务类 + hook 关键方法
var HOOKS = [
  ['com.deltainventory.app.MainActivity', ['onCreate', 'startScreenCapture', 'initProcessor']],
  ['com.deltainventory.app.domain.ScanProcessor', ['init', 'process', 'start', 'stop']],
  ['com.deltainventory.app.vision.IconMatcher', ['matchRegion', 'match']],
  ['com.deltainventory.app.vision.IconScanEngine', ['scan']],
  ['com.deltainventory.app.capture.CaptureService', ['onCreate', 'onStartCommand']]
];
function hookJava() {
  Java.perform(function () {
    Java.enumerateLoadedClasses({
      onMatch: function (n) { if (/^com\.deltainventory/.test(n)) log({ type: 'class', name: n }); },
      onComplete: function () { log({ type: 'classes_done' }); }
    });
    HOOKS.forEach(function (t) {
      var C;
      try { C = Java.use(t[0]); } catch (e) { log({ type: 'miss', cls: t[0] }); return; }
      t[1].forEach(function (mn) {
        try {
          var m = C[mn];
          if (!m || !m.overloads) return;
          m.overloads.forEach(function (ov, i) {
            ov.implementation = function () {
              var args = [];
              for (var k = 0; k < arguments.length; k++) {
                try { args.push(String(arguments[k])); } catch (e) { args.push('<obj>'); }
              }
              log({ type: 'call', cls: t[0], method: mn, ov: i, args: args });
              return ov.apply(this, arguments);
            };
            log({ type: 'hooked', cls: t[0], method: mn, ov: i, sig: ov.toString().slice(0, 200) });
          });
        } catch (e) { log({ type: 'err', where: t[0] + '.' + mn, msg: String(e) }); }
      });
    });
  });
}
setTimeout(function () { try { hookJava(); } catch (e) { log({ type: 'err', where: 'hookJava', msg: String(e) }); } }, 700);
