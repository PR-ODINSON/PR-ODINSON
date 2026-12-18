# Depthwise separable convolutions: the arithmetic behind efficient CNNs

**TL;DR:** A standard convolution mixes space and channels in one expensive operation. A depthwise separable convolution splits it into two cheaper ones: filter each channel spatially on its own, then mix channels with a 1x1 convolution. For a 3x3 kernel that is roughly 8 to 9 times fewer multiply-adds, which is the entire reason MobileNet-class models exist.

## The cost of a standard convolution

Take an input feature map of size `Df x Df` with `M` channels, and produce `N` output channels with a `Dk x Dk` kernel. Every output pixel in every output channel is a dot product over `Dk x Dk x M` values, so the cost is:

```
standard:  Dk^2 * M * N * Df^2
```

The expensive part is the product `M * N`. Doubling both input and output channels quadruples the cost, even though the spatial filtering each channel needs has not changed.

## The factorization

Depthwise separable convolution, popularized by MobileNet (Howard et al., 2017) and Xception (Chollet, 2017), assumes spatial filtering and channel mixing can be done separately:

1. **Depthwise step:** one `Dk x Dk` filter per input channel, no mixing. Cost: `Dk^2 * M * Df^2`.
2. **Pointwise step:** a 1x1 convolution that mixes channels. Cost: `M * N * Df^2`.

```
separable: Dk^2 * M * Df^2 + M * N * Df^2
ratio:     1/N + 1/Dk^2
```

For `Dk = 3` and any reasonable `N`, the ratio is close to `1/9`. You keep the same input and output shapes and pay about an eighth of the arithmetic. Parameter count drops by the same factor.

## Why it works, and where it hurts

The bet is that spatial patterns and channel correlations are only weakly coupled, so forcing the network to learn them in separate steps loses little. Empirically that bet holds well at moderate widths, which is why depthwise blocks show up in MobileNetV2/V3, EfficientNet's MBConv, and even ConvNeXt, which uses large 7x7 depthwise kernels as its spatial mixer.

The costs are real, though:

- **Less expressive per layer.** Cross-channel spatial patterns (a red edge next to a green edge) cannot be detected in one step; they need the pointwise layer before or after to cooperate. Narrow networks feel this first.
- **FLOPs are not latency.** Depthwise convolution has low arithmetic intensity: few operations per byte loaded. On GPUs it is often memory-bound and runs slower than its FLOP count promises. A dense 3x3 can beat it in wall-clock time at small channel counts.
- **Optimization quirks.** Depthwise kernels see only one channel of gradient signal, so they can be sensitive to learning rate and initialization, especially with large kernels.

## The design lesson

This is a clean example of a recurring move in architecture design: find the axis along which an operation factorizes, split it, and spend the savings on width or depth. Attention factorizes differently (content-based routing instead of fixed spatial weights), and state-space models factorize sequence mixing from channel mixing in almost the same spirit. Whenever a block looks expensive, the first question worth asking is which of its dimensions are actually coupled, and which are just multiplied together out of habit.

**Read next:** Howard et al., "MobileNets: Efficient Convolutional Neural Networks for Mobile Vision Applications" (2017); Chollet, "Xception: Deep Learning with Depthwise Separable Convolutions" (2017).
