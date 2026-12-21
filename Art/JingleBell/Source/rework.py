from pathlib import Path
file=Path(__file__).parent
p=file/'paint.py'
s=p.read_text(encoding='utf-8-sig')
s=s[:s.index('def logo():')]+(file/'mark.py').read_text(encoding='utf-8-sig')+'\n'+s[s.index('def sheet('):]
s=s[:s.index("    if name=='Frost':")]+"    stamps(ink,name,size)\n"+s[s.index("    if name=='Peppermint':"):]
s=s.replace("height=.055*grain+.017*brush+.019*fine-.84*chip-.26*scuff-.32*scratch+paint*(-1.30 if dark else .22)","height=.032*grain+.008*brush+.012*fine-.82*chip-.25*scuff-.27*scratch+paint*(0 if name in ('Bore','Frost','Receiver') else .2)")
s=s.replace("[33,17,14] if dark else [247,232,201]","[60,29,24] if dark else [251,244,227]").replace(".035*grain+.035*fine+.029*brush",".031*grain+.024*fine+.015*brush").replace(".045*brush",".022*brush").replace(".064*cloudy",".045*cloudy").replace(".048*cloudy",".034*cloudy").replace(".47+.57*np.exp(-(u-.20)**2/.03)",".44+.58*np.exp(-(u-.08)**2/.03)")
p.write_text(s,encoding='utf8')
