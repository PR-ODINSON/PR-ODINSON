# Self-attention as a soft dictionary lookup

**TL;DR:** Self-attention lets every token in a sequence retrieve information from every other token, including itself. Each token advertises what it contains (a key), asks for what it needs (a query), and hands over a payload (a value). The output is a weighted average of values, where the weights come from how well each query matches each key. It is a dictionary lookup made soft and differentiable.

## From hard lookup to soft lookup

An ordinary dictionary lookup is discrete: given a query key, you find the one matching entry and return its value. That is not differentiable, so gradient descent cannot learn what to look up. Attention relaxes both parts. Keys need not match exactly, only be similar, and instead of returning a single value it returns a mixture of all values, weighted by similarity.

Concretely, stack the token representations into a matrix `X` of shape `n x d_model`, and project them three ways with learned matrices:

```
Q = X W_Q    K = X W_K    V = X W_V
Attention(Q, K, V) = softmax(Q K^T / sqrt(d_k)) V
```

Row `i` of `Q K^T` holds the dot product of token `i`'s query with every token's key: a score for how relevant each token is to token `i`. Softmax turns those scores into weights that sum to 1, and multiplying by `V` forms the weighted average of values. The output for token `i` is therefore a summary of the whole sequence, biased toward whatever its query went looking for.

Two details matter. First, the division by `sqrt(d_k)`: dot products grow in magnitude with `d_k`, which would push softmax into its saturated region where gradients nearly vanish. Scaling keeps scores where softmax stays responsive. Second, queries, keys, and values are separate projections of the same input. A token can advertise one thing (its key), search for something else (its query), and deliver a third thing when found (its value). That separation is where much of the expressive power lives.

## Tradeoffs and failure modes

- **Quadratic cost.** The score matrix is `n x n`, so compute and memory grow with the square of sequence length. This is the central constraint that later work (sparse patterns, FlashAttention, state-space models) tries to escape.
- **No built-in order.** Without positional information, attention is permutation equivariant: shuffle the input tokens and the outputs shuffle identically. Word order, pixel position, and time must be injected separately, which is why positional encodings exist.
- **Softmax dilution.** Weights must sum to 1, so as sequences grow longer, attention mass spreads thinner and a single relevant token can be drowned out unless its score grows to compensate. Sharp retrieval over very long contexts is genuinely hard for this mechanism.
- **Averaging blurs.** The output is a convex combination of values, so it cannot directly copy one token exactly or count occurrences. Stacked layers and multiple heads work around this, but the single-layer operation is a mixer, not a router.

## The design lesson

The lasting idea is content-based addressing: instead of wiring fixed connections between positions, as a convolution does, let the data decide which positions communicate, and make that decision differentiable so it can be learned. The price is quadratic cost and no free notion of order or locality. Almost every sequence architecture since negotiates with that price: keep the lookup, but make it cheaper, sparser, or structured.

**Read next:** Vaswani et al., "Attention Is All You Need" (2017); Bahdanau, Cho, and Bengio, "Neural Machine Translation by Jointly Learning to Align and Translate" (2015).
