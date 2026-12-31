/* AI Wrapped. The QR contains the public guide address only. No network requests. */
(() => {
  const url='https://rikka314.github.io/ai-wrapped/ai/';
  const repo='https://github.com/rikka314/ai-wrapped';
  const qr=["00000000000000000000000000000000000000000", "00000000000000000000000000000000000000000", "00000000000000000000000000000000000000000", "00000000000000000000000000000000000000000", "00001111111010100011000111111011111110000", "00001000001000110001101001100010000010000", "00001011101000010010000001001010111010000", "00001011101000111000101100001010111010000", "00001011101011110011000011010010111010000", "00001000001010010010100100000010000010000", "00001111111010101010101010101011111110000", "00000000000000001011000111100000000000000", "00000111111101001001110100001001100010000", "00000101100100110101111110110011011010000", "00000000101001000000010000100100101100000", "00000111110111100010011011111110111100000", "00001101111011111100000010111100110010000", "00000010000011001110101001010110010110000", "00001110011110111100001011001110010100000", "00001100100100101110100001101110101000000", "00001111011010110001100010001101100010000", "00001100000010011101100111110111011010000", "00001010101101000100110011000001101100000", "00000000010000001011011001111011111010000", "00001011011111011000000100110101110110000", "00001011010000000111111011010011010010000", "00001001101010110101000101101000010100000", "00001000100011001100111111001011111100000", "00001011001101110110010100001111100010000", "00000000000010001011011110001000101010000", "00001111111011010101100011011010101000000", "00001000001010101001001111111000111010000", "00001011101010100101011000001111110000000", "00001011101011010010001000011100101010000", "00001011101011100000010010100011011000000", "00001000001010100110110111010000111000000", "00001111111000110001011100111101000100000", "00000000000000000000000000000000000000000", "00000000000000000000000000000000000000000", "00000000000000000000000000000000000000000", "00000000000000000000000000000000000000000"];
  const compact=(v,max,fallback)=>{
    const s=String(v||'').replace(/[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]/g,' ').trim();
    return !s || /@|https?:|www\.|\d{7}|sk-|[A-Za-z0-9]{23}|(?:[A-Z]:[\\/]|\/Users\/)/i.test(s)?fallback:Array.from(s).slice(0,max).join('');
  };
  function draw(canvas,model={}){
    const year=/^(19|20|21)\d\d$/.test(String(model.year))?String(model.year):String(new Date().getFullYear());
    const badge=compact(model.badge,14,'下一站，轮到你。');
    const share=compact(model.share,32,'把这一年的对话，折成一架纸飞机。');
    canvas.width=1080;canvas.height=1920;
    const c=canvas.getContext('2d'),navy='#092343',ink='#101e40',red='#d83719',cream='#fff9e9',sans='"Avenir Next","PingFang SC","Microsoft YaHei",sans-serif',serif='"Songti SC","Source Han Serif SC","Noto Serif CJK SC","SimSun",serif';
    function fill(color){c.fillStyle=color}
    function box(x,y,w,h,color){fill(color);c.fillRect(x,y,w,h)}
    function poly(points,color){fill(color);c.beginPath();for(const [x,y] of points)c.lineTo(x,y);c.closePath();c.fill()}
    function path(desc,color,width=2,dash=[]){c.strokeStyle=color;c.lineWidth=width;c.setLineDash(dash);c.stroke(new Path2D(desc));c.setLineDash([])}
    function text(t,x,y,size,font,max=934,color=navy,weight='700'){
      let v=size;
      do c.font=weight+' '+v--+'px '+font;while(c.measureText(t).width>max&&v>16);
      fill(color); c.fillText(t,x,y,max)
    }
    function star(x,y,r,color){poly([[x,y-r],[x+r*.18,y-r*.17],[x+r*.77,y],[x+r*.18,y+r*.17],[x,y+r],[x-r*.18,y+r*.17],[x-r*.77,y],[x-r*.18,y-r*.17]],color)}
    let seed=52315;
    function rnd(){seed=(1664525*seed+1013904223)>>>0;return seed/4294967296}
    const bg=c.createLinearGradient(0,0,0,1340);bg.addColorStop(0,'#f5f1e0');bg.addColorStop(.45,'#fff5e5');bg.addColorStop(1,'#ffd096');box(0,0,1080,1920,bg);
    poly([[73,96],[134,75],[112,129],[101,108],[118,92],[94,105]],navy);
    text('AI WRAPPED',152,117,40,sans,410,navy,'900');
    text('ANNUAL  /  '+year,717,115,31,sans,290);
    path('M75 165 H1005',navy,2);
    text(year,72,365,197,'Georgia,serif',834,red,'italic bold');
    text('我的 AI 年报',666,351,49,sans,340);
    text(badge,65,524,126,serif,943,navy,'900');
    text(share,77,615,45,sans,932,navy,'600');
    const sun=c.createLinearGradient(500,760,590,1310);
    sun.addColorStop(0,'#fd3619');sun.addColorStop(1,'#ff9252');
    c.beginPath();c.arc(610,1070,302,0,2*Math.PI);fill(sun);c.fill();
    c.save();c.clip();for(let i=0;i<20;i++)box(285,1040+13*i,640,1+i/7,'#ffe0bb88');c.restore();
    path('M-16 1130 C346 1123 223 812 137 951 C51 1090 511 1125 852 786',navy,3,[12,13]);
    path('M240 869 Q580 536 1078 800','#1a345567',2);
    star(188,781,36,navy);star(317,1037,20,navy);star(533,973,30,cream);star(982,938,27,navy);
    c.save();c.translate(649,712);c.rotate(-.14);c.scale(1.17,1.17);
    poly([[4,43],[312,8],[119,154],[87,86]],ink);
    poly([[4,43],[312,8],[87,86]],'#fff');
    poly([[87,86],[312,8],[107,99],[119,154]],'#8aa4d5');poly([[107,99],[312,8],[194,149]],'#dbe6f8');
    path('M74 63L110 56M85 69L119 61',red,3.5);c.restore();
    const ridges=[
      ['#adbfd8',[[0,1073],[118,1110],[298,1083],[399,1120],[559,1010],[650,1072],[710,1039],[937,1135],[1080,1024]]],
      ['#668fca',[[0,1190],[174,1090],[369,1190],[492,1110],[598,1147],[721,1080],[842,1132],[1010,1030],[1080,1051]]],
      ['#2559af',[[0,1105],[290,1198],[451,1254],[636,1154],[729,1184],[867,1110],[925,1122],[1080,1066]]],
      ['#133d90',[[0,1184],[197,1132],[331,1210],[432,1277],[697,1234],[823,1190],[1080,1115]]],
      [navy,[[0,1170],[208,1250],[354,1296],[509,1256],[671,1267],[810,1222],[913,1257],[1080,1189]]]
    ];
    for(const [color,r] of ridges){
      const pts=[];
      for(let x=0,i=0;x<=1080;x+=3){
        if(x>r[i+1][0])i++;
        const [a,b]=r[i],[h,k]=r[i+1];
        const y=b+(k-b)*(x-a)/(h-a)+4*(rnd()-.5)+3*Math.sin(x*.06)+1.7*Math.sin(x*.16);
        pts.push([x,y]);
        if(color===navy&&rnd()<.6&&(x<260||x>899)){let f=7+34*rnd();poly([[x-6,y+8],[x,y-f],[x+6,y+8]],color)}
      }
      poly([...pts,[1080,1460],[0,1460]],color);
      if(color==='#adbfd8')poly([[477,1071],[559,1010],[634,1064],[590,1053],[592,1069],[558,1035],[530,1076],[533,1042]],cream)
    }
    text('AIR MAIL',74,1388,31,sans,320,cream,'800');text('01   /   01',841,1388,33,sans,167,cream);
    for(let i=0;i<116000;i++){const x=rnd()*1080,y=rnd()*1440;box(x,y,1.3,1.3,rnd()>.5?'#0823450d':'#fffbed16')}
    box(0,1440,1080,480,cream);
    for(let x=0;x<1100;x+=30)box(x,1439,15,3,'#8195b0');
    text('把这张图发给你的 AI',68,1536,52,sans,655,navy,'800');
    text('说「也给我做一份」',65,1606,54,serif,665,red,'900');
    text('用我的对话与记忆，生成我的年度回顾。',70,1667,33,sans,647,navy,'500');
    text('附上年度称号、趣味竞猜和分享卡。',70,1717,33,sans,647,navy,'500');
    text('https://rikka314.github.io/ai-wrapped/ai/',70,1781,33,sans,662,navy,'600');
    const step=Math.floor(291/qr.length);
    const left=Math.round(878-(step*qr.length/2)),top=Math.round(1647-(step*qr.length/2));
    box(left,top,step*qr.length,step*qr.length,'#fff');
    qr.forEach((row,y)=>Array.from(row).forEach((v,x)=>{if(v==='1')box(left+x*step,top+y*step,step,step,'#071e3c')}));
    path('M72 1824H1008',navy,2);
    text('GITHUB    /    rikka314/ai-wrapped',70,1883,29,sans,730);
    text('↗',957,1885,44,sans,64);
    return canvas
  }
  window.WrappedShare=Object.freeze({draw,url,repo})
})();
