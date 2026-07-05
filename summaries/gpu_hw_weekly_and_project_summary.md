# GPU HW and SW Weekly and Project Summary

Last refreshed from Ed archive: 2026-06-07 22:34 UTC.

Archive source: `data/course_98643_archive_latest.json`

Ed thread links use: `https://edstem.org/us/courses/98643/discussion/{thread_id}`

## Weekly Class Summary

### Week 1: Course Launch, Setup, CUDA Basics, and Project 1

Status: complete as of 2026-05-25.

Primary threads:

- [#4](https://edstem.org/us/courses/98643/discussion/8078690) Welcome to CS7295 - GPU HW/SW
- [#3](https://edstem.org/us/courses/98643/discussion/8078689) Technology Setup
- [#16](https://edstem.org/us/courses/98643/discussion/8080985) Code samples and collaboration
- [#9](https://edstem.org/us/courses/98643/discussion/8079175), [#18](https://edstem.org/us/courses/98643/discussion/8082496), [#20](https://edstem.org/us/courses/98643/discussion/8083317) Quiz logistics and quiz format
- [#6](https://edstem.org/us/courses/98643/discussion/8079137), [#7](https://edstem.org/us/courses/98643/discussion/8079138), [#27](https://edstem.org/us/courses/98643/discussion/8086261), [#29](https://edstem.org/us/courses/98643/discussion/8089349), [#30](https://edstem.org/us/courses/98643/discussion/8089387), [#32](https://edstem.org/us/courses/98643/discussion/8091463) Project 1 threads

Summary:

- The course opened with Module 1 and an emphasis on GPU architecture foundations, CUDA programming, and connecting programming choices to hardware behavior.
- Week 1 work includes the Welcome module, Help and Support module, Honorlock onboarding, Quiz 1, Technology Setup, and Project 1.
- The teaching team emphasized Ed participation: good questions and correct answers can count toward participation credit, and useful posts should be liked so staff can identify strong contributions.
- Public Ed discussions should stay at the architectural/conceptual level. Do not post code, detailed solutions, or implementation-specific algorithms in public posts or external platforms.
- Private posts are appropriate only when the question is specific to an individual situation or would reveal solution details.
- The main setup work is getting GlobalProtect VPN, PACE/ICE access, CUDA tooling, and a working compile/run flow.
- PACE/ICE access may lag course start by several days. Access problems in the first week are expected, especially before accounts finish being provisioned.
- The CUDA Programming Guide reading confusion was clarified: focus on the PDF chapters corresponding to Introduction, Programming Model, Programming Interface, and Performance Guidelines; Hardware Implementation is also useful context.

Operational notes:

- CUDA projects are graded on ICE, with H100/CUDA 13.2 as the target grading environment.
- Local development is encouraged when possible, but final validation should happen on ICE.
- Projects 1, 2, and 4 involve CUDA programming.
- Project 3 uses a C++ GPU simulator and does not require a physical GPU.
- Project 5 uses Python and compiler/simulation concepts and does not require a GPU.

### Week 2: Project 1 Wrap-Up, Project 2 Launch, and Performance Tuning

Status: current / in progress as of 2026-06-07.

Primary threads:

- [#36](https://edstem.org/us/courses/98643/discussion/8093588) Welcome to GPUs Week #2
- [#37](https://edstem.org/us/courses/98643/discussion/8093593) Project 2 - FAQ
- [#38](https://edstem.org/us/courses/98643/discussion/8093599) Project 2 - Discussion Thread
- [#39](https://edstem.org/us/courses/98643/discussion/8093601) Project 2 - Performance
- [#51](https://edstem.org/us/courses/98643/discussion/8098093) P2 - Coding Advice
- [#43](https://edstem.org/us/courses/98643/discussion/8095586) PACE / ICE - Unavailable
- [#44](https://edstem.org/us/courses/98643/discussion/8095660) Paper Reading & Discussion Meetings with Participation Points
- [#55](https://edstem.org/us/courses/98643/discussion/8099555) CUDA version mismatch on ICE
- [#59](https://edstem.org/us/courses/98643/discussion/8100985) Notes & Resources for Performance Optimization
- [#67](https://edstem.org/us/courses/98643/discussion/8103843) cuda/barrier compile error on ICE
- [#82](https://edstem.org/us/courses/98643/discussion/8118113) sm_90 vs default Makefile target architecture

Summary:

- Week 2 opened with registration closed and a shift from Project 1 correctness to Project 2 performance engineering.
- Quiz 1 was due 5/26 (two attempts allowed). Quiz 2 opened for Module 2 (lessons 2.1–2.4), one attempt. Quizzes are open-notes, untimed, and can be paused between sessions as long as they are not submitted.
- Project 1 was due 5/31. Project 2 (bitonic sort) is due 6/14; staff repeatedly urge students to start early.
- Canvas Assignments tab is authoritative if it differs from the posted schedule.
- Biweekly paper-reading sessions launched at 1 PM ET during TA office hours, with participation points for presenters. Sessions on May 27, June 3, and June 8 covered MICRO 2025 GPU cores, HELM unified memory, and Warped-Compaction register-file bandwidth papers.
- Ed activity is heavily Project 2 focused. The performance thread ([#39](https://edstem.org/us/courses/98643/discussion/8093601)) has 76+ replies with students sharing H100 benchmark numbers at a high level only.

Operational notes:

- On May 27, a Coda datacenter cooling failure shut down all PACE clusters (Phoenix, Firebird, ICE). Cooling was restored and clusters returned to service the same day. Staff said a prolonged outage could extend P1 but would likely not affect P2's due date.
- `module load cuda gcc/12.3.0` may report CUDA 12.9 instead of 13.2; some students use `export PATH=/usr/local/cuda/bin:$PATH` to get 13.2. Staff noted docs are being updated and that development can continue meanwhile.
- `#include <cuda/barrier>` fails with default module load; `module load cuda/13.0.1` resolves it. Grading targets CUDA 13.2.
- H100 queue congestion increases near deadlines. Use `pace-check-queue ice-gpu` and `pace-check-queue coc-gpu` to check availability. No deadline extensions for ICE access difficulty.
- SSH + VS Code Remote is a common workflow; Interactive Desktop and other approaches are also acceptable.

Current-week updates from Ed:

- Staff confirmed the default Makefile targets `sm_75` intentionally. Newer architectures enable implicit compiler optimizations that undermine the learning goal; students must optimize kernels manually under default flags.
- Shared-memory bitonic sort is a common struggle. Peer advice: trace CPU sort on tiny inputs, identify values reused within a block, and apply Project 1 tiled-matmul intuition. Shared memory is not automatically faster if each value is used only once.
- Students report first working P2 implementations are far from full credit. Common bottlenecks are H2D transfer, occupancy, and memory throughput. Module 5 optimization lectures and Nsight Compute metrics are cited as more useful than repeatedly running `grade.py`.
- Non-power-of-2 array sizes perform worse because the sort network processes padding elements.

## Project Summaries

### Project 1: Tiled Matrix Multiplication

Status: due 5/31; past due as of 2026-06-07.

Primary FAQ and discussion threads:

- [#6](https://edstem.org/us/courses/98643/discussion/8079137) Project #1 - FAQ
- [#7](https://edstem.org/us/courses/98643/discussion/8079138) Project #1 - Discussion Thread
- [#13](https://edstem.org/us/courses/98643/discussion/8079946) ICE Cluster Access
- [#26](https://edstem.org/us/courses/98643/discussion/8085663) Useful tools for the ICE Cluster
- [#27](https://edstem.org/us/courses/98643/discussion/8086261) Project #1 - Performance
- [#29](https://edstem.org/us/courses/98643/discussion/8089349) TILE_WIDTH PR1
- [#30](https://edstem.org/us/courses/98643/discussion/8089387) PRJ1 grading
- [#32](https://edstem.org/us/courses/98643/discussion/8091463) PR1 Gradescope Validation

FAQ summary:

- Submission filename must be `kernel_pr1.cu`.
- The expected tested matrix widths are `16`, `128`, `512`, and `1024`.
- The assignment expects tiled matrix multiplication using shared memory.
- Students are not expected to support arbitrary unusual matrix sizes for grading.
- Students may experiment with different matrix sizes or tile widths locally, but should restore the required/default setup before submitting.
- Project 1 does not grade speedup. Correctness and required implementation features matter.
- Gradescope performs basic static/file checks and cannot run CUDA code because it has no GPU access.
- A Gradescope `1/1` or `All good!` result means the submitted file passed those checks; it does not prove the CUDA kernel is functionally correct.
- Staff will download submissions after the due date and run them on the cluster.

Common questions and gotchas:

- PACE/ICE access is provisioned automatically for enrolled students; students do not need to fill out a separate PACE participation form.
- Early 401/Unauthorized errors often mean access is not provisioned yet or the wrong VPN path is being used.
- Use the installed GlobalProtect VPN client, not the clientless/web VPN portal.
- It is acceptable, and often more productive, to develop locally first, but the code must be tested on ICE because grading happens there.
- The cluster gets busy near deadlines; start early and avoid saving all ICE validation for the end.
- For Project 1, "first available" NVIDIA GPU options are fine for functional testing because there is no performance grade.
- For later performance-sensitive projects, H100 access will matter more.
- SSH access goes through `login-ice.pace.gatech.edu`; after logging in, request a GPU with `salloc`.
- A development allocation example from the FAQ is:

```bash
salloc -N 1 -p ice-gpu -c 2 -G 1 --mem-per-cpu=8192 -t 60
module load cuda gcc/12.3.0
nvcc -x cu kernel.cu -o kernel
```

- For H100 testing, the FAQ gives:

```bash
salloc -N 1 -c 2 -G H100:1 --mem-per-cpu=8192 -t 60
```

- The project `main()` computes grid size with integer division using `matrixWidth / TILE_WIDTH`; this is part of why arbitrary matrix widths are not the grading target.
- The default `TILE_WIDTH` and specified matrix sizes are the grading target.
- `TILE_WIDTH = 64` would imply `64 x 64 = 4096` threads per block, exceeding the common NVIDIA limit of 1024 threads per block.
- The first run can show worse performance because of CUDA warm-up/JIT/startup effects.
- Small matrices can be slower on GPU because launch and transfer overhead dominate and the GPU is underutilized.
- Larger matrices show much larger speedups because the GPU has enough parallel work to amortize overhead.
- Increasing tile width can help up to a point, but benefits taper because block counts and occupancy/parallelism trade off.
- Gradescope shared-memory validation currently counts `__shared__` occurrences. A combined declaration such as one line declaring both shared arrays may fail validation; use separate `__shared__` declarations for each required shared array until the checker is improved.

Useful workflow notes from Ed:

- Windows users can use built-in SSH, Git Bash SSH, PuTTY, WinSCP, VS Code Remote Explorer, or private Georgia Tech GitHub repos for file transfer/workflow.
- Google Colab with CUDA 13.0 can be used for functional development, but final validation still belongs on ICE.
- WSL 2 can compile and run Project 1 locally, but CUDA debugging/profiling tools may require extra NVIDIA/Windows debugger settings.
- For Project 2 performance testing and full Project 4 functional testing, staff noted that H100 is expected, with A100 likely sufficient for Project 4 functional testing.

### Project 2: Bitonic Sort and Performance Tuning

Status: due 6/14; current / in progress as of 2026-06-07.

Primary FAQ and discussion threads:

- [#37](https://edstem.org/us/courses/98643/discussion/8093593) Project 2 - FAQ
- [#38](https://edstem.org/us/courses/98643/discussion/8093599) Project 2 - Discussion Thread
- [#39](https://edstem.org/us/courses/98643/discussion/8093601) Project 2 - Performance
- [#51](https://edstem.org/us/courses/98643/discussion/8098093) P2 - Coding Advice
- [#55](https://edstem.org/us/courses/98643/discussion/8099555) CUDA version on ICE
- [#56](https://edstem.org/us/courses/98643/discussion/8099771) Two bitonic sort visualisations
- [#59](https://edstem.org/us/courses/98643/discussion/8100985) Notes & Resources for Performance Optimization
- [#66](https://edstem.org/us/courses/98643/discussion/8103629) Helpful Resources about Shared Memory
- [#67](https://edstem.org/us/courses/98643/discussion/8103843) cuda/barrier compile error
- [#82](https://edstem.org/us/courses/98643/discussion/8118113) sm_90 vs default Makefile target

FAQ summary:

- Implement bitonic sort in CUDA. Bitonic sort as an algorithm requires power-of-2 lengths, but the project must handle arbitrary input sizes by padding to the next power of 2 before the GPU sort.
- Padding must happen after the H2D transfer timer starts. CPU sort uses unpadded generated data (lengths 2,000, 10,000, etc.).
- Both a shared-memory kernel phase and a global-memory kernel phase should be invoked for a fully sorted result.
- All GPU work must stay inside the four provided functions in `bitonic.cu`, within the timers. Timer avoidance (e.g., static constructors pre-allocating before `main()`) results in a zero on the project.
- Multi-threaded host code is not permitted. CUDA streams and asynchronous operations are allowed.
- Custom kernels, macros, and constants in `bitonic.cu` or `student.h` are allowed.
- Compile without `-g` and `-G` flags for performance testing.
- The grader compiles with: `nvcc -Xcompiler -rdynamic -lineinfo -x cu main.cu bitonic.cu -o a.out`. The default Makefile targets `sm_75` intentionally.
- Grading configuration: H100, 1 node, 2 cores, 1 GPU, 8 GB memory per core. Use "first available" GPU for development but tune on H100 for final numbers.
- Performance numbers vary on shared cluster GPUs; staff grade during idle periods. Share speedup, throughput, and occupancy numbers in [#39](https://edstem.org/us/courses/98643/discussion/8093601) to compare with peers, but do not share how you achieved them.
- Nsight Compute analysis is expected in the report. Debug flags and cluster GPU sharing can affect run-to-run stability.
- Report: 3 pages, Arial or Times 11pt, any citation format. IEEE double-column is acceptable. Graduate-level substance expected.

Common questions and gotchas:

- Local GPUs (e.g., RTX 5070) are useful for development but typically ~3x slower than H100; cluster H100 numbers are what matter.
- First working implementations are usually far from full credit. Common bottlenecks: H2D transfer time, memory throughput (target >80%), achieved occupancy (target >70%).
- Non-power-of-2 array sizes perform worse because the sort network processes padding elements.
- Shared-memory implementations can perform worse than naive global-memory versions if data is loaded into shared memory but used only once.
- Conditional branches in SIMT code can reduce effective parallelism when threads diverge.
- `module load cuda gcc/12.3.0` may not yield CUDA 13.2; try `export PATH=/usr/local/cuda/bin:$PATH` or `module load cuda/13.0.1`.
- ICE H100 access gets harder near the deadline; start early and work at off-peak hours.

Optimization areas from FAQ (not exhaustive; some may conflict):

- Shared memory, pinned memory, asynchronous operations, multiple kernels, memory transfer optimization, data type optimization.

Useful resources from Ed:

- Bitonic sort video: https://www.youtube.com/watch?v=uEfieI0MumY
- Prof. Vuduc bitonic sort lecture items 23–28 (comparator networks)
- NVIDIA CUDA C++ Best Practices Guide sections 10–13 ([#59](https://edstem.org/us/courses/98643/discussion/8100985))
- Lei Mao CUDA blog, Rimika optimization/profiling checklists ([#59](https://edstem.org/us/courses/98643/discussion/8100985))
- Student bitonic sort visualizations ([#56](https://edstem.org/us/courses/98643/discussion/8099771))
- Debug with small arrays (e.g., size 32, block size 4) before scaling up.

### Future Projects

No dedicated FAQ threads for Projects 3–5 are present in the current Ed archive yet.

Known setup expectations:

- Project 3 modifies a C++ GPU simulator and can be completed without a GPU.
- Project 4 is a CUDA project related to self-attention / LLM-style computation and will need GPU validation.
- Project 5 involves compiler-principles-style simulation in Python and does not require a GPU.

## Refresh Procedure

To update this summary for the current incomplete week:

1. Refresh Ed data:

```bash
./fetch_ed_threads.py --fetch-all --course-id 98643 --use-cache --delay 0
```

2. Review new or changed threads in:

```bash
threads/gpu-hw-and-sw_threads.md
threads/gpu-hw-and-sw/
```

3. Update this document:

```bash
summaries/gpu_hw_weekly_and_project_summary.md
```

Add new weekly sections when new weekly announcement posts appear. For the active/current week, keep `Status: current / in progress`; once the next week begins or a later weekly announcement appears, change the prior week to `complete`.

When adding thread references, link the `#number` to `https://edstem.org/us/courses/98643/discussion/{thread_id}`. The `thread_id` is the `id` field in each file under `threads/gpu-hw-and-sw/`.
