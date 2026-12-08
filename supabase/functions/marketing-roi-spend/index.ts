import { aggregate } from './spend.mjs';
// This digest is a verifier, never the reporting token. Rotate by replacing the digest and GitHub secret.
const TOKEN_SHA256='4539532fa752ce862833c88b23ad601ef71cb8542505d3c828dfab5cb70dfa6a';
const json=(body:unknown,status=200)=>new Response(JSON.stringify(body),{status,headers:{'Content-Type':'application/json','Cache-Control':'no-store'}});
async function pages(table:string,fields:string,start:string,end:string,order:string,extra:Record<string,string>={}) {
  const key=Deno.env.get('SUPABASE_SERVICE_ROLE_KEY');
  if(!key)throw Error('missing_backend_configuration');
  const rows:Record<string,unknown>[]= [];let total:number|undefined;
  for(let offset=0;;){
    const params=new URLSearchParams({select:fields,and:`(day.gte.${start},day.lte.${end})`,order,...extra});
    const r=await fetch(Deno.env.get('SUPABASE_URL')+'/rest/v1/'+table+'?'+params,{headers:{apikey:key,Authorization:'Bearer '+key,Prefer:'count=exact',Range:`${offset}-${offset+999}`}});
    if(!r.ok)throw Error('source_read_failed');
    const count=Number(r.headers.get('Content-Range')?.split('/')[1]);
    if(!Number.isSafeInteger(count)||count<0||(total!==undefined&&count!==total))throw Error('incomplete_source');total=count;
    const page=await r.json();if(!Array.isArray(page)||(!page.length&&offset<total))throw Error('incomplete_source');rows.push(...page);offset+=page.length;
    if(offset===total)return rows;if(offset>total)throw Error('incomplete_source');
  }
}
Deno.serve(async(req:Request)=>{
  if(req.method!=='GET')return json({error:'method_not_allowed'},405);
  const token=(req.headers.get('Authorization')||'').replace(/^Bearer /,'');
  const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(token));
  const digest=[...new Uint8Array(bytes)].map(v=>v.toString(16).padStart(2,'0')).join('');
  if(digest!==TOKEN_SHA256)return json({error:'unauthorized'},401);
  const u=new URL(req.url),start=u.searchParams.get('start')||'2026-10-01',end=u.searchParams.get('end')||new Date().toISOString().slice(0,10);
  if(!['2026-10-01','2026-11-01'].includes(start)||!/^\d{4}-\d{2}-\d{2}$/.test(end)||end<start||end>new Date().toISOString().slice(0,10))return json({error:'invalid_dates'},400);
  try{
    const [google,raw,meta]=await Promise.all([
      pages('google_ads_campaign_daily','day,campaign_id,cost',start,end,'day.asc,campaign_id.asc'),
      pages('google_ads_rows','day,row_key,data',start,end,'day.asc,row_key.asc',{report:'eq.campaign'}),
      pages('channel_daily','day,channel,campaign,spend',start,end,'day.asc,channel.asc,campaign.asc,medium.asc,content.asc,destination.asc',{source:'eq.meta_ads','spend':'not.is.null'})]);
    return json(aggregate(google,raw,meta));
  }catch{return json({error:'spend_verification_failed'},503)}
});
