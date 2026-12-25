# Multi-head attention: why split heads at all

**TL;DR:** One attention head produces one weighted average per token, so it asks one kind of question at a time. Multi-head attention runs several smaller heads in parallel, each in its own subspace, then concatenates them. Different heads track different relations in the same layer, for roughly the same compute.

## One head, one mixture

With token representations `X` of shape `n x d_model`, a single head computes `softmax(Q K^T / sqrt(d_k)) V`. Each output row is a convex combination of value vectors, with weights set by one similarity score per pair of tokens.

That forces a compromise. A token might need the previous token for syntax, a distant noun for coreference, and a section delimiter. One set of weights must serve all three, and since softmax weights sum to 1, raising one source lowers the others. Retrieved values also blend in one space before the next layer can separate them.

## The mechanism

Multi-head attention splits the model dimension across `h` heads, each with its own projections:

```
head_i = Attention(X W_Qi, X W_Ki, X W_Vi)
MultiHead(X) = Concat(head_1, ..., head_h) W_O
```

In the original transformer, `d_model = 512` and `h = 8`, so each head works in `d_k = d_v = 64` dimensions. The output projection `W_O` maps the concatenated 512 dimensions back to 512.

The cost argument is the elegant part. Eight heads of dimension 64 cost about the same as one head of dimension 512, because total projection size is unchanged: `h x d_model x d_k = d_model x d_model` when `h x d_k = d_model`. You are not buying extra capacity so much as partitioning the same capacity into independent retrieval channels.

With separate projections, heads can specialise. Trained transformers contain heads that attend to the previous token, follow syntactic relations, or fixate on the first token. None of that is programmed in. Separate softmaxes remove the compromise: each head's weights sum to 1 alone, so one can be sharp and local while another stays broad.

## Tradeoffs and failure modes

- **Heads are not all useful.** Pruning studies show many heads in a trained model can be removed with little loss, and some learn near-duplicate patterns. Head count is capacity you may not fully use.
- **Smaller heads, weaker matching.** Splitting reduces `d_k`, so each head computes similarity in a lower-dimensional space. Too many heads means each one expresses only coarse matching criteria.
- **Memory scales with heads.** There are `h` score matrices of size `n x n`, a real memory cost in naive implementations even when arithmetic is comparable. IO-aware kernels such as FlashAttention address part of this.
- **Interpretation is slippery.** A head's attention pattern shows where it looks, not what it extracts. The value and output projections decide what actually flows, so attention maps alone can mislead.

Multi-query and grouped-query attention share keys and values across heads to shrink the KV cache, trading some quality for cheaper decoding.

## The design lesson

When one mechanism must serve several competing purposes, split it into parallel copies with separate parameters and let each specialise, provided the split keeps total cost roughly constant. The same pattern appears in grouped convolutions and mixture of experts. Ask of any single shared bottleneck whether its outputs are forced to average things that should stay separate.

**Read next:** Vaswani et al., "Attention Is All You Need" (2017); Michel, Levy, and Neubig, "Are Sixteen Heads Really Better than One?" (2019); Voita et al., "Analyzing Multi-Head Self-Attention" (2019).
