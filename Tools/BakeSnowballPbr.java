import java.awt.image.BufferedImage;
import java.io.File;
import javax.imageio.ImageIO;

/**
 * Bakes 100% seamless spherical-space PBR snow textures (BaseColor, Normal, Roughness)
 * matching Snowball_V3 / live_mr_player.py Snow.usf hand-packed winter snow appearance:
 * - Multi-octave 3D noise evaluated on the unit sphere (zero seam at u=0/1 or poles!)
 * - Fluffy warm sunlit snow ridges + cool sky-blue packed-snow crevices (baked micro-AO)
 * - Crisp snow crust grains + sparse sparkling low-roughness ice crystal micro-facets
 */
public class BakeSnowballPbr {
    static double hash31(int ix, int iy, int iz) {
        long n = ix * 374761393L + iy * 668265263L + iz * 2147483647L;
        n = (n ^ (n >> 13)) * 1274126177L;
        n = n ^ (n >> 16);
        return (n & 0x7fffffffL) / (double) 0x7fffffffL;
    }

    static double n3(double x, double y, double z) {
        int ix = (int) Math.floor(x);
        int iy = (int) Math.floor(y);
        int iz = (int) Math.floor(z);
        double fx = x - ix, fy = y - iy, fz = z - iz;
        double ux = fx * fx * (3.0 - 2.0 * fx);
        double uy = fy * fy * (3.0 - 2.0 * fy);
        double uz = fz * fz * (3.0 - 2.0 * fz);
        double n000 = hash31(ix, iy, iz);
        double n100 = hash31(ix + 1, iy, iz);
        double n010 = hash31(ix, iy + 1, iz);
        double n110 = hash31(ix + 1, iy + 1, iz);
        double n001 = hash31(ix, iy, iz + 1);
        double n101 = hash31(ix + 1, iy, iz + 1);
        double n011 = hash31(ix, iy + 1, iz + 1);
        double n111 = hash31(ix + 1, iy + 1, iz + 1);
        double x00 = n000 + (n100 - n000) * ux;
        double x10 = n010 + (n110 - n010) * ux;
        double x01 = n001 + (n101 - n001) * ux;
        double x11 = n011 + (n111 - n011) * ux;
        double y0 = x00 + (x10 - x00) * uy;
        double y1 = x01 + (x11 - x01) * uy;
        return y0 + (y1 - y0) * uz;
    }

    static double snoise(double x, double y, double z) {
        return n3(x, y, z) * 2.0 - 1.0;
    }

    // Matches Snow.usf snowHull multi-frequency snow crust height field on unit sphere
    static double snowHeight(double nx, double ny, double nz) {
        double qx = nx + 3.17, qy = ny + 1.43, qz = nz + 5.29;
        double h = 0.42 * snoise(qx * 3.1, qy * 3.1, qz * 3.1)
                 + 0.28 * snoise(qx * 7.4, qy * 7.4, qz * 7.4)
                 + 0.18 * snoise(qx * 16.5, qy * 16.5, qz * 16.5)
                 + 0.12 * snoise(qx * 34.0, qy * 34.0, qz * 34.0);
        return h;
    }

    static int clampByte(double v) {
        int iv = (int) Math.round(v * 255.0);
        return Math.max(0, Math.min(255, iv));
    }

