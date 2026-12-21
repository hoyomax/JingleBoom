for ob in allmesh:
    bm=bmesh.new();bm.from_mesh(ob.data);bm.normal_update()
    print(ob.name,len([x for x in bm.edges if not x.is_manifold]),sum(1 for v in bm.verts if v.is_wire),bm.calc_volume(signed=True))
    if ob.name=='SM_Receiver':
        coords3=lambda q: tuple(round(i*10,3) for i in q)
        for f in bm.faces:
            if f.calc_area()>.0025 or f.index>566 and f.index<590 or abs(f.normal.x)>.86 and f.calc_area()>.0001:
                print(f.index,coords3(f.normal),[coords3(v.co) for v in f.verts])
    if ob==spring:
        print('spring',ob.location,ob.data.shape_keys.key_blocks[1].value)
        for q in ob.data.shape_keys.key_blocks:print(q.name,[coords3(q.data[i].co) for i in range(0,len(q.data),60)])
    bm.free()
