import com.hoyomax.xmasspace.spatial.NoelSway;
import java.nio.file.*;
import java.io.*;

// Replay the shipping constraint solver. Values are stage-space pitches.
class HangerTrace {
    public static void main(String[] args) throws IOException {
        var motion=new NoelSway();
        int hz=90;
        float a=0;
        try(var file=Files.newBufferedWriter(Path.of(args[0]))){
            for(int frame=0;frame<900;frame++){
                float speed=frame<90?0:frame<270?18:frame<450?-18:frame<540?9:0;
                a+=speed/hz;
                motion.step(a,speed,1f/hz);
                if(frame%9!=0)continue;
                file.write(Float.toString(a));
                for(int k=0;k<36;k++) {
                    for(var angles:new float[][]{motion.getTies(),motion.getCords(),motion.getBows(),motion.getBells()})
                        file.write(" "+angles[k]);
                }
                for(float blade:motion.getLeaves())file.write(" "+blade);
                for(float tilt:motion.getSway())file.write(" "+tilt);
                for(float twist:motion.getTwist())file.write(" "+twist);
                file.newLine();
            }
        }
    }
}
