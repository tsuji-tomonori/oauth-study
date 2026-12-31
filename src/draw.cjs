'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { createCanvas, loadImage, GlobalFonts } = require('@napi-rs/canvas');

const W = 1280, H = 720;
const { floor, round, min, max } = Math;
const cv = createCanvas(W, H);
const c = cv.getContext('2d');
c.lineJoin = 'round';
c.lineCap = 'round';
c.imageSmoothingEnabled = true;

const ink = '#454155';
const clamp = (t, a = 0, b = 1) => max(a, min(b, t));
const mix = (a, b, t) => a + (b - a) * t;
const ease = x => clamp(x) ** 2 * (3 - 2 * clamp(x));
const out = x => 1 - (1 - clamp(x)) ** 3;
const art = {}, icons = {};
let elapsed = 0, chapter = 0, fraction = 0;
let family = 'Noto Sans CJK JP';

async function prepare() {
  const dir = path.resolve(__dirname, '..', 'assets');
  if (process.env.OAUTH_FONT) {
    if (!GlobalFonts.registerFromPath(path.resolve(process.env.OAUTH_FONT), 'WorkshopJP')) {
      throw Error('OAUTH_FONT で指定したフォントを読み込めません。');
    }
    family = 'WorkshopJP';
  } else {
    const candidates = [family, 'Noto Sans JP', 'Yu Gothic', 'Meiryo', 'Hiragino Sans'];
    family = candidates.find(f => GlobalFonts.has(f));
    if (!family) throw Error('日本語フォントをインストールするか、OAUTH_FONT にフォントファイルを指定してください。');
  }
  for (const name of fs.readdirSync(dir).filter(f => f.endsWith('.webp'))) {
    art[path.parse(name).name] = await loadImage(path.join(dir, name));
  }
  const sheets = [
    ['cast', 'alice bob sly bot', 2],
    ['tokens', 'pan priv pub mail pass code seal bill time', 3],
    ['links', 'shop gate api app web pw cert book lock', 3]
  ];
  for (const [name, ids, grid] of sheets) {
    const image = art[name], w = image.width / grid, h = image.height / grid;
    ids.split(' ').forEach((key, i) => {
      icons[key] = [image, i % grid * w, floor(i / grid) * h, w, h];
    });
  }
}

function paint(fillColor, lineColor, weight) {
  if (fillColor) {
    c.fillStyle = fillColor;
    c.fill();
  }
  if (lineColor && weight) {
    c.strokeStyle = lineColor;
    c.lineWidth = weight;
    c.stroke();
  }
}

function L(x, y, x2, y2, color, width = 3) {
  c.beginPath();
  c.moveTo(x, y);
  c.lineTo(x2, y2);
  paint(null, color, width);
}

function O(x, y, radius, fillColor, stroke, weight = 3) {
  c.beginPath();
  c.arc(x, y, radius, 0, 2 * Math.PI);
  paint(fillColor, stroke, weight);
}

function R(x, y, w, h, radius, color, stroke, weight = 3) {
  c.beginPath();
  c.roundRect(x, y, w, h, max(0, min(w / 2, h / 2, radius)));
  paint(color, stroke, weight);
}

function fill(x, y, w, h, color) {
  c.fillStyle = color;
  c.fillRect(x, y, w, h);
}

function done() { c.restore(); }
function fade(alpha) { c.save(); c.globalAlpha *= clamp(alpha); }
function font(size, weight = 'bold') { c.font = weight + ' ' + size + 'px "' + family + '"'; }

function tx(s, x, y, size, color = ink, maxWidth = 1100, weight = 'bold',
            outline = null, width = 5, align = 'center') {
  font(size, weight);
  c.textAlign = align;
  c.textBaseline = 'middle';
  if (outline) {
    c.lineWidth = width;
    c.strokeStyle = outline;
    c.strokeText(s, x, y - 1, maxWidth);
  }
  c.fillStyle = color;
  c.fillText(s, x, y - 1, maxWidth);
}

// 図解、固定カメラの作画、画面内の端末表示に共通する描画処理。

function icon(id,x,y,w) {
  if (!id)return;
  if (['pair','hash','refund','stockTicket','orderTicket'].includes(id)) return symbol(id,x,y,w)
  if (id.startsWith('#')) {tx(id.slice(1),x,y,min(78,w*.39),ink,w*1.16);return}
  let [a,X,Y,A,B]=icons[id]||[]
  if (!a)throw Error('missing icon '+id)
  c.save();
  c.globalCompositeOperation='multiply';
  c.imageSmoothingQuality='high'
  c.drawImage(a,X+1,Y+1,A-2,B-2,x-w/2,y-w/2,w,w);
  c.restore()
}

function pic(n,x=0,y=0,w=W,h=607,fx=.5,fy=.44) {
  filmStill(n,x,y,w,h,fx,fy);
}
const charcoal='#39394d',leaf='#246c60',berry='#ae4f50',lilac='#705188',nut='#995629',teal='#4f887d',navy='#415979'

