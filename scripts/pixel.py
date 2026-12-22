"""Shared pixel-art pieces for the profile pictures. Standard library only."""
import math, random

SANS="'Segoe UI',-apple-system,BlinkMacSystemFont,Helvetica,Arial,sans-serif"
STILL="@media (prefers-reduced-motion:reduce){*{animation:none!important}}"

def runs(rows,u,x0=0,y0=0):
    """ascii rows -> {char: path data}, merging horizontal runs"""
    d={}
    for r,row in enumerate(rows):
        c=0
        while c<len(row):
            ch=row[c]; n=1
            while c+n<len(row) and row[c+n]==ch: n+=1
            if ch not in ". ": d.setdefault(ch,[]).append(f"M{x0+c*u} {y0+r*u}h{n*u}v{u}h{-n*u}z")
            c+=n
    return {k:"".join(v) for k,v in d.items()}
def px(rows,u,pal,x0=0,y0=0):
    return "".join(f'<path fill="{pal[k]}" d="{v}"/>' for k,v in runs(rows,u,x0,y0).items())
def R(x,y,w,h,f,extra=""): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{f}"{extra}/>'

FONT={ # 5x7, lowercase sits on the same baseline
"C":[".###.","#...#","#....","#....","#....","#...#",".###."],
"Y":["#...#","#...#",".#.#.","..#..","..#..","..#..","..#.."],
"J":["..###","...#.","...#.","...#.","...#.","#..#.",".##.."],
"h":["#....","#....","#.##.","##..#","#...#","#...#","#...#"],
"u":[".....",".....","#...#","#...#","#...#","#..##",".##.#"],
"a":[".....",".....",".###.","....#",".####","#...#",".####"],
"i":["#",".","#","#","#","#","#"],
"e":[".....",".....",".###.","#...#","#####","#....",".###."],
"n":[".....",".....","#.##.","##..#","#...#","#...#","#...#"],
" ":["..."]*7}
def word(s):
    rows=[""]*7
    for ch in s:
        for i in range(7): rows[i]+=FONT[ch][i]+"."
    return rows

FACE=["X...X","X...X",".X.X.","X...X",".XXX."]
CLOUD=["......####......","...########.....","..##########.##.",".###############","################"]
CLOUD2=["....###....",".########..","###########"]
PALM=["...gg...ggg...","..ggggggg.ggg.",".gg.gggggg..gg","gg..ggtggg...g","g..gg.t..gg...","...g..t...g...","......t.......",".....tt.......",".....t........",".....t........","....tt........","....t.........","....t.........","....t........."]

