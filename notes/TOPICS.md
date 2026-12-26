# Topic backlog

One topic per day, top to bottom within each section, sections in rotation. Check the box and add the date when a note is published. Add new topics at the end of a section, never reorder published ones.

## Architecture

- [x] Depthwise separable convolutions (2026-12-18)
- [x] Residual connections: why identity shortcuts train 100+ layer networks (2026-12-24)
- [ ] Inverted residuals and linear bottlenecks (MobileNetV2)
- [ ] Squeeze-and-excitation: channel attention for almost free
- [ ] Grouped convolutions and channel shuffle (ShuffleNet)
- [ ] Dilated convolutions and receptive field arithmetic
- [ ] U-Net skip connections: what the decoder actually recovers
- [ ] Patch embedding: turning images into sequences
- [ ] Window attention and shifted windows (Swin)
- [ ] ConvNeXt: what a modernized ResNet borrows from transformers

## Attention and sequence models

- [x] Self-attention as a soft dictionary lookup (2026-12-19)
- [x] Multi-head attention: why split heads at all (2026-12-25)
- [ ] Positional encoding: sinusoidal, learned, rotary (RoPE)
- [ ] KV cache: the memory bill for autoregressive decoding
- [ ] FlashAttention: IO-awareness beats FLOP counting
- [ ] State-space models: the recurrence behind Mamba
- [ ] Selective scan: input-dependent dynamics in S6
- [ ] Bidirectional scanning for vision SSMs
- [ ] Mixture of experts: sparse capacity, routing losses
- [ ] Long-context tradeoffs: attention vs recurrence vs hybrid

## Training

- [x] BatchNorm vs LayerNorm vs GroupNorm: which axes, which failures (2026-12-20)
- [x] Weight decay is not L2 under Adam (AdamW) (2026-12-26)
- [ ] Learning rate schedules: warmup, cosine, restarts
- [ ] Gradient clipping and vanishing gradients in RNNs
- [ ] Mixed precision: loss scaling and where FP16 breaks
- [ ] Label smoothing: calibration at a small accuracy cost
- [ ] Knowledge distillation: dark knowledge in soft targets
- [ ] EMA of weights: the free ensemble
- [ ] Data augmentation as prior: Mixup, CutMix, RandAugment
- [ ] Loss design for segmentation: Dice plus cross-entropy

## Efficiency

- [x] FLOPs vs latency: arithmetic intensity and memory bandwidth (2026-12-21)
- [ ] Quantization basics: INT8, per-channel scales, calibration
- [ ] Pruning: magnitude, structured vs unstructured
- [ ] LoRA: low-rank updates and where to place them
- [ ] Knowledge of parameter count vs activation memory
- [ ] Sliding-window inference for 3D volumes

## LLM systems and agents

- [x] Tokenization: BPE merges and vocabulary tradeoffs (2026-12-22)
- [ ] RAG failure modes: retrieval, chunking, grounding
- [ ] Function calling: schemas as contracts
- [ ] Multi-agent orchestration: planner, workers, verifier
- [ ] Context engineering: what to put in the window
- [ ] Evaluation harnesses: golden sets and regression checks

## MLOps and deployment

- [x] FastAPI serving patterns for model endpoints (2026-12-23)
- [ ] Docker images for ML: layer caching and size
- [ ] Experiment tracking with MLflow: what to log
- [ ] Model monitoring: drift, latency, silent failures
- [ ] Kubernetes basics for inference services
- [ ] CI for ML repos: tests that catch real breakage
