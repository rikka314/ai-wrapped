/* AI Wrapped. The QR contains the public homepage address only. No network requests. */
(() => {
  const url='https://rikka314.github.io/ai-wrapped/';
  const repo='https://github.com/rikka314/ai-wrapped';
  const qr=["00000000000000000000000000000000000000000", "00000000000000000000000000000000000000000", "00000000000000000000000000000000000000000", "00000000000000000000000000000000000000000", "00001111111001110010110000111011111110000", "00001000001000001011010110100010000010000", "00001011101011010010100001110010111010000", "00001011101000100010111110110010111010000", "00001011101011011100101110010010111010000", "00001000001011100010000101000010000010000", "00001111111010101010101010101011111110000", "00000000000001111010011001011000000000000", "00000100101010001000110111001101101000000", "00001011000110110101101001110100011100000", "00001111111100101110110000011100010100000", "00001001010010100000011011000110000100000", "00000111111010101111001110011011110100000", "00000000010110110000110100010001010000000", "00001001111111000111111101110110101100000", "00001011000111101011011111010110010000000", "00000001111110001010010001001010100100000", "00001010110001111000101001110000011100000", "00001010101011011101110010011001010100000", "00001101100101011011001000100011000010000", "00001001101111110010110000110010110000000", "00001000100111000100001110010100010100000", "00000010101100011101101011010000101100000", "00000001110101110011010001110011000010000", "00001100101100001100110111001111100010000", "00000000000010011001100000001000101100000", "00001111111001000011001011101010110000000", "00001000001001001001010111001000100010000", "00001011101011110001011110001111110110000", "00001011101001100001001101111011101100000", "00001011101000010010110100011011100000000", "00001000001011111110111111101000000000000", "00001111111000001111101011111010000010000", "00000000000000000000000000000000000000000", "00000000000000000000000000000000000000000", "00000000000000000000000000000000000000000", "00000000000000000000000000000000000000000"];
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
    c.save();
    c.textAlign='center';
    text(url,540,1385,54,sans,944,cream,'600');
    c.restore();
    for(let i=0;i<116000;i++){const x=rnd()*1080,y=rnd()*1440;box(x,y,1.3,1.3,rnd()>.5?'#0823450d':'#fffbed16')}
    box(0,1440,1080,480,cream);
    for(let x=0;x<1100;x+=30)box(x,1439,15,3,'#8195b0');
    text('微信扫一扫',70,1601,54,sans,560,red,'800');
    text('制作你的 AI 年报',66,1714,71,serif,518,navy,'900');
    path('M71 1778H583',navy,2);
    text('GITHUB    /    rikka314/ai-wrapped',70,1846,31,sans,535,navy,'600');
    const step=Math.floor(410/qr.length);
    const left=Math.round(830-(step*qr.length/2)),top=Math.round(1680-(step*qr.length/2));
    box(left,top,step*qr.length,step*qr.length,'#fff');
    qr.forEach((row,y)=>Array.from(row).forEach((v,x)=>{if(v==='1')box(left+x*step,top+y*step,step,step,'#071e3c')}));
    return canvas
  }
  window.WrappedShare=Object.freeze({draw,url,repo})
})();
