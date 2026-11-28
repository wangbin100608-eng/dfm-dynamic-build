console.log('[GADGET] script loaded, pid=' + Process.id + ' arch=' + Process.arch);
try {
  Java.perform(function () {
    console.log('[GADGET] Java.perform ready');
    Java.enumerateLoadedClasses({
      onMatch: function (n) { if (n.indexOf('com.deltainventory') === 0) console.log('[GADGET][CLASS] ' + n); },
      onComplete: function () { console.log('[GADGET] enumerate done'); }
    });
    var acts = [
      ['com.deltainventory.app.MainActivity', ['onCreate','startScreenCapture','initProcessor']],
      ['com.deltainventory.app.domain.ScanProcessor', ['init','process']],
      ['com.deltainventory.app.vision.IconMatcher', ['matchRegion','match']]
    ];
    acts.forEach(function (t) {
      var C; try { C = Java.use(t[0]); } catch (e) { console.log('[GADGET][MISS] ' + t[0]); return; }
      t[1].forEach(function (mn) {
        try {
          if (!C[mn] || !C[mn].overloads) return;
          C[mn].overloads.forEach(function (ov, i) {
            ov.implementation = function () {
              var a = []; for (var k = 0; k < arguments.length; k++) { try { a.push(String(arguments[k]).slice(0,80)); } catch (e) { a.push('?'); } }
              console.log('[GADGET][CALL] ' + t[0] + '.' + mn + '(' + a.join(',') + ')');
              return ov.apply(this, arguments);
            };
            console.log('[GADGET][HOOK] ' + t[0] + '.' + mn + '#' + i);
          });
        } catch (e) { console.log('[GADGET][ERR] ' + t[0] + '.' + mn + ' ' + e); }
      });
    });
  });
} catch (e) { console.log('[GADGET][FATAL] ' + e + '\n' + e.stack); }
