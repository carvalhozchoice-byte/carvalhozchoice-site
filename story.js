/* Arte do achado pro Status, Stories e feed — Carvalhoz Choice */
(function(){
const C={paper:'#f1ebdf',ink:'#221f1b',soft:'#5b5349',bronze:'#87601a',terra:'#b0533a',card:'#fffdf8',tape:'rgba(214,198,160,.78)'};
const FMT={story:[1080,1920],feed:[1080,1350],quad:[1080,1080]};
let fontsOk=null;
function fonts(){if(fontsOk)return fontsOk;const L=[['Instrument Serif','font/instrument-serif.woff2',{}],['Instrument Serif','font/instrument-serif-italic.woff2',{style:'italic'}],['DM Mono','font/dm-mono.woff2',{weight:'500'}]];
 fontsOk=Promise.all([...['500','700'].map(w=>document.fonts&&document.fonts.load?document.fonts.load(w+' 40px "DM Sans"').catch(()=>{}):0),...L.map(([f,u,d])=>{try{const ff=new FontFace(f,'url('+u+')',d);return ff.load().then(x=>{document.fonts.add(x)}).catch(()=>{})}catch(_){return Promise.resolve()}})]).then(()=>document.fonts&&document.fonts.ready).catch(()=>{});return fontsOk}
let qrOk=null;
function qrLib(){if(window.qrcode)return Promise.resolve();if(qrOk)return qrOk;qrOk=new Promise((r,j)=>{const s=document.createElement('script');s.src='vendor/qrcode.js';s.onload=r;s.onerror=j;document.head.appendChild(s)});return qrOk}
const SERIF='"Instrument Serif",Georgia,serif',MONO='"DM Mono",ui-monospace,monospace',SANS='"DM Sans",system-ui,sans-serif';
function rr(c,x,y,w,h,r){c.beginPath();c.moveTo(x+r,y);c.arcTo(x+w,y,x+w,y+h,r);c.arcTo(x+w,y+h,x,y+h,r);c.arcTo(x,y+h,x,y,r);c.arcTo(x,y,x+w,y,r);c.closePath()}
function wrap(c,t,x,y,mw,lh,max){const w=String(t).split(/\s+/);let l='',n=0;for(let i=0;i<w.length;i++){const s=l?l+' '+w[i]:w[i];if(c.measureText(s).width>mw&&l){if(n===max-1){while(c.measureText(l+'…').width>mw&&l.includes(' '))l=l.slice(0,l.lastIndexOf(' '));c.fillText(l+'…',x,y+n*lh);return y+(n+1)*lh}c.fillText(l,x,y+n*lh);n++;l=w[i]}else l=s}if(l){c.fillText(l,x,y+n*lh);n++}return y+n*lh}
function spaced(c,t,x,y,sp){let cx=x;for(const ch of t){c.fillText(ch,cx,y);cx+=c.measureText(ch).width+sp}return cx}
function spacedW(c,t,sp){let w=0;for(const ch of t)w+=c.measureText(ch).width+sp;return w-sp}
const IMC=new Map();
function load(list){const k=list.join('|');if(IMC.has(k))return IMC.get(k);const pr=load0(list);IMC.set(k,pr);pr.then(im=>{if(!im)IMC.delete(k)});return pr}
function load0(list){return new Promise(r=>{const go=i=>{if(i>=list.length)return r(null);const im=new Image();im.crossOrigin='anonymous';im.onload=()=>r(im);im.onerror=()=>go(i+1);im.src=list[i]};go(0)})}
function grain(c,W,H){const g=document.createElement('canvas');g.width=g.height=180;const x=g.getContext('2d'),d=x.createImageData(180,180);let s=7;for(let i=0;i<d.data.length;i+=4){s=(s*16807)%2147483647;const v=s%255;d.data[i]=d.data[i+1]=d.data[i+2]=v;d.data[i+3]=14}x.putImageData(d,0,0);c.save();c.fillStyle=c.createPattern(g,'repeat');c.fillRect(0,0,W,H);c.restore()}
function photo(c,im,x,y,w,h,rot){c.save();c.translate(x+w/2,y+h/2);c.rotate(rot);c.shadowColor='rgba(70,48,20,.20)';c.shadowBlur=46;c.shadowOffsetY=18;rr(c,-w/2,-h/2,w,h,14);c.fillStyle=C.card;c.fill();c.shadowColor='transparent';
 if(im){const p=w*.06,k=Math.min((w-2*p)/im.width,(h-2*p)/im.height),iw=im.width*k,ih=im.height*k;c.drawImage(im,-iw/2,-ih/2,iw,ih)}
 c.rotate(-.06);c.fillStyle=C.tape;c.fillRect(-w*.13,-h/2-26,w*.26,52);c.restore()}
function stamp(c,cx,cy,r,o){c.save();c.translate(cx,cy);c.rotate(.16);c.strokeStyle=C.terra;c.fillStyle=C.terra;c.globalAlpha=.92;
 c.lineWidth=r*.055;c.beginPath();c.arc(0,0,r,0,7);c.stroke();c.lineWidth=r*.02;c.beginPath();c.arc(0,0,r*.74,0,7);c.stroke();
 c.textAlign='center';c.textBaseline='middle';c.font=`400 ${r*.62}px ${SERIF}`;c.fillText('-'+o+'%',0,r*.02);
 c.font=`500 ${r*.13}px ${MONO}`;const t='PREÇO CONFERIDO · GARIMPO · ';const n=t.length;for(let i=0;i<n;i++){c.save();c.rotate(i/n*Math.PI*2);c.fillText(t[i],0,-r*.87);c.restore()}c.restore()}
function header(c,W,y,p,m){c.fillStyle=C.soft;c.font=`500 ${m}px ${MONO}`;c.textBaseline='alphabetic';const sp=m*.18;spaced(c,'ACHADO Nº '+p.id,72,y,sp);const r='CARVALHOZ CHOICE';spaced(c,r,W-72-spacedW(c,r,sp),y,sp);c.fillStyle='rgba(34,31,27,.25)';c.fillRect(72,y+m*.8,W-144,2)}
function priceBlock(c,p,o,x,y,big,mw){c.fillStyle=C.ink;c.textBaseline='alphabetic';
 if(o){c.font=`500 ${big*.24}px ${MONO}`;c.fillStyle=C.soft;const t='ERA R$ '+p.old;spaced(c,t,x,y,big*.03);const tw=spacedW(c,t,big*.03);c.fillRect(x+big*.24*2.5,y-big*.08,tw-big*.24*2.5,2.5);y+=big*.95}else y+=big*.7;
 c.fillStyle=C.ink;let f=big;c.font=`400 ${f}px ${SERIF}`;while(c.measureText('R$ '+p.price).width>mw&&f>40){f-=4;c.font=`400 ${f}px ${SERIF}`}c.fillText('R$ '+p.price,x,y);return y}
function quote(c,bol,t,x,y,mw,fs,max){if(!t)return y;const a=fs*2.1;if(bol){c.save();c.beginPath();c.arc(x+a/2,y+a/2,a/2,0,7);c.fillStyle='#efe3cc';c.fill();c.clip();c.drawImage(bol,x+a*.06,y+a*.06,a*.88,a*.88);c.restore()}
 c.fillStyle=C.bronze;c.font=`500 ${fs*.6}px ${MONO}`;spaced(c,'O BOLOTA DIZ',x+a+fs*.6,y+fs*.75,fs*.1);
 c.fillStyle=C.ink;c.font=`italic 400 ${fs}px ${SERIF}`;return wrap(c,'“'+t+'”',x+a+fs*.6,y+fs*1.95,mw-a-fs*.6,fs*1.18,max)}
function tag(c,x,y,w,h,link,qs){c.save();c.shadowColor='rgba(70,48,20,.14)';c.shadowBlur=30;c.shadowOffsetY=10;
 c.beginPath();const n=h*.22;c.moveTo(x+n,y);c.lineTo(x+w-14,y);c.arcTo(x+w,y,x+w,y+14,14);c.lineTo(x+w,y+h-14);c.arcTo(x+w,y+h,x+w-14,y+h,14);c.lineTo(x+n,y+h);c.lineTo(x,y+h-n);c.lineTo(x,y+n);c.closePath();c.fillStyle=C.card;c.fill();c.restore();
 c.fillStyle=C.paper;c.beginPath();c.arc(x+n*.75,y+h/2,h*.045,0,7);c.fill();c.strokeStyle='rgba(34,31,27,.35)';c.lineWidth=2;c.stroke();
 c.save();c.setLineDash([2,9]);c.strokeStyle='rgba(34,31,27,.28)';c.beginPath();c.moveTo(x+n*1.5,y+16);c.lineTo(x+n*1.5,y+h-16);c.stroke();c.restore();
 const q=qrcode(0,'M');qs=Math.min(qs,h-2*h*.12);q.addData(link);q.make();const N=q.getModuleCount(),cell=Math.floor(qs/N),qx=x+w-qs-h*.12,qy=y+(h-cell*N)/2;
 c.fillStyle=C.ink;for(let r=0;r<N;r++)for(let k=0;k<N;k++)if(q.isDark(r,k))c.fillRect(qx+k*cell,qy+r*cell,cell,cell);
 return {tx:x+n*1.5+h*.12,tw:qx-(x+n*1.5+h*.12)-h*.1}}
function tagText(c,tx,y,h,tw,s){c.fillStyle=C.bronze;c.font=`500 ${22*s}px ${MONO}`;spaced(c,'APONTA A CÂMERA',tx,y+h*.36,4*s);
 c.fillStyle=C.ink;c.font=`italic 400 ${40*s}px ${SERIF}`;const e=wrap(c,'e vai direto pro achado no Mercado Livre.',tx,y+h*.36+50*s,tw,44*s,2);
 c.fillStyle=C.soft;c.font=`500 ${19*s}px ${MONO}`;c.fillText('carvalhozchoice.pages.dev',tx,Math.min(e+14*s,y+h-h*.14))}
/* estilo cupom fiscal */
const K={bg:'#0b0908',cream:'#f2e8da',paper:'#fbfaf6',ink:'#2a2724',soft:'#6b655d',faint:'rgba(42,39,36,.42)',terra:'#b0533a'};
const nv=s=>parseFloat(String(s||'').replace(/\./g,'').replace(',','.'))||0;
const fbrl=v=>v.toLocaleString('pt-BR',{minimumFractionDigits:v%1?2:0,maximumFractionDigits:2});
function gray(im,sz){const g=document.createElement('canvas');g.width=g.height=sz;const x=g.getContext('2d');const k=Math.min(sz/im.width,sz/im.height);x.drawImage(im,(sz-im.width*k)/2,(sz-im.height*k)/2,im.width*k,im.height*k);
 try{const d=x.getImageData(0,0,sz,sz);for(let i=0;i<d.data.length;i+=4){const v=d.data[i]*.3+d.data[i+1]*.59+d.data[i+2]*.11,t=v<128?v*.55:v;d.data[i]=d.data[i+1]=d.data[i+2]=t}x.putImageData(d,0,0)}catch(_){}return g}
function dash(c,x,y,w,ch,fs){c.font=`500 ${fs}px ${MONO}`;const cw=c.measureText(ch).width;const n=Math.floor(w/cw);c.fillText(ch.repeat(n),x+(w-n*cw)/2,y)}
function row(c,a,b,x,y,w,fs,col){c.font=`500 ${fs}px ${MONO}`;c.fillStyle=col||K.ink;c.textAlign='left';c.fillText(a,x,y);c.textAlign='right';c.fillText(b,x+w,y);
 const aw=c.measureText(a).width,bw=c.measureText(b).width,dw=c.measureText('.').width,n=Math.floor((w-aw-bw-fs)/dw);c.textAlign='left';c.fillStyle=K.faint;if(n>0)c.fillText('.'.repeat(n),x+aw+fs/2,y);c.fillStyle=K.ink}
function center(c,t,cx,y,sp){c.textAlign='left';const w=spacedW(c,t,sp);spaced(c,t,cx-w/2,y,sp)}
function rstamp(o,s,col){col=col||K.terra;const w=330*s,h=150*s,g=document.createElement('canvas');g.width=w+40;g.height=h+40;const x=g.getContext('2d');x.translate(20,20);
 x.strokeStyle=col;x.fillStyle=col;x.lineWidth=7*s;rr(x,0,0,w,h,16*s);x.stroke();x.lineWidth=2.5*s;rr(x,12*s,12*s,w-24*s,h-24*s,9*s);x.stroke();
 x.textBaseline='middle';x.font=`500 ${21*s}px ${MONO}`;center(x,'BAIXOU',w/2,40*s,8*s);x.font=`500 ${76*s}px ${MONO}`;x.textAlign='center';x.lineWidth=2.5*s;x.fillText('-'+o+'%',w/2,h*.63);x.strokeText('-'+o+'%',w/2,h*.63);
 x.globalCompositeOperation='destination-out';let sd=11;for(let i=0;i<520;i++){sd=(sd*16807)%2147483647;const px=sd%(w+40);sd=(sd*16807)%2147483647;const py=sd%(h+40);sd=(sd*16807)%2147483647;x.globalAlpha=.25+(sd%60)/100;x.fillRect(px-20,py-20,1+sd%3*s,1+sd%2*s)}
 return g}
function receipt(p,o,im,bol,s,RW,ph,noPhoto){const rc=document.createElement('canvas');rc.width=RW;rc.height=4200;const c=rc.getContext('2d');const pad=52*s,w=RW-2*pad,cx=RW/2;c.textBaseline='alphabetic';c.fillStyle=K.ink;let y=60*s;
 if(bol){const z=Math.round(128*s);c.save();c.shadowColor='rgba(0,0,0,.18)';c.shadowBlur=18*s;c.shadowOffsetY=6*s;c.drawImage(bol,cx-z/2,y,z,z);c.restore();y+=z+48*s}
 c.font=`500 ${36*s}px ${MONO}`;center(c,'CARVALHOZ CHOICE',cx,y,6*s);y+=38*s;
 c.fillStyle=K.soft;c.font=`500 ${21*s}px ${MONO}`;center(c,'ACHADOS DO BOLOTA',cx,y,5*s);y+=30*s;center(c,'carvalhozchoice.pages.dev',cx,y,1*s);y+=34*s;
 c.fillStyle=K.faint;dash(c,pad,y,w,'-',24*s);y+=42*s;c.fillStyle=K.ink;
 const d=new Date(),dt=d.toLocaleDateString('pt-BR'),hr=d.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit'});
 c.font=`500 ${23*s}px ${MONO}`;c.textAlign='left';c.fillText('CUPOM DE GARIMPO',pad,y);c.textAlign='right';c.fillText('Nº '+String(p.id).padStart(6,'0'),pad+w,y);y+=34*s;
 c.fillStyle=K.soft;c.textAlign='left';c.fillText('DATA '+dt,pad,y);c.textAlign='right';c.fillText('HORA '+hr,pad+w,y);c.textAlign='left';y+=26*s;
 c.fillStyle=K.faint;dash(c,pad,y+14*s,w,'-',24*s);y+=56*s;c.fillStyle=K.ink;
 let phY=0;if(!noPhoto&&im){phY=y;c.fillStyle='#fff';c.fillRect(pad,y,w,ph);const q=14*s,k=Math.min((w-2*q)/im.width,(ph-2*q)/im.height),iw=im.width*k,ih=im.height*k;c.drawImage(im,cx-iw/2,y+(ph-ih)/2,iw,ih);c.strokeStyle='rgba(42,39,36,.16)';c.lineWidth=2;c.strokeRect(pad,y,w,ph);y+=ph+52*s}
 c.fillStyle=K.soft;c.font=`500 ${20*s}px ${MONO}`;c.fillText('ITEM  DESCRIÇÃO',pad,y);y+=38*s;c.fillStyle=K.ink;
 c.font=`500 ${28*s}px ${MONO}`;c.fillText('1x',pad,y);y=wrap(c,String(p.name).toUpperCase(),pad+56*s,y,w-56*s,38*s,3)+8*s;
 const pr=nv(p.price),ol=nv(p.old);
 if(o&&ol>pr){row(c,'PREÇO CHEIO','R$ '+fbrl(ol),pad,y+8*s,w,24*s);y+=42*s;row(c,'DESCONTO ('+o+'%)','-R$ '+fbrl(ol-pr),pad,y+8*s,w,24*s);y+=24*s}
 c.fillStyle=K.faint;dash(c,pad,y+28*s,w,'=',24*s);y+=96*s;c.fillStyle=K.ink;
 c.font=`500 ${26*s}px ${MONO}`;c.textAlign='left';c.fillText('VOCÊ PAGA',pad,y-10*s);let f=78*s;c.font=`500 ${f}px ${MONO}`;const tt='R$ '+p.price;while(c.measureText(tt).width>w-190*s&&f>30){f-=3;c.font=`500 ${f}px ${MONO}`}c.textAlign='right';c.fillText(tt,pad+w,y);c.textAlign='left';
 const stY=y;y+=34*s;c.fillStyle=K.faint;dash(c,pad,y,w,'-',24*s);y+=50*s;c.fillStyle=K.ink;
 const pitch=p._pitch;if(pitch){c.font=`500 ${23*s}px ${MONO}`;c.fillStyle=K.soft;c.fillText('OBS:',pad,y);c.fillStyle=K.ink;y=wrap(c,pitch,pad+76*s,y,w-76*s,33*s,3)+10*s;c.fillStyle=K.faint;dash(c,pad,y,w,'-',24*s);y+=56*s;c.fillStyle=K.ink}
 const q=qrcode(0,'M');q.addData(p.url);q.make();const N=q.getModuleCount(),cell=Math.max(2,Math.floor(Math.min(300*s,w*.62)/N)),qs=cell*N;c.fillStyle=K.ink;for(let r=0;r<N;r++)for(let k=0;k<N;k++)if(q.isDark(r,k))c.fillRect(Math.round(cx-qs/2)+k*cell,y+r*cell,cell,cell);y+=qs+50*s;
 c.font=`500 ${22*s}px ${MONO}`;center(c,'APONTE A CÂMERA PRO ACHADO',cx,y,3*s);y+=32*s;c.fillStyle=K.soft;center(c,'NO MERCADO LIVRE',cx,y,3*s);y+=46*s;
 c.fillStyle=K.faint;dash(c,pad,y,w,'-',24*s);y+=46*s;c.fillStyle=K.soft;c.font=`500 ${20*s}px ${MONO}`;center(c,'* O BOLOTA AGRADECE A PREFERÊNCIA *',cx,y,1.5*s);y+=30*s;center(c,'PREÇO CONFERIDO NA HORA DO GARIMPO',cx,y,1*s);y+=60*s;
 if(o&&!noPhoto&&im){const st=rstamp(o,s*.92);c.save();c.translate(pad+w-st.width*.38,phY+ph-st.height*.18);c.rotate(-.13);c.globalAlpha=.86;c.drawImage(st,-st.width/2,-st.height/2);c.restore()}
 const H=Math.ceil(y),out=document.createElement('canvas');out.width=RW;out.height=H;const oc=out.getContext('2d');
 const t=16*s,z=11*s;oc.beginPath();oc.moveTo(0,z);for(let x=0;x<RW;x+=t){oc.lineTo(x+t/2,0);oc.lineTo(Math.min(x+t,RW),z)}oc.lineTo(RW,H-z);for(let x=RW;x>0;x-=t){oc.lineTo(x-t/2,H);oc.lineTo(Math.max(x-t,0),H-z)}oc.closePath();
 oc.fillStyle=K.paper;oc.fill();oc.save();oc.clip();const gr=oc.createLinearGradient(0,0,RW,0);gr.addColorStop(0,'rgba(0,0,0,.025)');gr.addColorStop(.5,'rgba(0,0,0,0)');gr.addColorStop(1,'rgba(0,0,0,.03)');oc.fillStyle=gr;oc.fillRect(0,0,RW,H);oc.drawImage(rc,0,0);oc.restore();return out}
function place(c,r,cx,cy,mw,mh,rot){const k=Math.min(1,mw/r.width,mh/r.height),w=r.width*k,h=r.height*k;c.save();c.translate(cx,cy);c.rotate(rot);c.shadowColor='rgba(60,45,25,.22)';c.shadowBlur=40;c.shadowOffsetY=16;c.drawImage(r,-w/2,-h/2,w,h);c.restore();return k}
function cupom(c,W,Hh,fmt,p,o,im,bol){const bg=c.createLinearGradient(0,0,0,Hh);bg.addColorStop(0,'#090706');bg.addColorStop(.3,'#120d0a');bg.addColorStop(.62,'#4b3726');bg.addColorStop(1,'#c29c76');c.fillStyle=bg;c.fillRect(0,0,W,Hh);grain(c,W,Hh);
 if(fmt==='story'){let ph=620,r=receipt(p,o,im,bol,1,820,ph);const mh=Hh-150;if(r.height>mh){ph=Math.max(300,ph-(r.height-mh));r=receipt(p,o,im,bol,1,820,ph)}place(c,r,W/2,Hh/2+6,900,Hh-110,-.012)}
 else{const fd=fmt==='feed',pw=fd?430:400,phh=fd?500:460,px=62,py=fd?250:150;photo(c,im,px,py,pw,phh,-.045);
  c.fillStyle=K.cream;c.font=`italic 400 ${fd?40:36}px ${SERIF}`;c.textAlign='left';c.save();c.translate(px+24,py+phh+(o?215:(fd?90:80)));c.rotate(-.03);c.fillText('o Bolota achou isso aqui',0,0);c.restore();
  if(o){const st=rstamp(o,.78,K.cream);c.save();c.translate(px+pw*.42,py+phh+62);c.rotate(-.08);c.globalAlpha=.88;c.drawImage(st,-st.width/2,-st.height/2);c.restore()}
  const r=receipt(p,o,im,bol,1,760,0,1);place(c,r,W-62-260,Hh/2,520,Hh-90,.014)}}
/* estilo tela de bloqueio (padrão) */
function tlines(c,t,mw,max){const w=String(t).split(/\s+/);const out=[];let l='';for(const x of w){const s=l?l+' '+x:x;if(c.measureText(s).width>mw&&l){out.push(l);l=x}else l=s}if(l)out.push(l);if(out.length>max){const k=out.slice(0,max);let z=k[max-1];while(c.measureText(z+'…').width>mw&&z.includes(' '))z=z.slice(0,z.lastIndexOf(' '));k[max-1]=z+'…';return k}return out}
function tfade(im,w,h){const o=document.createElement('canvas');o.width=w;o.height=h;const x=o.getContext('2d');x.drawImage(im,0,0,w,h);x.globalCompositeOperation='destination-out';const f=Math.round(Math.min(w,h)*.11);
 for(const [x0,y0,x1,y1,rx,ry,rw,rh] of [[0,0,f,0,0,0,f,h],[w,0,w-f,0,w-f,0,f,h],[0,0,0,f,0,0,w,f],[0,h,0,h-f,0,h-f,w,f]]){const g=x.createLinearGradient(x0,y0,x1,y1);g.addColorStop(0,'rgba(0,0,0,1)');g.addColorStop(.45,'rgba(0,0,0,.4)');g.addColorStop(1,'rgba(0,0,0,0)');x.fillStyle=g;x.fillRect(rx,ry,rw,rh)}return o}
function tqr(c,link,x,y,size){const q=qrcode(0,'M');q.addData(link);q.make();const N=q.getModuleCount(),cell=Math.floor(size/N),s=cell*N;c.fillStyle='#1d1a17';const ox=Math.round(x+(size-s)/2),oy=Math.round(y+(size-s)/2);for(let r=0;r<N;r++)for(let k=0;k<N;k++)if(q.isDark(r,k))c.fillRect(ox+k*cell,oy+r*cell,cell,cell)}
const TL={story:{dY:160,dF:36,cY:372,cF:228,nY:430,nH:300,fs:31,bl:4,pr:[56,762,968,600],pc:[56,1392,466,440],qw:[558,1392,466,440,300]},
 feed:{dY:100,dF:30,cY:246,cF:146,nY:284,nH:232,fs:28,bl:3,pr:[56,546,600,714],pc:[684,546,340,324],qw:[684,898,340,362,250]},
 quad:{dY:76,dF:26,cY:190,cF:112,nY:222,nH:204,fs:25,bl:3,pr:[56,450,600,574],pc:[684,450,340,270],qw:[684,746,340,278,196]}};
function tela(c,W,H,fmt,p,o,im,ic){const L=TL[fmt]||TL.story,pr=nv(p.price),ol=nv(p.old);
 const bg=c.createLinearGradient(0,0,0,H);bg.addColorStop(0,'#090706');bg.addColorStop(.32,'#120d0a');bg.addColorStop(.66,'#4b3726');bg.addColorStop(1,'#c29c76');c.fillStyle=bg;c.fillRect(0,0,W,H);
 const gl=c.createRadialGradient(W/2,H*.78,40,W/2,H*.78,H*.47);gl.addColorStop(0,'rgba(255,226,190,.18)');gl.addColorStop(1,'rgba(255,226,190,0)');c.fillStyle=gl;c.fillRect(0,0,W,H);grain(c,W,H);
 const d=new Date(),dia=d.toLocaleDateString('pt-BR',{weekday:'long',day:'numeric',month:'long'}),hr=d.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit'});
 c.textBaseline='alphabetic';c.textAlign='center';c.fillStyle='rgba(255,248,238,.86)';c.font=`500 ${L.dF}px ${SANS}`;c.fillText(dia.charAt(0).toUpperCase()+dia.slice(1),W/2,L.dY);c.fillStyle='#fbf4ea';c.font=`700 ${L.cF}px ${SANS}`;c.fillText(hr,W/2,L.cY);c.textAlign='left';
 const sh=(b,y)=>{c.shadowColor='rgba(0,0,0,.25)';c.shadowBlur=b;c.shadowOffsetY=y};const ns=()=>{c.shadowColor='transparent';c.shadowBlur=0;c.shadowOffsetY=0};
 const glass=(x,y,w,h,r,a)=>{c.save();sh(40,14);rr(c,x,y,w,h,r);c.fillStyle=`rgba(255,250,243,${a})`;c.fill();c.restore();c.strokeStyle='rgba(255,250,243,.2)';c.lineWidth=2;rr(c,x,y,w,h,r);c.stroke()};
 const solid=(x,y,w,h,r)=>{c.save();sh(44,16);rr(c,x,y,w,h,r);c.fillStyle='#fff';c.fill();c.restore()};
 // notificação: Bolota, nome do produto e a fala dele
 const nx=56,ny=L.nY,nw=W-112,nh=L.nH,fs=L.fs,iz=Math.round(fs*2.9),pd=Math.round(fs*.95),tx=nx+pd*1.7+iz,tw=nw-(tx-nx)-pd;glass(nx,ny,nw,nh,42,.16);
 c.font=`500 ${fs}px ${SANS}`;const bl=tlines(c,p._pitch||(o?'Baixou '+o+'% hoje.':'Achei esse aqui pra você.'),tw,L.bl),ty=ny+(nh-fs*(1.25+1.32+1.28*bl.length))/2;if(ic)c.drawImage(ic,nx+pd*.9,ty,iz,iz);
 c.fillStyle='#fbf4ea';c.font=`700 ${fs+1}px ${SANS}`;c.fillText('Bolota',tx,ty+fs*.95);c.fillStyle='rgba(251,244,234,.6)';c.font=`500 ${fs-3}px ${SANS}`;c.textAlign='right';c.fillText('agora',nx+nw-pd*1.2,ty+fs*.95);c.textAlign='left';
 c.fillStyle='#fbf4ea';c.font=`700 ${fs}px ${SANS}`;c.fillText(tlines(c,p.name,tw,1)[0],tx,ty+fs*2.27);c.fillStyle='rgba(251,244,234,.92)';c.font=`500 ${fs}px ${SANS}`;bl.forEach((l,k)=>c.fillText(l,tx,ty+fs*(2.27+1.28*(k+1))));
 // produto
 const [px,py,pw,ph]=L.pr;solid(px,py,pw,ph,52);c.save();rr(c,px,py,pw,ph,52);c.clip();if(im){const q=Math.min(pw,ph)*.08,k=Math.min((pw-2*q)/im.width,(ph-2*q)/im.height),iw=Math.round(im.width*k),ih=Math.round(im.height*k);c.drawImage(tfade(im,iw,ih),px+(pw-iw)/2,py+(ph-ih)/2,iw,ih)}c.restore();
 if(o){const bf=Math.round(Math.min(pw,ph)*.06),bw=bf*4.9,bh=bf*1.95;c.fillStyle='rgba(20,15,11,.86)';rr(c,px+bf*.9,py+bf*.9,bw,bh,bh/2);c.fill();c.fillStyle='#fbf4ea';c.font=`700 ${bf}px ${SANS}`;c.textAlign='center';c.fillText('-'+o+'%',px+bf*.9+bw/2,py+bf*.9+bh*.68);c.textAlign='left'}
 // preço
 const [cx,cy,cw,chh]=L.pc,u=chh/440,m=Math.round(40*Math.min(1,cw/466));glass(cx,cy,cw,chh,48,.15);c.fillStyle='rgba(251,244,234,.7)';c.font=`500 ${Math.round(30*u)}px ${SANS}`;c.fillText('Você paga',cx+m,cy+80*u);
 let f=Math.round(104*u);c.font=`700 ${f}px ${SANS}`;const pt='R$ '+p.price;while(c.measureText(pt).width>cw-2*m&&f>30){f-=3;c.font=`700 ${f}px ${SANS}`}c.fillStyle='#fbf4ea';c.fillText(pt,cx+m-2,cy+200*u);
 if(o&&ol>pr){c.fillStyle='rgba(251,244,234,.6)';c.font=`500 ${Math.round(30*u)}px ${SANS}`;const t='era R$ '+fbrl(ol);c.fillText(t,cx+m,cy+270*u);c.fillRect(cx+m,cy+259*u,c.measureText(t).width,2.5);c.fillStyle='#fbf4ea';c.font=`700 ${Math.round(29*u)}px ${SANS}`;c.fillText(tlines(c,'economiza R$ '+fbrl(ol-pr),cw-2*m,1)[0],cx+m,cy+326*u)}else{c.fillStyle='rgba(251,244,234,.7)';c.font=`500 ${Math.round(30*u)}px ${SANS}`;c.fillText('preço de hoje',cx+m,cy+270*u)}
 if(chh>=400){c.fillStyle='rgba(251,244,234,.55)';c.font=`500 24px ${SANS}`;c.fillText('carvalhozchoice.pages.dev',cx+m,cy+chh-44)}
 // QR
 const [qx,qy,qw,qh,qs]=L.qw;solid(qx,qy,qw,qh,48);tqr(c,p.url,qx+(qw-qs)/2,qy+(qh-qs)*.3,qs);c.fillStyle='#2a2622';c.font=`700 ${Math.round(Math.min(28,qw*.075))}px ${SANS}`;c.textAlign='center';c.fillText('Abrir no Mercado Livre',qx+qw/2,qy+qh-(qh-qs)*.26);c.textAlign='left';
 c.fillStyle='rgba(251,244,234,.85)';rr(c,W/2-140,H-30,280,10,5);c.fill()}
/* estilo vitrine (padrão): cara do ícone, preço no topo, Bolota falando */
function vsq(c,x,y,w,h,n){n=n||4.4;c.beginPath();const cx=x+w/2,cy=y+h/2,a=w/2,b=h/2;for(let i=0;i<=160;i++){const t=i/160*2*Math.PI,ct=Math.cos(t),st=Math.sin(t);c.lineTo(cx+a*Math.sign(ct)*Math.pow(Math.abs(ct),2/n),cy+b*Math.sign(st)*Math.pow(Math.abs(st),2/n))}c.closePath()}
function vfit(c,t,f,s,mw,min){c.font=f(s);while(c.measureText(t).width>mw&&s>(min||30)){s-=2;c.font=f(s)}return s}
const VL={story:{lab:150,pf:170,pc:[190,430,700,640,40],nm:[80,1,48,2,54],ah:400,qs:250,bf:31,bl:4,col:0},
 feed:{lab:96,pf:134,pc:[60,310,600,640,36],nm:[1010,0,40,2,46],ah:270,qs:240,bf:26,bl:6,col:[690,310,330]},
 quad:{lab:72,pf:110,pc:[60,250,560,560,32],nm:[866,0,34,2,40],ah:210,qs:210,bf:23,bl:5,col:[650,250,370]}};
function vitrine(c,W,H,fmt,p,o,im,ac){const L=VL[fmt]||VL.story,CRm='#fbf4ea',pr=nv(p.price),ol=nv(p.old);
 const g=c.createLinearGradient(0,0,0,H);g.addColorStop(0,'#030202');g.addColorStop(.22,'#0a0705');g.addColorStop(.62,'#4a3323');g.addColorStop(.86,'#9a6c45');g.addColorStop(1,'#e6b585');c.fillStyle=g;c.fillRect(0,0,W,H);
 const [px,py,pw,ph,pad]=L.pc,gx=px+pw/2,gy=py+ph*.45,gl=c.createRadialGradient(gx,gy,40,gx,gy,Math.max(pw,ph)*.95);gl.addColorStop(0,'rgba(255,214,170,.38)');gl.addColorStop(.5,'rgba(255,200,150,.10)');gl.addColorStop(1,'rgba(255,200,150,0)');c.fillStyle=gl;c.fillRect(0,0,W,H);
 const sh=(b,y,a)=>{c.shadowColor='rgba(0,0,0,'+(a||.35)+')';c.shadowBlur=b;c.shadowOffsetY=y};
 // preço
 c.textAlign='center';c.fillStyle='rgba(251,244,234,.6)';c.font=`500 ${Math.round(L.pf*.17)}px ${SANS}`;c.fillText(o?'BAIXOU '+o+'%':'ACHADO DO DIA',W/2,L.lab);
 const pt='R$ '+p.price,fs=vfit(c,pt,s=>`400 ${s}px ${SERIF}`,L.pf,W-160);c.fillStyle=CRm;c.fillText(pt,W/2,L.lab+fs*.98);
 if(o&&ol>pr){c.font=`500 ${Math.round(L.pf*.18)}px ${SANS}`;c.fillStyle='rgba(251,244,234,.55)';const t='era R$ '+fbrl(ol),tw=c.measureText(t).width,ty=L.lab+fs+L.pf*.27;c.fillText(t,W/2,ty);c.fillRect(W/2-tw/2,ty-L.pf*.065,tw,2.5)}
 // produto
 c.save();sh(70,30,.5);vsq(c,px,py,pw,ph);c.fillStyle='#fff';c.fill();c.restore();c.save();vsq(c,px,py,pw,ph);c.clip();if(im){const k=Math.min((pw-2*pad)/im.width,(ph-2*pad)/im.height),iw=Math.round(im.width*k),ih=Math.round(im.height*k);c.drawImage(tfade(im,iw,ih),px+(pw-iw)/2,py+(ph-ih)/2,iw,ih)}c.restore();
 // nome
 const [ny,cen,nf,nmax,nlh]=L.nm;c.fillStyle=CRm;c.font=`400 ${nf}px ${SERIF}`;c.textAlign=cen?'center':'left';let y=cen?py+ph+ny:ny;for(const l of tlines(c,p.name,cen?W-200:pw,nmax)){c.fillText(l,cen?W/2:px,y);y+=nlh}c.textAlign='left';
 // Bolota, balão e QR
 const qs=L.qs,qx=W-50-qs,qy=H-(fmt==='quad'?40:fmt==='feed'?50:70)-qs,ah=L.ah,aw=ac?ac.width*ah/ac.height:0;let ax,ay,bx,bw,byy,bh,bl,tail;
 c.font=`500 ${L.bf}px ${SANS}`;const lh=L.bf*1.36,bp=L.bf*1.1;
 if(!L.col){ax=50;ay=H-60-ah;bx=ax+aw+10;bw=W-bx-50;bl=tlines(c,p._pitch,bw-2*bp,L.bl);bh=bp*1.9+bl.length*lh;byy=qy-36-bh;tail=[[bx+30,byy+bh-6],[bx-26,byy+bh+40],[bx+80,byy+bh-6]]}
 else{const [cx,cy,cw]=L.col;bx=cx;bw=cw;bl=tlines(c,p._pitch,bw-2*bp,L.bl);bh=bp*1.9+bl.length*lh;byy=cy;ax=cx+(cw-aw)/2;ay=byy+bh+34;tail=[[bx+cw*.42,byy+bh-6],[bx+cw*.5,byy+bh+30],[bx+cw*.62,byy+bh-6]]}
 if(ac){c.save();sh(40,16,.5);c.drawImage(ac,ax,ay,aw,ah);c.restore()}
 c.save();sh(30,10);rr(c,bx,byy,bw,bh,Math.min(44,bh/2));c.fillStyle='#f6f1ea';c.fill();c.beginPath();c.moveTo(...tail[0]);c.lineTo(...tail[1]);c.lineTo(...tail[2]);c.fill();c.restore();
 c.fillStyle='#231a12';c.font=`500 ${L.bf}px ${SANS}`;bl.forEach((l,i)=>c.fillText(l,bx+bp,byy+bp*.95+L.bf*.95+i*lh));
 c.save();sh(30,10);vsq(c,qx,qy,qs,qs);c.fillStyle='#fff';c.fill();c.restore();tqr(c,p.url,qx+qs*.1,qy+qs*.1,qs*.8);
 c.textAlign='right';c.fillStyle='rgba(30,20,12,.85)';c.font=`700 ${Math.round(qs*.104)}px ${SANS}`;c.fillText('abre no Mercado Livre',qx-24,qy+qs-24);if(fmt!=='quad'){c.font=`500 ${Math.round(qs*.096)}px ${SANS}`;c.fillStyle='rgba(30,20,12,.65)';c.fillText('carvalhozchoice.pages.dev',qx-24,qy+qs-24-qs*.15)}c.textAlign='left';
 grain(c,W,H)}
/* estilos novos (13/12): queda de preço registrada pelo Bolota */
const qd=p=>{const a=nv(p.prev),b=nv(p.price);if(!a||!b||a<=b)return null;const z=Math.round((1-b/a)*100);return z>=5?{de:a,por:b,z,d:p.prevd||''}:null};
const RS=v=>'R$ '+fbrl(v);
const RS2=v=>'R$ '+v.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
function ncard(c,im,x,y,w,h,r,sh){c.save();c.shadowColor='rgba(0,0,0,'+(sh||.32)+')';c.shadowBlur=50;c.shadowOffsetY=20;rr(c,x,y,w,h,r);c.fillStyle='#fff';c.fill();c.restore();c.save();rr(c,x,y,w,h,r);c.clip();if(im){const q=Math.min(w,h)*.08,k=Math.min((w-2*q)/im.width,(h-2*q)/im.height),iw=Math.max(1,Math.round(im.width*k)),ih=Math.max(1,Math.round(im.height*k));c.drawImage(tfade(im,iw,ih),x+(w-iw)/2,y+(h-ih)/2,iw,ih)}c.restore()}
function nfoot(c,p,x,y,w,qs,dark){const qx=x+w-qs;c.save();c.shadowColor='rgba(0,0,0,.25)';c.shadowBlur=24;c.shadowOffsetY=8;rr(c,qx,y,qs,qs,qs*.12);c.fillStyle='#fff';c.fill();c.restore();tqr(c,p.url,qx+qs*.09,y+qs*.09,qs*.82);
 const col=dark?'#fbf4ea':'#221f1b',soft=dark?'rgba(251,244,234,.62)':'#5b5349',f=Math.max(19,qs*.105),cy=y+qs/2-f*1.3;c.textAlign='left';c.textBaseline='alphabetic';
 c.fillStyle=soft;c.font=`500 ${f*.78}px ${MONO}`;spaced(c,'APONTA A CÂMERA',x,cy,f*.12);
 c.fillStyle=col;c.font=`700 ${f*1.22}px ${SANS}`;c.fillText('abre no Mercado Livre',x,cy+f*1.6);
 c.fillStyle=soft;c.font=`500 ${f*.82}px ${SANS}`;c.fillText('carvalhozchoice.pages.dev',x,cy+f*2.85)}
function nname(c,t,x,y,w,fs,max,col,al){c.fillStyle=col;c.font=`400 ${fs}px ${SERIF}`;c.textAlign=al||'left';const L=tlines(c,t,w,max);L.forEach((l,i)=>c.fillText(l,al==='center'?x+w/2:x,y+i*fs*1.1));c.textAlign='left';return y+L.length*fs*1.1}
function bez(a,b,c1,c2,t){const u=1-t;return [u*u*u*a[0]+3*u*u*t*c1[0]+3*u*t*t*c2[0]+t*t*t*b[0],u*u*u*a[1]+3*u*u*t*c1[1]+3*u*t*t*c2[1]+t*t*t*b[1]]}
function hdrD(c,W,y,f,l,r,col){c.textBaseline='alphabetic';c.fillStyle=col;c.font=`500 ${f}px ${MONO}`;const sp=f*.2;spaced(c,l,60,y,sp);spaced(c,r,W-60-spacedW(c,r,sp),y,sp)}

/* 1. ESCORREGADOR: o preço desce a rampa e o Bolota desce junto */
const ESL={story:{hd:96,hl:[300,200,46],card:[120,410,840,630],ch:[60,1078,960,440],nm:[1592,48,2],ft:[60,1690,230]},
 feed:{hd:76,hl:[232,150,36],card:[60,330,460,560],ch:[548,330,472,560],nm:[962,42,2],ft:[60,1078,212]},
 quad:{hd:64,hl:[186,118,30],card:[60,268,430,440],ch:[516,268,504,440],nm:[770,36,1],ft:[60,840,186]}};
function escorregador(c,W,H,fmt,p,o,im,b3){const L=ESL[fmt]||ESL.story,q=qd(p),CR='#fbf4ea',pr=nv(p.price),ol=nv(p.old);
 const g=c.createLinearGradient(0,0,0,H);g.addColorStop(0,'#0b0806');g.addColorStop(.45,'#1d140e');g.addColorStop(1,'#5a3e27');c.fillStyle=g;c.fillRect(0,0,W,H);
 const gl=c.createRadialGradient(W*.75,L.ch[1]+L.ch[3]*.6,30,W*.75,L.ch[1]+L.ch[3]*.6,W*.8);gl.addColorStop(0,'rgba(240,170,100,.22)');gl.addColorStop(1,'rgba(240,170,100,0)');c.fillStyle=gl;c.fillRect(0,0,W,H);
 hdrD(c,W,L.hd,fmt==='quad'?18:21,'CARVALHOZ CHOICE','ACHADO Nº '+p.id,'rgba(251,244,234,.55)');
 // manchete
 const [hy,hf,sf]=L.hl;c.fillStyle=CR;c.textAlign='left';
 if(q){c.font=`400 ${hf}px ${SERIF}`;const t1='caiu ',w1=c.measureText(t1).width;c.fillText(t1,56,hy);c.fillStyle='#f0a868';c.font=`italic 400 ${hf}px ${SERIF}`;c.fillText(q.z+'%',56+w1,hy);
  c.fillStyle='rgba(251,244,234,.7)';c.font=`500 ${sf}px ${SANS}`;c.fillText('desde a última conferência do Bolota',60,hy+sf*1.5)}
 else{let F=hf;c.font=`400 ${F}px ${SERIF}`;while(c.measureText('achado do dia').width>W-120&&F>40){F-=4;c.font=`400 ${F}px ${SERIF}`}c.fillText('achado do dia',56,hy);c.fillStyle='rgba(251,244,234,.7)';c.font=`500 ${sf}px ${SANS}`;c.fillText('preço conferido pelo Bolota',60,hy+sf*1.5)}
 const [cx,cy,cw,chh]=L.card;ncard(c,im,cx,cy,cw,chh,fmt==='story'?56:44,.5);
 // painel
 const [x,y,w,h]=L.ch,s=fmt==='story'?1:w/560;c.save();rr(c,x,y,w,h,44);c.fillStyle='rgba(255,246,234,.08)';c.fill();c.strokeStyle='rgba(255,246,234,.16)';c.lineWidth=2;c.stroke();c.restore();
 const pad=Math.round(36*s+8);
 if(q){const f1=Math.round(22*s+4),f2=Math.round(54*s+6),f3=Math.round(84*s+8),by=y+h-pad*.7-f3*.95-f1*2.3,ay=Math.max(y+pad+f1+f2*1.1+24*s,by-h*.32);const A=[x+w*.13,ay],B=[x+w*.87,by],c1=[A[0]+w*.36,A[1]],c2=[B[0]-w*.36,B[1]];
  c.save();c.setLineDash([6,10]);c.strokeStyle='rgba(251,244,234,.28)';c.lineWidth=2;c.beginPath();c.moveTo(A[0],A[1]);c.lineTo(x+w-pad,A[1]);c.stroke();c.restore();
  const ar=c.createLinearGradient(0,A[1],0,y+h);ar.addColorStop(0,'rgba(240,168,104,.30)');ar.addColorStop(1,'rgba(240,168,104,0)');c.beginPath();c.moveTo(A[0],A[1]);c.bezierCurveTo(...c1,...c2,...B);c.lineTo(B[0],y+h-2);c.lineTo(A[0],y+h-2);c.closePath();c.fillStyle=ar;c.fill();
  c.beginPath();c.moveTo(A[0],A[1]);c.bezierCurveTo(...c1,...c2,...B);c.strokeStyle='#f0a868';c.lineWidth=7*s+1;c.lineCap='round';c.stroke();
  for(const [P,fc] of [[A,'rgba(251,244,234,.85)'],[B,'#f0a868']]){c.beginPath();c.arc(P[0],P[1],11*s+3,0,7);c.fillStyle=fc;c.fill();c.lineWidth=4;c.strokeStyle='#1d140e';c.stroke()}
  // rótulos
  c.textAlign='left';c.fillStyle='rgba(251,244,234,.62)';c.font=`500 ${f1}px ${SANS}`;c.fillText('último preço registrado',x+pad,y+pad+f1*.9);
  c.fillStyle='rgba(251,244,234,.9)';c.font=`400 ${f2}px ${SERIF}`;c.fillText(RS(q.de),x+pad,y+pad+f1+f2*.95);const dw=c.measureText(RS(q.de)).width;
  if(q.d){c.fillStyle='rgba(251,244,234,.5)';c.font=`500 ${f1}px ${MONO}`;c.fillText('em '+q.d,x+pad+dw+f1*.7,y+pad+f1+f2*.95)}
  c.textAlign='right';c.fillStyle='#f0a868';c.font=`700 ${f1}px ${SANS}`;c.fillText('agora',x+w-pad,B[1]+f1*2.3);
  c.fillStyle=CR;let f=f3;c.font=`400 ${f}px ${SERIF}`;while(c.measureText(RS(q.por)).width>w*.62&&f>30){f-=3;c.font=`400 ${f}px ${SERIF}`}c.fillText(RS(q.por),x+w-pad,B[1]+f1*2.3+f*.95);c.textAlign='left';
  // Bolota descendo a rampa
  if(b3){const t=fmt==='story'?.6:.74,P=bez(A,B,c1,c2,t),P2=bez(A,B,c1,c2,t+.02),an=Math.atan2(P2[1]-P[1],P2[0]-P[0]),bh=Math.round(150*s+20),bw=b3.width*bh/b3.height;c.save();c.translate(P[0],P[1]);c.rotate(an*.8);c.shadowColor='rgba(0,0,0,.45)';c.shadowBlur=24;c.shadowOffsetY=10;c.drawImage(b3,-bw/2,-bh*.96,bw,bh);c.restore()}}
 else{const f1=Math.round(24*s+4),f3=Math.round(104*s+10);c.textAlign='left';c.fillStyle='rgba(251,244,234,.62)';c.font=`500 ${f1}px ${SANS}`;c.fillText('preço de hoje',x+pad,y+pad+f1);
  let f=f3;c.fillStyle=CR;c.font=`400 ${f}px ${SERIF}`;while(c.measureText('R$ '+p.price).width>w*.62&&f>30){f-=3;c.font=`400 ${f}px ${SERIF}`}c.fillText('R$ '+p.price,x+pad,y+pad+f1*1.4+f*.95);
  if(o&&ol>pr){c.fillStyle='rgba(251,244,234,.55)';c.font=`500 ${f1}px ${SANS}`;const t='era R$ '+fbrl(ol),tw=c.measureText(t).width,ty=y+pad+f1*2.6+f;c.fillText(t,x+pad,ty);c.fillRect(x+pad,ty-f1*.33,tw,2.5);c.fillStyle='#f0a868';c.font=`700 ${f1}px ${SANS}`;c.fillText('-'+o+'% no anúncio',x+pad,ty+f1*1.6)}
  if(b3){const bh=Math.round(h*(fmt==='story'?.62:.42)),bw=b3.width*bh/b3.height;c.save();c.shadowColor='rgba(0,0,0,.45)';c.shadowBlur=24;c.shadowOffsetY=10;c.drawImage(b3,x+w-pad*.6-bw,y+h-bh-pad*.5,bw,bh);c.restore()}}
 const [ny,nf,nm]=L.nm;nname(c,p.name,60,ny,W-120,nf,nm,CR);
 const [fx,fy,qs]=L.ft;nfoot(c,p,fx,fy,W-2*fx,qs,1);grain(c,W,H)}

/* 2. REMARCAÇÃO: etiqueta velha riscada, etiqueta nova por cima */
function lbl(c,x,y,w,h,rot,fill,cb){c.save();c.translate(x+w/2,y+h/2);c.rotate(rot);c.shadowColor='rgba(60,40,20,.28)';c.shadowBlur=22;c.shadowOffsetY=10;
 const z=h/9,n=9;c.beginPath();c.moveTo(-w/2,-h/2);c.lineTo(w/2,-h/2);for(let i=0;i<n;i++){c.lineTo(w/2-z*.9,-h/2+(i+.5)*h/n);c.lineTo(w/2,-h/2+(i+1)*h/n)}c.lineTo(-w/2,h/2);for(let i=n;i>0;i--){c.lineTo(-w/2+z*.9,-h/2+(i-.5)*h/n);c.lineTo(-w/2,-h/2+(i-1)*h/n)}c.closePath();c.fillStyle=fill;c.fill();c.shadowColor='transparent';cb(c,-w/2,-h/2,w,h);c.restore()}
function marker(c,x0,y0,x1,y1,wd,col){c.save();c.strokeStyle=col;c.lineCap='round';c.lineWidth=wd;c.globalAlpha=.9;c.beginPath();c.moveTo(x0,y0);const n=6;for(let i=1;i<=n;i++){const t=i/n;c.lineTo(x0+(x1-x0)*t,y0+(y1-y0)*t+(i%2?-1:1)*wd*.35)}c.stroke();c.restore()}
const RML={story:{hd:112,hf:24,card:[60,180,960,720],O:[250,960,560,200,-.05],N:[330,1172,650,260,.035],S:[915,985,105],B:[60,1190,260],N2:[330,1010,650,260,.03],O2:[380,1310,470,150,-.04],nm:[1545,50,2],ft:[60,1688,232]},
 feed:{hd:84,hf:20,card:[60,130,960,460],O:[60,626,500,180,-.05],N:[330,780,620,215,.035],S:[905,663,92],B:[70,828,170],N2:[300,622,640,235,.03],O2:[360,874,440,120,-.04],nm:[1050,40,1],ft:[60,1100,200]},
 quad:{hd:70,hf:18,card:[60,110,470,560],O:[560,132,440,170,-.05],N:[560,318,460,200,.035],S:[920,600,84],B:[585,520,150],N2:[560,150,460,210,.03],O2:[580,400,420,130,-.04],nm:[730,36,2],ft:[60,850,180]}};
function remarcacao(c,W,H,fmt,p,o,im,b3,ic){const L=RML[fmt]||RML.story,q=qd(p),INK='#221f1b',OR='#e4572e',pr=nv(p.price),ol=nv(p.old);
 const g=c.createLinearGradient(0,0,W,H);g.addColorStop(0,'#e3cfae');g.addColorStop(1,'#cfb187');c.fillStyle=g;c.fillRect(0,0,W,H);
 let sd=3;c.save();c.globalAlpha=.08;c.strokeStyle='#5b3d1c';for(let i=0;i<900;i++){sd=(sd*16807)%2147483647;const x=sd%W;sd=(sd*16807)%2147483647;const y=sd%H;sd=(sd*16807)%2147483647;c.lineWidth=1+sd%2;c.beginPath();c.moveTo(x,y);c.lineTo(x+8+sd%26,y+(sd%7-3));c.stroke()}c.restore();
 hdrD(c,W,L.hd,L.hf,'CARVALHOZ CHOICE',q?'PREÇO NOVO':'ACHADO Nº '+p.id,'rgba(34,31,27,.7)');c.fillStyle='rgba(34,31,27,.25)';c.fillRect(60,L.hd+L.hf*.8,W-120,2);
 const [cx,cy,cw,chh]=L.card;ncard(c,im,cx,cy+L.hf*1.2,cw,chh-L.hf*1.2,30,.22);
 const txt=(c2,t,v,d,w,h,col,big)=>{c2.textBaseline='alphabetic';c2.fillStyle=col;const f=h*.12;c2.font=`500 ${f}px ${MONO}`;spaced(c2,t,h*.24,h*.27,f*.16);
  let F=h*(big?.4:.36);c2.font=`500 ${F}px ${MONO}`;while(c2.measureText(v).width>w-h*.55&&F>20){F-=2;c2.font=`500 ${F}px ${MONO}`}c2.fillText(v,h*.22,h*.3+F*1.02);const vw=c2.measureText(v).width;if(d){c2.font=`500 ${f}px ${MONO}`;c2.globalAlpha=.72;spaced(c2,d,h*.24,h*.88,f*.12);c2.globalAlpha=1}return [vw,h*.3+F*1.02-F*.33]};
 const nova=(t,v)=>(c2,x,y,w,h)=>{c2.save();c2.translate(x,y);txt(c2,t,v,'',w,h,'#fff7ec',1);const z=h*.2;if(ic)c2.drawImage(ic,w-h*.24-z,h*.7,z,z);c2.fillStyle='#fff7ec';c2.font=`500 ${h*.075}px ${MONO}`;c2.textAlign='right';c2.fillText('CONFERIDO PELO BOLOTA',w-h*.24-z-h*.05,h*.7+z*.66);c2.textAlign='left';c2.restore()};
 const L5=(a,fill,cb)=>lbl(c,a[0],a[1],a[2],a[3],a[4],fill,cb);
 if(q){L5(L.O,'#fbf7ea',(c2,x,y,w,h)=>{c2.save();c2.translate(x,y);const [vw,my]=txt(c2,'ÚLTIMO PREÇO REGISTRADO',RS2(q.de),q.d?'VISTO EM '+q.d:'',w,h,INK,0);marker(c2,h*.16,my+h*.04,h*.26+vw,my-h*.04,h*.055,OR);c2.restore()});
  L5(L.N,OR,nova('AGORA',RS2(q.por)));
  const [sx,sy,r]=L.S;c.save();c.translate(sx,sy);c.rotate(-.12);c.shadowColor='rgba(0,0,0,.3)';c.shadowBlur=20;c.shadowOffsetY=8;c.beginPath();c.arc(0,0,r,0,7);c.fillStyle=INK;c.fill();c.shadowColor='transparent';c.strokeStyle='rgba(251,244,234,.5)';c.lineWidth=2;c.beginPath();c.arc(0,0,r*.86,0,7);c.stroke();
  c.fillStyle='#fbf4ea';c.textAlign='center';c.font=`500 ${r*.2}px ${MONO}`;c.fillText('CAIU',0,-r*.28);c.font=`400 ${r*.72}px ${SERIF}`;c.fillText(q.z+'%',0,r*.42);c.restore();c.textAlign='left'}
 else{L5(L.N2,OR,nova('PREÇO DE HOJE',RS2(pr)));
  if(o&&ol>pr)L5(L.O2,'#fbf7ea',(c2,x,y,w,h)=>{c2.save();c2.translate(x,y);c2.fillStyle=INK;c2.font=`500 ${h*.15}px ${MONO}`;spaced(c2,'NO ANÚNCIO',h*.24,h*.36,2);let F=h*.3;c2.font=`500 ${F}px ${MONO}`;const t='-'+o+'%  era '+fbrl(ol);while(c2.measureText(t).width>w-h*.5&&F>14){F-=1;c2.font=`500 ${F}px ${MONO}`}c2.fillText(t,h*.22,h*.76);c2.restore()})}
 if(b3){const [bx,by,bh]=L.B,bw=b3.width*bh/b3.height;c.save();c.shadowColor='rgba(60,40,20,.35)';c.shadowBlur=24;c.shadowOffsetY=12;c.drawImage(b3,bx,by,bw,bh);c.restore()}
 const [ny,nf,nm]=L.nm;nname(c,p.name,60,ny,fmt==='quad'?470:W-120,nf,nm,INK);
 const [fx,fy,qs]=L.ft;nfoot(c,p,fx,fy,W-2*fx,qs,0);grain(c,W,H)}

/* 3. PAINEL: letreiro de aeroporto, o preço vira as plaquinhas */
function flaps(c,t,x,y,mw,th,hi){const n=t.length,gap=Math.max(3,th*.08);let tw=Math.min(th*.72,(mw-gap*(n-1))/n);for(let i=0;i<n;i++){const ch=t[i],cx=x+i*(tw+gap);
  if(ch!==' '){const g=c.createLinearGradient(0,y,0,y+th);g.addColorStop(0,'#302a25');g.addColorStop(.5,'#24201c');g.addColorStop(.5,'#1a1714');g.addColorStop(1,'#231f1b');rr(c,cx,y,tw,th,tw*.12);c.fillStyle=g;c.fill();
   c.fillStyle=hi?'#f4b14a':'#f4ead8';c.font=`500 ${th*.66}px ${MONO}`;c.textAlign='center';c.textBaseline='middle';c.fillText(ch,cx+tw/2,y+th*.53);c.textBaseline='alphabetic';c.textAlign='left';c.fillStyle='rgba(0,0,0,.65)';c.fillRect(cx,y+th/2-1,tw,2)}}return x+n*(tw+gap)-gap}
const PNL={story:{hd:96,card:[140,150,660,620],bo:[60,820,960,720],nm:[1610,48,2,60,960],ft:[60,1690,230],b:[810,600,230]},
 feed:{hd:72,card:[60,110,430,430],bo:[60,590,960,470],nm:[200,46,4,530,490],ft:[60,1100,200],b:[860,450,150]},
 quad:{hd:60,card:[60,96,400,400],bo:[60,530,960,320],nm:[170,38,4,500,520],ft:[60,880,170],b:[880,402,136]}};
function painel(c,W,H,fmt,p,o,im,b3){const L=PNL[fmt]||PNL.story,q=qd(p),pr=nv(p.price),ol=nv(p.old),CR='#f4ead8';
 c.fillStyle='#0d0b09';c.fillRect(0,0,W,H);const gl=c.createRadialGradient(W/2,H*.15,40,W/2,H*.15,H*.9);gl.addColorStop(0,'rgba(244,177,74,.16)');gl.addColorStop(1,'rgba(244,177,74,0)');c.fillStyle=gl;c.fillRect(0,0,W,H);
 hdrD(c,W,L.hd,fmt==='quad'?18:21,'PAINEL DE PREÇOS','CARVALHOZ CHOICE','rgba(244,177,74,.85)');
 const [cx,cy,cw,chh]=L.card;ncard(c,im,cx,cy,cw,chh,30,.6);
 const [x,y,w,h]=L.bo;c.save();c.shadowColor='rgba(0,0,0,.6)';c.shadowBlur=40;c.shadowOffsetY=16;rr(c,x,y,w,h,26);c.fillStyle='#14110f';c.fill();c.restore();c.strokeStyle='rgba(244,234,216,.10)';c.lineWidth=2;rr(c,x,y,w,h,26);c.stroke();
 for(const [a,b] of [[x+18,y+18],[x+w-18,y+18],[x+18,y+h-18],[x+w-18,y+h-18]]){c.beginPath();c.arc(a,b,5,0,7);c.fillStyle='#3a332c';c.fill()}
 const rows=q?[['ÚLTIMO PREÇO REGISTRADO'+(q.d?' · '+q.d:''),RS2(q.de),0],['AGORA',RS2(q.por),1],['CAIU',q.z+'%',1]]:[['PREÇO DE HOJE',RS2(pr),1],o&&ol>pr?['DESCONTO NO ANÚNCIO','-'+o+'%',0]:['CONFERIDO EM',(p.date||''),0],['ONDE','MERCADO LIVRE',0]];
 const pad=Math.max(34,w*.05),rh=(h-pad*2)/rows.length,inl=rh<130,lf=inl?19:Math.max(17,Math.min(24,w*.026));
 rows.forEach(([lb,v,hi],i)=>{const ry=y+pad+i*rh;c.fillStyle='rgba(244,177,74,.85)';c.font=`500 ${lf}px ${MONO}`;c.textAlign='left';
  if(inl){const lw=w*.3,ls=(()=>{c.font=`500 ${lf}px ${MONO}`;const o=[];for(const part of lb.split(' · '))o.push(...tlines(c,part,(lw-24)/1.2,2));return o})(),th=Math.min(rh*.74,(w-2*pad-lw)/Math.max(v.length,6)/.8,110);ls.forEach((t,k)=>spaced(c,t,x+pad,ry+rh/2+lf*.35+(k-(ls.length-1)/2)*lf*1.4,lf*.12));flaps(c,v,x+pad+lw,ry+(rh-th)/2,w-2*pad-lw,th,hi)}
  else{spaced(c,lb,x+pad,ry+lf,lf*.14);const th=Math.min(rh-lf*2.5,(w-2*pad)/Math.max(v.length,6)/.8,110);flaps(c,v,x+pad,ry+lf*1.9,w-2*pad,th,hi)}});
 if(b3){const [bx,by,bh]=L.b,bw=b3.width*bh/b3.height;c.save();c.shadowColor='rgba(0,0,0,.55)';c.shadowBlur=26;c.shadowOffsetY=12;c.drawImage(b3,bx,by,bw,bh);c.restore()}
 const [ny,nf,nm,nx,nw]=L.nm;nname(c,p.name,nx,ny,nw,nf,nm,CR);
 const [fx,fy,qs]=L.ft;nfoot(c,p,fx,fy,W-2*fx,qs,1);grain(c,W,H)}
/* KIT DE RAUL: verde-dólar, cordão de ouro e o 7 de notas */
const RAL={story:{hd:96,hf:21,tp:[200,30],tt:[330,150],sv:[600,150,440],card:[120,420,840,780],st:[150,450,96],nm:[1300,50,2,120,840],pr:[1500,150],cu:1592,ft:[60,1664,214]},
 feed:{hd:76,hf:19,tp:[150,24],tt:[250,108],sv:[330,96,330],card:[60,300,500,640],st:[84,322,76],nm:[372,42,3,600,420],pr:[700,104],cu:[0],ft:[60,1084,200]},
 quad:{hd:64,hf:17,tp:[126,21],tt:[210,88],sv:[300,70,280],card:[60,256,460,520],st:[80,276,66],nm:[320,36,2,556,464],pr:[548,90],cu:[0],ft:[60,836,180]}};
function rchain(c,x0,y0,x1,y1,sag,r){const n=Math.max(8,Math.round(Math.hypot(x1-x0,y1-y0)/(r*1.55))),mx=(x0+x1)/2,my=(y0+y1)/2+sag;
 const pt=t=>{const u=1-t;return [u*u*x0+2*u*t*mx+t*t*x1,u*u*y0+2*u*t*my+t*t*y1]};
 for(let i=0;i<=n;i++){const t=i/n,[x,y]=pt(t),[xa,ya]=pt(Math.min(1,t+.01)),a=Math.atan2(ya-y,xa-x);c.save();c.translate(x,y);c.rotate(a+(i%2?Math.PI/2:0));
  const g=c.createLinearGradient(-r,-r,r,r);g.addColorStop(0,'#fff1b8');g.addColorStop(.45,'#e2b34a');g.addColorStop(1,'#7a5214');
  c.shadowColor='rgba(0,0,0,.45)';c.shadowBlur=r*.6;c.shadowOffsetY=r*.25;c.beginPath();c.ellipse(0,0,r,r*.62,0,0,7);c.ellipse(0,0,r*.55,r*.24,0,0,7,true);c.fillStyle=g;c.fill('evenodd');c.restore()}}
const st0=f=>f==='story'?26:f==='feed'?20:18;
function raul(c,W,H,fmt,p,o,im,sv){const L=RAL[fmt]||RAL.story,CR='#f6efd9',GD='#e8c25c',pr=nv(p.price),ol=nv(p.old),cl=p.raul==='acucarado'?'AÇUCARADO':'CLÁSSICO';
 const g=c.createLinearGradient(0,0,0,H);g.addColorStop(0,'#03120b');g.addColorStop(.5,'#0a2d1d');g.addColorStop(1,'#124a30');c.fillStyle=g;c.fillRect(0,0,W,H);
 // linhas de nota de dólar
 c.save();c.strokeStyle='rgba(232,194,92,.07)';c.lineWidth=1.6;for(let k=0;k<26;k++){c.beginPath();for(let x=0;x<=W;x+=12){const y=H*.12+k*(H/24)+Math.sin(x/70+k*.7)*14;x?c.lineTo(x,y):c.moveTo(x,y)}c.stroke()}c.restore();
 const gl=c.createRadialGradient(W*.7,L.card[1]+L.card[3]*.3,30,W*.7,L.card[1]+L.card[3]*.3,W*.9);gl.addColorStop(0,'rgba(120,230,160,.16)');gl.addColorStop(1,'rgba(120,230,160,0)');c.fillStyle=gl;c.fillRect(0,0,W,H);grain(c,W,H);
 c.save();c.strokeStyle='rgba(232,194,92,.38)';c.lineWidth=2;rr(c,26,26,W-52,H-52,26);c.stroke();c.strokeStyle='rgba(232,194,92,.18)';rr(c,38,38,W-76,H-76,20);c.stroke();c.restore();
 hdrD(c,W,L.hd,L.hf,'CARVALHOZ CHOICE','KIT DE RAUL · '+cl,'rgba(232,194,92,.8)');
 // título
 c.textAlign='left';c.fillStyle=GD;c.font=`500 ${L.tp[1]}px ${MONO}`;spaced(c,'TROPA DOS RAULS',60,L.tp[0],L.tp[1]*.28);
 c.font=`400 ${L.tt[1]}px ${SERIF}`;c.fillStyle=CR;const t1='kit de ',w1=c.measureText(t1).width;c.fillText(t1,56,L.tt[0]);c.fillStyle=GD;c.font=`italic 400 ${L.tt[1]}px ${SERIF}`;c.fillText('raul',56+w1,L.tt[0]);
 // o 7 de notas atrás do card
 if(sv){const [sx,sy,sh]=L.sv,sw=sv.width*sh/sv.height;c.save();c.shadowColor='rgba(0,0,0,.5)';c.shadowBlur=40;c.shadowOffsetY=18;c.drawImage(sv,sx,sy,sw,sh);c.restore()}
 const [cx,cy,cw,ch]=L.card;ncard(c,im,cx,cy,cw,ch,fmt==='story'?48:38,.55);
 c.save();c.strokeStyle=GD;c.lineWidth=3;rr(c,cx,cy,cw,ch,fmt==='story'?48:38);c.stroke();c.restore();
 rchain(c,cx-20,cy+ch*.10,cx+cw+20,cy+ch*.10,ch*.16,fmt==='story'?15:11);
 {const of=/loja oficial/i.test(p.desc||''),tt=of?'ORIGINAL · LOJA OFICIAL':'ORIGINAL',f=st0(fmt);c.font=`700 ${f}px ${SANS}`;const tw=spacedW(c,tt,f*.18),bw=tw+f*1.6,bh=f*2.1,bx=cx+cw-bw-f*.9,by=cy+ch-bh-f*.9;c.save();c.shadowColor='rgba(0,0,0,.35)';c.shadowBlur=16;c.shadowOffsetY=6;rr(c,bx,by,bw,bh,bh/2);c.fillStyle='#0a2d1d';c.fill();c.restore();c.strokeStyle=GD;c.lineWidth=2.5;rr(c,bx,by,bw,bh,bh/2);c.stroke();c.fillStyle=GD;c.textAlign='left';spaced(c,tt,bx+f*.8,by+bh*.66,f*.18)}
 if(o){const [ox,oy,orr]=L.st;c.save();c.shadowColor='rgba(0,0,0,.4)';c.shadowBlur=20;c.shadowOffsetY=8;c.beginPath();c.arc(ox+orr*.2,oy+ch*.2+orr,orr,0,7);const sg=c.createLinearGradient(0,oy,0,oy+orr*2);sg.addColorStop(0,'#f8dd8a');sg.addColorStop(1,'#c3912c');c.fillStyle=sg;c.fill();c.restore();
  c.fillStyle='#0a2d1d';c.textAlign='center';c.font=`700 ${Math.round(orr*.62)}px ${SANS}`;c.fillText('-'+o+'%',ox+orr*.2,oy+ch*.2+orr*1.2);c.textAlign='left'}
 // nome e preço
 const st=fmt==='story',[ny,nf,nmax,nx,nw]=L.nm,tx=st?120:nx;nname(c,p.name,tx,ny,st?840:nw,nf,nmax,CR,'left');
 const [py,pf]=L.pr,pt='R$ '+p.price,fs=vfit(c,pt,z=>`400 ${z}px ${SERIF}`,pf,(st?840:nw));const pg=c.createLinearGradient(0,py-fs,0,py);pg.addColorStop(0,'#fff1b8');pg.addColorStop(.6,GD);pg.addColorStop(1,'#a8771f');c.fillStyle=pg;c.fillText(pt,tx,py);
 let ey=py+fs*.42;if(ol>pr){c.font=`500 ${Math.round(fs*.22)}px ${SANS}`;c.fillStyle='rgba(246,239,217,.6)';const t='era R$ '+fbrl(ol),tw=c.measureText(t).width;c.fillText(t,tx,ey);c.fillRect(tx,ey-fs*.075,tw,2.5);ey+=fs*.36}
 if(p.cupom&&p.cupom.pc){c.font=`700 ${Math.round(fs*.22)}px ${SANS}`;c.fillStyle='#8be0a8';c.fillText('com cupom R$ '+p.cupom.pc,tx,ey)}
 const [fx,fy,qs]=L.ft;nfoot(c,p,fx,fy,W-2*fx,qs,true)}
async function make(p,fmt,H,style){await Promise.all([fonts(),qrLib()]);const [W,Hh]=FMT[fmt]||FMT.story;const cv=document.createElement('canvas');cv.width=W;cv.height=Hh;const c=cv.getContext('2d');
 c.fillStyle=C.paper;c.fillRect(0,0,W,Hh);grain(c,W,Hh);
 let im=await load(H.MLI.test(p.img)?[H.src(p.img),H.MLU(p.img)]:[H.src(p.img)]);if(!im)im=await load(['img/bolota.png']);const bol=await load(['img/bolota.png']);
 const o=H.off(p),pitch=p.pitch?H.sc(p.pitch):'',link=p.url;
 if(style==='esc'||style==='rem'||style==='pai'){const b3=await load(['img/bolota-3d.png']),ic=await load(['img/icone.png']);const pp=Object.assign({},p,{_pitch:pitch});if(style==='esc')escorregador(c,W,Hh,fmt,pp,o,im,b3);else if(style==='rem')remarcacao(c,W,Hh,fmt,pp,o,im,b3,ic);else painel(c,W,Hh,fmt,pp,o,im,b3);return new Promise((r,j)=>{try{cv.toBlob(b=>b?r(b):j(new Error('blob')),'image/png')}catch(e){j(e)}})}
 if(!style||style==='vitrine'){const ac=await load(['img/bolota-3d.png']);vitrine(c,W,Hh,fmt,Object.assign({},p,{_pitch:pitch}),o,im,ac);return new Promise((r,j)=>{try{cv.toBlob(b=>b?r(b):j(new Error('blob')),'image/png')}catch(e){j(e)}})}
 if(style==='raul'){const sv=await load(['img/kit-raul-7.webp']);raul(c,W,Hh,fmt,Object.assign({},p,{_pitch:pitch}),o,im,sv);return new Promise((r,j)=>{try{cv.toBlob(b=>b?r(b):j(new Error('blob')),'image/png')}catch(e){j(e)}})}
 if(style==='tela'){const ic=await load(['img/icone.png']);tela(c,W,Hh,fmt,Object.assign({},p,{_pitch:pitch}),o,im,ic);return new Promise((r,j)=>{try{cv.toBlob(b=>b?r(b):j(new Error('blob')),'image/png')}catch(e){j(e)}})}
 if(style!=='etiqueta'){const ic=await load(['img/icone.png']);cupom(c,W,Hh,fmt,Object.assign({},p,{_pitch:pitch}),o,im,ic||bol);return new Promise((r,j)=>{try{cv.toBlob(b=>b?r(b):j(new Error('blob')),'image/png')}catch(e){j(e)}})}
 if(fmt==='story'){header(c,W,112,p,24);photo(c,im,130,196,820,730,-.03);if(o)stamp(c,890,236,108,o);
  c.fillStyle=C.ink;c.font=`400 70px ${SERIF}`;let y=wrap(c,p.name,72,1040,936,76,2);
  y=priceBlock(c,p,o,72,y+40,140,936);quote(c,bol,pitch,72,y+44,936,40,2);
  const th=260,ty=1920-64-th;const t=tag(c,72,ty,936,th,link,210);tagText(c,t.tx,ty,th,t.tw,1)}
 else if(fmt==='feed'){header(c,W,92,p,21);photo(c,im,96,160,520,560,-.035);if(o)stamp(c,556,182,84,o);
  c.fillStyle=C.ink;c.font=`400 50px ${SERIF}`;let y=wrap(c,p.name,676,232,332,56,5);
  priceBlock(c,p,o,676,y+24,92,332);
  const q2=quote(c,bol,pitch,96,770,888,34,2);
  const th=250,ty=1350-56-th;const t=tag(c,72,ty,936,th,link,196);tagText(c,t.tx,ty,th,t.tw,.92)}
 else {header(c,W,84,p,20);photo(c,im,90,146,480,500,-.035);if(o)stamp(c,514,166,78,o);
  c.fillStyle=C.ink;c.font=`400 46px ${SERIF}`;let y=wrap(c,p.name,634,214,374,52,4);
  priceBlock(c,p,o,634,y+20,84,374);
  const th=260,ty=1080-56-th;const t=tag(c,72,ty,936,th,link,200);tagText(c,t.tx,ty,th,t.tw,.92)}
 return new Promise((r,j)=>{try{cv.toBlob(b=>b?r(b):j(new Error('blob')),'image/png')}catch(e){j(e)}})}
window.CCStory={make,FMT,STY:{raul:'Kit de Raul',esc:'Escorregador',rem:'Remarcação',pai:'Painel',vitrine:'Vitrine',tela:'Tela de bloqueio'}};
})();
