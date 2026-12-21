#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>

#include "../../native/sim_world.h"

// Reads line-delimited float records:
//   dt in[0..127]
// Writes line-delimited float records:
//   out[0..319]
int main(int argc, char** argv) {
    if (argc < 3) {
        std::fprintf(stderr, "Usage: sim_cli <in.txt> <out.txt>\n");
        return 1;
    }
    std::ifstream fin(argv[1]);
    std::ofstream fout(argv[2]);
    if (!fin || !fout) {
        std::fprintf(stderr, "Failed to open input/output files\n");
        return 2;
    }

    xmas::World world;
    world.seed(0.0f, 1.55f, 0.0f, 0.0f, 0.0f, -1.0f);

    float inBuf[xmas::World::INPUT_SIZE]{};
    float outBuf[xmas::World::OUTPUT_SIZE]{};
    std::string line;
    int frames = 0;

    while (std::getline(fin, line)) {
        if (line.empty()) continue;
        std::istringstream iss(line);
        float dt = 1.0f / 30.0f;
        if (!(iss >> dt)) continue;
        for (int i = 0; i < xmas::World::INPUT_SIZE; ++i) {
            if (!(iss >> inBuf[i])) inBuf[i] = 0.0f;
        }
        world.tick(dt, inBuf, xmas::World::INPUT_SIZE, outBuf, xmas::World::OUTPUT_SIZE);
        for (int i = 0; i < xmas::World::OUTPUT_SIZE; ++i) {
            if (i > 0) fout << ' ';
            fout << outBuf[i];
        }
        fout << '\n';
        frames++;
    }

    std::printf("sim_cli processed %d frames cleanly\n", frames);
    return 0;
}
