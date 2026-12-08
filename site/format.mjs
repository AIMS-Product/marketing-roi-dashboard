export const money=v=>v==null?'':new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:2,minimumFractionDigits:0}).format(v);
export const unit=v=>v==null?'':new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:2,minimumFractionDigits:0}).format(v);
export const roi=v=>v==null?'':`${v.toFixed(1)}%`;
export function csvCell(v){let s=v==null?'':String(v);if(/^[=+@\t\r]/.test(s)||(/^-/.test(s)&&!/^-[\d.]+$/.test(s)))s="'"+s;return '"'+s.replaceAll('"','""')+'"'}
export function sortRows(rows,key,dir=1){return [...rows].sort((a,b)=>{if(a[key]==null)return b[key]==null?0:1;if(b[key]==null)return -1;return dir*(typeof a[key]==='string'?a[key].localeCompare(b[key]):a[key]-b[key])})}
