import test from 'node:test';import assert from 'node:assert/strict';import {unit,roi,csvCell,sortRows} from '../site/format.mjs';
test('unknown stays blank; confirmed zero remains visible',()=>{assert.equal(unit(null),'');assert.equal(unit(0),'$0');assert.equal(roi(null),'');assert.equal(roi(-100),'-100.0%')});
test('CSV escapes formulas and quotes',()=>{assert.equal(csvCell('=SUM(A1)'),`"'=SUM(A1)"`);assert.equal(csvCell('a"b'),'"a""b"');assert.equal(csvCell(-100),'"-100"')});
test('sort leaves unknown last in either direction',()=>{assert.deepEqual(sortRows([{x:null},{x:1},{x:2}],'x',-1).map(r=>r.x),[2,1,null])});