function txt(s,x,y,h=36,col=charcoal,w=1050,align='center') {
  font(h);
  let width=c.measureText(s).width
  let newh=width>w?max(h*.78,h*w/width):h
  tx(s,x,y,newh,col,w,'bold',null,0,align)
}

function cc(s,good=leaf) {return /^!/.test(s)?berry:/^~/.test(s)?lilac:/^\+/.test(s)?leaf:good}
const read=s=>s?.replace(/^[!~+]/,'')||''
const S=(n,...a)=>a[min(n,a.length-1)]

function panel(n,fy=.44) {pic(n,0,0,W,607,.5,fy)}

function plateTitle(s) {
  let a=read(s),co=cc(s,charcoal)
  font(42);
  let w=min(1050,c.measureText(a).width);
  R(640-w/2-6,150,w+12,11,6,'#fbe4b9')
  txt(a,640,134,42,co,1080)
}

function page(s) {
  let bgc=['#fdf6ed','#fff7ee','#f4faf7','#f2f8f8','#fcf4e8','#eff7f2','#eff6f4','#fff4e9','#f6f2fa','#f8f4ea','#f2f7fb','#faf6eb','#faf4ef','#f5f4fb','#faf4ef','#fff7eb'][chapter]
  fill(0,0,W,720,bgc)
  // ノートの破線
  for (let x=2;x<1280;x+=31) {L(x,87,x+14,87,'#a089752b',1.6)}
  fill(0,89,1280,518,'#fffffc')
  plateTitle(s)
}

function note(s) {
  if (!s)return
  let co=cc(s,leaf),t=read(s);
  let v=co===berry?'#fbe5df':co===lilac?'#eee7f4':'#e1f1eb'
  font(31);
  let w=min(1125,c.measureText(t).width)+62
  R(640-w/2,510,w,64,30,v)
  txt(t,640,540,31,co,w-32)
}

function arr(x,y,j,k=teal) {
  let u=j>x?1:-1
  L(x,y,j,y,k,4.5);
  L(j-15*u,y-11,j,y,k,4.5);
  L(j-15*u,y+11,j,y,k,4.5)
}

function one(id,x,y,z=210,w=310) {
  let [n,caption,small]=id.split(':')
  icon(n,x,y,z)
  if (caption)txt(read(caption),x,y+z/2+24,31,cc(caption,ink),w)
  if (small)txt(read(small),x,y+z/2+64,25,cc(small,navy),w)
}

function strip(title,st,foot='',connect='→',visible=20) {
  page(title);
  let ts=st.split('|'),l=ts.length,g=[0,0,525,390,294,237][l],z=[0,228,224,202,179,161][l],y=ts.some(v=>v.split(':').length>2)?290:310
  ts.forEach((id,j)=>{
    if (j>=visible)return
    let x=640+(j-(l-1)/2)*g;
    let focus=j===min(ts.length,visible)-1&&j>0; if (focus)fade(.25+.75*out(elapsed/.43))
    if (j&&connect) {
      let c=connect.length>1?[...connect][j-1]:connect
      if (c==='→')arr(x-g+z/2+13,y,x-z/2-13)
      else if (c==='←')arr(x-z/2-13,y,x-g+z/2+13)
      else if (c&&c!==' ')txt(c,x-g/2,y,49,c==='≠'?berry:teal,80)
    }
    one(id,x,y,z,l===2?445:g-29);
    if (focus)done()
  })
  note(foot)
}

function flow(title,left,middle,right,bottom='',flip=false) {
  page(title);
  one(left,204,309,216,319);
  one(right,1076,309,216,319)
  let [n,d]=middle.split(':');
  let co=cc(d,leaf)
  icon(n,640,254,137)
  txt(read(d),640,364,35,co,596)
  if (!flip)arr(351,323,929,co);
  else arr(929,323,351,co);
  movingArrow(flip?929:351,flip?351:929,323,co)
  note(bottom)
}

function folio(frame,title,ic,main,small='',footer='',mirror=false) {
  let x=mirror?275:1005
  fill(0,0,1280,640,'#fffaf2')
  let d=mirror?558:0
  pic(frame,d,0,722,607,.5,.5)
  L(d+(mirror?0:722),0,d+(mirror?0:722),607,'#e1d4c4',2)
  txt(read(title),x,137,34,cc(title,ink),487)
  icon(ic,x,285,203);
  txt(read(main),x,423,39,cc(main,leaf),496)
  if (small)txt(read(small),x,478,29,cc(small,ink),485)
  if (footer)txt(read(footer),x,543,27,cc(footer,navy),480)
}

function dip(title,a,b,footer='',sign='') {
  strip(title,a+'|'+b,footer,sign)
}

function twin(A,B,textA,textB,bottom='') {
  page(bottom)
  for (let [n,s,x] of [[A,textA,38],[B,textB,660]]) {
    c.save();
    c.beginPath();
    c.roundRect(x,201,581,299,19);
    c.clip();
    pic(n,x,201,581,299);
    c.restore();
    txt(read(s),x+290,546,33,cc(s,ink),574)
  }
}

