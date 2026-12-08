import test from 'node:test';import assert from 'node:assert/strict';import {aggregate} from '../supabase/functions/marketing-roi-spend/spend.mjs';
const google=[{day:'2026-11-01',cost:213.08113}],raw=[{day:'2026-11-01',data:{costMicros:'213081130'}}],meta=[{day:'2026-11-01',channel:'Webinar',campaign:'a',spend:1.23},{day:'2026-11-01',channel:'Meta Ads',campaign:'b',spend:2}];
test('spend reconciles micros and separates webinar from other Meta',()=>{const r=aggregate(google,raw,meta);assert.equal(r.daily.find(x=>x.channel==='Google Ads').spend,'213.081130');assert.equal(r.daily.find(x=>x.channel==='Internal Webinar').spend,'1.23');assert.equal(r.daily.find(x=>x.channel==='Meta Ads').spend,'2.00')});
test('mismatched source is rejected',()=>assert.throws(()=>aggregate([{...google[0],cost:200}],raw,meta),/reconciliation/));
test('duplicate positive campaign day is rejected',()=>assert.throws(()=>aggregate(google,raw,[...meta,meta[0]]),/duplicate/));
test('missing or invalid costs never become zero',()=>{assert.throws(()=>aggregate([],[],meta),/missing/);assert.throws(()=>aggregate(google,raw,[{...meta[0],spend:-1}]),/invalid/) });
