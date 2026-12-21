"""Contact sheets of studio views."""
from PIL import Image,ImageDraw
from pathlib import Path
import sys
out=Path(__file__).resolve().parents[2]/'output/christmas_hats_v2_cartoon/atelier_v7'
def sheet(mode,view,ids,w,cols,f):
    items=[]
    for i in ids:
        p=next(out.glob(f'{i:02}_*'),out/'_qa')
        for a in view:items.append((i,p/mode/(a+'.png')))
    board=Image.new('RGB',(w*cols,(w+18)*((len(items)+cols-1)//cols)),'#152935')
    d=ImageDraw.Draw(board)
    for j,(i,path) in enumerate(items):
        x=j%cols*w;y=j//cols*(w+18)
        if path.is_file():
            tile=Image.open(path).convert('RGB').resize((w,w),Image.Resampling.LANCZOS)
            board.paste(tile,(x,y));d.text((x+5,y+w+1),str(i)+' '+path.stem,fill='white')
    board.save(f)
if __name__=='__main__':sheet(sys.argv[1],sys.argv[2].split(','),list(map(int,sys.argv[5:])),int(sys.argv[3]),int(sys.argv[4]),out/'_qa/board.jpg')