def skyline(P,u,W,ground,night):
    """buildings as pixel columns; returns body + lit windows"""
    rnd=random.Random(7); s=""; win=[]
    def b(cx,w,h,col,lights=True):
        nonlocal s
        s+=R(cx*u,ground-h*u,w*u,h*u,col)
        if lights:
            for yy in range(2,h-1,2):
                for xx in range(1,w-1,2):
                    if rnd.random()<.55: win.append((cx+xx,ground-(h-yy)*u))
    far,mid=P["far"],P["mid"]
    for cx,w,h in [(80,9,9),(90,7,14),(98,9,10),(108,6,17),(140,9,13),(150,7,19),(158,10,11),(169,7,15),(177,9,9),(187,8,12)]: b(cx,w,h,far)
    # KL-style twin towers with a bridge
    for cx in (119,130):
        for w,h in [(9,20),(7,26),(5,31),(3,35),(1,42)]:
            s+=R((cx+(9-w)//2)*u,ground-h*u,w*u,h*u,mid)
        for yy in range(3,29,2):
            for xx in ((2,4,6) if yy<20 else (3,5)):
                if rnd.random()<.7: win.append((cx+xx,ground-yy*u))
    s+=R(128*u,ground-15*u,2*u,u,mid)+R(128*u,ground-17*u,2*u,u,mid)
    # lookout tower
    s+=R(104*u,ground-27*u,2*u,27*u,mid)+R(102*u,ground-30*u,6*u,3*u,mid)+R(103*u,ground-32*u,4*u,2*u,mid)+R(int(104.5*u),ground-38*u,u,6*u,mid)
    groups=[[],[],[]]
    for i,(x,y) in enumerate(win): groups[i%3].append(f"M{x*u} {y}h{u}v{u}h{-u}z")
    for i,g in enumerate(groups): s+=f'<path class="w w{i}" fill="{P["win"]}" d="{"".join(g)}"/>'
    return s
def hills(u,W,H,base,amp,period,phase,col):
    d=f"M0 {H}"; y=None
    for c in range(0,W//u):
        ny=base-round(amp*(math.sin((c+phase)/period)+.45*math.sin((c+phase)/period*2.3)))*u
        if ny!=y: d+=(f"V{ny}" if y is None else f"H{c*u}V{ny}"); y=ny
    return f'<path fill="{col}" d="{d}H{W}V{H}z"/>'

DAY=dict(sky=["#bfe0f5","#cde7f6","#dbedf5","#e9f2f0","#f5f1e4","#fbecd6"],far="#b9cbe0",mid="#8fa8cb",win="#f7fafc",h1="#a9cfae",h2="#7fb68e",h3="#5c9a76",ink="#1c2541",sub="#34436b",shadow="#ffffff",face="#7f97d8",tile="#ffffff",halo="#ffffff",cloud="#ffffff",cloudop=".9",g="#3f8263",t="#8a6a4c",border="#c3d6e6")
NIGHT=dict(sky=["#0d1330","#111a3c","#172348","#1e2c56","#283765","#354373"],far="#1d294f",mid="#121b3a",win="#ffd88a",h1="#1b3a4a",h2="#142d3c",h3="#0e212e",ink="#f3f5ff",sub="#c3cdf0",shadow="#0a0f26",face="#8fa6e6",tile="#e9edfb",halo="#b9c7f5",cloud="#3b4a7d",cloudop=".55",g="#1f4a47",t="#33283a",border="#26325c")
NIGHT["mid"]="#3d4f8f"
SUNSET=["#5f6bb0","#8d78b8","#c585ae","#ec9a94","#f9b783","#ffd596"]
def bands(cols,ground=330):
    n=len(cols); return "".join(R(0,round(i*ground/n/6)*6,1200,390-round(i*ground/n/6)*6,c) for i,c in enumerate(cols))
def scenery(P,night):
    W,H,u=1200,390,6
    s=hills(u,W,H,300,3,17,0,P["h1"])+skyline(P,u,W,330,night)+hills(u,W,H,336,2.4,13,40,P["h2"])
    beam,pil,rail=("#2a3560","#222c52","#46548a") if night else ("#c9d1df","#b4bfd2","#e9edf4")
    s+="".join(R(x,318,12,60,pil)+R(x-6,312,24,6,pil) for x in range(54,1200,132))+R(0,300,W,12,beam)+R(0,297,W,3,rail)
    return s
def front(P):
    s=""
    for x,y,uu in [(1064,216,9),(985,262,6),(30,250,7)]: s+=f'<g class="p" style="animation-delay:-{x%5}s">{px(PALM,uu,P,x,y)}</g>'
    return s+hills(6,1200,390,366,1.4,21,9,P["h3"])
def orb(tile,halo,face,cls):
    fx,fy,t,g=966,62,20,4; size=5*t+4*g
    s=f'<g class="{cls}"><g class="bob"><rect class="halo" x="{fx-38}" y="{fy-38}" width="{size+76}" height="{size+76}" rx="38" fill="{halo}"/><rect x="{fx-20}" y="{fy-20}" width="{size+40}" height="{size+40}" rx="22" fill="{tile}"/>'
    for r in range(5):
        for c in range(5):
            if FACE[r][c]=="X": s+=R(fx+c*(t+g),fy+r*(t+g),t,t,face,' rx="3"'+(' class="eye"' if r==2 else ""))
    return s+"</g></g>"
def train():
    s=""
    for i in range(4):
        x=i*102; s+=R(x,267,96,30,"#f4f6fb",' rx="5"')+R(x,285,96,5,"#e0564a")+R(x+96,280,6,10,"#4d556d")
        s+="".join(R(x+8+j*22,272,15,9,"#8fb4dd") for j in range(4))+"".join(R(x+8+j*22,272,15,9,"#ffe2a0",' class="nt"') for j in range(4))
    return f'<g class="train">{s}{R(402,276,6,6,"#ffd88a")}</g>'
def boom(cx,cy,r,col,delay):
    a=""
    for n,rr,z in ((14,r,6),(9,r*.58,5)):
        a+="".join(f"M{cx+rr*math.cos(2*math.pi*k/n):.0f} {cy+rr*math.sin(2*math.pi*k/n):.0f}h{z}v{z}h-{z}z" for k in range(n))
    return f'<path class="fw" style="animation-delay:calc(var(--o) + {delay}s)" d="{a}" fill="{col}"/>'
