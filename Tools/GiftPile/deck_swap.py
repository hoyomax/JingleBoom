from pathlib import Path
p=Path(__file__).resolve().parent
def edit(fn,*pairs):
 f=p/fn;s=f.read_text(encoding='utf-8-sig')
 for a,b in pairs:
  if isinstance(a,list):
   i=s.index(a[0]);a=s[i:s.index(a[1],i)]
  assert a in s,a
  s=s.replace(a,b)
 f.write_text(s,encoding='utf8')
edit('deck_assets.py',(['def gun():','    for name,r,col'],'def rings():\n'),('    gun()','    rings()'))
edit('deck_page.py',('from pathlib import Path','from pathlib import Path\nimport base64'),('临时枪模','HOYO-BooM'),("read(P/'deck_player.js')",'''("const SOURCE='"+base64.b64encode((P.parents[1]/'app/src/main/assets/launcher/HOYO-BooM.glb').read_bytes()).decode()+"';\\n")+read(P/'deck_player.js').replace('/*PBR*/',read(P/'deck_pbr.glsl')).replace('/*ORIGINAL*/',read(P/'deck_gltf.js'))'''))
edit('deck_player.js',(['function gun(a){','function render(){'],''),('out vec4 frag;','out vec4 frag;\n/*PBR*/'),(' float a=max(0.,dot(n,l));',' if(pbr){frag=vec4(shade(n,v,p),1.);return;}\n float a=max(0.,dot(n,l));'),("'alpha','gain','tint'","'alpha','gain','tint','base','params','emit','pbr','nm','orm','hasNorm','normalScale'"),('const unpack=(s,T)=>new T','const unpack=(s,T)=>typeof s!="string"?s:new T'),('const white=texture(),texes=[];','const white=texture(),texes=[];\n/*ORIGINAL*/\ngl.uniform1i(uni.nm,1);gl.uniform1i(uni.orm,2);'),('   gl.bindTexture(gl.TEXTURE_2D,texes[a.tex]||white);','''   gl.uniform1i(uni.pbr,a.pbr?1:0);
   if(a.pbr){
     gl.uniform3fv(uni.base,a.base);gl.uniform3fv(uni.emit,a.emit);gl.uniform4fv(uni.params,a.params);
     gl.uniform1f(uni.normalScale,a.normalScale);gl.uniform1i(uni.hasNorm,a.norm>=0?1:0);
     gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,texes[a.norm]||white);
     gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,texes[a.orm]||white);
     gl.activeTexture(gl.TEXTURE0)
   }
   gl.bindTexture(gl.TEXTURE_2D,texes[a.tex]||white);'''),("im.src='data:image/jpeg;base64,'+s;await im.decode();texes[i]=texture(im)","im.src=typeof s=='string'?'data:image/jpeg;base64,'+s:URL.createObjectURL(s);await im.decode();texes[i]=texture(im);if(typeof s!='string')URL.revokeObjectURL(im.src)"),('let elbow=[.338,-.303,-.181],delta=[-.084+offset[0],.114+offset[1],-.292]','let elbow=[.342,-.307,-.206],delta=[-.054+offset[0],.128+offset[1],-.292]'),("home=[-.59,-.30,-.28]","home=[-.59,-.30,-.28]"),('if(!grab)p=mix(middle,home,S((t-6.18)/.54))','if(!grab){p=mix(middle,home,S((t-6.18)/.54));p[2]+=.18*Math.sin(PI*C((t-6.18)/.54))}'))
edit('deck.js',('[0,.129,-.066]', '[-.012,.116,.149]'),('[-.051,.124,.083]:[0,0,-.348]','[-.1397,-.0033,-.0018]:[0,0,-.436]'),('p[2]*=this.tube.s[2];','p=mul(p,this.tube.s[2]);'))

