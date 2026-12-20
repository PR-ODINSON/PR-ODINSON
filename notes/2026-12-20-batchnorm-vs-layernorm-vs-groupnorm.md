# BatchNorm vs LayerNorm vs GroupNorm: which axes, which failures

**TL;DR:** BatchNorm, LayerNorm, and GroupNorm all standardize activations and then rescale them with learned parameters. They differ in which elements are pooled for the mean and variance. That choice decides batch dependence, inference behaviour, and architectural fit.

## One formula, three pooling axes

For a feature map of shape `N x C x H x W` (batch, channels, height, width), each layer computes

```
y = gamma * (x - mu) / sqrt(var + eps) + beta
```

where `mu` and `var` are a mean and variance over some set of elements, and `gamma` and `beta` are learned scale and shift parameters. The layers differ only in the set:

- **BatchNorm** pools over `N, H, W` separately for each channel. Each channel gets its own mean and variance, estimated from every spatial position of every sample in the batch. It has one `gamma` and `beta` per channel.
- **LayerNorm** pools over `C, H, W` separately for each sample. Every sample is standardized using only its own activations. In a transformer the same idea applies per token, pooling over the feature dimension.
- **GroupNorm** splits the channels into `G` groups and pools over the channels in one group plus `H, W`, separately for each sample. It interpolates between the other two: `G = 1` is LayerNorm on a feature map, and `G = C` is InstanceNorm, where each channel of each sample is standardized alone.

## The inference-time difference

BatchNorm is the only one whose behaviour changes between training and inference. During training it uses the current batch statistics while maintaining running averages of the mean and variance; at inference it switches to those frozen averages, so each sample is processed independently. LayerNorm and GroupNorm need no switch, since their statistics come from the sample itself.

That switch is a source of bugs. Forgetting evaluation mode, or evaluating on data whose distribution differs from training, makes BatchNorm apply the wrong statistics, and the running averages can lag behind a rapidly changing network.

## Tradeoffs and failure modes

- **Small batches break BatchNorm.** With few samples, its statistics are noisy estimates. This bites in detection and segmentation, where large images force small batches, and it is the main reason GroupNorm exists.
- **Batch dependence leaks information.** One sample's activations depend on its batchmates, so correlated batches, such as patches from the same scan, violate the assumption that the batch represents the data.
- **LayerNorm discards per-sample scale.** Standardizing each token removes its overall magnitude. For transformers this stabilizes deep residual stacks and handles variable lengths, but absolute scale cannot carry signal through the layer.
- **GroupNorm needs a group count.** Channels per group matter more than the raw count. Too many groups approaches InstanceNorm, which can wash out contrast a task may need.
- **None fix a bad architecture.** Normalization rescales activations; it does not create gradient paths. It complements residual connections rather than replacing them.

## The design lesson

Normalization is a statement about which variation you consider nuisance. BatchNorm treats per-channel shifts across the dataset as nuisance and pays with batch dependence and a train-test switch. LayerNorm and GroupNorm treat per-sample shifts as nuisance and pay by discarding scale information. Choose based on batch size, data correlation, and sequence length. The formula is the easy part; the axes are the design.

**Read next:** Ioffe and Szegedy, "Batch Normalization: Accelerating Deep Network Training by Reducing Internal Covariate Shift" (2015); Ba, Kiros, and Hinton, "Layer Normalization" (2016); Wu and He, "Group Normalization" (2018).
