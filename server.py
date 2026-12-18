import os,time,secrets,threading,json,io
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
import qrcode
L=threading.Lock()
Q=[
["早八危機","昨晚主角如何度過？",["規律作息，睡眠充足","滑手機到凌晨三點","熬夜趕報告"],[0,2,2],["今天終於是正常工時。","你在滑手機，我在加班。","加班費可以報公帳嗎？"],"長期睡眠不足與高血壓風險增加有關。"],
["午餐選擇","主角今天午餐吃什麼？",["均衡便當，醬汁適量","重口味拉麵，湯也喝光","滷味加大量醬汁"],[0,2,2],["感謝你改善我的工作環境。","這碗湯的鈉含量值得注意。","醬汁是不是不用錢？"],"長期攝取過多鈉可能使血壓升高。少喝高鈉湯汁、醬料適量。"],
["下課自由時間","主角決定如何休息？",["散步或打球","追劇，偶爾起身活動","一路坐到睡覺前"],[0,1,2],["今天有員工活動！","休息也很重要。","換椅子不算運動。"],"規律活動與減少久坐有助心血管健康。"],
["健康警報","醫師告知主角血壓偏高，但沒有不舒服，該怎麼做？",["正確量測、記錄並接受評估","沒有頭痛，先不理會"],[0,2],["終於有人看我的工作報表！","沒發警報不代表正常。"],"高血壓常無症狀。成人居家量測722：連續7天、早晚各一次、每次量2遍。量測前安靜休息5分鐘，手臂與心臟同高，由醫療人員解讀。"]]
def fresh():return dict(r=-1,phase="lobby",end=0,votes={},players=set(),score=0,winner=None,session=secrets.token_hex(8))
S=fresh()
def counts():return [list(S["votes"].values()).count(i) for i in range(len(Q[S["r"]][2]))] if 0<=S["r"]<4 else []
def close():
 if S["phase"]!="vote":return
 c=counts();w=c.index(max(c)) if sum(c) else None
 S["winner"]=w
 if w is not None:S["score"]+=Q[S["r"]][3][w]
 S["phase"]="result"
def tick():
 if S["phase"]=="vote" and time.time()>=S["end"]:close()