const reversed=new Set(['night2', 'robot0'])

function filmStill(n,x,y,w,h,fx,fy) {

  let a=art[n.slice(0,-1)],num=+n.at(-1)
  if (!a || !(num >= 0 && num < 4))throw Error('missing panel '+n)
  let aw=a.width*.5,ah=a.height*.5,m=5,iw=aw-2*m,ih=ah-2*m,s=max(w/iw,h/ih)
  let u=w/s,v=h/s,ix=(iw-u)*fx,iy=(ih-v)*fy
  c.save();
  c.imageSmoothingQuality='low'
  if (reversed.has(n)) {c.translate(x*2+w,0);c.scale(-1,1)}
  c.drawImage(a,aw*(num%2)+m+ix,ah*floor(num/2)+m+iy,u,v,x,y,w,h)
  c.restore()
}

function uiCheck(x,y,r=23,co=leaf) {
  O(x,y,r,co);
  L(x-r*.50,y,x-r*.14,y+r*.35,'white',r*.18);
  L(x-r*.14,y+r*.35,x+r*.53,y-r*.36,'white',r*.18)
}

function displayPhone(n,what='consent') {
  const press=n.startsWith('press'),k=+n.at(-1)
  filmStill(press ? "press0" : n,0,0,W,607,.5,press ? 0.115 : 0.52)
  const cx=640

  function button(label,y,shade=leaf) {
    R(cx-131,y-32,262,64,25,shade);
    txt(label,cx,y,25,'#fffdf7',244)
  }

  function title(label,ic='shop') {
    icon(ic,cx,140,115)
    txt(label,cx,226,29,ink,282)
    L(526,261,754,261,'#d7c6ae',2)
  }
  if (what==='ledger'||what==='blank') {
    title('今日の家計簿','book')
    txt('お買い物',cx,307,26,nut,265)
    L(516,427,764,427,'#dfcfbb',2)
    if (what==='ledger') {
      let v=out(elapsed/.5);
      fade(v);
      c.translate(0,17*(1-v))
      R(509,344,262,69,14,'#e6f1e6');
      icon('pan',550,380,58)
      txt('食パン',628,378,27,ink,112);
      txt('1 斤',719,378,27,leaf,76)
      done()
      if (elapsed>.45) {fade(out((elapsed-.45)/.38));uiCheck(cx,480);txt('記録しました',cx,541,26,leaf,258);done()}
    }
  } else if (what==='wallet') {
    title('家計簿アプリ','book');
    txt('お店の購入履歴を',cx,317,27,ink,266);
    txt('取り込む',cx,365,30,ink,247)
    button('パン屋さんと連携',465)
  } else if (what==='unsafe') {
    title('家計簿アプリ','book')
    txt('パン屋のパスワード',cx,307,25,berry,267)
    txt('● ● ● ● ● ●',cx,368,23,ink,260)
    button('アプリに送信',461,berry)
    R(852,216,372,173,26,'#fff8f2',berry)
    txt('×　危険な例',1038,266,31,berry)
    txt('アプリに渡ってしまう',1038,331,28,ink)
  } else if (what==='signin'||what==='signed') {
    title('パン屋さん')
    txt('アリス',cx,316,32,ink,257)
    if (what==='signin') {
      txt('● ● ● ● ● ●',cx,374,23,navy,258);
      button('ログイン',468)
      txt('bakery.example',cx,536,23,leaf)
    } else {uiCheck(cx,394,31);txt('ログインしました',cx,474,26,leaf,273)}
  } else if (what==='limited') {
    title('家計簿アプリ','book')
    txt('注文履歴を読む',cx,313,29,leaf,259)
    uiCheck(cx,373,28)
    txt('注文を追加する',cx,464,29,berry,259)
    txt('許可していません',cx,519,24,berry,259)
  } else {
    title('パン屋さん')
    txt('家計簿アプリに',cx,291,28,ink,264)
    txt('注文履歴を読む',cx,333,30,leaf,276)
    txt('ことを許可しますか？',cx,376,26,ink,276)
    if (what==='accept') {
      button('読み取りを許可',439,'#245b52')
      let m=ease(elapsed/.48);
      fade(1-m);
      O(625,415,13+53*m,null,'#ffce6c',5);
      done()
    } else button('読み取りを許可',439)
    txt('キャンセル',cx,535,22,navy,208)
  }
  // 指先をボタンの上に重ねる。
  if (press) tapGesture(k)
}

function laptop(n,title,primary,rows,foot,mode=0) {
  filmStill(n,0,0,W,607,.5,.49)
  let x=n==='desk1'?626:n==='desk3'?654:652
  let y=n==='desk1'?292:306, tone=mode<0?berry:mode>0?leaf:navy
  txt(title,x,y-143,29,navy,521)
  L(x-230,y-109,x+230,y-109,'#dccaba',2)
  txt(primary,x,y-56,39,charcoal,543)
  let ls=rows.split('|')
  for (let [i,s] of ls.entries())txt(s,x,y+19+(i-(ls.length-1)/2)*46,29,navy,541)
  let v=out((elapsed-.18)/.46);
  fade(v);
  c.translate(0,8*(1-v))
  R(x-243,y+82,486,67,20,mode<0?'#fae1d9':'#deede5')
  txt(foot,x,y+115,31,tone,455);
  done()
}

