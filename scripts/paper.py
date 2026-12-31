"""Build the student paper from the checked CSVs and exported Vivado reports."""
import re
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from experiment import generate
from frames import residuals
from check_results import rows

W,H=A4
L,R=46,W-46
M=R-L
navy='#142D44'
teal='#006D69'
gray='#455E70'
orange='#AE4F24'
pale='#E7F3F2'
line='#BFCDD3'
Path('report').mkdir(exist_ok=True)
c=Canvas('report/Plasma_Detection.pdf',pagesize=A4)
c.setAuthor('Kanishk Tripathi')
c.setTitle('Adaptive FPGA event detection on synthetic plasma diagnostic signals')


def text(x,y,s,size=10,font='Helvetica',color=navy,align='left'):
    c.setFont(font,size)
    c.setFillColor(HexColor(color))
    (c.drawString if align=='left' else c.drawRightString)(x,H-y,s)


def rule(x,y,x2,y2,color=line,w=.6):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(w)
    c.line(x,H-y,x2,H-y2)


def box(x,y,w,h,col):
    c.setFillColor(HexColor(col))
    c.rect(x,H-y-h,w,h,stroke=0,fill=1)


def para(y,s,size=11.3,width=M,x=L,font='Times-Roman',color=navy):
    p=Paragraph(s,ParagraphStyle('t',fontName=font,fontSize=size,leading=size*1.3,
                textColor=HexColor(color)))
    _,h=p.wrap(width,800)
    p.drawOn(c,x,H-y-h)
    return y+h


def page(n,label):
    text(L,34,'ELECTRONICS   /   FPGA DESIGN',8.5,'Helvetica-Bold',teal)
    text(R,34,label,8.5,'Helvetica-Bold',gray,'right')
    rule(L,44,R,44,teal,1.2)
    rule(L,796,R,796)
    text(L,813,'Kanishk Tripathi     /     Student research project     /     December 2026',8.3,'Helvetica',gray)
    text(R,813,f'{n}   /   3',8.4,'Helvetica-Bold',gray,'right')


def head(y,s):
    text(L,y,s,14,'Helvetica-Bold',teal)


def table(y,headers,data,xs,em=()):
    for i,row in enumerate([headers]+data):
        yy=y+i*19
        if i==0 or i in em:
            box(L,yy,M,19,navy if i==0 else pale)
        for j,(s,x) in enumerate(zip(row,xs)):
            text(L+x,yy+13,str(s),9.2,'Helvetica-Bold' if i==0 or i in em else 'Helvetica',
                 '#FFFFFF' if i==0 else navy,'right' if j else 'left')
        rule(L,yy+19,R,yy+19)
    return yy+19


def pct(s):
    return f'{float(s)*100:.2f}%'


def get(mode,name,group='all'):
    return next(q for q in rows(mode+'_summary.csv') if q['set']==name and q['group']==group)


def stats(label,r):
    return [label]+[r[k] for k in ['tp','fp','fn']]+[pct(r[k]) for k in ['precision','recall','f1']]


def chart():
    x=generate(29,20)[45].samples
    base=[a-b for a,b in zip(x,residuals(x))]
    xx=lambda i:L+37+i*(M-46)/255
    yy=lambda s:572-(s-1750)*126/500
    box(xx(149),446,xx(161)-xx(149),126,'#F9E0CA')
    for y in [1800,1900,2000,2100,2200]:
        rule(xx(0),yy(y),xx(255),yy(y),'#DDE7EA')
        text(L+30,yy(y)+3,str(y),8,'Helvetica',gray,'right')
    for a,col,w in [(x,navy,.75),(base,teal,1.6)]:
        for i in range(255):
            rule(xx(i),yy(a[i]),xx(i+1),yy(a[i+1]),col,w)
    for i in [0,50,100,150,200,255]:
        text(xx(i)+5,584,str(i),8,'Helvetica',gray,'right')
    text(xx(132),461,'Pulse',9,'Helvetica-Bold',orange)
    text(xx(210),461,'Spike',9,'Helvetica-Bold',gray)
    text(L+35,434,'ADC counts',8.5,'Helvetica-Bold',gray)
    text(R-10,434,'Estimated baseline',8.5,'Helvetica-Bold',teal,'right')
    text(R-6,598,'Sample index',8.5,'Helvetica',gray,'right')


