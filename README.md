# Qwen4-35B-A3B on AMD Ryzen AI Max+ 395: Strata vs. the new AI engine Gufo

**Benchmarks with llama.cpp (HIP / Vulkan) and vLLM ROCm, up to one million tokens of context**

Japanese version (Qiita): <https://qiita.com/nabe2030/items/bff6bdb492437a9252f1>

## TL;DR

We ran Qwen4-35B-A3B on a GMKtec EVO-X2 mini PC (AMD Ryzen AI Max+ 395 "Strix Halo", 128 GB unified memory) with four inference engines and compared them.

- **Long context**: finding three records in a ledger of about 1.035M tokens, **Gufo answered in 10 min 47 s**, all three correct. Plain llama.cpp took 1 h 06 min 41 s with Vulkan and 2 h 14 min 43 s with HIP. At about 515K tokens, Gufo took 4 min 09 s, a tuned Strata 12 min 32 s, and llama.cpp 23 to 37 minutes.
- **Generation speed**: at concurrency 1 (one person), Gufo produces about 80 tok/s, roughly twice llama.cpp. With one GPU session, however, Gufo's aggregate output stays flat at 80 tok/s, and at concurrency 32 a request waits 82 s for its first content token. For many users, llama.cpp HIP scales to 122 tok/s at concurrency 32.
- **One long request plus short queries**: with two GPU sessions, short queries sent while Gufo was reading a 515K-token ledger came back in **1.2 s** instead of 124 s. The long request took only 4% longer.
- **OpenCode**: pasting a 930K-token ledger into the prompt took 18 min 38 s and got one of three records wrong. Passing the ledger as a file let Qwen3.8-Flash-Next on Strata answer all three correctly in 15.8 s.
- **Japanese knowledge, vision, and code editing**: JamC-QA (Japanese multiple choice) scored 53.88%, below Qwen3.8-Flash-Next (64.57%). All 13 vision tasks completed and returned faster than on a DGX Spark. Aider Polyglot passed 50 of 225 exercises on the first attempt and 135 within two attempts.

My takeaway: **on this machine, run Gufo with two GPU sessions as the daily engine**, so it can read long documents and still answer everyday questions at the same time. For questions that need Japanese knowledge, Qwen3.8-Flash-Next still has a place.

## Background: Flash-Next on this machine so far

We had been trying to make Qwen3.8-Flash-Next (Flash-Next below) the daily model on the EVO-X2, and it was not a smooth ride.

