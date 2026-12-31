"use strict";
const $ = id => document.getElementById(id);
const initialItems = [
  {Code:"SKU-A",Length:120,Width:80,Height:50,Weight:0.5,Quantity:4,VerticalRotation:1},
  {Code:"SKU-B",Length:100,Width:90,Height:65,Weight:0.7,Quantity:2,VerticalRotation:0},
  {Code:"SKU-C",Length:80,Width:60,Height:45,Weight:0.2,Quantity:2,VerticalRotation:1}
];
const initialBoxes = [
  {Code:"Box-S",Length:220,Width:170,Height:115,MaxWeight:20},
  {Code:"Box-M",Length:340,Width:260,Height:150,MaxWeight:20},
  {Code:"Box-L",Length:420,Width:300,Height:220,MaxWeight:20}
];
const itemFields=["Code","Length","Width","Height","Weight","Quantity","VerticalRotation"];
const boxFields=["Code","Length","Width","Height","MaxWeight"];
let results={}, requests=[], responses=[], selectedMode=null, selectedCarton=0, running=false;
function node(tag, text, cls) {
  const el=document.createElement(tag); if(text!==undefined)el.textContent=text;if(cls)el.className=cls;return el;
}
function appendRow(target, value) {
  const item=target==="items", fields=item?itemFields:boxFields;
  const tr=node("tr");
  for(const field of fields){
    const td=node("td");
    let input;
    if(field==="VerticalRotation"){
      input=node("select"); for(const [v,label] of [[1,"Any"],[0,"Upright"]]){const o=node("option",label);o.value=v;input.append(o);}
    }else{
      input=node("input");input.required=true;
      if(field==="Code"){input.type="text";input.maxLength=64;}
      else{input.type="number";input.step=field==="Quantity"?"1":"any";input.min=field==="Quantity"?"1":"0.000001";input.max=field==="Quantity"?"24":field.includes("Weight")?"1000":"3000";}
    }
    input.dataset.field=field;input.setAttribute("aria-label",field);input.value=value[field];td.append(input);tr.append(td);
  }
  const td=node("td"),b=node("button","×","remove");b.type="button";b.setAttribute("aria-label", "Remove row");b.onclick=()=>{tr.remove();updateUnits();markStale();};td.append(b);tr.append(td);$(target).append(tr);updateUnits();markStale();
}
function readRows(target){
  return Array.from($(target).rows).map(tr=>Object.fromEntries([...tr.querySelectorAll("input,select")].map(e=>[e.dataset.field,e.dataset.field==="Code"?e.value.trim():Number(e.value)])));
}
function markStale(){if(!running&&Object.keys(results).length)$("status").textContent="Inputs changed · solve again to refresh results.";}
$("form").addEventListener("input",markStale);
$("form").addEventListener("change",markStale);
function updateUnits(){const n=readRows("items").reduce((s,i)=>s+i.Quantity,0);$("units").textContent=n+" physical items / 24 maximum";}
function reset(){
  if(running)return;
  $("form").reset();$("items").replaceChildren();$("boxes").replaceChildren();
  initialItems.forEach(i=>appendRow("items",i));initialBoxes.forEach(b=>appendRow("boxes",b));
  results={};requests=[];responses=[];selectedMode=null;selectedCarton=0;render();
  $("status").textContent="Run the solver to see live results.";$("error").hidden=true;
}
$("reset").onclick=reset;
$("items").addEventListener("input",updateUnits);
$("add-item").onclick=()=>{if($("items").rows.length<24)appendRow("items",{Code:"SKU-"+($("items").rows.length+1),Length:100,Width:80,Height:50,Weight:0.5,Quantity:1,VerticalRotation:1});};
$("add-box").onclick=()=>{if($("boxes").rows.length<8)appendRow("boxes",{Code:"Box-"+($("boxes").rows.length+1),Length:300,Width:200,Height:150,MaxWeight:20});};
function payload(mode){
  const n=id=>Number($(id).value);
  return {items:readRows("items"),boxes:readRows("boxes"),config:{mode,max_fill_pct:n("normal-fill"),high_item_count_threshold:n("threshold"),high_item_count_max_fill_pct:n("high-fill"),bin_buffer:{length:n("buffer-l"),width:n("buffer-w"),height:n("buffer-h")},max_runtime_ms:n("budget")}};
}
function setBusy(v){
  running=v;$("solve").textContent=v?"Solving…":"Solve order →";
  $("form").querySelectorAll("input,button,select").forEach(el=>el.disabled=v);$("reset").disabled=v;
}
function errorText(e){if(Array.isArray(e))return e.map(x=>x.loc.join(".")+": "+x.msg).join("\n");return String(e||"Request failed");}
$("form").addEventListener("submit",async e=>{
  e.preventDefault();if(running)return;
  const modes=$("mode").value==="both"?["fast","best"]:[$("mode").value];const first=payload(modes[0]);
  if(!first.items.length||!first.boxes.length||first.items.reduce((s,i)=>s+i.Quantity,0)>24){$("error").hidden=false;$("error").textContent="Enter at least one item and carton, with at most 24 physical items.";return;}
  if(first.items.some(i=>!i.Code)||first.boxes.some(i=>!i.Code)){$("error").hidden=false;$("error").textContent="Every item and carton needs a code.";return;}
  setBusy(true);results={};requests=[];responses=[];selectedMode=null;selectedCarton=0;$("error").hidden=true;render();
  let failures=[];
  for(const mode of modes){
    $("status").textContent="Running "+mode.toUpperCase()+"…";const body={...first,config:{...first.config,mode}};requests.push(body);renderInspector();
    try{
      const start=performance.now();
      const res=await fetch("/pack",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
      const data=await res.json();responses.push({mode,http_status:res.status,client_elapsed_ms:Math.round(performance.now()-start),body:data});
      if(!res.ok)throw Error(errorText(data.detail));
      results[mode]=data;if(!selectedMode)selectedMode=mode;
    }catch(err){failures.push(mode.toUpperCase()+": "+err.message);}
    render();
  }
  $("status").textContent=Object.keys(results).length?"Live solver response · "+Object.keys(results).map(x=>x.toUpperCase()).join(" & "):"No packing result returned.";
  $("error").hidden=!failures.length;$("error").textContent=failures.join("\n");setBusy(false);
});
function fmt(n,d=1){return Number(n).toLocaleString(undefined,{maximumFractionDigits:d});}
function renderInspector(){
  $("request-json").textContent=requests.length?JSON.stringify(requests,null,2):"No request yet.";
  $("response-json").textContent=responses.length?JSON.stringify(responses,null,2):"No response yet.";
  $("download").disabled=!responses.length;
}
$("download").onclick=()=>{
  const blob=new Blob([JSON.stringify({requests,responses},null,2)],{type:"application/json"}),url=URL.createObjectURL(blob);
  const a=node("a");a.href=url;a.download="packing-demo.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
function render(){
  $("metrics").replaceChildren();$("tabs").replaceChildren();
  for(const [mode,data] of Object.entries(results)){
    const r=data.result,m=r.metrics,c=node("div",undefined,"metric");
    c.append(node("h3",mode.toUpperCase()),node("div",fmt(m.box_count,0)+" "+(m.box_count===1?"carton":"cartons"),"number"));
    for(const [a,b,cls] of [["External fill",fmt(m.overall_utilization_pct)+"%"],["Carton volume",fmt(m.total_external_box_volume/1000000,2)+" L"],["Solver time",fmt(r.runtime_ms,2)+" ms"],["API time",fmt(data.api_elapsed_ms,2)+" ms"],["Validation",r.validation.valid?"Passed":"Failed",r.validation.valid?"valid":"invalid"],["Search",r.search_status.replaceAll("_"," ")]]){
      const row=node("div",undefined,"statline");row.append(node("span",a),node("strong",b,cls));c.append(row);
    }
    if(mode==="best"){const row=node("div",undefined,"statline");row.append(node("span","Optimality"),node("strong",r.optimality_proven?"Proven":"Not proven"));c.append(row);}
    $("metrics").append(c);
    const tab=node("button",mode.toUpperCase(),mode===selectedMode?"active":"");tab.type="button";tab.setAttribute("aria-pressed",String(mode===selectedMode));tab.onclick=()=>{selectedMode=mode;selectedCarton=0;render();};$("tabs").append(tab);
  }
  const boxes=results[selectedMode]?.result.packed_boxes||[];
  const sel=$("carton-select");sel.replaceChildren();sel.disabled=!boxes.length;
  if(!boxes.length)sel.append(node("option","Carton"));
  boxes.forEach((b,i)=>{const o=node("option",(i+1)+". "+b.box_code);o.value=i;sel.append(o);});
  sel.value=selectedCarton;$("angle").disabled=!boxes.length;$("empty").hidden=!!boxes.length;
  renderInspector();draw();renderDetails();
}
$("carton-select").onchange=e=>{selectedCarton=Number(e.target.value);draw();renderDetails();};
const colors=["#3b82f6","#14b8a6","#ef9960","#8b73d8","#ec729a","#94a943","#4a9cab","#a87959"];
function color(code){let hash=0;for(const c of code)hash=(hash*31+c.charCodeAt(0))>>>0;return colors[hash%colors.length];}
function activeBox(){return results[selectedMode]?.result.packed_boxes[selectedCarton];}
function renderDetails(){
  const b=activeBox(),target=$("details");target.replaceChildren();$("legend").replaceChildren();if(!b)return;
  const r=results[selectedMode].result, bm=r.metrics.boxes.find(m=>m.box_instance_id===b.instance_id);
  const d=b.usable_dimensions;const meta=node("p",b.box_code+" · usable "+[d.length,d.width,d.height].map(x=>fmt(x)).join(" × ")+" mm · "+fmt(bm?.packed_weight||0)+" kg · "+fmt(bm?.usable_utilization_pct||0)+"% fill","detail-meta");target.append(meta);
  if(selectedMode==="best")target.append(node("p","Result source: "+r.best_result_source.replaceAll("_"," "),"detail-meta"));
  for(const code of [...new Set(b.placements.map(p=>p.item_code))]){
    const span=node("span");const dot=node("i");dot.style.background=color(code);span.append(dot,node("span",code));$("legend").append(span);
  }
  const scroll=node("div",undefined,"table-scroll"),tbl=node("table",undefined,"detail-table"),head=node("thead"),hr=node("tr");
  ["Item","XYZ position (mm)","Packed size (mm)"].forEach(v=>hr.append(node("th",v)));head.append(hr);tbl.append(head);
  const body=node("tbody");for(const p of b.placements){const tr=node("tr");const o=p.orientation,q=p.position;[p.item_instance_id,[q.x,q.y,q.z].map(x=>fmt(x)).join(", "),[o.length,o.width,o.height].map(x=>fmt(x)).join(" × ")].forEach(s=>tr.append(node("td",s)));body.append(tr);}tbl.append(body);scroll.append(tbl);const panel=node("details",undefined,"placements");panel.append(node("summary","Item placements ("+b.placements.length+")"),scroll);target.append(panel);
}
// Rotatable orthographic projection of the exact XYZ/orientation returned by the solver.
const canvas=$("scene"),ctx=canvas.getContext("2d");
let drag=null;
$("angle").oninput=draw;
canvas.addEventListener("pointerdown",e=>{if(!activeBox())return;drag={x:e.clientX,angle:Number($("angle").value)};canvas.setPointerCapture(e.pointerId);});
canvas.addEventListener("pointermove",e=>{if(!drag)return;let angle=drag.angle+(e.clientX-drag.x)*0.7;$("angle").value=((angle+180)%360+360)%360-180;draw();});
for(const event of ["pointerup","pointercancel","lostpointercapture"])canvas.addEventListener(event,()=>drag=null);
function cuboid(x,y,z,l,w,h){return [[x,y,z],[x+l,y,z],[x+l,y+w,z],[x,y+w,z],[x,y,z+h],[x+l,y,z+h],[x+l,y+w,z+h],[x,y+w,z+h]];}
function draw(){
  const rect=canvas.getBoundingClientRect(),ratio=window.devicePixelRatio||1;
  canvas.width=rect.width*ratio;canvas.height=rect.height*ratio;ctx.setTransform(ratio,0,0,ratio,0,0);
  const b=activeBox();if(!b)return;
  const d=b.usable_dimensions,angle=Number($("angle").value)*Math.PI/180,c=Math.cos(angle),s=Math.sin(angle),el=0.52;
  const project=([x,y,z])=>[c*x-s*y,(s*x+c*y)*Math.sin(el)-z*Math.cos(el),(s*x+c*y)*Math.cos(el)+z*Math.sin(el)];
  const corners=cuboid(0,0,0,d.length,d.width,d.height).map(project);
  const xs=corners.map(p=>p[0]),ys=corners.map(p=>p[1]),minX=Math.min(...xs),minY=Math.min(...ys),maxX=Math.max(...xs),maxY=Math.max(...ys);
  const scale=Math.min((rect.width-50)/(maxX-minX),(rect.height-50)/(maxY-minY));
  const xy=p=>[(p[0]-(minX+maxX)/2)*scale+rect.width/2,(p[1]-(minY+maxY)/2)*scale+rect.height/2];
  function path(points){ctx.beginPath();points.forEach((p,i)=>{const [x,y]=xy(p);i?ctx.lineTo(x,y):ctx.moveTo(x,y);});ctx.closePath();}
  const faceIds=[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]];
  const visible=(pts)=>{const [a,b,c]=pts;return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])>0;};
  path([corners[0],corners[1],corners[2],corners[3]]);ctx.fillStyle="#dee7f2";ctx.fill();
  const faces=[];
  for(const p of b.placements){
    const q=p.position,o=p.orientation,verts=cuboid(q.x,q.y,q.z,o.length,o.width,o.height).map(project);
    faceIds.forEach((ids,i)=>{const pts=ids.map(j=>verts[j]);if(visible(pts))faces.push({pts,depth:pts.reduce((a,p)=>a+p[2],0)/4,color:color(p.item_code),shade:i===1?0:i%2===0?0.22:0.12});});
  }
  // Paint far faces first (smaller camera depth).
  faces.sort((a,b)=>a.depth-b.depth);
  for(const f of faces){path(f.pts);ctx.fillStyle=f.color;ctx.fill();ctx.fillStyle="rgba(13,28,51,"+f.shade+")";ctx.fill();ctx.strokeStyle="#ffffffaa";ctx.lineWidth=1;ctx.stroke();}
  ctx.strokeStyle="#506780a0";ctx.lineWidth=1.1;ctx.setLineDash([5,4]);
  for(const [i,j] of [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]]){const a=xy(corners[i]),b=xy(corners[j]);ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();}
  ctx.setLineDash([]);
}
new ResizeObserver(draw).observe(canvas);reset();