function movingArrow(a,b,y,color) {
  if (elapsed<=0||elapsed>=1.28)return;
  const r=clamp(elapsed/1.28)
  let x=mix(a,b,ease(r)),m=min(1,r/.16,(1-r)/.16)
  O(x,y,13*m,'#fff5db',color,3);
  O(x,y,6.6*m,'#d9a15d')
}

function runSteps(x,y,n,co) {
  if (elapsed>1.6||!n)return
  let t=clamp(elapsed/1.6),j=round(t*n)
  if (j===n)return
  O(x+j*64,y,18,'#fdcf80',co,3)
}

// 各レイヤーを元の比率のまま動かす。画面と手は別々に描く。
function tapGesture(k) {
  if (k !== 1 && k !== 2) return;
  const reach = k === 1 ? ease((fraction-.12)/.88) : 1-ease((fraction-.14)/.69);
  const x = mix(292,626,reach);
  const y = mix(702,440,reach) - Math.sin(Math.PI*reach)*38;
  c.save();
  c.shadowColor = '#53261532';
  c.shadowOffsetY = 5 + (1-reach)*14;
  c.shadowBlur = 4 + (1-reach)*6;
  c.drawImage(art.gestures,1090,0,1082,724,x-1010*.56,y-84*.56,1082*.56,724*.56);
  c.restore();
}

// 封蝋の接地時刻を効果音と共有。予備動作、加速、押し込み、離す動作。
function stamp(keys) {
  const contact = keys[2][0];
  const t = fraction-contact;
  const lift = ease((t+.39)/.19);
  const fall = clamp((t+.20)/.20);
  const rise = ease((t-.052)/.16);
  const press = ease((t+.02)/.055);
  const x = 611, y = 526;
  c.drawImage(art.writingDesk,0,0,1280,610);
  const height = 113+20*lift-133*fall*fall + 149*rise;
  const cx = x-9*(1-lift)-13*rise;
  const cy = y-height-9+6*press;
  c.save();
  c.translate(x,y);
  c.beginPath();
  c.ellipse(2,5,65+22*press,28+12*press,0,0,2*Math.PI);
  paint('#9b4441','#833734',3);
  c.beginPath();
  c.ellipse(0,0,64+21*press,26+12*press,0,0,2*Math.PI);
  paint('#c35449','#8d3838',3);
  if (press > .5) {
    c.beginPath(); c.ellipse(0,0,69,30,0,0,2*Math.PI);
    paint('#a73e3d','#ed8871',3);
    c.rotate(-.43);
    L(-36,0,39,0,'#ffda90',2);
    for(let i=-21;i<=27;i+=12) for(const d of [-1,1]) {
      c.beginPath(); c.ellipse(i,6*d,8,3,d*.62,0,2*Math.PI);
      paint('#ffe295');
    }
  }
  c.restore();
  c.save();
  c.shadowColor = '#66301c30';
  c.shadowOffsetY = 4+height*.095;
  c.shadowBlur = 4+height*.075;
  c.drawImage(art.gestures,0,0,1050,724,cx-883*.735,cy-607*.735,1050*.735,724*.735);
  c.restore();
}

// 真上から見た交換。奥と手前で経路を分け、両方が止まってから手を離す。
function exchangePaint(keys) {
  const reach = ease((fraction-.055)/(keys.at(-1)[0]-.055));
  const pass = Math.sin(Math.PI*reach);
  fill(0,0,W,607,'#ecc9a9');
  for(let i=0;i<86;i++) {
    const y=i*7.3;
    L(0,y,W,y+3*Math.sin(i*2),'#a35e3419',.5+i%3*.5);
  }
  function glass(right,x,y) {
    c.save();
    c.shadowColor='#69391859';
    c.shadowBlur=5+7*pass;
    c.shadowOffsetY=12+pass*11;
    c.shadowOffsetX=5;
    const s=.95, anchor=right?293:795;
    c.drawImage(art.glasses,right?1086:0,0,1086,724,x-anchor*s,y-184*s,1086*s,724*s);
    c.restore();
  }
  glass(false,mix(302,836,reach),mix(253,213,reach)-85*pass);
  glass(true,mix(979,390,reach),mix(361,381,reach)+84*pass);
}

function detail(subject) {
  const y = { envelope: 3, glasses: 474 }[subject];
  if (y === undefined) throw Error('不明な手元のカット '+subject);
  c.drawImage(art.details,347,y,978,464,0,0,W,607);
}

