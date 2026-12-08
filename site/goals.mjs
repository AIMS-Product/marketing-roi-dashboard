import {goalRows} from './trend-math.mjs';
const number=v=>v==null?'':new Intl.NumberFormat('en-US',{maximumFractionDigits:1}).format(v);
export const percent=v=>v==null?'':v.toFixed(1)+'%';
export function renderGoals(container,rows,plan,period,level='minimum',actual=true){
 container.replaceChildren();if(!plan)return;
 const table=document.createElement('table'),head=document.createElement('thead'),body=document.createElement('tbody');
 const hr=document.createElement('tr');for(const title of ['Goal channel','Booked','Target','% to goal']){const th=document.createElement('th');th.textContent=title;hr.append(th)}head.append(hr);table.append(head,body);
 for(const row of goalRows(rows,plan,period,level,actual)){
  const tr=document.createElement('tr');if(row.key==='total')tr.className='goal-total';
  for(const value of [row.label,number(row.actual),number(row.goal),percent(row.percent)]){const td=document.createElement('td');td.textContent=value;tr.append(td)}
  if(row.percent!=null){const bar=document.createElement('progress');bar.max=100;bar.value=Math.min(100,row.percent);bar.setAttribute('aria-label',row.label+' goal progress');tr.lastChild.append(bar)}
  body.append(tr);
 }
 container.append(table);
}
