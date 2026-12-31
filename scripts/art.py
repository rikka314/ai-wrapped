"""Original inline vector artwork for the paper-flight edition. No third-party assets."""
import math, random

def svg(viewbox, body, cls='', extra=''):
    return f'<svg aria-hidden="true" focusable="false" class="{cls}" viewBox="{viewbox}" xmlns="http://www.w3.org/2000/svg" {extra}>{body}</svg>'

def plane():
    return svg('0 0 320 160','''<path fill="#091c42" d="M4 43L312 8 119 154 87 86Z"/>
    <path fill="#fffefa" d="M4 43L312 8 87 86Z"/>
    <path fill="#849cce" d="M87 86L312 8 107 99 119 154Z"/>
    <path fill="#e7eff9" d="M107 99L312 8 194 149Z"/>
    <path stroke="#fff" stroke-width="3" d="M109 99L304 11"/>
    <path d="M74 63L110 56M85 69L119 61" stroke="#f44426" stroke-width="3.5"/>''','plane')

def landscape():
    # Hand-set ridgelines. Subdivide each ridge deterministically for print texture.
    rng=random.Random(211)
    def ridge(points,jag=0.085):
        def go(a,b):
            if b[0]-a[0]<5: return [a]
            p=((a[0]+b[0])/2,(a[1]+b[1])/2+rng.uniform(-1,1)*(b[0]-a[0])*jag)
            return go(a,p)+go(p,b)
        pts=[p for a,b in zip(points,points[1:]) for p in go(a,b)]+points[-1:]
        return [(round(x,1),round(y,1)) for x,y in pts]
    def path(pts):
        return 'M'+' '.join('%g,%g'%p for p in pts)
    ridges=[
        ('#adbfd6',[(0,329),(246,291),(388,340),(635,210),(700,234),(881,82),(940,128),(1012,101),(1110,204),(1201,155),(1322,245),(1500,130),(1600,224)]),
        ('#668dcb',[(0,308),(112,279),(287,335),(450,275),(508,310),(620,264),(682,293),(825,177),(848,203),(936,148),(1031,258),(1137,196),(1200,273),(1360,129),(1383,151),(1483,81),(1600,163)]),
        ('#2a5bb6',[(0,238),(148,311),(315,325),(498,408),(586,367),(800,311),(990,227),(1096,287),(1212,222),(1273,242),(1379,195),(1433,202),(1523,117),(1600,90)]),
        ('#113e95',[(0,266),(94,227),(170,246),(270,294),(482,398),(594,424),(746,372),(926,351),(1072,305),(1162,313),(1300,244),(1435,162),(1600,224)]),
        ('#102d65',[(0,198),(67,218),(168,294),(318,349),(508,391),(729,405),(964,366),(1147,373),(1352,311),(1512,260),(1600,195)]),
        ('#081d40',[(0,242),(155,269),(272,353),(417,381),(584,441),(746,464),(945,413),(1045,375),(1110,328),(1185,312),(1275,358),(1473,291),(1600,278)])]
    out=[]
    for i,(color,pts) in enumerate(ridges):
        data=ridge(pts,0.075 if i<3 else 0.045)
        out.append(f'<path fill="{color}" d="{path(data)}V500H0Z"/>')
        if i==0:
            out.append('<path fill="#faf4df" d="'+path([p for p in data if 790<=p[0]<1080])+'L1000 136 1020 176 959 137 943 164 883 103 894 153 856 132 803 170 822 137Z"/>')
        if i in (1,2):
            for a,b in [(1300,1500),(738,1030),(500,719)]:
                for x,y in data:
                    if a<x<b and rng.random()<.23:
                        w=rng.randrange(9,65)
                        out.append(f'<path fill="#edf2fa" opacity=".15" d="M{x} {y}l-{w} {round(w*1.4)} 8 -22Z"/>')
        if i>=3:
            trees=[]
            for x,y in data:
                if (i==5 and 1030<x<1285) or rng.random()<.27:continue
                h=round((5+32*(abs(x-800)/800)**4)*rng.uniform(.35,1.6)*(i-2)/3)
                w=round(h*.19,1)
                trees.append(f'M{x} {y-h}l{w} {h+6}h-{w*2}Z')
            out.append(f'<path fill="{color}" d="{"".join(trees)}"/>')
    # Tiny hiker with orange shell, hiking poles and a rucksack.
    out.append('''<g transform="translate(1170 310)"><path stroke="#081d40" stroke-width="4" d="M-1 3L-5 -14 4 -14 9 5"/><circle fill="#081d40" cy="-39" r="4"/><rect fill="#0b2245" x="4" y="-32" width="7" height="17" rx="3"/><path fill="#ff4a21" d="M-5 -34Q-1 -39 4 -34L7 -12H-7Z"/><path stroke="#ed4b21" stroke-width="4" fill="none" d="M-5 -29L-10 -20 -16 -24"/><path stroke="#0a1d40" stroke-width="1.5" d="M-15 -26L-19 5"/></g>''')
    return svg('0 0 1600 500',''.join(out),'hills','preserveAspectRatio="none"')