function paintDiagram(phase,k) {

  let nb=['#f2cf54','#d25b5b','#5488c4','#efa34e','#6aad76','#956749']
  let labels=['黄','赤','青','橙','緑','茶']
  page(phase==='add'?'交換した色に、もう一度自分の色を足す':phase==='mix'?'同じ黄色に、秘密の色を足す':'順番が違っても、結果は同じ')
  let rows=phase==='mix'?[[0,1,3],[0,2,4]]:phase==='add'?[[4,1,5],[3,2,5]]:[[0,2,1,5],[0,1,2,5]]
  rows.forEach((ns,i)=>{
    let y=265+i*144,L=ns.length
    txt(['ブラウザ','サーバー'][i],182,y,31,navy,152)
    ns.forEach((n,j)=>{
      let x=(L===4?345:390)+j*(L===4?237:322)
      let future=(phase==='add'?k<i*2+1:phase==='mix'?k<i:false)
      if (future&&j>0)return
      O(x,y,49,nb[n],'#51393699',2)
      txt(labels[n],x,y,32,n===0?ink:'white',60)
      if (j>0)txt(j===L-1?'＝':'＋',x-(L===4?116:161),y,43,ink)
    })
  })
  note(phase==='mix'?'自分で足した色は、相手に伝えない':phase==='add'?'受け取った色に、自分だけの色を重ねる':'たとえの中の「自分の色」が、それぞれの秘密')
}

function booking() {
  laptop('desk1','ボブさんの画面　／　予約一覧','本日の注文',
    '会員番号 17　　 食パン　 1 斤|会員番号 17　　 食パン　20 斤','本人の注文はどちら？')
}

function symbol(id,x,y,w) {
  c.save()
  c.translate(x,y)
  c.scale(w/180,w/180)
  if(id==='refund') {
    O(0,-8,54,'#ffeab4','#bb813b',5)
    txt('￥',0,-8,60,nut)
    arr(64,65,-64,nut)
  } else if(id==='pair') {
    for (const dir of [-1,1]) {
      R(dir*39-34,-49,68,98,12,'#eee6fb',lilac,4)
      L(dir*20,-16,dir*57,-16,lilac,6)
      L(dir*20,14,dir*57,14,lilac,6)
    }
    O(0,0,19,'#fffdf4',lilac,4)
  } else if(id==='hash') {
    R(-80,-40,160,80,16,'#e2edfc',navy,4)
    txt('7F2…',0,0,44,navy)
  } else {
    const stock=id==='stockTicket', col=stock?leaf:nut
    R(-84,-49,168,98,14,stock?'#dff3eb':'#ffeed5',col,4)
    for(let i=-30;i<=30;i+=15)L(40,i,40,i+5,col,3)
    if(stock) {
      R(-53,-20,67,52,4,'#fbf5df',col,4)
      R(-58,-32,77,17,4,'#fbf5df',col,4)
      L(-31,0,-8,0,col,5)
    } else icon('pan',-21,0,89)
  }
  c.restore()
}

function destination(stock) {
  page('在庫の窓口に、どちらの券を出す？')
  icon('bot',175,321,178)
  txt('集計ロボ',175,445,29)
  arr(290,318,403)
  arr(752,318,880)
  icon(stock?'stockTicket':'orderTicket',578,312,235)
  txt(stock?'在庫用の券':'注文用の券',578,445,31,stock?leaf:nut)
  icon('stockTicket',1040,286,157)
  txt('在庫の窓口',1040,394,31,leaf)
  txt(stock?'○　利用できる':'×　利用できない',1040,449,32,stock?leaf:berry)
  note(stock?'券の宛先と窓口が一致':'!注文用の券は、在庫の窓口では使えない')
}

function rules(){
  page('有効な券を持つボブさんが注文を見るとき')
  const cols=[236,486,726,998]
  const rows=[['時刻','注文の店舗','結果','判断の理由'],
    ['午前 10 時','一号店','○　許可','全条件を満たす'],
    ['午前 10 時','二号店','×　拒否','担当店舗が違う'],
    ['午後 7 時','一号店','×　拒否','勤務時間外']]
  rows.forEach((r,i)=>{
    const y=209+i*79
    R(92,y-33,1096,66,14,i===0?navy:i===1?'#e1f1eb':'#fcf1eb')
    r.forEach((s,j)=>txt(s,cols[j],y,29,i===0?'white':j>1?(i===1?leaf:berry):ink,288))
  })
  note('担当は一号店　／　勤務時間は午前 9 時から午後 6 時まで')
}

function keys(step){
  const app=step===4, key=app?'A':'B'
  page(app?'家計簿アプリの証明を確認':'拾った人が作った証明を確認')
  icon(app?'app':'sly',206,289,168)
  txt(app?'家計簿アプリ':'拾った人',206,400,29)
  txt('署名に使った鍵 '+key,206,446,27,navy)
  function row(y,label,detail,result,color) {
    R(365,y-61,834,122,22,'#f7f5ef','#e7e2d9',2)
    txt(label,545,y,29,ink,315)
    txt(detail,857,y,28,navy,284)
    O(1121,y,37,color)
    txt(result,1121,y,47,'white')
  }
  row(257,'① 署名の検証','公開鍵 '+key+' で確認','○',leaf)
  if(step>=2)row(405,'② 鍵の照合','券は A　証明は '+key,app?'○':step===2?'？':'×',app?leaf:step===2?navy:berry)
  note(['','署名自体は正しい','券と証明の公開鍵は同じ？','!鍵が一致しないため、注文 API は利用を拒否','鍵が一致したので、次の確認へ'][step])
}

