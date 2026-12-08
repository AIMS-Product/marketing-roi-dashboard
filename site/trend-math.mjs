export const metrics=[['booked','Booked',false],['cost_per_booked','$/book',true],['shown','Shown',false],['cost_per_shown','$/show',true],['closed','Closed',false],['cost_per_closed','$/close',true],['revenue','Revenue',false],['cost','Cost',null],['roi','ROI',false]];
export function difference(a,b,key,lower=false,partial=false){
 if(partial)return {text:'Partial period',tone:'muted',value:null};
 if(a==null||b==null)return {text:'',tone:'muted',value:null};
 const delta=b-a;
 if(!delta)return {text:key==='roi'?'0.0 pp':'0.0%',tone:'muted',value:0};
 const value=key==='roi'?delta:a===0?null:delta/Math.abs(a)*100;
 const sign=delta>0?'+':'';
 const text=value==null?'New':sign+value.toFixed(1)+(key==='roi'?' pp':'%');
 const good=lower===null?null:lower?delta<0:delta>0;
 return {text,tone:good==null?'muted':good?'positive':'negative',value};
}
export function groupFor(channel,plan){return plan?.groups.find(g=>g.channels.includes(channel))}
export function target(plan,group,period,level='minimum',preview=false){
 if(!plan||!period||(!preview&&period.start<plan.effective_from))return null;
 const [y,m]=period.start.slice(0,7).split('-').map(Number),[by,bm]=plan.base_month.split('-').map(Number);
 const elapsed=(y-by)*12+m-bm;
 if(elapsed<0)return null;
 const base=group[period.kind]?.[level];
 return base==null?null:base*(1+plan.monthly_growth_rate)**elapsed;
}
export function progress(actual,goal){return actual==null||goal==null||goal<=0?null:actual/goal*100}
export function goalRows(rows,plan,period,level='minimum',actual=true){
 const result=plan.groups.map(group=>({label:group.label,key:group.key,actual:actual?rows.filter(r=>group.channels.includes(r.channel)).reduce((n,r)=>n+r.booked,0):null,goal:target(plan,group,period,level)}));
 const assigned=new Set(plan.groups.flatMap(g=>g.channels));
 const unassigned=rows.filter(r=>!assigned.has(r.channel)).reduce((n,r)=>n+r.booked,0);
 result.push({label:'No channel target assigned',key:'unassigned',actual:actual?unassigned:null,goal:null});
 result.push({label:'All marketing',key:'total',actual:actual?rows.reduce((n,r)=>n+r.booked,0):null,goal:target(plan,plan.total,period,level)});
 return result.map(r=>({...r,percent:progress(r.actual,r.goal)}));
}
export function joinedRows(a,b){
 const left=new Map(a.map(r=>[r.channel,r])),right=new Map(b.map(r=>[r.channel,r]));
 const empty=channel=>({channel,booked:0,shown:0,closed:0,revenue:0,cost:null,cost_per_booked:null,cost_per_shown:null,cost_per_closed:null,roi:null});
 return [...new Set([...left.keys(),...right.keys()])].map(channel=>({channel,a:left.get(channel)||empty(channel),b:right.get(channel)||empty(channel),missingA:!left.has(channel),missingB:!right.has(channel)}));
}
