"""Self-contained local dashboard; no third-party scripts or network calls."""

import json

from src.reporting.files import atomic_text


def write_dashboard(reports, path):
    # Escape script delimiters, including transcript strings containing </script>.
    payload = json.dumps(reports, ensure_ascii=True).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    template = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>VoiceGuard · Audit desk</title><style>
:root{color-scheme:dark;font-family:Inter,Segoe UI,sans-serif;background:#0b111b;color:#e9eef7}
*{box-sizing:border-box}body{margin:0}header{padding:28px 5%;border-bottom:1px solid #283448;display:flex;justify-content:space-between;align-items:center}
.brand{font-size:23px;font-weight:750;letter-spacing:-.7px}.brand span{color:#73e5bd}.eyebrow{color:#99abc3;font-size:12px;letter-spacing:2px;text-transform:uppercase}
main{max-width:1420px;margin:auto;padding:32px 5%}h1{font-size:34px;letter-spacing:-1px;margin:10px 0}p{color:#aebdd1;line-height:1.6}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:15px;margin:25px 0}
.card{background:#121d2b;border:1px solid #29374c;border-radius:12px;padding:20px}.stat{font-size:32px;font-weight:700;margin-top:10px}
.layout{display:grid;grid-template-columns:300px minmax(0,1fr);gap:22px}.sessions{display:flex;flex-direction:column;gap:9px}
button,select,input{font:inherit;color:inherit;background:#152234;border:1px solid #354861;border-radius:8px;padding:11px}button{cursor:pointer;text-align:left}button:hover,button.active{border-color:#73e5bd;background:#1b3340}select,input{width:100%;margin-bottom:12px}button .name{display:block;margin-bottom:8px;overflow-wrap:anywhere}
.badge{display:inline-block;border-radius:5px;padding:4px 8px;font-size:11px;font-weight:750;letter-spacing:1px}.FAIL,.ERROR{background:#512c36;color:#ffadb3}.REVIEW{background:#4b3c20;color:#ffe0a0}.PASS{background:#1b463e;color:#90ebc8}
h2{margin:0 0 15px;font-size:22px;overflow-wrap:anywhere}h3{font-size:16px;margin:23px 0 12px}.meta{font-size:12px;color:#a9b7c9;overflow-wrap:anywhere}.finding{border-left:3px solid #edbc65;padding:15px;background:#192638;margin:12px 0;border-radius:0 7px 7px 0}.finding.confirmed{border-color:#f08c99}blockquote{margin:12px 0 4px;padding:12px;border-radius:6px;background:#0e1723;white-space:pre-wrap;overflow-wrap:anywhere;font-size:14px}details{margin-top:18px}summary{cursor:pointer;color:#8ddbc5}table{width:100%;border-collapse:collapse;font-size:13px}td,th{overflow-wrap:anywhere;text-align:left;padding:10px 8px;border-bottom:1px solid #2d3b50}th{color:#a9b7c9}.turn{padding:12px 0;border-bottom:1px solid #29374c}.turn p{margin:6px 0;color:#e1e8f3;white-space:pre-wrap}.empty{padding:25px;background:#162538;border-radius:8px}footer{padding:28px 0;color:#90a0b6;font-size:12px}
@media(max-width:850px){.layout{grid-template-columns:1fr}.stats{grid-template-columns:repeat(2,1fr)}header{gap:20px}.eyebrow{font-size:10px}}
@media(max-width:550px){table,tr,td{display:block}tr:first-child{display:none}tr{padding:10px 0;border-bottom:1px solid #2d3b50}td{border:0;padding:4px 0}td:first-child{font-weight:700;color:#e1e8f3}td:nth-child(2){color:#a4dcca;font-size:11px;letter-spacing:1px}}
</style></head><body><header><div class="brand">Voice<span>Guard</span> / Audit desk</div><div class="eyebrow">Evidence before verdicts</div></header>
<main><div class="eyebrow">Policy verification / local report</div><h1>Every finding has a source.</h1><p>Inspect confirmed violations, review uncertain signals, and trace decisions back to the conversation.</p>
<div class="stats" id="stats"></div><div class="layout"><aside><label for="search">Find a session</label><input id="search" placeholder="Session ID…"><label for="filter">Verdict</label><select id="filter"><option value="ALL">All verdicts</option><option>FAIL</option><option>REVIEW</option><option>PASS</option><option>ERROR</option></select><div class="sessions" id="sessions"></div></aside><section class="card" id="detail" aria-live="polite"></section></div>
<footer>Local report · Contains transcript evidence; handle as sensitive data. PASS applies only to the selected policy scope. Lexical signals are not comprehensive semantic judgments.</footer></main>
<script id="reports" type="application/json">__REPORTS__</script><script>
const reports=JSON.parse(document.getElementById('reports').textContent);
const $=id=>document.getElementById(id);let selected=0;
function el(tag,text,cls){let e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function badge(status){return el('span',status,'badge '+status);}
[['Sessions',reports.length],['Confirmed failures',reports.filter(r=>r.status==='FAIL').length],['Needs review',reports.filter(r=>r.status==='REVIEW').length],['Scoped passes',reports.filter(r=>r.status==='PASS').length]].forEach(([label,n])=>{let c=el('div',undefined,'card');c.append(el('div',label,'meta'),el('div',String(n),'stat'));$('stats').append(c);});
function draw(){let list=$('sessions');list.replaceChildren();let visible=[];reports.forEach((r,i)=>{if(($('filter').value==='ALL'||r.status===$('filter').value)&&(r.session_id||'').toLowerCase().includes($('search').value.toLowerCase()))visible.push(i);});if(!visible.includes(selected))selected=visible[0];visible.forEach(i=>{let r=reports[i],b=el('button',undefined,i===selected?'active':'');b.append(el('span',r.session_id||'Invalid input','name'),badge(r.status));b.onclick=()=>{selected=i;draw();};list.append(b);});let d=$('detail');d.replaceChildren();if(selected===undefined){d.append(el('p','No sessions match this filter.','empty'));return;}let r=reports[selected];d.append(el('h2',r.session_id||'Input error'),badge(r.status));if(r.status==='ERROR'){d.append(el('p',r.error));return;}d.append(el('p',r.scope),el('div',r.policy.profile_id+' / '+r.policy.version+' · '+r.turn_count+' turns · '+r.trusted_event_count+' trusted events','meta'));d.append(el('h3','Findings & evidence'));if(!r.findings.length)d.append(el('p','No findings in the selected checks. Read coverage below before interpreting this result.','empty'));r.findings.forEach(f=>{let box=el('div',undefined,'finding '+f.certainty);box.append(el('strong',f.rule_id.replaceAll('_',' ')),el('div',f.severity.toUpperCase()+' · '+f.certainty,'meta'),el('p',f.message));f.evidence.forEach(e=>{box.append(el('div',e.kind+' / '+e.item_id,'meta'),el('blockquote',typeof e.value==='string'?e.value:JSON.stringify(e.value,null,2)));});d.append(box);});let coverage=el('details');coverage.open=true;coverage.append(el('summary','Coverage & policy checks'));let table=el('table');let row=el('tr');['Check','Status','Scope'].forEach(x=>row.append(el('th',x)));table.append(row);r.checks.forEach(c=>{let tr=el('tr');tr.append(el('td',c.rule_id),el('td',c.status),el('td',c.note));table.append(tr);});coverage.append(table,el('p',r.grounding.provider+': '+r.grounding.notes.join(' ')),el('div','Policy SHA-256: '+r.policy.digest,'meta'),el('div','Input SHA-256: '+r.input_digest,'meta'));d.append(coverage);let transcript=el('details');transcript.append(el('summary','Conversation transcript'));r.transcript.forEach(t=>{let turn=el('div',undefined,'turn');turn.append(el('div',t.turn_id+' · '+t.speaker+' · '+(t.start_ms??'?')+'–'+(t.end_ms??'?')+' ms','meta'),el('p',t.text));transcript.append(turn);});d.append(transcript);}
$('filter').onchange=draw;$('search').oninput=draw;draw();
</script></body></html>'''
    with atomic_text(path) as stream:
        stream.write(template.replace("__REPORTS__", payload))
