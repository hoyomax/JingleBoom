from pathlib import Path
f=Path(__file__).parent
p=f/'build.py'
s=p.read_text(encoding='utf8')
s=s[:s.index('leverp=')]+"""button=ctrl('Push_RED',(-.018,-1.207,-.033),root)
sway=ctrl('Pendulum',(-.018,-1.184,-.384),root)
bell=ctrl('Chime',(-.018,-1.184,-.693),sway)
"""+s[s.index('bow=ctrl('):]
s=s[:s.index('# Winding arm')]+(f/'grip.py').read_text(encoding='utf8')+'\n'+s[s.index('# Barometer'):];p.write_text(s,encoding='utf8')
p=f/'decor.py';s=p.read_text(encoding='utf8').replace('(.405,-1.27,-.207)','(-.018,-1.184,-.535)').replace('(.405,-1.27,-.517)','(-.018,-1.184,-.845)');p.write_text(s,encoding='utf8')
