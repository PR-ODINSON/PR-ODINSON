# Weight decay is not L2 under Adam (AdamW)

**TL;DR:** With plain SGD, adding an L2 penalty to the loss and decaying weights directly are the same update. With Adam they are not, because Adam rescales each coordinate's gradient by its running second moment. AdamW fixes this by applying decay outside the adaptive step, so every weight shrinks at the intended rate regardless of its gradient history.

## Why SGD hides the difference

L2 regularization adds `(lambda / 2) ||theta||^2` to the loss, so the gradient gains a term `lambda * theta`. An SGD step then reads:

```
theta <- theta - lr * (grad + lambda * theta)
       = (1 - lr * lambda) * theta - lr * grad
```

The second form is weight decay: shrink the weight by a fixed fraction, then step. Under SGD the two are algebraically identical, which is why the names are used interchangeably in older code.

## What Adam changes

Adam does not step along the raw gradient. It keeps exponential averages `m` of the gradient and `v` of its square, then steps by roughly `lr * m_hat / (sqrt(v_hat) + eps)`. If the L2 term is folded into the gradient, it gets divided by `sqrt(v_hat)` too. A coordinate with large, frequent gradients has a large `v`, so its decay term is shrunk and it barely decays. A coordinate with small or rare gradients has a small `v`, so the same nominal `lambda` produces a much stronger pull toward zero. The regularization strength becomes an accident of gradient scale, varying per parameter and over time. In practice this made L2 in Adam surprisingly ineffective, and tuning `lambda` behaved unpredictably across layers.

AdamW decouples the two operations:

```
theta <- theta - lr * (m_hat / (sqrt(v_hat) + eps) + lambda * theta)
```

The adaptive term handles the loss gradient, and the decay term shrinks the weight directly, outside the per-coordinate rescaling. Every weight now decays at rate `lr * lambda` per step, as intended. Implementations differ in whether the learning rate multiplies `lambda`, so check the convention before copying a value between frameworks.

## Tradeoffs and failure modes

- **Decay is not free capacity control.** Too much decay fights fitting and can undertrain large models; too little loses the generalization benefit. The useful range is narrow enough that `lambda` deserves its own sweep, separate from learning rate.
- **Not every parameter should decay.** Biases and normalization gains and shifts are usually excluded, since shrinking them toward zero has no clear capacity meaning and can hurt. Parameter groups exist largely for this split.
- **Interaction with the schedule.** If decay is multiplied by `lr`, a cosine schedule also anneals decay late in training. That is often desirable, but it means `lambda` values do not transfer across schedules or batch sizes.
- **Scale invariance complicates intuition.** For weights followed by normalization, the function depends on direction more than magnitude, so decay mostly controls the effective learning rate of the direction. The simple shrinkage story is incomplete there.

## The design lesson

Equivalences that hold for one optimizer can silently break when the update rule changes. When a regularizer is meant to act on the parameter itself, apply it to the parameter, not through a gradient path that another mechanism rescales. Check where each term enters the update, not just what the loss function says.

**Read next:** Loshchilov and Hutter, "Decoupled Weight Decay Regularization" (2019); Kingma and Ba, "Adam: A Method for Stochastic Optimization" (2015); Zhang et al., "Why Are Adaptive Gradient Methods Not Better than SGD?" (2020).
