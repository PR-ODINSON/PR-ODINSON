# FastAPI serving patterns for model endpoints

**TL;DR:** A model endpoint is a queue in front of expensive compute, wrapped in validation. FastAPI gives typed request and response schemas, dependency injection, and async support, but the patterns that keep it correct are boring ones: load the model once at startup, keep blocking inference off the event loop, bound concurrency and payload size, and separate liveness from readiness.

## Load once, validate at the edge

Loading weights inside a handler repeats disk reads on every request. Load them in the application lifespan instead, keep model and preprocessing state in one object, and close it on shutdown. Startup then fails loudly if weights are missing.

Define request and response models with Pydantic so malformed input is rejected before it reaches the model, with shapes, lengths, and ranges constrained in the schema. Carry the model version in every response, so a bad deploy is traceable from one logged response.

## Async is not parallelism

FastAPI runs `async def` handlers on the event loop. A synchronous inference call inside one blocks every other request handled by that worker, including health checks. Plain `def` handlers run in a thread pool instead, which suits CPU bound inference that releases the GIL in native libraries. For genuinely async work, such as calling another service, `async def` is the right tool.

The capacity maths is Little's law: concurrency `L = lambda x W`, where `lambda` is requests per second and `W` is mean latency in seconds. At 50 requests per second and 0.2 seconds per prediction, about 10 predictions are in flight on average. If one worker runs one prediction at a time, that load needs roughly 10 workers, threads, or replicas, and tail latency needs headroom above the mean.

Dynamic batching trades latency for throughput: wait a few milliseconds, group requests, run one batched forward pass, split the results. It pays when per request overhead is high, and hurts under sparse traffic, where the wait is pure added latency.

## Tradeoffs and failure modes

- **Unbounded queues hide overload.** Accepting every request turns a traffic spike into timeouts for everyone. Cap in flight work and return 429 or 503 with a retry hint when saturated.
- **No timeout, no deadline.** Set client and server timeouts, and check remaining budget before expensive steps. Work finished after the caller gave up is wasted compute.
- **Health checks that lie.** Liveness should only say the process is up. Readiness should say the model is loaded and able to serve, so load balancers do not route to a cold replica.
- **Oversized payloads.** Images and long texts need explicit size limits and streaming where appropriate, or memory becomes the failure mode.
- **Silent version drift.** Preprocessing, tokenizers, and label ordering are part of the model. Version and ship them together, and log the version on every prediction.
- **Blocking the event loop.** One synchronous call in an async handler can stall the whole worker while looking fine in single request tests.

## The design lesson

Treat the endpoint as a contract plus a queue. The contract is typed schemas, explicit errors, and a model version in every response. The queue is bounded concurrency, timeouts, and backpressure, sized from Little's law rather than hope. FastAPI makes the contract easy to write; the queue discipline is still the designer's job.

**Read next:** Crankshaw et al., "Clipper: A Low-Latency Online Prediction Serving System" (2017); Gujarati et al., "Serving DNNs like Clockwork: Performance Predictability from the Bottom Up" (2020); Romero et al., "INFaaS: Automated Model-less Inference Serving" (2021).
