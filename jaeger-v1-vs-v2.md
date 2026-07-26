# Jaeger v1 vs v2

## Summary

| | v1 | v2 |
|---|---|---|
| Core | Custom Go services | Built on the OpenTelemetry Collector |
| Binaries | Separate `agent`, `collector`, `query`, `ingester` | Single `jaeger` binary, roles set via config |
| Config | Per-binary CLI flags | One OTel-Collector-style YAML (`receivers`/`processors`/`exporters`/`extensions`) |
| Protocol | Jaeger protocol native, OTLP via translation | OTLP native end-to-end, no translation layer |
| Client libs | Jaeger client SDKs | OpenTelemetry SDKs (Jaeger clients archived) |
| Status | **EOL 2025-12-31** — no more releases, fixes, or security patches | Actively developed |

## Why v2 exists

Jaeger v1 predates OpenTelemetry and had its own collector/agent/query pipeline. v2 replaces that core with the OTel Collector framework: a trace pipeline is just `receivers -> processors -> exporters`, plus `extensions` for storage backends and the query API. This is why v2 config looks like OTel Collector config instead of classic Jaeger flags.

## Which to use

**v2.** v1 hit end-of-life on 2025-12-31 — it's unsupported as of today. v2 is also functionally a superset: native OTLP, no protocol translation overhead, and one config format instead of four binaries' worth of flags.

## What this repo already does

`values/jaeger-1.yaml`, `values/jaeger-2.yaml`, and `values/jaeger-tenant-1.yaml` are already v2-style — they set `userconfig` with `receivers.otlp`, `processors.batch`, `extensions.jaeger_storage`/`jaeger_query`, and `service.pipelines`, which is OTel Collector config, not v1 flags. The `jaegertracing/jaeger` chart version pinned in `helmfile.yaml` (4.11.0) deploys the v2 binary. No change needed — just confirming the existing setup is on the right track.

## Sources

- [Jaeger v2 released: OpenTelemetry in the core! (CNCF)](https://www.cncf.io/blog/2024/11/12/jaeger-v2-released-opentelemetry-in-the-core/)
- [Jaeger v1 End-of-life (GitHub issue #6321)](https://github.com/jaegertracing/jaeger/issues/6321)
- [Jaeger at 10: Forged in Community, Reborn in OpenTelemetry (CNCF)](https://www.cncf.io/blog/2025/09/01/jaeger-at-10-forged-in-community-reborn-in-opentelemetry/)
- [Towards Jaeger v2 — Moar OpenTelemetry! (Yuri Shkuro)](https://medium.com/jaegertracing/towards-jaeger-v2-moar-opentelemetry-2f8239bee48e)