HTML=r"""<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>我的心臟想離職 LIVE</title><style>*{box-sizing:border-box}body{background:#fff3eb;color:#432c39;font:18px system-ui;margin:0}main{max-width:1100px;margin:auto;padding:24px}h1{font-size:clamp(32px,5vw,56px);margin:8px 0}section{background:white;border:1px solid #efd1cc;border-radius:24px;padding:24px;margin:16px 0}button{font:inherit;font-weight:bold;border:0;border-radius:14px;background:#a83d55;color:white;padding:14px 20px;margin:5px;cursor:pointer}.opt{display:block;width:100%;text-align:left;background:#fce3df;color:#432c39;margin:10px 0}.bar{background:#f5d5d1;height:16px;border-radius:20px;overflow:hidden}.bar i{display:block;background:#b94b64;height:100%;transition:width .3s}.grid{display:grid;grid-template-columns:1fr 2fr;gap:18px}.heart{font-size:100px;text-align:center}.timer{font-size:48px;font-weight:bold;color:#a83d55}img{width:220px;max-width:100%}small{color:#a34b60}@media(max-width:650px){.grid{display:block}main{padding:14px}section{padding:16px}}</style><main><small>♥ 心臟勞動權益委員會 · LIVE</small><h1>我的心臟想離職</h1><p>大學生血壓生存記</p><div id="status">正在連線…</div><p id="notice" role="status" style="color:#a83d55;margin:4px 0" hidden></p><div id="view"></div><p><small>遊戲積分並非實際血壓或疾病風險。</small></p></main><script>
const host=location.pathname==='/host';
const readStore=k=>{try{return localStorage.getItem(k)||''}catch{return ''}};
const writeStore=(k,v)=>{try{localStorage.setItem(k,v)}catch{}};
let id=readStore('heart-id')||(typeof crypto!=='undefined'&&typeof crypto.randomUUID==='function'?crypto.randomUUID():Date.now().toString(36)+Math.random().toString(36).slice(2));writeStore('heart-id',id);
let state,busy=false,hostBusy=false,joined='',voted=readStore('heart-vote'),error='',renderedHtml='';const view=document.getElementById('view');
function setText(id,value){const e=document.getElementById(id);if(e&&e.textContent!==value)e.textContent=value}
function notice(text){const e=document.getElementById('notice');if(e){e.hidden=!text;if(e.textContent!==text)e.textContent=text}}
async function request(url,options={}){const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),6500);try{const r=await fetch(url,{...options,signal:controller.signal});const d=await r.json();if(!r.ok)throw Error(d.error||'連線異常，請再試一次');return d}catch(e){if(e.name==='AbortError'||e instanceof TypeError)throw Error('連線暫時不穩，請再試一次');throw e}finally{clearTimeout(timeout)}}
async function send(action,extra={}){return request('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,id,...extra})})}
async function act(a){if(hostBusy)return;hostBusy=true;notice('');try{await send(a);await poll()}catch(e){notice(e.message+'；請稍候確認目前畫面。')}finally{hostBusy=false}}
async function vote(choice){if(busy||!state||state.phase!=='vote')return;const round=state.r,session=state.session,tag=session+':'+round;if(voted===tag)return;busy=true;try{await send('vote',{choice,round,session});voted=tag;writeStore('heart-vote',voted);error=''}catch(e){if(e.message==='本關已投票'){voted=tag;writeStore('heart-vote',voted);error=''}else{error=e.message}}finally{busy=false;render()}}
function render(){if(!state)return;let s=state,q=s.question,total=s.counts.reduce((a,b)=>a+b,0),tag=s.session+':'+s.r;setText('status','已入場 '+s.players+' 人 · 已投票 '+total+' 人');let content='';
if(s.phase==='lobby'){content=host?'<h2>掃描 QR Code 入場</h2><img src="/qr.png" alt="入場 QR Code"><p>手機可使用行動網路或 Wi-Fi</p><button onclick="act(\'next\')">開始第一關</button>':'<h2>入場成功！</h2><p>等待主持人開始遊戲。</p>'}
else if(s.phase==='done'){content='<h2>'+(s.score<=2?'心臟友善企業':s.score<=5?'心臟加班主管':'心臟勞資協商中')+'</h2><p>高血壓常無症狀，長期未控制可能增加中風、心臟病與腎臟疾病風險。</p><p>規律作息、均衡飲食、適度活動、正確量測與遵循醫療建議。</p>'}
else{content='<small>第 '+(s.r+1)+' 關 · '+q[0]+'</small><h2>'+q[1]+'</h2>';if(s.phase==='vote'){content+='<div class="timer" id="live-timer"></div>';if(host){content+=q[2].map((o,i)=>'<p>'+String.fromCharCode(65+i)+'. '+o+'　<span id="live-count-'+i+'"></span></p><div class="bar"><i id="live-bar-'+i+'" style="width:0%"></i></div>').join('')+'<button onclick="act(\'close\')">提前截止</button>'}else{content+=(voted===tag)?'<h3>投票成功！等待結果。</h3>':q[2].map((o,i)=>'<button class="opt" onclick="vote('+i+')">'+String.fromCharCode(65+i)+'. '+o+'</button>').join('');content+='<p id="err"></p>'}}
else{content+='<h3>'+(s.winner===null?'本關無人投票':'全班選擇：'+q[2][s.winner])+'</h3>'+q[2].map((o,i)=>'<p>'+o+'：'+(total?Math.round(s.counts[i]/total*100):0)+'%（'+s.counts[i]+'票）</p>').join('')+'<h3>衛教時間</h3><p>'+q[5]+'</p>'+(host?'<button onclick="act(\'next\')">'+(s.r===3?'公布結局':'下一關')+'</button>':'')}}
let speech=s.phase==='result'&&s.winner!==null?q[4][s.winner]:s.phase==='done'?'我不要求加薪，只希望你重視健康。':'我全年無休，今天請多指教。';let html=(host?'<div class="grid"><section><div class="heart">'+(s.score>=4?'💔':'❤️')+'</div><h3>'+speech+'</h3><p>加班指數 '+s.score+' / 8</p><div class="bar"><i style="width:'+s.score/8*100+'%"></i></div></section><section>':'<section>')+content+'</section>'+(host?'</div><button onclick="if(confirm(\'重新開始？\'))act(\'reset\')">重新開始</button>':'');if(renderedHtml!==html){view.innerHTML=html;renderedHtml=html}if(s.phase==='vote'){setText('live-timer',Math.max(0,Math.ceil(s.remaining))+' 秒');if(host)s.counts.forEach((count,i)=>{const p=total?Math.round(count/total*100):0;setText('live-count-'+i,p+'%（'+count+'票）');const bar=document.getElementById('live-bar-'+i);if(bar&&bar.style.width!==p+'%')bar.style.width=p+'%'})}setText('err',error)}
let polling=false;async function poll(){if(polling)return;polling=true;try{const next=await request('/api/state',{cache:'no-store'});if(!state||next.session!==state.session||next.r!==state.r){error='';notice('')}state=next;if(!host&&joined!==state.session){await send('join');joined=state.session}render()}catch(e){setText('status','連線暫時中斷，正在重試…')}finally{polling=false}}poll();setInterval(poll,host?700:1000);
</script></html>"""
class H(BaseHTTPRequestHandler):
 def out(self,b,typ,status=200):
  self.send_response(status);self.send_header("Content-Type",typ);self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(b)
 def j(self,x,status=200):self.out(json.dumps(x,ensure_ascii=False).encode(),"application/json; charset=utf-8",status)
 def do_GET(self):
  p=self.path.split("?")[0]
  if p=="/api/state":
   with L:
    tick();r=S["r"];self.j(dict(r=r,phase=S["phase"],remaining=max(0,S["end"]-time.time()),players=len(S["players"]),counts=counts(),winner=S["winner"],score=S["score"],session=S["session"],question=Q[r] if 0<=r<4 else None))
  elif p=="/qr.png":
   url=os.environ.get("RENDER_EXTERNAL_URL","http://localhost:"+os.environ.get("PORT","8765"));b=io.BytesIO();qrcode.make(url+"/").save(b,format="PNG");self.out(b.getvalue(),"image/png")
  elif p in ("/","/host"):self.out(HTML.encode(),"text/html; charset=utf-8")
  else:self.j({"error":"not found"},404)
 def do_POST(self):
  if self.path!="/api/action":return self.j({"error":"not found"},404)
  try:
   n=int(self.headers.get("Content-Length","0"))
   if not 0<n<=4096:raise ValueError()
   d=json.loads(self.rfile.read(n));a=d["action"]
  except Exception:return self.j({"error":"bad request"},400)
  with L:
   tick()
   if a in ("join","vote"):
    p=d.get("id")
    if not isinstance(p,str) or not 1<=len(p)<=100:return self.j({"error":"invalid id"},400)
    if len(S["players"])>=500 and p not in S["players"]:return self.j({"error":"房間已滿"},400)
    S["players"].add(p)
    if a=="vote":
     v=d.get("choice");r=S["r"]
     if S["phase"]!="vote" or d.get("round")!=r or d.get("session")!=S["session"] or type(v)!=int or not 0<=v<len(Q[r][2]):return self.j({"error":"投票已截止或尚未開始"},400)
     if p in S["votes"]:return self.j({"error":"本關已投票"},400)
     S["votes"][p]=v
   elif a=="reset":S.clear();S.update(fresh())
   elif a=="next" and S["phase"] in ("lobby","result"):
    S["r"]+=1;S["votes"]={};S["winner"]=None;S["phase"]="done" if S["r"]==4 else "vote";S["end"]=time.time()+15
   elif a=="close":close()
   self.j({"ok":True})
if __name__=="__main__":ThreadingHTTPServer(("0.0.0.0",int(os.environ.get("PORT","8765"))),H).serve_forever()
