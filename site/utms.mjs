import {money} from './format.mjs';
const el=(tag,value,cls)=>{const e=document.createElement(tag);e.textContent=value??'';if(cls)e.className=cls;return e};
export function toggle(cell,label,expanded,action){
 const button=el('button','','channel-toggle');button.setAttribute('aria-expanded',String(expanded));button.setAttribute('aria-label',(expanded?'Hide':'Show')+' UTMs for '+label);button.append(el('span',expanded?'▾':'▸','utm-caret'),el('span',label));button.dataset.channel=label;button.onclick=()=>{action();[...document.querySelectorAll('.channel-toggle')].find(e=>e.dataset.channel===label)?.focus({preventScroll:true})};cell.replaceChildren(button);
}
export function hasUtms(...rows){return rows.some(row=>row?.utm_breakdown?.length)}
export function details(a,b,colspan,labels=[]){
 const tr=el('tr','','utm-detail'),td=document.createElement('td');td.colSpan=colspan;tr.append(td);
 const field=a?.utm_field||b?.utm_field||'utm_campaign';td.append(el('strong',field==='utm_content'?'UTM content':'UTM campaign','utm-title'));
 td.append(el('p','Marketing + Social DM bookings and verified closes. Shown calls, costs and ROI remain at channel level.','small'));
 const table=el('table','','utm-table'),head=document.createElement('thead'),hr=document.createElement('tr');
 const columns=b?['UTM value',labels[0]+' booked',labels[1]+' booked',labels[0]+' closed',labels[1]+' closed',labels[0]+' revenue',labels[1]+' revenue']:['UTM value','Booked','Closed','Revenue'];
 for(const title of columns){const th=el('th',title);th.scope='col';hr.append(th)}head.append(hr);table.append(head);
 const left=new Map((a?.utm_breakdown||[]).map(r=>[r.value,r])),right=new Map((b?.utm_breakdown||[]).map(r=>[r.value,r])),body=document.createElement('tbody');
 const count=k=>(left.get(k)?.booked||0)+(right.get(k)?.booked||0);const keys=[...new Set([...left.keys(),...right.keys()])].sort((x,y)=>count(y)-count(x)||x.localeCompare(y));
 for(const key of keys){const x=left.get(key)||{booked:0,closed:0,revenue:0},y=right.get(key)||{booked:0,closed:0,revenue:0},row=document.createElement('tr');for(const value of b?[key,x.booked,y.booked,x.closed,y.closed,money(x.revenue),money(y.revenue)]:[key,x.booked,x.closed,money(x.revenue)])row.append(el('td',value));body.append(row)}
 table.append(body);const scroll=el('div','','utm-scroll');scroll.append(table);td.append(scroll);return tr;
}