- **llama.cpp with Vulkan**: short chats worked, but long contexts were not stable, so we moved Flash-Next to a DGX Spark for a while.
- **Strata at 256K**: switching to Strata, which officially supports the Ryzen AI Max+ 395, made 256K contexts stable from OpenCode. ([nabe2030/strata-evo-x2-256k](https://github.com/nabe2030/strata-evo-x2-256k))
- **Strata at 524K**: we then extended the context to 524K tokens and built a daily setup with image input and KV-cache offload to SSD. ([nabe2030/strata-kv-ssd-offload_ryzen-ai-max-395](https://github.com/nabe2030/strata-kv-ssd-offload_ryzen-ai-max-395))

Then Qwen4-35B-A3B arrived. On a DGX Spark, it beat Flash-Next at code editing with thinking enabled ([nabe2030/qwen4-35b-a3b-dgx-spark](https://github.com/nabe2030/qwen4-35b-a3b-dgx-spark)). It has about one third of Flash-Next's parameters and supports up to 1M tokens of context, so it was worth trying on the EVO-X2 too.

We ran Qwen4-35B-A3B on the same machine with four inference engines. A new AI engine, **Gufo**, which has a dedicated runner for Qwen4-35B-A3B, beat the Strata setup we had been building up, by a wide margin on long contexts.

## How LLMs run on AMD GPUs

On NVIDIA GPUs, almost every inference engine runs on CUDA. AMD is different, so here is a quick map.

```mermaid
flowchart TB
    subgraph E["Inference engines"]
        L["llama.cpp"]
        V["vLLM"]
        S["Strata"]
        G["Gufo"]
    end
    subgraph P["GPU platforms"]
        H["ROCm / HIP<br>(AMD compute platform)"]
        K["Vulkan<br>(cross-vendor API)"]
    end
    D["Radeon 8060S<br>(Ryzen AI Max+ 395 iGPU)"]
    L --> H
    L --> K
    V --> H
    S --> H
    G -.-> H
    H --> D
    K --> D
```

- **ROCm** is AMD's GPU compute platform, the counterpart of CUDA.
- **HIP** is ROCm's programming interface. It is close to CUDA, so it is used to port CUDA code to AMD GPUs. llama.cpp's HIP build is essentially its CUDA code compiled with HIP.
- **Vulkan** is a cross-vendor graphics API that can also do compute. llama.cpp's Vulkan build does not need ROCm; on Linux it only needs the GPU driver (Mesa). Since ROCm support for consumer AMD GPUs used to lag, Vulkan was the easy choice, and we had been using it on this machine.
- **llama.cpp** is the most widely used engine for GGUF models, with HIP and Vulkan builds.
- **vLLM** is strong at batching many requests. On a DGX Spark it was the fastest engine for Qwen4-35B-A3B. It has a ROCm build for AMD.
- **Strata** is an engine aimed at running large MoE models such as Flash-Next on GPUs like the Ryzen AI Max+ 395. It is what made Flash-Next usable on this machine. We used v0.2.28 (HIP), which can also load Qwen4-35B-A3B.
- **Gufo** is a new open-source AI engine built specifically for the Ryzen AI Max+ 395, described in the next section.

The line from Gufo to ROCm / HIP is dotted because Gufo's official documentation does not name its GPU platform; HIP is mentioned only in community reports.

Which of HIP and Vulkan is faster depends on the model and settings. When we measured Qwen3.8-27B earlier, they swapped places depending on whether MTP was on. So we measured both builds of llama.cpp here.

## Gufo, the new AI engine

### Built by Ryzen AI Max+ 395 owners

Gufo is an MIT-licensed open-source AI engine announced in September 2026 in the Framework Desktop community ([announcement](https://community.frame.work/t/gufo-the-all-in-one-strix-halo-inference-engine/85083)). Its authors, two Framework Desktop owners, say they got tired of juggling llama.cpp forks tuned for different models and built a vertically integrated engine for the hardware they own.

The principles they listed include:

- Run text, audio, image, and video models in one engine.
- Optimize for 128 GiB machines, while still working on smaller ones.
- Support only the best models for their size, to keep code and testing focused.
- Publish per-model quality reports, and do not share kernels between models.
- Treat concurrency, cancellation, and conversation caching as first-class features.
- Keep production dependencies minimal.

Gufo is a separate engine, not a llama.cpp fork, and it loads GGUF weights. According to the [repository](https://github.com/gufo-org/gufo), one binary serves text, embedding, speech, image, and video models through OpenAI-compatible APIs on Linux and Windows. Supported models include Qwen4-35B-A3B, Qwen3.8-Flash-Next, Qwen3.8-27B, DeepSeek V4 Flash, Qwen3-ASR/TTS, Qwen-Image-2.1 (image generation and editing), and MiniMax H3 (video with sound). Qwen4-35B-A3B support arrived in [v0.40.0](https://github.com/gufo-org/gufo/releases/tag/v0.40.0) on December 4, 2026. We did not test image or video generation here.

### How Gufo works

The diagram covers the parts relevant to these measurements, based on Gufo's documentation and what we confirmed in its source code.

```mermaid
flowchart LR
    C["Client<br>(OpenCode, benchmark client)"] -->|OpenAI-compatible API| A["Front end<br>connection and queue limits"]
    A --> SC["Scheduler<br>assigns a free session"]
    subgraph GPU["Radeon 8060S (96 GiB GPU memory)"]
        SC --> S1["GPU session 1<br>context limit 512K / 1M<br>KV cache and work memory"]
        SC --> S2["GPU session 2<br>(with --sessions 2)"]
        S1 --> R["Qwen4-35B-A3B runner<br>model-specific kernels + MTP drafting"]
        S2 --> R
        W[("Model weights<br>(GGUF, shared across sessions)")] --- R
    end
    R -->|generated tokens| C
```

- **Model-specific runner**: each model has its own runner and kernels, rather than a generic set of building blocks shared by all models. Reading a 1M-token input at around 1,700 tok/s is likely a result of this.
- **MTP drafting**: the MTP layer that ships with Qwen4-35B-A3B predicts the next few tokens, and the main model verifies them in one pass. About 55% of drafted tokens were accepted in our runs.
- **GPU sessions**: `--sessions` sets how many requests are processed at once, and `--context` sets the context limit of each session. Adding sessions shares the model weights; only per-session KV cache and work memory grow. When all sessions are busy, new requests wait in a queue. Our throughput runs used one session.
- **Conversation cache**: Gufo keeps a conversation cache for harnesses like OpenCode that resend long conversations (we disabled it for the speed and long-context runs).

Gufo sends a role-only "start" event before the first content token: immediately if the request can run, or after 5 s for a queued request. This matters for how we count waiting time below.

## Setup and method

| Item | Details |
|---|---|
| Machine | GMKtec EVO-X2 (AMD Ryzen AI Max+ 395, Radeon 8060S, 128 GB memory) |
| GPU memory | 96 GiB assigned in BIOS (about 30 GiB left for the OS) |
| Model | Qwen4-35B-A3B. unsloth GGUF UD-Q4_K_XL (two parts) shared by llama.cpp, Strata, and Gufo. vLLM used the official FP8 model |
| llama.cpp | upstream at the time of testing. HIP (aace1f5), Vulkan (a9d9b7e) |
| vLLM | official ROCm nightly (0.35.0rc1.dev376) |
| Strata | v0.2.28 (HIP) |
| Gufo | v0.40.0 |

[Pinned model revision](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/85a51187d937d87d799be9a10fa30732ee31432c) · [Strata v0.2.28](https://github.com/Niko1221/Strata/releases/tag/v0.2.28) · [Gufo v0.40.0](https://github.com/gufo-org/gufo/releases/tag/v0.40.0)

We used the four standard axes of our lab (IoT Media Laboratory), plus long-context tests as the main topic:

1. **Generation speed**: 200 ShareGPT conversations at several concurrency levels (`vllm bench serve`)
2. **Japanese knowledge**: JamC-QA (2,309 multiple-choice questions about Japan)
3. **Vision**: our own 13 tasks on 8 real photos
4. **Code editing**: Aider Polyglot (225 exercises)

For the speed runs, the client ran on a separate machine and sent requests over the network. **Prompt caching was disabled for every engine**, because a warm cache skips prefill and makes an engine look faster than it is. We confirmed the cache was off by sending the same request twice and by checking server counters. Each condition was measured once.

## Generation speed: Gufo for one user, llama.cpp HIP for many

Concurrency is the number of requests the client keeps in flight. Concurrency 1 to 4 corresponds to one person; 8 and above to a team sharing one machine.

![Concurrency vs. aggregate output. Gufo stays at about 80 tok/s. llama.cpp HIP passes Gufo at concurrency 4 and reaches 122 tok/s at 32. vLLM reaches 67 tok/s at 32.](figures/fig1_throughput.png)

| Engine | c=1 | 2 | 4 | 8 | 16 | 32 |
|---|---:|---:|---:|---:|---:|---:|
| Gufo (1 GPU session) | **80.18** | **80.55** | 80.66 | 80.83 | 80.13 | 80.42 |
| llama.cpp HIP | 42.48 | 64.90 | **88.01** | **100.62** | **118.77** | **122.29** |
| llama.cpp Vulkan | 45.49 | 63.97 | 84.38 | 99.58 | 86.72 | 98.17 |
| vLLM ROCm (FP8) | 16.09 | 25.59 | 33.74 | 38.35 | 53.59 | 66.66 |

Units are tok/s (total generated tokens of 200 requests divided by wall time). All 200 requests completed in every condition.

**At concurrency 1 and 2, Gufo is the fastest**, about twice llama.cpp. MTP drafts are accepted around 55% of the time, which speeds up a single request.

With one GPU session, however, Gufo's aggregate output stays at 80 tok/s regardless of concurrency, because it processes one request at a time. The cost shows up as waiting time.

![Concurrency vs. time to the first content token. Gufo is 0.17 s at concurrency 1 but 82 s at 32. llama.cpp stays at 1.2 to 1.4 s even at 32.](figures/fig2_ttft.png)

Gufo's median time to the first content token grew from 0.17 s at concurrency 1 to 7.8 s at 4 and 82 s at 32. llama.cpp adds slots as concurrency rises, so it starts answering within 1.2 to 1.4 s even at 32. HIP also overtakes Gufo in aggregate output at concurrency 4 and reaches 122 tok/s at 32.

HIP and Vulkan are about even up to concurrency 8; above that HIP is ahead. Vulkan dipped at 16 and recovered at 32 (one run each). vLLM rose steadily with concurrency to 66.66 tok/s at 32 but stayed below both llama.cpp builds and Gufo at every level. vLLM was started with a maximum of 16 concurrent sequences for c=1 to 16 and 32 for c=32.

Because the benchmark client counts Gufo's role-only start event as the first token, Gufo's waiting times in the table and figure were recomputed to the first content token.

## Long context: reading a one-million-token ledger

### Finding three records in a ledger

We built a ledger whose rows are all different and asked for the codes of three records near the beginning, middle, and end, with thinking set to high. 39,421 rows come to about 1.035M tokens; half of it, 19,623 rows, to about 515K tokens.

![Time to answer. At about 515K tokens: Gufo 4m 09s, tuned Strata 12m 32s, Vulkan 23m 37s, HIP 36m 53s. At about 1.035M tokens: Gufo 10m 47s, Vulkan 1h 06m 41s, HIP 2h 14m 43s.](figures/fig3_ledger.png)

| Engine | ~515K tokens | ~1.035M tokens |
|---|---:|---:|
| Gufo | **4 min 09 s** | **10 min 47 s** |
| Strata (tuned) | 12 min 32 s | not measured |
| llama.cpp Vulkan | 23 min 37 s | 1 h 06 min 41 s |
| llama.cpp HIP | 36 min 53 s | 2 h 14 min 43 s |

Prompt cache was 0 in every run, and every answer was 3/3 correct. HIP at 1.035M tokens first hit a 2-hour limit after reading 94% of the input; the table shows the rerun with a 3-hour limit.

Even plain llama.cpp read a million-token input to the end and answered correctly, a big step from the days when Flash-Next was unstable on long contexts. It is slow, though. Prefill speed was 365 tok/s (Vulkan) and 234 tok/s (HIP) at about 515K tokens, and 260 tok/s (Vulkan) and 129 tok/s (HIP) at about 1.035M tokens. The longer the input, the slower the reading.

On long inputs, Vulkan was faster than HIP. HIP is often said to be better at long prefill, but with this model and these versions it was the other way around.

### Compared with Strata

Before the ledger tests, we compared against Strata with an input that hides three lookup keys in repeated filler text.

| Limit | Model and engine | Input tokens | Time to answer |
|---|---|---:|---:|
| 512K | Flash-Next + Strata (current daily setup) | 515,090 | 8 min 48 s |
| 512K | Qwen4-35B-A3B + Strata (defaults) | 515,060 | 28 min 19 s |
| 512K | Qwen4-35B-A3B + Gufo | 515,060 | **3 min 54 s** |
| 1M | Qwen4-35B-A3B + Strata (defaults) | 1,035,060 | 83 min 56 s |
| 1M | Qwen4-35B-A3B + Gufo | 1,035,060 | **10 min 09 s** |

Prompt cache was 0 and all answers were 3/3 correct.

Given the same ~1.035M tokens, Gufo answered in about one eighth of Strata's time. Most of the gap was prefill: 1,702 tok/s for Gufo versus 206 tok/s for Strata. Generation also differed (84.3 vs. 18.7 tok/s), but the answers are short, so it matters less.

Strata had room for tuning. Its defaults left zero slots for the expert cache, so we set `--mmap-experts` with 10,240 slots and tuned the GPU kernels, which cut a 66K-token version of the same test from 140.66 s to 83.84 s. Adding a Q8 MTP raised generation from 52.5 to 58.7 tok/s, but time to answer stayed at 84.00 s, against 23.16 s for Gufo. On the 515K-token ledger, the tuned Strata still took about three times as long as Gufo.

**Qwen4-35B-A3B on Gufo clearly beat the Strata setup we had been building on long contexts.** Even against our daily Flash-Next on Strata, the 512K test dropped from 8 min 48 s to 3 min 54 s.

## One long request and short queries at the same time

What I want from this machine is to run one long OpenCode job while still answering other short questions. As shown above, Gufo with one GPU session processes one request at a time, so short queries wait while it reads a long ledger.

Gufo lets you set the number of GPU sessions at startup. With two, it shares the model weights and processes two requests in parallel. We sent ten short queries (thinking off, at most 32 tokens) every 30 seconds while Gufo read the 515K-token ledger.

![Short queries while Gufo reads a 515K-token ledger. Median time to first content token: 124.4 s with one GPU session, 1.2 s with two.](figures/fig4_sessions.png)

| GPU sessions | Ledger answer | Long request time | Short queries returned before the long request finished | Time to first content token for short queries sent during prefill (median of 9) | Peak VRAM |
|---:|---:|---:|---:|---:|---:|
| 1 | 3/3 | 248.47 s | 0/10 | 124.42 s | 43.71 GiB |
| 2 | 3/3 | 259.19 s | **10/10** | **1.23 s** | 41.83 GiB |

With one session, no short query returned until the long request finished. With two, all ten returned during the long request, about 1.2 s to the first content token. The long request took 10.72 s (4%) longer, and peak VRAM did not increase.

That makes Gufo a realistic daily engine.

## Using it from OpenCode: pass the ledger as a file

Next, instead of calling the API directly, we asked the OpenCode harness (v2.0.24) to "look up three records in the ledger and write them to answer.json". OpenCode sends the request to the model and reads or writes files according to the model's tool calls. The ledger had 35,055 rows, passed in two ways.

| Model and engine | How the ledger was passed | Time | Correct | Largest single request input |
|---|---|---:|---:|---:|
| Qwen4-35B-A3B + Gufo | pasted into the prompt | 18 min 38 s | 2/3 | 926,603 tokens |
| Flash-Next + Strata | given as a file | **15.80 s** | **3/3** | 7,107 tokens |

With the ledger pasted, Qwen4-35B-A3B on Gufo read about 930K tokens and wrote the file, but put the code of record 7,803 into record 18,228 in the middle. OpenCode's title-generation request also read about 920K tokens and took about 550 s; it ran alongside the main request, so it does not simply add to 18 min 38 s.

Given a file, OpenCode searched for and read only the rows it needed, so the largest request was 7,107 tokens. Model and engine also differ here, so this is not only an effect of how the ledger was passed. Still, for checking local documents, passing a file cuts both input and waiting time by orders of magnitude.

In both runs, the first requests (title generation and the first main request) had zero cached tokens. Later requests in the same job reused the shared prefix (927,864 tokens on Gufo; 6,835 and 7,085 tokens on Strata). This is how harnesses normally behave, so it is included in the times.

We also ran short tasks: three CSV-to-JSON conversions and three Python code fixes, once each, at 512K with thinking high. JSON was graded by exact match and code by three tests per task.

| Model and engine | Passed | Total time for 6 tasks |
|---|---:|---:|
| Qwen4-35B-A3B + Gufo | 6/6 | **103.05 s** |
| Flash-Next + Strata | 6/6 | 208.83 s |
| Qwen4-35B-A3B + Strata (defaults) | 6/6 | 251.06 s |
| Qwen4-35B-A3B + Strata (tuned) | 5/6 | 141.84 s |

The tuned Strata failed a ranking task with ties (the spec says two people tied for first are followed by third; it returned second). Six tasks are sensitive to run-to-run variation, so treat this as a small sanity check close to everyday work.

## Japanese, vision, and code editing

These measure the model itself. llama.cpp, Strata, and Gufo load the same GGUF, so model capability is basically the same; we measured with Gufo.

### Japanese knowledge (JamC-QA)

All 2,309 questions, with three fixed examples from the dev set, thinking off, temperature 0.

| Environment | Correct | Accuracy |
|---|---:|---:|
| Ryzen AI Max+ 395, Qwen4-35B-A3B + Gufo (Q4) | 1,244/2,309 | 53.88% |
| DGX Spark, Qwen4-35B-A3B (FP8) | 1,265/2,309 | 54.79% |
| DGX Spark, Flash-Next (NVFP4) | 1,491/2,309 | 64.57% |

Despite different quantization and engines, the two Qwen4-35B-A3B runs are within one point. Flash-Next is about ten points ahead. On 300 questions shared with an earlier run on this machine, Qwen4-35B-A3B got 155 (51.67%) and Flash-Next on Strata 198 (66.00%); 27 were correct only for Qwen4-35B-A3B and 70 only for Flash-Next. Flash-Next is stronger on Japanese knowledge.

### Vision

Same eight photos as before: five descriptions, five JSON extractions, and three safety-gear checks. The table shows average response time per request.

| Environment | Description (5) | JSON (5) | Safety gear (3) |
|---|---:|---:|---:|
| Ryzen AI Max+ 395, Qwen4-35B-A3B + Gufo | **10.68 s** | **2.41 s** | **3.16 s** |
| DGX Spark, Qwen4-35B-A3B | 17.89 s | 3.31 s | 6.77 s |
| DGX Spark, Flash-Next | 50.46 s | 18.23 s | 18.27 s |

All 13 tasks completed, and all 8 JSON outputs parsed. Head counts in the safety-gear photos (1, 4, 2) matched our records. The third photo does not show feet, so safety shoes were not graded. Timing differences include the whole stack: GPU, quantization, and engine.

### Code editing (Aider Polyglot)

The same 225 exercises as the DGX Spark run, with thinking high and the whole edit format. We compare exercises passed on the first attempt and cumulatively after one more chance to fix.

![Aider Polyglot, 225 exercises. Qwen4-35B-A3B + Gufo on Ryzen AI Max+ 395: 50 first attempt, 135 within two. Qwen4-35B-A3B on DGX Spark: 45 and 139. Flash-Next on DGX Spark: 73 and 128.](figures/fig5_aider.png)

| Setup | First attempt | Within 2 attempts |
|---|---:|---:|
| Ryzen AI Max+ 395, Qwen4-35B-A3B + Gufo | 50/225 (22.22%) | 135/225 (60.00%) |
| DGX Spark, Qwen4-35B-A3B | 45/225 (20.00%) | 139/225 (61.78%) |
| DGX Spark, Flash-Next (earlier run) | 73/225 (32.44%) | 128/225 (56.89%) |

Qwen4-35B-A3B gave nearly the same results on both machines. Against Flash-Next, it passed 23 fewer on the first attempt and 7 more within two. If you can feed test results back for a fix, Qwen4-35B-A3B gets more exercises through.

The output limit per response was 32,768 tokens including thinking. 27 exercises (30 responses) hit this limit and were cut off; 4 of them eventually passed. We did not check whether a higher limit would have helped, so read these numbers as results at a 32,768-token output limit. The 225 exercises took 11 h 05 min 29 s.

## Discussion

### Long-context usability is decided by prefill speed

The biggest gap was not in generation but in prefill. Generation differed by about 2x, while the time to read a million-token input differed 6 to 12x between Gufo and llama.cpp, and 8x against Strata with default settings. In long-context work, the input is far longer than the answer, so most of the waiting is reading time.

The same reason explains why tuning Strata's kernels and adding MTP barely shortened a search that returns a short answer. When choosing an engine for long contexts, look at prefill tok/s and time to answer on real documents, not generation tok/s.

### Gufo is built to push one request through fast; parallelism comes from sessions

Gufo looks designed to finish a single request as fast as possible. One request gets fast prefill and fast generation, but with one session, aggregate output is fixed at 80 tok/s and waiting time piles up when requests overlap.

llama.cpp batches requests, so each one is slower, but aggregate output grows with concurrency and waiting time stays short. For 10 or 20 people sharing one machine, plain llama.cpp HIP is the better fit.

Gufo's GPU sessions bridge the gap. Two sessions were enough for "one long job plus everyday questions", the typical use for an individual or a small team. How many sessions to run, and how much the long request slows down, depends on your workload.

### Plain llama.cpp works, but a dedicated engine still matters

On ROCm or Vulkan, plain llama.cpp read a million-token input to the end and answered correctly. AMD's software stack has clearly come a long way since Flash-Next was unstable on long contexts.

Still, the difference is "one to two hours" versus "ten minutes". The former works for a benchmark but not as a daily tool. For daily long-context work on this machine, an engine tuned for the model makes a real difference. Which of HIP and Vulkan is faster also flipped between short chats and long inputs. On AMD GPUs, you have to measure per model and per workload.

### Faster engines do not remove the need to choose a model

What an engine cannot change is the model's capability. Qwen4-35B-A3B passed more Aider exercises than Flash-Next when allowed a fix, but scored about ten points lower on Japanese knowledge, and mixed up one record when given a 930K-token paste in OpenCode.

On this machine, I will run Qwen4-35B-A3B on Gufo with two GPU sessions for long-document work and everyday questions, pass documents as files where possible, and check the resulting files with tests or cross-checks. For questions that need Japanese knowledge, I will keep Flash-Next in the mix.

## GembaBench: agentic server-operations tasks

We also compared Qwen4-35B-A3B + Gufo with Qwen3.8-Flash-Next + Strata on [GembaBench](https://github.com/nabe2030/gembabench), a hands-on benchmark of server audit, forensics, upgrade planning, upgrades, containment, and code fixes run through OpenCode. Flash-Next + Strata scored 5 points higher on the sum of medians (161 vs. 156 of 166), mainly on the audit and forensics tasks, while Gufo was faster on 4 of 6 tasks. See [GEMBABENCH.md](GEMBABENCH.md) for the full report.

## Data

Aggregated results are in [`data/`](data/):

- `throughput.csv`: generation speed by engine and concurrency (aggregate tok/s, median time to first content token, median TPOT)
- `long_context.csv`: long-context tests (input tokens, time to answer, prefill and decode tok/s, correct answers)
- `gufo_sessions.csv`: Gufo with one and two GPU sessions
- `aider.csv`, `jamcqa.csv`: model capability results
- `scripts/make_figures.py`: regenerates the figures in `figures/`. Values are embedded in the script; run it from the repository root.
- `scripts/make_figures_gembabench.py`: regenerates the GembaBench figures (`figures/gembabench_*.png`) in the same way.

## License

Text, figures, and data in this repository are released under the Apache License 2.0. Model weights and third-party software keep their own licenses.
