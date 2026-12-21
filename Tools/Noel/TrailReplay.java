import java.nio.*;
import java.nio.file.*;
import com.hoyomax.xmasspace.spatial.*;

// Replay verify_hat_targets.cpp output through the compiled release classes.
// Use the same packed style, visibility and size gates as VolumeFx.stepFromSim.
class TrailReplay {
    public static void main(String[] args) throws Exception {
        var buf=ByteBuffer.wrap(Files.readAllBytes(Path.of(args[0]))).order(ByteOrder.LITTLE_ENDIAN);
        var world=new VolumeWorld();
        float[] out=new float[SimFrame.OUTPUT_SIZE];
        int[] themes={0,1,2,3,4,5,6,7,8,9,10,11,-1,2,11,1,6,4};
        var layout=SimFrame.INSTANCE;
        System.out.println("catalogue,slot,trail,frames_in_flight,frames_with_wake,peak_triangles");
        for(int k=0;k<18;k++){
            if(k==12)continue;
            int active=0,drawn=0,peak=0,slot=-1;
            world.clear();
            for(int f=0;f<180;f++) {
                if(buf.getInt()!=k)throw new AssertionError("capture");
                slot=buf.getInt();
                for(int i=0;i<out.length;i++)out[i]=buf.getFloat();
                int off=layout.hatBase(slot);
                if((int)out[off]!=SimFrame.HAT_FLYING)continue;
                active++;
                var cover=HeadCover.Companion.read(out,slot);
                int effect=cover!=null?cover.getEffect():layout.winterId(out,slot)-1;
                if(themes[k]!=effect)throw new AssertionError("wrong key "+k+" -> "+effect);
                world.begin(out[SimFrame.OUT_CLOCK],0,1.6f,0,out[SimFrame.OUT_FLOOR_Y]);
                boolean visible=out[off+1]>.5f && out[off+10]>.001f;
                world.advance(slot,effect,true,false,false,visible,out[off+3],out[off+4],out[off+5],out[off+10],f==0);
                world.finish();
                var batch=world.getFlight();
                if(batch.getDropped()!=0)throw new AssertionError("overflow");
                if(batch.getUsed()>0)drawn++;
                peak=Math.max(peak,batch.getUsed()/12);
            }
            if(active<3 || drawn<active-3)throw new AssertionError("missing trail "+k+" "+drawn+"/"+active);
            System.out.printf("%d,%d,%d,%d,%d,%d%n",k,slot,themes[k],active,drawn,peak);
        }
        if(buf.hasRemaining())throw new AssertionError("extra records");
    }
}
