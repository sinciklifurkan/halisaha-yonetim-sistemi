'use strict';
const API = 'http://127.0.0.1:8000/api';
const $ = s => document.querySelector(s);
const roles = {admin:'Yönetici',employee:'Çalışan',customer:'Müşteri'};
const statusNames = {pending:'Bekliyor',confirmed:'Onaylandı',completed:'Tamamlandı',cancelled:'İptal edildi',failed:'Başarısız',refunded:'İade edildi',scheduled:'Planlandı',in_progress:'Devam ediyor'};
const today = () => {const d=new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;};
const money = n => Number(n).toLocaleString('tr-TR',{style:'currency',currency:'TRY'});
function logout(){sessionStorage.removeItem('gf_token');location.href='index.html';}
async function api(path,method='GET',body){
 const token=sessionStorage.getItem('gf_token');
 const headers={Accept:'application/json'};
 if(token) headers.Authorization='Bearer '+token;
 if(body!==undefined)headers['Content-Type']='application/json';
 let r;try{r=await fetch(API+path,{method,headers,body:body===undefined?undefined:JSON.stringify(body)});}catch(e){throw Error('Backend bağlantısı kurulamadı. Sunucuyu kontrol edin.');}
 if(r.status===204)return null;
 const data=await r.json().catch(()=>({}));
 if(!r.ok){if(r.status===401 && path!='/auth/login' && path!='/auth/register')logout();throw Error(Array.isArray(data.detail)?data.detail.map(x=>x.loc.join('.')+': '+x.msg).join('; '):(data.detail||'HTTP '+r.status));}
 return data;
}
function el(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
function message(text,error=false){const n=$('#message');if(n){n.textContent=text;n.className=error?'gf-message error':'gf-message';}}
function button(text,fn){const b=el('button',text,'gf-btn');b.type='button';b.onclick=async()=>{b.disabled=true;try{await fn();}catch(e){message(e.message,true);}finally{b.disabled=false;}};return b;}
function options(select,rows,key,label,empty){select.replaceChildren();if(empty!==undefined)select.append(new Option(empty,''));rows.forEach(r=>select.append(new Option(label(r),r[key])));}
function query(obj){return '?'+new URLSearchParams(Object.entries(obj).filter(([k,v])=>v!==''&&v!==null&&v!==undefined)).toString();}
async function session(){if(!sessionStorage.getItem('gf_token')){logout();throw Error('Oturum gerekli');}const u=await api('/auth/me');$('.admin-info').textContent=`${u.first_name} ${u.last_name} · ${roles[u.role]}`;$('#logout').onclick=logout;return u;}
function table(container,columns,rows,actions){container.replaceChildren();const wrap=el('div',undefined,'table-wrapper'),t=el('table',undefined,'reservation-table'),head=el('thead'),hr=el('tr');columns.forEach(c=>hr.append(el('th',c[0])));if(actions)hr.append(el('th','İşlem'));head.append(hr);t.append(head);const body=el('tbody');for(const r of rows){const tr=el('tr');columns.forEach(c=>tr.append(el('td',String(typeof c[1]==='function'?c[1](r):r[c[1]]??'—'))));if(actions){const td=el('td');actions(r,td);tr.append(td);}body.append(tr);}t.append(body);wrap.append(t);container.append(wrap);if(!rows.length)container.append(el('p','Kayıt bulunamadı.'));}
async function init(){const u=await session();document.querySelectorAll('[data-role]').forEach(a=>{const r=a.dataset.role;if(r==='admin'&&u.role!=='admin'||r==='staff'&&u.role==='customer')a.remove();});return u;}
