import com.hoyomax.xmasspace.spatial.*;
import java.io.*;
import java.util.*;
import java.nio.file.*;
class OpeningReplay {
    static Path out=Path.of("output/OpeningQA");
    static float[][] rows(Scanner s,int n,int k){
        float[][] r=new float[n][k];
        for(float[] row:r)for(int j=0;j<k;j++)row[j]=s.nextFloat();
        return r;
    }
    static void pose(DataOutputStream f,GiftPose p)throws IOException{
        for(float v:new float[]{p.getX(),p.getY(),p.getZ(),p.getQx(),p.getQy(),p.getQz(),p.getQw(),p.getScale(),p.getScale()*p.getSy(),p.getScale()*p.getSz()}){
            if(!Float.isFinite(v))throw new AssertionError();
            f.writeFloat(v);
        }
    }
    static void surface(DataOutputStream f,VolumeBuffer b)throws IOException{
        f.writeInt(b.getUsed());
        for(int j=0;j<b.getUsed();++j)f.writeInt(b.getPacked()[j]);
    }
    public static void main(String[] args)throws Exception{
        Locale.setDefault(Locale.ROOT);
        Scanner s=new Scanner(out.resolve("track.txt"));
        int n=s.nextInt();
        GiftDrop d=new GiftDrop(s.nextFloat(),s.nextInt(),s.nextInt(),s.nextFloat(),s.nextFloat(),rows(s,n,7),rows(s,n,7));
        float[][] offsets=rows(s,18,4);
        float[] natural=rows(s,1,18)[0];
        float[][][] pile=new float[n][][];
        for(int k=0;k<n;k++)pile[k]=rows(s,18,10);
        GiftFlight g=new GiftFlight(d,new GiftPile(pile,natural,rows(s,s.nextInt(),54),rows(s,1,n)[0]));
        Scanner rack=new Scanner(out.resolve("racks.txt"));
        VolumeWorld w=new VolumeWorld();
        int peak=0,complete=-1;
        try(DataOutputStream f=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(out.resolve("poses.bin"))));
            DataOutputStream slow=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(out.resolve("slow.bin"))));
            DataOutputStream dense=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(out.resolve("dense.bin"))))){
            for(int j=0;j<720;j++){
                for(GiftPose p:g.getDocks())p.setScale(0);
                for(int i=rack.nextInt();i>=0;i=rack.nextInt()){
                    GiftPose h=new GiftPose();
                    h.set(rack.nextFloat(),rack.nextFloat(),rack.nextFloat(),rack.nextFloat(),rack.nextFloat(),rack.nextFloat(),rack.nextFloat(),rack.nextFloat());
                    GiftPose p=g.getDocks()[i];float[] r=offsets[i];
                    if(p.getScale()!=0)throw new AssertionError();
                    p.set(r[0],r[1],r[2],0,0,0,1,1/r[3]);p.parent(h);
                }
                g.advance(1/90f,0,1.60f,0,0,-.25f,-.968f,0,false);
                if(g.getDone() && complete<0){
                    complete=j; int count=0;
                    for(int i=0;i<18;++i){
                        GiftPose p=g.getItems()[i],a=g.getDocks()[i];
                        if(Math.abs(p.getScale()-a.getScale())>.0001f)throw new AssertionError();
                        if(p.getScale()<.001f)continue;
                        count++;
                        if(Math.abs(p.getX()-a.getX())+Math.abs(p.getY()-a.getY())+Math.abs(p.getZ()-a.getZ())>.00001f)throw new AssertionError();
                    }
                    if(count!=18)throw new AssertionError();
                }
                w.begin(j/90f,0,1.6f,0,0);w.finish();
                w.drawOpening(g.getSinceImpact(),g.getBody().getX(),0,g.getBody().getZ(),g.getRim());
                peak=Math.max(peak,(w.getLight().getUsed()+w.getSolid().getUsed())/12);
                pose(dense,g.getBody());pose(dense,g.getLid());
                for(GiftPose p:g.getItems())pose(dense,p);
                pose(dense,g.getTray());
                if(j<414){
                    pose(slow,g.getBody());pose(slow,g.getLid());
                    for(GiftPose p:g.getItems())pose(slow,p);
                    pose(slow,g.getTray());surface(slow,w.getSolid());surface(slow,w.getLight());
                }
                if(j%3!=2)continue;
                pose(f,g.getBody());pose(f,g.getLid());
                for(GiftPose p:g.getItems())pose(f,p);
                pose(f,g.getTray());
                surface(f,w.getSolid());surface(f,w.getLight());
            }
        }
        if(complete<0 || peak==0)throw new AssertionError();
        System.out.printf("90 Hz handoff %.3fs; opening FX peak %d tris%n",(complete+1)/90.,peak);
        try(PrintWriter f=new PrintWriter(Files.newBufferedWriter(out.resolve("effects.csv")))){
            f.println("key,held,flight,impact,combined_peak,solid_peak,light_peak,dropped");
            for(int key=0;key<18;key++){
                w.clear(); int[] max=new int[6];int lost=0;
                for(int j=0;j<560;j++){
                    float a=Math.max(0,Math.min(1,(j-60)/60f));
                    w.begin(j/90f,0,1.6f,0,0);
                    w.advance(key<12?0:6,key,j>=60&&j<120,j>=120,j<60,true,-.25f+.25f*a,1.35f+.26f*a+.8f*a*(1-a),-.35f-1.35f*a,1,false);
                    w.finish();
                    int u=w.getSolid().getUsed()/12,v=w.getLight().getUsed()/12;
                    int stage=Math.min(2,j/60);
                    max[stage]=Math.max(max[stage],u+v);
                    max[3]=Math.max(max[3],u+v);max[4]=Math.max(max[4],u);max[5]=Math.max(max[5],v);
                    lost+=w.getSolid().getDropped()+w.getLight().getDropped();
                }
                f.print(key);for(int v:max)f.print(","+v);f.println(","+lost);
                if(lost>0)throw new AssertionError();
            }
        }
    }
}
