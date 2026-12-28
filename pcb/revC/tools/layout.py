# single source of truth: placements; verifies connectivity against intended netlist
import re,json
L='abcde';R='fghij'
POS=dict(zip('abcdefghij',[0,1,2,3,4,7,8,9,10,11]))
POS['z']=17   # not a board column: the ADC's analog pin row, 0.6 in right of column j, off the board edge
def strip(h):
    if h in('L+','L-','R+','R-') or h[0]=='z':return h
    c,r=h[0],int(h[1:]);assert 1<=r<=63,h
    return ('L' if c in L else 'R')+str(r)
parts=[] # ref,value,kind,{pin:hole},note
def P(ref,val,kind,pins,note=''):parts.append((ref,val,kind,pins,note))
# Booster ladder on the a-e side: diodes in c/d, capacitors in column a, phase resistors across the gap.
for n,(a,b) in {'D1':('d22','d26'),'D2':('c26','c30'),'D3':('d30','d34'),'D4':('c34','c38'),'D5':('d38','d42')}.items():
    P(n,'1N5819','diode',{'A':a,'K':b},'stripe toward '+b)
P('D6','1N5819','diode',{'A':'i21','K':'i26'},'stripe toward i26')
for n,(a,b) in {'C1':('a26','a24'),'C2':('a30','a28'),'C3':('a34','a32'),'C4':('a38','a36'),'C5':('a42','a44')}.items():
    P(n,'4.7 µF 50 V','cap',{'+':a,'-':b},'minus stripe at '+b)
