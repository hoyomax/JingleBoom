// Smoke test the offline catalogue with the minimal DOM it uses.
const {readFileSync,existsSync}=require('fs');
const path=require('path'),vm=require('vm'),assert=require('assert');
const root=path.resolve(__dirname,'../../output/christmas_hats_v2_cartoon/atelier_v7');
const html=readFileSync(path.join(root,'index.html'),'utf8');
const script=html.split('<script>')[1].split('</script>')[0];
const page={};const make=()=>({style:{},value:50,appendChild(b){buttons.push(b)},setAttribute(k,v){this[k]=v}});
const buttons=[],modes=['hero','face','detail','rear'].map(view=>({...make(),dataset:{view}}));
const document={createElement:make,querySelector(q){return page[q]??=make()},querySelectorAll(q){return q==='#modes button'?modes:buttons}};
vm.runInNewContext(script,{location:{hash:'#04'},window:{innerWidth:1270},document});
assert(page['#right'].src.startsWith('04_'));
assert.equal(buttons.length,11);
function test(file){assert(existsSync(path.join(root,file)),file)}
for(let b of buttons){
  b.onclick();test(b.innerHTML.match(/src="([^"]+)"/)[1]);
  for(let m of modes){
    m.onclick();for(const k of ['#right','#left'])test(page[k].src);
    for(const k of ['#full','#pair','#glb','#blend'])test(page[k].href);
    assert.equal(page.label.hidden,m.dataset.view==='rear');
    for(const x of [0,35,100]){
      page.input.value=x;page.input.oninput();
      assert.equal(page['#left'].style.clipPath,'inset(0 '+(m.dataset.view==='rear'?100:100-x)+'% 0 0)');
    }
  }
}
for(const link of html.matchAll(/href="([^"]+)"/g))test(link[1]);
console.log('11 models, 44 views, clipping endpoints, preview and model links checked');