def sky():
    return '''<div class="sun" aria-hidden="true"><i></i></div>'''+svg('0 0 800 600','''
    <g fill="none" stroke="#112d60" stroke-width="1.6" opacity=".76">
    <path class="trace" d="M-71 501C-4 420 96 463 196 356C322 222 139 178 178 287C216 391 456 241 590 102" stroke-dasharray="7 10"/>
    <path opacity=".52" d="M238 191Q423 -91 706 79M718 88l12 8M108 393l-11 10"/>
    </g><g fill="#102849"><path d="M199 116l4 17 14 4-14 4-4 18-4-18-14-4 14-4Z"/>
    <path d="M739 264l3 14 12 3-12 3-3 15-3-15-12-3 12-3Z"/><circle cx="446" cy="48" r="3"/>
    <circle cx="126" cy="312" r="4"/></g>
    <g fill="#fff8e7"><path d="M344 217l4 17 15 4-15 4-4 18-4-18-15-4 15-4Z"/>
    <path d="M508 345l3 11 11 3-11 3-3 11-3-11-11-3 11-3Z"/></g>''','flight')+plane()

def stars():
    rng=random.Random(71)
    dust=''.join(f'<circle cx="{rng.randint(1,698)}" cy="{rng.randint(2,498)}" r="{round(rng.uniform(.4,1.7),1)}" opacity="{round(rng.uniform(.35,.92),2)}"/>' for _ in range(156))
    return svg('0 0 700 500','<g fill="#fffbe0">'+dust+'''</g><g class="starmap" stroke="#dbe4ff" fill="none" stroke-dasharray="4 6"><path d="M77 155 310 94 596 189 418 392 77 155 352 249 596 189 M310 94 352 249 418 392"/></g><g class="companions" fill="#ffe3a3">'''+''.join(f'<path transform="translate({x} {y})" d="M0 -15L3 -3 15 0 3 3 0 15 -3 3 -15 0 -3 -3Z"/>' for x,y in [(77,155),(310,94),(596,189),(418,392)])+'''</g><circle cx="352" cy="249" r="26" fill="none" stroke="#b2ccff" opacity=".53"/><path transform="translate(352 249)" fill="#fff" d="M0 -40L5 -6 31 0 5 6 0 40 -5 6 -31 0 -5 -6Z"/>''','constellation')

def seed():
    return svg('0 0 490 490','''<g fill="none" stroke="currentColor"><circle cx="245" cy="245" r="222" stroke-dasharray="1 7" stroke-width="7"/>
    <circle cx="245" cy="245" r="204"/><circle cx="245" cy="245" r="173" opacity=".34"/>
    <path d="M5 245H88M402 245H485M245 4V88M245 402V486"/>
    <path d="M80 176L142 155M343 323L404 307" stroke-dasharray="4 5"/></g>
    <g transform="rotate(-32,245,245)"><ellipse fill="#a33926" opacity=".28" cx="246" cy="261" rx="75" ry="132"/>
    <path d="M240 112C145 119 140 356 221 380Q279 393 302 310C328 215 306 111 240 112Z" fill="#121e39"/>
    <path fill="#b96232" d="M238 118C178 118 156 234 194 330Q234 405 274 326C329 217 297 114 238 118Z"/>
    <path fill="#f0b373" d="M218 132Q138 203 222 352Q200 263 218 132Z"/>
    <path fill="none" stroke="#202039" stroke-width="6" d="M189 161Q223 187 286 166M181 195Q224 225 297 199M176 232Q223 256 303 233M180 266Q228 296 299 269M191 306Q234 335 291 304M204 335Q245 363 276 333"/>
    <path stroke="#ffdfb0" stroke-width="3" fill="none" d="M192 163Q221 188 255 178M186 200Q211 216 239 213M182 237Q210 254 238 249M185 273Q204 285 231 286"/>
    <path d="M221 125L203 108 224 114 239 97 249 114 277 107 260 126Z" fill="#14203a"/></g>''','specimen')