function compareHash(){
  page('注文 API で、二つの印を比べる')
  for(const [i,s] of ['受け取った利用券','署名付きの証明'].entries()){
    const y=254+i*158
    icon(i?'seal':'pass',141,y,120)
    txt(s,341,y,29,ink,250)
    arr(480,y,740)
    txt(i?'取り出す':'計算する',610,y-34,28,leaf)
    icon('hash',862,y,187)
  }
  L(981,254,1009,254,navy);L(1009,254,1009,412,navy);L(981,412,1009,412,navy)
  txt('○ 一致',1110,333,34,leaf)
  note('利用券から計算した値と、証明に書かれた値を照合する')
}

function ending(){
  page('アリスさんが許可したのは、履歴の読み取り')
  icon('app',187,306,182);txt('家計簿アプリ',187,439,30)
  icon('pass',392,263,121);arr(304,323,483);txt('閲覧用の券',391,374,26,leaf)
  icon('api',604,306,177);txt('注文 API が判断',604,439,30)
  for(const [i,label] of ['○　履歴を読む','×　追加で注文する'].entries()){
    const y=258+144*i, co=i?berry:leaf
    L(707,323,752,323,co);L(752,323,752,y,co);arr(752,y,818,co)
    R(840,y-50,363,100,20,i?'#fbe5df':'#e1f1eb')
    txt(label,1021,y,32,co)
  }
  note('パン屋のパスワードはアプリに渡さない')
}
// 歩数は署名を説明するための小さな例。暗号処理は行わない。

function stepDiagram(i,k) {
  const s= i==='key'?5:i==='nonce'?3:i==='sum'?[5,8,13,13][k]||13:13
  let dbl=['check','order','match','changed'].includes(i), wrong=i==='changed'&&k>2
  let h=i==='key'?'秘密の 5 歩と、公開する点':i==='nonce'?'今回だけの 3 歩と、署名に入れる点':i==='sum'?'歩数を足してみよう':i==='check'?'お店が比べる二つの行き先':i==='order'?'計算の順番が違っても、着く場所は同じ':i==='changed'?'リクエストの内容が変わったら？':'二つの計算結果を比較する'
  page(h)

  function path(y,lab,n,stops=[],co=leaf) {
    txt(lab,182,y,28,charcoal,285)
    let x=347
    let step=64
    L(x,y,x+step*13,y,'#bdd9d1',5)
    for (let j=0;j<=13;j++) {
      let used=j<=n
      let marked=j===n||stops.includes(j)
      let color=used?(j<=3&&stops.includes(3)?lilac:co):'#b1b5bf'
      if (j&&used)L(x+step*(j-1)+(stops.includes(j-1)?23:10),y,x+step*j-(marked?22:10),y,color,5)
      if (j===0)O(x,y,8,co)
      else O(x+j*step,y,marked?24:12,marked?color:used?'#e1f3e9':'#f0f4f3',used?color:'#d7dfdd',marked?2:2.7)
      if (marked)txt('●',x+j*step,y-1,16,'white',35)
    }
    runSteps(x,y,n,co); if (!dbl)txt(n+' 歩の点',x+step*n,y+64,30,co,154)
  }
  if (dbl) {
    path(258,'合計の 13 歩',13,[],leaf)
    if (i!=='check'||k>=2) {
        if (wrong) {
          txt('変更後のリクエスト',182,405,28,berry,285)
          txt('点の計算に使う倍率が変わり、同じ場所に着かない',757,405,31,berry,800)
        } else path(410,'点を足す',13,[3,8],navy)
        if (!wrong) {txt('署名の前半',436,350,24,lilac,190);txt('＋ 公開鍵の点',705,350,24,navy,220);txt('＋ 公開鍵の点',1035,350,24,navy,210)}
    } else txt('もう一方は、どこに着く？',670,405,33,navy,730)
    note(wrong?'!二つの行き先が一致しない':i==='check'&&k<2?'まず、署名の後半にある歩数で計算する':'署名の前半の点に、公開鍵の点を 2 回足す')
  } else {
    let line=i==='sum'?S(k,'5 歩を 2 回足す','3 ＋ 5 ＝ 8','3 ＋ 5 ＋ 5 ＝ 13'):i==='nonce'?'今回のリクエストから作った数　3':'秘密鍵から作った数　5'
    txt(line,640,239,38,i==='nonce'?lilac:navy)
    path(339,'出発点',s,i==='sum'&&k>0?[3,8].filter(j=>j<=s):[],i==='nonce'?lilac:leaf)
    note(i==='key'?'公開するのは、5 歩進んだ先の「点」':i==='nonce'?'3 歩進んだ先の「点」を、署名の前半にする':k>=2?'合計の「13」を、署名の後半に書く':'ここでは小さな数に置き換えて考える')
  }
}

