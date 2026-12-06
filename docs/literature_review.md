# Literature review and implementation relationship

These references inform design choices. We do not reproduce their published accuracy numbers, claim to implement their complete systems, or bundle their model weights.

| Primary source | Relevant idea | VoiceGuard implementation and boundary |
| --- | --- | --- |
| Cohen, Havelund, Omer, Peled, [Temporal Guardrails for LLM Conversations: A Runtime Verification Framework](https://aiverification.org/2026/talks/paper1/), SAIV 2026 | Ground conversational language into propositions and monitor past-time temporal policies. | Separate grounding from named deterministic temporal checks. No general ptLTL parser or reproduction of TemporalGuard experiments. |
| Zhao et al., [BabelSafe: A Policy-Grounded Multilingual Safety Benchmark for LLMs](https://arxiv.org/abs/2605.00689), 2026 | Policy-grounded multilingual evaluation and BabelGuard variants. | Include English/Hindi/Arabic diagnostic cases and distinct illustrative policy profiles. No regulatory validation or BabelGuard deployment is claimed. |
| Inan et al., [Llama Guard: LLM-based Input-Output Safeguard for Human-AI Conversations](https://arxiv.org/abs/2312.06674), 2023 | A safety taxonomy can classify inputs and outputs with adaptable categories. | Separate customer injection attempts from agent harmful behavior; configurable category definitions for optional model grounding. Llama Guard weights are not used. |
| Ray et al., [τ-Voice: Benchmarking Full-Duplex Voice Agents on Real-World Domains](https://arxiv.org/abs/2603.13686), 2026 | Ground task verification in environment state and evaluate interaction dynamics. | Check payment claims against backend events and measure timing separately. No τ-Voice task runs, simulator, or equivalent voice benchmark scores. |

The earlier discussion also mentioned Hamming, Evalgent, and Future AGI as commercial evaluation references. This implementation does not depend on those products and makes no comparative performance claim.

The optional local adapter follows Ollama's official [chat API](https://docs.ollama.com/api/chat) and [structured-output documentation](https://docs.ollama.com/capabilities/structured-outputs): it sends a JSON schema, disables streaming, and validates returned evidence. A JSON schema only constrains structure; it does not establish semantic correctness. The initial Phi experiment timed out. The strengthening pass measured real Qwen3 4B inference; see the frozen evaluation and error analysis in [semantic evaluation](semantic_evaluation.md).

Primary abstracts and official protocol pages were checked during implementation. Full paper reproductions, independent model comparisons, artifact license review for future weight downloads, and regulatory source analysis remain future work.


## Implemented local model

The strengthening pass uses [Qwen3 4B](https://huggingface.co/Qwen/Qwen3-4B), distributed by [Ollama as a Q4_K_M model](https://ollama.com/library/qwen3:4b) under Apache-2.0. The model artifact is approximately 2.5 GB and is not bundled in the source repository. Decode parameters, installed digest, prompt hash, and evaluation predictions are recorded with the results. [Ollama's thinking controls](https://docs.ollama.com/capabilities/thinking) support disabling reasoning output for this classification path; that setting is explicit rather than relying on a changing model default.

Model-vendor capability claims are not treated as project accuracy. The project's own frozen 40-case authored evaluation measures English/Hindi/Arabic classification, including paraphrases, negation, quotations, and injection attempts. Its limitations are reported alongside the scores.
