const robot=$('robot'),stage=$('stage'),canvas=$('particles'),ctx=canvas.getContext('2d');
let camera=null,voice=false,recognition=null,drag=null,raf=0,stamp=0;
const inDesk=()=>document.body.classList.contains('desk');
const statusLine=s=>$('deskStatus').textContent=s;
const idle='Drag Kaelix to position the projection';
function drawHolo(time){
 const still=opt.still||matchMedia('(prefers-reduced-motion: reduce)').matches;
 if(time-stamp<32&&raf)return;
 stamp=time;
 let d=Math.min(2,devicePixelRatio),w=Math.round(canvas.clientWidth*d),h=Math.round(canvas.clientHeight*d);
 if(!w||!h)return;
 if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
 ctx.setTransform(w/500,0,0,h/400,0,0);ctx.clearRect(0,0,500,400);
 let t=still?0:time/1000;
 const ring=(r,y,col,width=1,a=0,b=Math.PI*2)=>{ctx.beginPath();ctx.ellipse(250,y,r,r*.19,0,a,b);ctx.strokeStyle=col;ctx.lineWidth=width;ctx.stroke()};
 let grad=ctx.createRadialGradient(0,0,0,0,0,160);
 grad.addColorStop(0,'#dcffff');grad.addColorStop(.25,'#56faff9f');grad.addColorStop(.64,'#04a7ff33');grad.addColorStop(1,'#0985ff00');
 ctx.save();ctx.translate(250,348);ctx.scale(1,.28);ctx.fillStyle=grad;ctx.fillRect(-160,-160,320,320);ctx.restore();
 ring(122,349,'#6dceff50');ring(107,348,'#8ccaff8a',1.4);ring(89,348,'#5ff7ff',2);ring(70,348,'#9fffef',2.5);
 for(let i=0;i<4;i++){let a=t*.8+i*Math.PI/2;ring(112,348,'#adfff8',3,a,a+.68);ring(98,348,'#56bdff',2,-a,-a+1)}
 for(let i=0;i<60;i++){let a=i*Math.PI/30-t*.21;ring(127,348,'#5efaff8c',i%5?2:5,a,a+.024)}
 for(let i=0;i<90;i++){
 let u=(i*.618+t*(.09+.04*(i%3)))%1,a=i*2.4+t*(i%2?.45:-.52),r=62+u*120+(i%5)*7;
 let x=250+Math.cos(a)*r,y=348-322*u+Math.sin(a)*r*.18;
 ctx.fillStyle='rgba(135,251,255,'+(.8*Math.sin(Math.PI*u))+')';ctx.fillRect(x,y,i%3+1,i%7===0?6:2)
 }
}
function loop(t){raf=0;if(!document.hidden&&robot.getBoundingClientRect().bottom>0)drawHolo(t);if(!opt.still&&!matchMedia('(prefers-reduced-motion: reduce)').matches)raf=requestAnimationFrame(frame)}
function frame(t){if(t-stamp>32)loop(t);else raf=requestAnimationFrame(frame)}
function redraw(){cancelAnimationFrame(raf);loop(performance.now())}
new ResizeObserver(redraw).observe(robot);redraw();
function deskInfo(){
 $('deskInfo').innerHTML='<span>'+esc($('mode').textContent)+'</span><span>'+(r?money(r.spend)+' · '+r.a.length+' creators':'No plan')+'</span><span>'+(llm?'AI connected':'Local tools')+'</span>'
}
function stopCam(){if(camera)camera.getTracks().forEach(t=>t.stop());camera=null;$('deskVideo').srcObject=null;document.body.classList.remove('camera');$('camera').textContent='Camera';statusLine(idle)}
function desk(enable){
 document.body.classList.remove('zoom');document.body.classList.toggle('desk',enable);
 if(enable){stage.append(robot);deskInfo();statusLine(idle);$('exitDesk').focus()}
 else{stopCam();stopListening();window.speechSynthesis?.cancel();document.querySelector('.hero').append(robot);$('deskBtn').focus()}
 redraw()
}
$('deskBtn').onclick=()=>desk(true);$('exitDesk').onclick=()=>desk(false);
robot.onclick=()=>{if(!inDesk())desk(true)};
$('size').oninput=e=>robot.style.setProperty('--scale',e.target.value/100);
$('center').onclick=()=>{['--x','--y','--scale'].forEach(k=>robot.style.removeProperty(k));$('size').value=100};
robot.onpointerdown=e=>{if(!inDesk())return;let b=robot.getBoundingClientRect();drag=[e.clientX-b.left-b.width/2,e.clientY-b.top-b.height/2];robot.setPointerCapture(e.pointerId)};
robot.onlostpointercapture=robot.onpointercancel=robot.onpointerup=()=>drag=null;
document.addEventListener('pointermove',e=>{
 const b=robot.getBoundingClientRect(),clamp=(x,n,m)=>Math.max(n,Math.min(m,x));
 if(drag&&inDesk()){
 const s=stage.getBoundingClientRect();
 robot.style.setProperty('--x',clamp(100*(e.clientX-drag[0]-s.left)/s.width,12,88)+'%');
 robot.style.setProperty('--y',clamp(100*(e.clientY-drag[1]-s.top)/s.height,20,80)+'%')
 }
 if(opt.still||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
 robot.style.setProperty('--yaw',clamp((e.clientX-b.left-b.width/2)*.035,-14,14)+'deg');
 robot.style.setProperty('--pitch',clamp((b.top+b.height/2-e.clientY)*.025,-8,8)+'deg')
});
$('camera').onclick=async()=>{
 if(camera){stopCam();return}
 if(!navigator.mediaDevices?.getUserMedia){statusLine('Camera unavailable. Use localhost or HTTPS.');return}
 try{
 $('camera').disabled=true;statusLine('Camera stays on this device. Waiting for permission…');
 camera=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false});
 if(!inDesk()){stopCam();return}
 $('deskVideo').srcObject=camera;document.body.classList.add('camera');$('camera').textContent='Stop camera';statusLine('Camera overlay · Drag the base onto your desk');
 camera.getVideoTracks()[0].onended=stopCam
 }catch{stopCam();statusLine('Camera unavailable or blocked. Virtual desk is still active.')}finally{$('camera').disabled=false}
};
function speak(text){
 if(!voice||!window.speechSynthesis)return;
 speechSynthesis.cancel();let u=new SpeechSynthesisUtterance(text.replaceAll('₹',' rupees '));u.lang='en-IN';u.rate=1;
 u.onstart=()=>document.body.classList.add('speaking');u.onend=u.onerror=()=>document.body.classList.remove('speaking');speechSynthesis.speak(u)
}
$('talk').onclick=()=>{
 if(!window.speechSynthesis){say('Voice playback is unavailable in this browser.');return}
 voice=!voice;$('talk').classList.toggle('on',voice);$('talk').setAttribute('aria-pressed',voice);
 if(voice)speak('Hi '+opt.name+'. I am '+opt.bot+'. '+summary());else{speechSynthesis.cancel();document.body.classList.remove('speaking')}
};
function stopListening(){recognition?.abort();recognition=null;$('listen').classList.remove('on')}
$('listen').onclick=()=>{
 if(recognition){stopListening();return}
 let SR=window.SpeechRecognition||window.webkitSpeechRecognition;
 if(!SR){say('Speech input is unavailable. Type your request below.');return}
 if(!confirm('Your browser may send audio to its speech recognition service. Record one question? Review the transcript before sending.'))return;
 window.speechSynthesis?.cancel();
 let rec=recognition=new SR();rec.lang='en-IN';rec.maxAlternatives=1;
 rec.onresult=e=>{$('cmd').value=e.results[0][0].transcript.slice(0,550);$('cmd').focus()};
 rec.onend=()=>{recognition=null;$('listen').classList.remove('on')};
 rec.onerror=e=>{if(e.error!=='aborted')say('Voice input unavailable. Check browser permissions or type instead.')};
 try{rec.start();$('listen').classList.add('on')}catch{stopListening()}
};
window.addEventListener('pagehide',()=>{stopCam();stopListening();window.speechSynthesis?.cancel()});
document.addEventListener('visibilitychange',()=>{if(document.hidden){stopCam();stopListening();window.speechSynthesis?.cancel()}else redraw()});