// Preserve the lead-in and let the last pose settle before the explanatory cut.
function acting(name, fy, keys) {
  if (name==='sign') return stamp(keys);
  if (name==='mix') return exchangePaint(keys);
  const end = keys.at(-1)[0];
  const span = min(.64, max(.4, end-keys[1][0]+.24));
  const begin = clamp(keys[1][0]-.16,.12,.84-span);
  const phase = clamp((fraction-begin)/span)*(keys.length-1);
  const i = floor(phase);
  panel(name+keys[i][1],fy);
  if (i+1<keys.length) {
    fade(ease((phase-i-.27)/.46));
    panel(name+keys[i+1][1],fy);
    done();
  }
}

// 左にパンの看板、右に箱の看板。説明の途中で左右を入れ替えない。
const counters = require('./counters.json');
const pairRoles = ['orders', 'inventory'];

function counterPair(focus, orderText, inventoryText) {
  if (focus !== 'both' && !pairRoles.includes(focus)) throw Error('窓口の指定を確認してください');
  fill(0, 0, W, H, '#fff8eb');
  // 上端を固定し、両方の看板を章タイトルの下に収める。
  pic('robot2', 0, 78, W, 529, 0.5, 0);
  pairRoles.forEach((role, i) => {
    const active = focus === 'both' || focus === role;
    const { label, color } = counters[role];
    const x = i ? 1000 : 280;
    if (!active) {
      // 中央のロボを隠さず、反対側の窓口だけを一段暗くする。
      const gradient = c.createLinearGradient(i ? W : 0, 0, 640, 0);
      gradient.addColorStop(0, '#26233382');
      gradient.addColorStop(0.55, '#26233382');
      gradient.addColorStop(0.84, '#26233300');
      fill(i * 640, 78, 640, 529, gradient);
    }
    const text = i ? inventoryText : orderText;
    const y = active && text ? 434 : 500;
    const tone = active ? color : '#555361';
    R(x - 210, y, 420, 68, 21, tone, '#fffaf2', 2);
    tx(label, x, y + 34, 32, '#ffffff', 388);
    if (active && text) {
      R(x - 201, y + 74, 402, 59, 19, '#fffcf4fa');
      tx(text, x, y + 104, 28, color, 376);
    }
  });
}

// 発券動作の元シートにはパンの絵がある。看板内だけに受付の鍵を重ねる。
// 座標は各コマの左上（余白の5pxを含む）から。4コマとも看板は固定。
function authorizationSign(x, y, w, h) {
  c.save();
  c.translate(x, y);
  c.scale(w / 826, h / 460.5);
  c.translate(-5, -5);
  c.beginPath();
  c.moveTo(484, 109);
  c.quadraticCurveTo(498, 63, 565, 58);
  c.quadraticCurveTo(620, 58, 616, 111);
  c.quadraticCurveTo(577, 129, 507, 137);
  c.quadraticCurveTo(483, 137, 484, 109);
  c.closePath();
  c.fillStyle = '#ffe4bf';
  c.fill();
  // robot0 の錠前。ロボが画面左に立つカメラに合わせて反転する。
  c.translate(554, 98);
  c.scale(-1, 1);
  c.beginPath();
  c.roundRect(-27, -36, 54, 72, 15);
  c.clip();
  c.drawImage(art.robot, 306, 63, 55, 72, -27.5, -36, 55, 72);
  c.restore();
}

function counter(role, stage, symbol, value, detail) {
  const entry = counters[role];
  const frames = entry?.[stage];
  if (!Array.isArray(frames)) throw Error('窓口と動作の組み合わせが不正です ' + role + '/' + stage);
  const returning = ['result', 'issue', 'reply'].includes(stage);
  const index = min(frames.length - 1, floor(elapsed / 0.36));
  const { color, light, label, short } = entry;
  fill(0, 0, W, H, '#fff9ee');
  const x = 34, y = 127, w = 730, h = 407;
  c.save();
  c.beginPath();
  c.roundRect(x, y, w, h, 22);
  c.clip();
  pic(frames[index], x, y, w, h);
  if (index+1<frames.length) {
    fade(ease((elapsed-.36*index-.18)/.18));
    pic(frames[index+1], x, y, w, h);
    done();
  }
  if (role === 'authorization' && stage === 'issue') authorizationSign(x, y, w, h);
  c.restore();
  R(x, y, w, h, 22, null, '#b799793e', 2);

  // 受け渡しの間は同じ場所に窓口名を表示し、矢印は返答時だけ反転する。
  const mid = 1015;
  R(mid - 222, 105, 444, 460, 24, '#fffefb', '#dfd5c5', 2);
  R(mid - 206, 121, 412, 68, 16, color);
  tx(label, mid, 156, 34, '#fffefa', 385);
  tx('集計ロボ', mid - 132, 237, 24, ink, 121);
  tx(short, mid + 132, 237, 24, ink, 130);
  const [a, b] = returning ? [mid + 55, mid - 55] : [mid - 55, mid + 55];
  arr(a, 237, b, color);
  movingArrow(a, b, 237, color);
  const badge = value.includes('在庫用') ? 'stockTicket' : 'orderTicket';
  if (symbol==='pass') icon(badge, mid, 335, 178);
  else icon(symbol, mid, 342, 138);
  tx(value, mid, 446, 39, color, 398);
  R(mid - 201, 488, 402, 56, 18, light);
  tx(detail, mid, 517, 25, color, 382);
}


