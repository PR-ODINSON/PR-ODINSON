# FLOPs vs latency: arithmetic intensity and memory bandwidth

**TL;DR:** FLOP counts measure arithmetic work, not time. Latency is set by whichever resource runs out first: compute throughput or memory bandwidth. Arithmetic intensity, FLOPs per byte moved, tells you which side of that line an operation sits on.

## The roofline in one equation

Every kernel has two costs. It performs `F` floating point operations and moves `B` bytes between memory and the compute units. Hardware offers a peak compute rate `P` in FLOP/s and a peak bandwidth `W` in bytes/s. The fastest possible time is bounded by both:

```
time >= max(F / P, B / W)
```

Arithmetic intensity is `I = F / B`, measured in FLOP per byte. The machine has a balance point `P / W`: if `I` is above it, the kernel is compute bound and time tracks FLOPs. If `I` is below it, the kernel is memory bound and time tracks bytes. On a modern GPU this balance point is typically well over 100 FLOP per byte, so many everyday operations never approach peak compute.

## Where common operations sit

A large matrix multiplication reuses each loaded element many times. For square `n x n` matrices, FLOPs grow as `2n^3` while bytes grow as roughly `3n^2` elements, so intensity rises with `n`. Big GEMMs are compute bound, which is why they hit high utilization.

Elementwise operations are the opposite. Adding two vectors, applying a nonlinearity, or normalizing activations does a handful of FLOPs per element while reading and writing every element. Intensity is near 1 FLOP per byte or lower, so these kernels are pure bandwidth tests. Depthwise convolutions lean memory bound too: data reuse is low even though the FLOP count looks efficient on paper.

Autoregressive decoding is the extreme case. Generating one token reads essentially all model weights for one matrix-vector product per layer, so intensity is about 1 to 2 FLOP per byte. Decode is a bandwidth problem, and batching helps by amortizing each weight read over more sequences.

## Tradeoffs and failure modes

- **FLOP reduction can slow you down.** Replacing a dense convolution with a depthwise one cuts FLOPs sharply, but if the result is memory bound and poorly parallelized, measured latency may barely move, or worsen on hardware optimized for dense GEMMs.
- **Fusion beats arithmetic savings.** Fusing an elementwise chain into one kernel removes intermediate reads and writes. No FLOPs change, yet latency drops because bytes moved dropped.
- **Precision is a bandwidth lever.** FP16 or INT8 storage halves or quarters bytes for the same values. For memory bound kernels this is a direct speedup, separate from any faster arithmetic units.
- **Cache changes the effective `B`.** Bytes that hit in SRAM or L2 are far cheaper than HBM traffic. FlashAttention wins by keeping intermediates on chip, even recomputing some values: extra FLOPs, far fewer bytes.
- **Small shapes underfill the machine.** Kernel launch overhead, low occupancy, and tail effects dominate tiny layers. FLOP counts say nothing about any of these.

## The design lesson

Report FLOPs, but design against bytes. Before optimizing an architecture, estimate arithmetic intensity for its main operations and compare it with the target hardware balance point. If the workload is memory bound, spend effort on fusion, precision, layout, batching, and cache reuse. Cutting FLOPs only pays when compute is actually the bottleneck.

**Read next:** Williams, Waterman, and Patterson, "Roofline: An Insightful Visual Performance Model for Multicore Architectures" (2009); Dao et al., "FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness" (2022); Pope et al., "Efficiently Scaling Transformer Inference" (2023).
