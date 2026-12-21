"""Local interactive scene inspector. Uses geometry directly; reads no preview frames."""
from produce import Stage,clock,orbit_key,look,OUT,points,V,hat_pose,main_cam,names,wishes,cos,sin
import time
import argparse
from PIL import Image,ImageTk
import tkinter as tk
from tkinter import ttk

def examine(n,t,mode,az,el,zoom):
    if mode==0:return main_cam(t)
    if mode==1:
        center=V([.11,.14,.405]) if t<2.80 else V([.50,.174,0.])
        r=2.14 if t<2.80 else 1.86
    elif mode==2:
        center=points(hat_pose(t,n-1),[0,.152,0])
        r=1.06
    else:
        center=V([.5,.486,-.051])
        r=1.13
    v=V([sin(az)*cos(el),sin(el),cos(az)*cos(el)])
    return look(center+r*zoom*v,center,1.32)

def verify():
    # Only offscreen draws. Use an oblique position not present in the movies.
    from PIL import ImageChops
    (OUT/'review').mkdir(exist_ok=True)
    sheet=Image.new('RGB',(4*352,3*198))
    for n in range(1,13):
        scene=Stage(396,4,n)
        t=clock(2.57,n)
        im=scene.still(t,None,examine(n,t,1,.74,-.097,1.01))
        other=scene.still(t,None,examine(n,t,1,-.84,.16,1.0))
        assert scene.c.error=='GL_NO_ERROR'
        assert ImageChops.difference(im,other).getbbox() is not None
        sheet.paste(im.resize((352,198),Image.Resampling.LANCZOS),((n-1)%4*352,(n-1)//4*198))
        scene.c.release()
    sheet.save(OUT/'review'/'free-views.jpg',quality=95)
    print('12 x 2 offscreen views OK')

class Viewer:
    def __init__(self,root):
        self.root=root
        self.scene=None
        self.n=1;self.mode=1
        self.az=.21;self.el=.125;self.zoom=1.
        self.running=False;self.dirty=True
        self.last=time.perf_counter()
        self.sec=tk.DoubleVar(root,2.57)
        bg='#08111f';fg='#eaf2f8';gold='#ffd58c'
        root.configure(bg=bg)
        root.title('XmasSpace    /    04    ·    三维特效查看器')
        w=min(1280,(root.winfo_screenwidth()-80)//16*16,(root.winfo_screenheight()-230)//9*16)
        w=max(640,w); self.h=w//16*9
        bar=tk.Frame(root,bg=bg);bar.pack(fill='x',padx=10,pady=10)
        self.menu=ttk.Combobox(bar,values=[f'{i+1:02}  {s}   /   {wishes[i]}' for i,s in enumerate(names)],state='readonly',width=24)
        self.menu.current(0)
        self.menu.pack(side='left',padx=3)
        self.menu.bind('<<ComboboxSelected>>',lambda e:self.switch(self.menu.current()+1))
        def btn(label,func):
            b=tk.Button(bar,text=label,command=func,fg=fg,bg='#193047',activebackground=gold,relief='flat',padx=9,pady=5)
            b.pack(side='left',padx=3);return b
        self.views=[btn(name,lambda m=i:self.view(m)) for i,name in enumerate(('导演镜头','自由绕拍','跟随帽子','祝福特写'))]
        self.label=tk.Label(bar,bg=bg,fg=gold)
        self.label.pack(side='right',padx=8)
        self.screen=tk.Canvas(root,width=w,height=self.h,highlightthickness=0,bg='#000612')
        self.screen.pack()
        self.canvas_image=self.screen.create_image(0,0,anchor='nw')
        self.screen.bind('<Button-1>',self.start)
        self.screen.bind('<B1-Motion>',self.motion)
        self.screen.bind('<MouseWheel>',self.wheel)
        bar=tk.Frame(root,bg=bg);bar.pack(fill='x',padx=10,pady=6)
        self.toggle=btn('播放',self.play)
        for text,when in [('蓄势',.85),('飞行',2.57),('命中',3.71),('立体字',5.44)]:
            btn(text,lambda v=when:self.jump(v))
        self.slider=ttk.Scale(bar,from_=0,to=8.18,variable=self.sec,command=self.slide)
        self.slider.pack(side='left',padx=9,fill='x',expand=True)
        self.slider.bind('<Button-1>',lambda _:self.stop(),add='+')
        tk.Label(root,text='拖动画面旋转  ·  滚轮推拉  ·  空格播放或暂停  ·  左右键逐帧  ·  按 R 恢复视角    /    现场渲染，无声',bg=bg,fg='#a8bdd1').pack(pady=(0,9))
        root.bind('<space>',lambda _:self.play())
        root.bind('<Key-r>',lambda _:self.view(self.mode))
        root.bind('<Left>',lambda _:self.jump(self.sec.get()-1/60.))
        root.bind('<Right>',lambda _:self.jump(self.sec.get()+1/60.))
        root.protocol('WM_DELETE_WINDOW',self.close)
        self.view(1)
        root.after(40,self.refresh)
    def close(self):
        if self.scene:self.scene.c.release()
        self.root.destroy()
    def switch(self,n):
        self.stop()
        self.n=n
        if self.scene:self.scene.c.release()
        self.scene=None;self.dirty=True
    def view(self,i):
        self.mode=i;self.az=.0;self.el=.104;self.zoom=1.
        if i==3 and not 4.61<self.sec.get()<6.76:self.jump(5.44)
        for j,b in enumerate(self.views):
            b.config(bg='#ffcf78' if i==j else '#193047',fg='#1a1313' if i==j else '#eaf2f8')
        self.dirty=True
    def jump(self,s):
        self.stop()
        self.sec.set(max(0,min(8.18,s)))
        self.dirty=True
    def slide(self,v):self.dirty=True
    def stop(self):
        self.running=False;self.toggle.config(text='播放')
    def play(self):
        if self.running:self.stop()
        else:
            self.running=True;self.toggle.config(text='暂停')
            self.last=time.perf_counter()
    def start(self,e):
        if self.mode==0:self.view(1)
        self.x=e.x;self.y=e.y
    def motion(self,e):
        self.az-=(e.x-self.x)*.008
        self.el=max(-1.48,min(1.48,self.el+(e.y-self.y)*.008))
        self.x=e.x;self.y=e.y;self.dirty=True
    def wheel(self,e):
        if self.mode==0:self.view(1)
        self.zoom=max(.22,min(3.,self.zoom*.89**(e.delta/120)))
        self.dirty=True
    def refresh(self):
        if self.scene is None:
            self.scene=Stage(self.h,4,self.n)
            self.last=time.perf_counter()
        if self.running:
            now=time.perf_counter()
            self.sec.set((self.sec.get()+min(.125,now-self.last))%8.2)
            self.last=now;self.dirty=True
        if self.dirty:
            self.dirty=False
            s=self.sec.get(); t=clock(s,self.n)
            cam=examine(self.n,t,self.mode,self.az,self.el,self.zoom)
            image=self.scene.still(t,None,cam)
            self.photo=ImageTk.PhotoImage(image)
            self.screen.itemconfigure(self.canvas_image,image=self.photo)
            self.label.config(text=f'{s:.2f} s  /  8.20 s')
        self.root.after(6 if self.running else 14,self.refresh)

if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--test',action='store_true')
    if arg.parse_args().test:verify()
    else:
        root=tk.Tk()
        Viewer(root)
        root.mainloop()
