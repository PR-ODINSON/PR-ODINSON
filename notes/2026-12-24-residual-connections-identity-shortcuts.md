# Residual connections: why identity shortcuts train 100+ layer networks

**TL;DR:** A residual block does not learn a full transformation. It learns a correction to its input: `y = x + F(x)`. That addition gives gradients a direct path backwards and makes the identity function trivial to represent.

## The degradation problem

Before residual networks, stacking more layers could make training error worse, not just test error, which ruled out overfitting. A 56-layer plain network could train worse than a 20-layer one, even though it could in principle copy the shallower model and set the extra layers to identity. Gradient descent struggled to find that identity through nonlinear layers, and gradients through many Jacobians tended to shrink or explode.

## The mechanism

A residual block computes:

`y = x + F(x, W)`

where `F` is usually two or three convolutions with normalisation and nonlinearities. If the optimal mapping is close to identity, the block only has to push `F(x)` towards zero, which weight decay and small initialisation already favour.

The gradient story is the important part. For a loss `L`:

`dL/dx = dL/dy x (I + dF/dx)`

The identity term `I` passes the gradient reaching `y` back to `x` unchanged, plus whatever flows through `F`. Across many blocks there is always a path of identity terms only. Unrolling the recurrence:

`x_L = x_l + sum of F_i(x_i)` over blocks `i = l` to `L - 1`

Later features are the earlier features plus a sum of corrections, and the gradient with respect to `x_l` contains the gradient with respect to `x_L` directly, undiminished by depth.

When dimensions change, the shortcut needs a projection: `y = W_s x + F(x)`, usually a 1x1 convolution. Identity shortcuts are preferred where shapes allow, because projections add parameters and can block the clean gradient path.

## Tradeoffs and failure modes

- **Activation growth.** Because each block adds to the stream, activation magnitude can grow with depth. Normalisation placement matters: pre-activation designs, which normalise before each convolution and keep the shortcut completely clean, train deeper networks more reliably than the original post-activation layout.
- **The correction can dominate.** If `F(x)` grows large relative to `x`, the block is no longer a small refinement and the benefits fade. Scaling the residual branch, as some transformer variants do, is one control.
- **Memory and compute still scale.** Residuals fix optimisation, not cost, and they do not fix badly scaled activations without normalisation and sensible initialisation.
- **Bottleneck tradeoffs.** For deep variants, 1x1 convolutions compress channels before the expensive 3x3 convolution and expand them after. This cuts compute sharply, but the compressed representation can lose information if the bottleneck is too narrow.

## The design lesson

Make the default behaviour of a block the identity, and let learning spend its effort on the deviation. Transformer blocks are residual streams with attention and MLP corrections added in, for the same reason. When a deep model will not train, ask whether gradients have a route that does not depend on every layer behaving well.

**Read next:** He et al., "Deep Residual Learning for Image Recognition" (2016); He et al., "Identity Mappings in Deep Residual Networks" (2016); Veit et al., "Residual Networks Behave Like Ensembles of Relatively Shallow Networks" (2016).