P('C6','47 nF','ccap',{'1':'i56','2':'R-'})
for n,r in {'R1':24,'R2':32,'R3':28,'R4':36}.items(): P(n,'220 Ω','res',{'1':f'g{r}','2':f'e{r}'})
P('R5','2 kΩ 1%','res',{'1':'c42','2':'c46'},'fault limiter')
P('R6','470 kΩ 1%','res',{'1':'e42','2':'e48'})
P('R7','100 kΩ 1%','res',{'1':'c48','2':'L-'})
P('R8','33 kΩ 1%','res',{'1':'d63','2':'d58'})
P('R9','15 kΩ 1%','res',{'1':'b58','2':'L-'})
P('R10','1 kΩ','res',{'1':'e55','2':'e51'})
P('R11','10 kΩ','res',{'1':'c57','2':'c62'})
P('R12','1 kΩ 1%','res',{'1':'c52','2':'L-'},'sets the 1 mA ceiling')
P('R13','10 kΩ','res',{'1':'e62','2':'f62'})
P('R14','470 kΩ 1%','res',{'1':'e60','2':'f60'},'return-side divider')
P('R15','100 kΩ 1%','res',{'1':'i60','2':'R-'})
P('R16','100 kΩ','res',{'1':'c51','2':'L-'},'holds Q1 off if a wire falls out')
P('R17','220 Ω','res',{'1':'j15','2':'j22'},'booster supply')
P('C7','1 nF','ccap',{'1':'d56','2':'d57'},'stops the op-amp ringing')
P('Q1','ZVNL110A','mos',{'D':'d50','G':'d51','S':'d52'},'flat side faces column a')
P('U1','MCP6002','dip',{'1':'e56','2':'e57','3':'e58','4':'e59','5':'f59','6':'f58','7':'f57','8':'f56'},'notch toward row 56')
lp={i:f'c{i}' for i in range(1,21)};lp.update({i:f'h{41-i}' for i in range(21,41)})
P('Pico','Pico H','pico',{str(k):v for k,v in lp.items()},'USB end at row 1')
# Adafruit STEMMA QT boards, pin rows along the bottom edge with VIN on the left. Hung off the right edge
# (component side up), VIN ends up at the top. ADS1115: I2C row in column j, analog row 0.6 in further right, off the board.
ads=['VDD','GND','SCL','SDA','ADDR','ALRT'];ana=['A+','A3','A2','A1','A0','A-']
P('ADS1115','ADC','mod',{**{n:f'j{37+i}' for i,n in enumerate(ads)},**{n:f'z{37+i}' for i,n in enumerate(ana)}})
dac=['VDD','GND','SCL','SDA','A0','VOUT'];P('MCP4725','DAC','mod',{n:f'j{49+i}' for i,n in enumerate(dac)})
A={**{n:37+i for i,n in enumerate(ads)},**{n:37+i for i,n in enumerate(ana)}};D={n:49+i for i,n in enumerate(dac)}
W=[] # a,b,color,what
def w(a,b,c,t):W.append((a,b,c,t))
w('i5','R+','red','Pico 3V3 (pin 36) to right + rail');w('i3','R-','blk','Pico GND (pin 38) to right − rail')
w('b3','L-','blk','Pico GND (pin 3) to left − rail');w('R+','L+','red','Right + rail to left + rail')
w('R-','L-','blk','Right − rail to left − rail');w('i2','j26','red','Pico VSYS (pin 39) to battery after D6')
w('a9','j24','yel','GP6 to R1');w('a11','j32','yel','GP8 to R2');w('a10','j28','org','GP7 to R3');w('a12','i36','org','GP9 to R4')
w('b24','b32','yel','Phase A link');w('b28','b36','org','Phase B link')
w('b44','L-','blk','C5 minus to ground')
w('b48',f"z{A['A2']}",'grn','Booster monitor to ADC A2');w('j60',f"z{A['A3']}",'grn','Return monitor to ADC A3')
w('c55','c56','blu','Op-amp output to R10');w('b52','a62','grn','Q1 source (sense) to R11 and R13')
w('i62',f"z{A['A0']}",'grn','Sense to ADC A0');w(f"h{D['VOUT']}",'a63','blu','DAC VOUT to R8')
w('h56','R+','red','U1 pin 8 to 3.3 V');w('b59','L-','blk','U1 pin 4 to ground');w('h59','R-','blk','U1 pin 5 (spare half) to ground');w('h57','h58','wht','U1 pins 6 and 7 joined (spare half)')
w(f"h{A['VDD']}",'R+','red','ADC power');w(f"h{A['GND']}",'R-','blk','ADC ground');w(f"h{A['ADDR']}",f"g{A['GND']}",'blk','ADC ADDR to GND (0x48)')
w('b6',f"h{A['SDA']}",'pur','GP4 SDA to ADC');w('b7',f"h{A['SCL']}",'gry','GP5 SCL to ADC')
w(f"h{D['VDD']}",f"g{A['VDD']}",'red','DAC power, from the ADC power row');w(f"h{D['GND']}",f"f{A['GND']}",'blk','DAC ground, to the ADC ground row')
w(f"g{A['SDA']}",f"h{D['SDA']}",'pur','SDA, ADC to DAC');w(f"g{A['SCL']}",f"h{D['SCL']}",'gry','SCL, ADC to DAC')
w('f22','e22','wht','R17 to D1, across the centre gap')
# Numbered from the top of the board down, by the first row each jumper touches (rail ends at their rail row).
W=[W[i-1] for i in (6,2,3,1,27,28,7,9,8,10,33,11,12,24,25,29,15,26,30,14,32,31,18,13,17,19,16,20,23,21,22,5,4)]
off=[('Battery red, after switch','h21'),('Battery black','j3'),('Pedal common','a46'),('Pedal, normally open contact','b60'),('Return jack J3, T+R+S','a60'),('Probe jack J2, tip','a50'),
('OLED VCC','R+'),('OLED GND','R-'),('OLED SDA',f"g{D['SDA']}"),('OLED SCL',f"g{D['SCL']}"),
('Encoder A','b14'),('Encoder B','b15'),('Encoder switch','b16'),('Encoder commons (2)','L-'),('Piezo','b20'),('Piezo other leg','L-')]
if __name__=='__main__':
    par={}
    def f(x):
        par.setdefault(x,x)
        while par[x]!=x:x=par[x]
        return x
    holes={}
    def use(h,who):
        if len(h)>2 or h[1:].isdigit():
            if h[0]=='z' and holes.get(h,'').startswith('ADS1115.') and who.startswith('W'):holes[h]+='+'+who;return   # female jumper end on an ADC pin
            assert h not in holes,(h,who,holes[h]);holes[h]=who
    for r,v,k,p,n in parts:
        for q,h in p.items():use(h,r+'.'+q)
    for i,(a,b,c,t) in enumerate(W,1):
        use(a,f'W{i}');use(b,f'W{i}');par[f(strip(a))]=f(strip(b))
    for n,h in off:
        use(h,n)
    for h in holes:
        if h[0] in'defg' and int(h[1:])<=20:raise SystemExit('under pico '+h)
    nets={}
    for r,v,k,p,n in parts:
        for q,h in p.items():nets.setdefault(f(strip(h)),set()).add(f'{r}.{q}')
    for n,h in off:nets.setdefault(f(strip(h)),set()).add(n)
    want={
    '3V3':'Pico.36 U1.8 C6.1 ADS1115.VDD MCP4725.VDD OLED_VCC',
    'VSYS':'Pico.39 D6.K','BAT':'D6.A Battery_red,_after_switch',
    'PA':'R1.2 R2.2 C1.- C3.-','PB':'R3.2 R4.2 C2.- C4.-',
    'G6':'Pico.9 R1.1','G8':'Pico.11 R2.1','G7':'Pico.10 R3.1','G9':'Pico.12 R4.1',
    'N1':'D1.K D2.A C1.+','N2':'D2.K D3.A C2.+','N3':'D3.K D4.A C3.+','N4':'D4.K D5.A C4.+',
    'FEED':'Pico.26 R17.1','BIN':'R17.2 D1.A','HV':'D5.K C5.+ R5.1 R6.1','P1':'R5.2 Pedal_common','RET':'Return_jack_J3,_T+R+S Pedal,_normally_open_contact R14.1','MON':'R6.2 R7.1 ADS1115.A2','MONR':'R14.2 R15.1 ADS1115.A3',
    'NDL':'Q1.D Probe_jack_J2,_tip','GATE':'Q1.G R10.2 R16.1','SENSE':'Q1.S R12.1 R11.2 R13.1',
    'OUT':'U1.1 R10.1 C7.1','INN':'U1.2 R11.1 C7.2','INP':'U1.3 R8.2 R9.1','DACO':'MCP4725.VOUT R8.1','ADC0':'R13.2 ADS1115.A0','SP':'U1.6 U1.7',
    'SDA':'Pico.6 ADS1115.SDA MCP4725.SDA OLED_SDA','SCL':'Pico.7 ADS1115.SCL MCP4725.SCL OLED_SCL',
    'EA':'Pico.14 Encoder_A','EB':'Pico.15 Encoder_B','ES':'Pico.16 Encoder_switch','BZ':'Pico.20 Piezo',
    'GND':'Pico.3 Pico.38 C5.- C6.2 R7.2 R9.2 R12.2 R15.2 R16.2 U1.4 U1.5 ADS1115.GND ADS1115.ADDR MCP4725.GND Battery_black OLED_GND Encoder_commons_(2) Piezo_other_leg'}
    got={frozenset(x.replace(' ','_') for x in s) for s in nets.values()}
    ok=0
    for k,s in want.items():
        s=frozenset(s.split())
        if s in got:ok+=1;got.discard(s)
        else:print('MISMATCH',k,s,[g for g in got if g&s])
    print('nets ok',ok,'/',len(want));print('leftover',[list(g) for g in got if len(g)>1 or not re.match(r'Pico|ADS|MCP4725',list(g)[0])]);print('wires',len(W),'holes',len(holes))