page(1,'01   /   QUESTION AND DESIGN')
text(L,82,'Adaptive FPGA event detection on',25,'Times-Bold')
text(L,111,'synthetic plasma diagnostic signals',25,'Times-Bold')
text(L,137,'Kanishk Tripathi',11,'Helvetica-Bold',teal)
text(R,137,'Verilog   /   Artix-7   /   Simulation study',9.4,'Helvetica',gray,'right')
a=get('frame','audit')
b=get('live','audit')
y=para(158,f'<b>Abstract.</b> I compared four ways to detect a short positive pulse in a noisy 12-bit signal. The main design question was how much accuracy I could gain by waiting for the complete record. In a separate test of 4,000 synthetic records, a buffered detector achieved <b>{pct(a["f1"])} event F1</b>. A live version achieved {pct(b["f1"])} with a median delay of one sample. The biggest remaining problem was detecting weak pulses that lasted only two samples. All detection results come from simulation.',11.6)
head(y+27,'1   Why test a moving baseline?')
y=para(y+38,'A fixed threshold can miss a pulse when the background signal falls. If the background rises, the same threshold can start producing false alarms. Gas puff imaging studies of Alcator C-Mod report intermittent bursts with asymmetric waveforms [1]. I used rectangular pulses so that the exact start and end would be known for scoring. That simplification makes this an electronics experiment with a plasma diagnostic application in mind.')
y=para(y+7,'I started with a fixed threshold of 2,176 counts. The second detector used the mean of the previous 16 samples plus 52 counts. Both waited for two consecutive crossings and fired once per run. The example below shows why I then tried adding evidence over longer windows.')
print('p1 text end',y)
chart()
para(606,'<b>Figure 1.</b> Original trace 45. A 48-count pulse spans samples 149 to 160 on a falling baseline. The buffered detector selected sample 154. All three live designs missed this pulse. The much larger spike at sample 233 is interference.',9.6,font='Helvetica',color=gray)
head(675,'2   Two ways to use more samples')
y=para(687,'The live circuit compares the sum of 2, 6 or 12 samples with the mean of the 16 samples before that window, multiplied by its width. It requires an excess of 122, 248 or 460 counts respectively. It waits for 15 quiet samples before rearming, so overlapping windows from one pulse can share a trigger.')
y=para(y+6,'The buffered circuit stores 256 samples, estimates a straight baseline across the record and searches for the strongest window. This works when only one event is needed per record. It cannot replace a live trigger in a feedback loop.')
print('p1 end',y)
c.showPage()

page(2,'02   /   EXPERIMENT')
text(L,82,'How I tested the detectors',23,'Times-Bold')
head(111,'3   Baseline estimate and event score')
y=para(124,'Let A and B be the sums of the first and last 128 samples. The estimated baseline at sample i is the line through the two half-record means at indices 64 and 192. The implementation uses an integer accumulator with 14 fractional bits.')
text(L+33,y+22,'baseline(i) = floor( [128 A + (i - 64)(B - A)] / 16384 )',12,'Courier-Bold',teal)
y=para(y+34,'After subtracting the estimate, I sum each window and subtract a gate of 96, 204 or 336 counts for widths 2, 6 or 12. The highest nonnegative score wins. I report its left middle sample. Both new designs exclude the first 16 samples from event windows and veto windows containing a positive excursion above 250 counts relative to their baseline.')
head(y+26,'4   Data and scoring')
y=para(y+38,'Each record starts near 2,000 counts. Half have a linear drift of +160 or -160 counts. I added independent Gaussian noise with a standard deviation of 20 counts, one isolated 300-count spike and at most one positive pulse. The nine pulse types combine heights of 48, 96 and 192 counts with widths of 2, 6 and 12 samples. One record in ten contains only background and interference.')
y=para(y+6,'I selected thresholds on separate development sets. A detection counts only if its index falls inside the injected pulse. A wrong location adds both a miss and a false positive. Extra triggers also count as false positives. F1 = 2TP / (2TP + FP + FN). For the buffered detector the index describes location, while for a live circuit it is the actual trigger sample.')
head(y+25,'5   Results')
data=[stats('Fixed',r) if r['detector']=='fixed' else stats('Moving mean',r) for r in rows('summary.csv') if r['group']=='all']
data+=[stats('Live windows',get('live','original')),stats('Buffered',get('frame','original'))]
xs=[8,157,203,249,342,418,M-8]
y=table(y+37,['Original 400','TP','FP','FN','Precision','Recall','F1'],data,xs,[4])
y=table(y+12,['Larger tests','TP','FP','FN','Precision','Recall','F1'],
        [stats(label+' / '+name,get(mode,name)) for name in ['fresh','audit'] for mode,label in [('live','Live'),('frame','Buffered')]],xs,[2,4])