const draw = {
  counterPair, counter, destination, rules, keys, compareHash, ending,
  panel, acting, detail, strip, dip, flow, twin, folio, booking,
  paintDiagram, stepDiagram, displayPhone, laptop
};
const groupNames = ['注文', '通信', '連携', '委任', '権限', '保護', '復習'];
const groups = [0, 0, 1, 1, 2, 2, 2, 3, 3, 4, 4, 4, 5, 5, 5, 6];
const captions = new Map();

function splitCaption(text) {
  if (captions.has(text)) return captions.get(text);
  const limit = W - 84;
  const chars = Array.from(text);
  for (let size = 36; size >= 26; size -= 2) {
    font(size);
    const width = s => c.measureText(s).width;
    if (width(text) <= limit) {
      captions.set(text, { lines: [text], size });
      return captions.get(text);
    }
    let score = Infinity, lines;
    for (let i = 1; i < chars.length; i++) {
      const a = chars.slice(0, i).join('').trimEnd();
      const b = chars.slice(i).join('').trimStart();
      if (/^[、。！？）」』・ーぁぃぅぇぉっゃゅょ]/u.test(b) || /[（「『]$/u.test(a)) continue;
      if (/[0-9A-Za-z.]$/.test(a) && /^[0-9A-Za-z.]/.test(b)) continue;
      if (/[0-9]$/.test(a) && /^[時分斤店舗番回歩]/.test(b)) continue;
      const left = width(a), right = width(b);
      if (max(left, right) > limit) continue;
      const penalty = /[、。？]$/.test(a) ? 0 : /[はがをでにともらの]$/.test(a) ? 165 : 490;
      const cost = Math.abs(left - right) + penalty;
      if (cost < score) { lines = [a, b]; score = cost; }
    }
    if (lines) {
      captions.set(text, { lines, size });
      return captions.get(text);
    }
  }
  throw Error('字幕を二行に収められません。台本の文を分けてください。 ' + text);
}

function hud(cut, frame, total) {
  font(23);
  const titleWidth = min(570, c.measureText(cut.title).width + 8);
  const width = titleWidth + 173;
  R(23, 18, width, 47, 16, '#fffbf2f7', '#8979706a', 1.75);
  icon('pan', 53, 41, 33);
  tx(cut.title, 81, 42, 23, ink, titleWidth, 'bold', null, 1, 'left');
  L(width - 75, 29, width - 75, 54, '#c1cfc6', 1.8);
  tx(cut.number + ' / ' + cut.count, width - 27, 41, 19, '#38756e', 76);
  const group = groups[chapter];
  R(844, 18, 411, 47, 17, '#fffcf3f7', '#8979706a', 1.75);
  groupNames.forEach((name, index) => {
    const x = 878 + index * 57;
    if (index === group) R(x - 25, 25, 50, 33, 13, '#b9e1d3');
    if (index < group) O(x, 56, 2.3, '#499886');
    tx(name, x, 41, 17, index === group ? '#255a56' : index < group ? '#47756c' : '#666476', 42);
  });
  if (cut.credit) {
    R(686, 566, 568, 34, 12, '#fffcf4ef');
    tx('音声　' + cut.credit, 970, 583, 19, ink, 550);
  }
  fill(0, 607, W, 113, '#fffcf4');
  fill(0, 607, W, 4, '#d9ded7');
  const progress = W * (frame + 1) / total;
  fill(0, 607, progress, 4, '#66ab9b');
  O(progress, 609, 5, '#487e73');
  const { lines, size } = splitCaption(cut.text);
  lines.forEach((line, n) => {
    tx(line, 640, lines.length === 1 ? 664 : 642 + 44 * n, size, '#3c4158', W - 80);
  });
}

function frameAt(cut, offset, total) {
  chapter = cut.chapter - 1;
  fraction = offset / max(1, cut.frames - 1);
  // 短いカットでも図の完成状態を見せる。
  elapsed = max(offset / 24, fraction * 2.1);
  const [name, ...args] = cut.op;
  if (!Object.hasOwn(draw, name)) throw Error('不明なカット ' + name);
  fill(0, 0, W, H, '#fffcf4');
  draw[name](...args);
  hud(cut, cut.start + offset, total);
  return cv;
}

module.exports = { prepare, frameAt, W, H };
