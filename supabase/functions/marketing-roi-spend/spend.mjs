export function aggregate(google, raw, meta) {
  const daily=new Map(), micros=new Map(), checks=new Map(), seen=new Set();
  const add=(day,channel,value)=>{const k=day+'|'+channel;daily.set(k,(daily.get(k)||0)+value)};
  for(const r of google){const v=Number(r.cost);if(r.cost==null||!Number.isFinite(v)||v<0)throw Error('invalid_google_cost');checks.set(r.day,(checks.get(r.day)||0)+v)}
  for(const r of raw){const v=Number(r.data?.costMicros);if(r.data?.costMicros==null||!Number.isSafeInteger(v)||v<0)throw Error('invalid_google_micros');micros.set(r.day,(micros.get(r.day)||0)+v)}
  if(checks.size===0||micros.size===0)throw Error('missing_google_source');
  for(const day of new Set([...checks.keys(),...micros.keys()])){if(!checks.has(day)||!micros.has(day)||Math.abs(checks.get(day)-micros.get(day)/1e6)>0.00001)throw Error('google_reconciliation_failed');add(day,'Google Ads',micros.get(day)/1e6)}
  for(const r of meta){if(r.spend==null)continue;const v=Number(r.spend);if(!Number.isFinite(v)||v<0)throw Error('invalid_meta_spend');if(v>0){const k=r.day+'|'+r.campaign;if(seen.has(k))throw Error('duplicate_meta_campaign_day');seen.add(k)}add(r.day,r.channel==='Webinar'?'Internal Webinar':'Meta Ads',Math.round(v*100)/100)}
  if(!meta.length)throw Error('missing_meta_source');
  return {retrieved_at:new Date().toISOString(),validation:{google_micros_agrees:true,meta_duplicate_campaign_days:0},daily:[...daily].sort(([a],[b])=>a.localeCompare(b)).map(([k,v])=>{const [day,channel]=k.split('|');return {day,channel,spend:channel==='Google Ads'?v.toFixed(6):v.toFixed(2)}})};
}
