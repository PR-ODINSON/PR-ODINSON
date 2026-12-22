# Tokenization: BPE merges and vocabulary tradeoffs

**TL;DR:** A tokenizer decides the units a language model actually sees. Byte pair encoding (BPE) learns those units from data by repeatedly merging the most frequent adjacent pair of symbols, starting from characters or bytes. Vocabulary size then trades sequence length against embedding cost and sparsity.

## How BPE learns merges

Start with a corpus split into base symbols: characters in the original subword BPE, or the 256 byte values in byte-level BPE, which can represent any text with no unknown token.

Training is a greedy compression loop:

```
repeat until vocabulary reaches target size V:
    count every adjacent symbol pair in the corpus
    merge the most frequent pair into a new symbol
    record the merge rule, in order
```

If `(t, h)` is most frequent, it becomes `th`, which can later merge with `e` to form `the`. Each merge adds one vocabulary entry. The ordered merge list is the tokenizer: encoding applies rules in learned order, earliest first, and a different order can segment the same word differently.

The result is frequency-shaped: common words become single tokens, rare words split into familiar pieces, and novel strings fall back to fragments or bytes. "Tokenization" might become `token` + `ization`.

## The vocabulary size tradeoff

Vocabulary size `V` pulls both ways. Embeddings cost `V x d` parameters at model width `d`, and the output head usually costs the same again unless weights are tied. At `V = 50,000` and `d = 1,024`, that is about 51 million parameters before any transformer block.

In return, larger vocabularies shorten sequences. Attention grows roughly with the square of sequence length and the KV cache linearly, so fewer tokens save compute and memory. Frequent words also get one well-trained embedding instead of pieces the model must assemble.

Going too far creates sparsity: late-added tokens are rare, so their embeddings get few updates and stay poorly trained. Capacity also goes to near-duplicates, such as capitalisation or leading-space variants learned separately.

## Tradeoffs and failure modes

- **Not neutral preprocessing.** Merges follow corpus frequency, so underrepresented languages split into far more tokens per word, costing more compute and context for the same sentence.
- **Models see tokens, not characters.** Spelling and digit arithmetic suffer because that structure hides inside merged tokens; many tokenizers cap digit chunks at three.
- **Boundaries can fight the task.** A merge gluing a prefix to a stem can make some completions awkward, especially when a continuation tokenizes differently from the prompt.
- **Special tokens are a security surface.** Role or tool-call tokens must never be producible from raw user text, or a user can forge a system turn.
- **Changing the tokenizer changes the model.** Embeddings are tied to token identities, so swapping vocabularies after pretraining is not a drop-in change.

## The design lesson

Pick vocabulary size as an architecture decision. Estimate embedding cost at your model width, measure tokens per word on text matching your users and languages, and check numbers, code, and rare names. BPE is a dial between character and word models; set it from data and compute budget.

**Read next:** Sennrich, Haddow, and Birch, "Neural Machine Translation of Rare Words with Subword Units" (2016); Kudo and Richardson, "SentencePiece: A simple and language independent subword tokenizer and detokenizer for Neural Text Processing" (2018); Radford et al., "Language Models are Unsupervised Multitask Learners" (2019).