    public static void main(String[] args) throws Exception {
        File outDir = new File(args.length > 0 ? args[0] : "app/src/main/assets");
        outDir.mkdirs();

        final int W = 1024;
        final int H = 512;
        BufferedImage baseImg = new BufferedImage(W, H, BufferedImage.TYPE_INT_RGB);
        BufferedImage normImg = new BufferedImage(W, H, BufferedImage.TYPE_INT_RGB);
        BufferedImage roughImg = new BufferedImage(W, H, BufferedImage.TYPE_INT_RGB);

        for (int y = 0; y < H; y++) {
            double v = (y + 0.5) / H;
            double phi = Math.PI * v; // 0 (+Y north) .. PI (-Y south)
            double sp = Math.sin(phi);
            double cp = Math.cos(phi);

            for (int x = 0; x < W; x++) {
                double u = (x + 0.5) / W;
                double theta = 2.0 * Math.PI * u;
                double ct = Math.cos(theta);
                double st = Math.sin(theta);

                double nx = sp * ct;
                double ny = cp;
                double nz = sp * st;

                // Tangent basis matching ProceduralMeshes.kt:
                // T = dP/du = (-sin(theta), 0, cos(theta))
                // B = dP/dv = (cos(phi)*cos(theta), -sin(phi), cos(phi)*sin(theta))
                double tx = -st, ty = 0.0, tz = ct;
                double bx = cp * ct, by = -sp, bz = cp * st;

                double hC = snowHeight(nx, ny, nz);
                double eps = 0.012;
                double hT = snowHeight(nx + tx * eps, ny + ty * eps, nz + tz * eps);
                double hB = snowHeight(nx + bx * eps, ny + by * eps, nz + bz * eps);

                double grain = n3(nx * 28.0 + 11.2, ny * 28.0 + 7.4, nz * 28.0 + 3.9);
                double crystal = n3(nx * 68.0 + 21.7, ny * 68.0 + 15.1, nz * 68.0 + 9.3);

                // Snow.usf style sparkling ice crystal micro-facets
                double f1 = Math.max(0.0, Math.min(1.0, (crystal - 0.74) / 0.22));
                double f2 = Math.max(0.0, Math.min(1.0, (grain - 0.44) / 0.36));
                double sparkle = f1 * f1 * f2;

                // Crevice cool-blue AO tint vs fluffy sunlit snow white ridge (keeps crisp 3D definition in VST!)
                double ao = Math.max(0.0, Math.min(1.0, 0.56 + 0.46 * hC));
                double micro = (grain - 0.5) * 0.065 + (crystal - 0.5) * 0.045;

                double r = (0.74 + 0.24 * ao) + micro + sparkle * 0.14;
                double g = (0.81 + 0.18 * ao) + micro + sparkle * 0.12;
                double b = (0.91 + 0.09 * ao) + micro * 0.8 + sparkle * 0.10;

                int baseRgb = (clampByte(r) << 16) | (clampByte(g) << 8) | clampByte(b);
                baseImg.setRGB(x, y, baseRgb);

                // Tangent-space normal map from finite differences along T and B
                double bumpStrength = 1.65;
                double dHdT = (hT - hC) / eps * 0.042 * bumpStrength;
                double dHdB = (hB - hC) / eps * 0.042 * bumpStrength;
                // Add fine crystal facet normal kick
                double fnx = -dHdT + (grain - 0.5) * 0.16;
                double fny = -dHdB + (crystal - 0.5) * 0.16;
                double fnz = 1.0;
                double flen = Math.sqrt(fnx * fnx + fny * fny + fnz * fnz);
                fnx /= flen; fny /= flen; fnz /= flen;

                int normRgb = (clampByte(fnx * 0.5 + 0.5) << 16)
                            | (clampByte(fny * 0.5 + 0.5) << 8)
                            | clampByte(fnz * 0.5 + 0.5);
                normImg.setRGB(x, y, normRgb);

                // Roughness map: powdery matte snow (0.84..0.94) + glistening ice-crystal facets (0.18)
                double rough = Math.max(0.16, Math.min(0.95, 0.89 - 0.08 * ao + (grain - 0.5) * 0.10 - sparkle * 0.68));
                int rb = clampByte(rough);
                int roughRgb = (rb << 16) | (rb << 8) | rb;
                roughImg.setRGB(x, y, roughRgb);
            }
        }

        ImageIO.write(baseImg, "png", new File(outDir, "snowball_basecolor.png"));
        ImageIO.write(normImg, "png", new File(outDir, "snowball_normal.png"));
        ImageIO.write(roughImg, "png", new File(outDir, "snowball_roughness.png"));
        System.out.println("Baked snowball PBR textures into " + outDir.getAbsolutePath());
    }
}