y=para(y+11,'<b>Tables 1 and 2.</b> Each larger set has 3,600 pulses and 400 controls. After inspecting the first live run, I changed the rearming logic to suppress duplicate triggers. The audit set was generated separately after that change. I kept the buffered settings fixed for all three tests.',9.4,font='Helvetica',color=gray)
ci=next(r for r in rows('uncertainty.csv') if r['mode']=='frame' and r['set']=='audit')
y=para(y+11,f'The buffered detector reached {pct(get("frame","audit","flat")["f1"])} F1 on flat traces and {pct(get("frame","audit","drift")["f1"])} on drifting traces in the audit. Resampling complete audit records 2,000 times gave an approximate 95% interval of {pct(ci["lower95"])} to {pct(ci["upper95"])} for overall F1. This interval only describes variation under the synthetic generator.')
print('p2 end',y)
c.showPage()

def resources(prefix):
    path=Path('results/vivado')
    util=(path/(prefix+'_core_util.rpt')).read_text()
    timing=(path/(prefix+'_core_timing.rpt')).read_text()
    def count(label):
        return re.search(r'\| '+label+r' +\| +(\d+)',util).group(1)
    info=next(line.split() for line in timing.splitlines()
              if line.startswith('sample_clock ') and '{' not in line)
    return ['Buffered' if prefix=='frame' else 'Live',count('Slice LUTs'),
            count('Slice Registers'), count('Block RAM Tile'),count('DSPs'),info[1],info[5]]


page(3,'03   /   LIMITS AND IMPLEMENTATION')
text(L,82,'Where the detectors still struggle',23,'Times-Bold')
head(111,'6   Weak pulses and false alarms')
para(124,'In the audit, 212 of the 251 missed events in buffered mode were 48-count pulses lasting only two samples. At that height, the pulse is just 2.4 times the noise standard deviation. Summing over longer windows helped when the signal lasted long enough.')
text(L,191,'Recall at 48 counts',10,'Helvetica-Bold',navy)
for i,(mode,col) in enumerate([('live',gray),('frame',teal)]):
    box(R-152+i*72,183,14,8,col)
    text(R-132+i*72,191,'Live' if i==0 else 'Buffered',9,'Helvetica',gray)
for i,width in enumerate([2,6,12]):
    y=211+i*40
    text(L,y+10,str(width)+' samples',9.5,'Helvetica-Bold')
    for j,(mode,col) in enumerate([('live',gray),('frame',teal)]):
        v=float(get(mode,'audit','48x'+str(width))['recall'])
        box(L+85,y+j*14-4,356,9,'#EFF3F6')
        box(L+85,y+j*14-4,356*v,9,col)
        text(R-4,y+j*14+4,pct(v),9,'Helvetica-Bold',col,'right')
y=para(333,'<b>Figure 2.</b> Each pair uses the same 400 audit pulses. The full bar represents 100% recall. The buffered method can use samples on both sides of a pulse.',9.4,font='Helvetica',color=gray)
y=para(y+9,'On 400 records without a pulse, the buffered version raised 28 false alarms and the live version generated 17 false triggers. If real events are rare, these false positives will have a larger effect on precision. ')
head(y+25,'7   FPGA implementation and verification')
y=para(y+37,'I routed both cores in Vivado 2026.2 for an Artix-7 XC7A35T-1 (CPG236) at 100 MHz. Counts include interface registers. Setup and hold show worst slack in nanoseconds.')
y=table(y+10,['Core','LUTs','Registers','BRAM','DSP','Setup','Hold'],
         [resources('live'),resources('frame')],[8,141,218,282,337,417,M-8],[2])
y=para(y+9,'These are internal, out-of-context timing results [2]. The external ports have no board delays in this run. The earlier direct-interface baseline tests failed hold timing. A board design still needs pin assignments, clock and converter constraints, and measurement with real inputs.')
y=para(y+6,'XSim matched Python on 8,504 buffered records and 2,163,002 live cycles. At 100 MHz, capture and processing take 256 + 260 clocks, or 5.16 microseconds per record without gaps. Live triggers had median and 95th percentile delays of one and five samples on matched audit events.')
head(y+25,'8   Conclusion')
y=para(y+36,'For replaying one candidate event per record, I would use the buffered circuit. For a continuous stream I would keep the live detector and accept lower recall. My next test would use labelled experimental records with overlapping bursts and longer periods without an event.')
y=para(y+12,'[1] O. E. Garcia et al., “Intermittent fluctuations in the Alcator C-Mod scrape-off layer for ohmic and high confinement mode plasmas,” 2018. <link href="https://arxiv.org/abs/1801.00612" color="#006D69">arXiv:1801.00612</link>.',8.9,font='Helvetica',color=gray)
y=para(y+5,'[2] AMD, <link href="https://docs.amd.com/r/2022.2-English/up905-vivado-hierarchical-design/Context-Constraints" color="#006D69">Vivado Design Suite User Guide, Hierarchical Design (UG905)</link>, Context Constraints, 2022.2.',8.9,font='Helvetica',color=gray)
print('p3 end',y)
c.showPage()
c.save()

