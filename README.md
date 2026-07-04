# Jaeger Demo Architecture

- Nghiên cứu về Tracing multi-tenant. Thử nghiệm với Jaeger, VictoriaMetrics, OpenTelemetry Collector, OpenSearch.
- Deployed with `helmfile` on a `kind` cluster.

## Flow

Each tenant follows the same pipeline:

```mermaid
flowchart LR
    H[hotrod-n] --> OC[otelcol-n]
    OC --> VT[VictoriaTraces]
    OC --> J[jaeger-n]

    subgraph "VictoriaTraces Pipeline"
        VT --> JUI[jaeger-ui-n]
    end

    subgraph "Jaeger Pipeline"
        J --> JBUILTIN[jaeger-built-in-ui-n]
    end

    J <--> OS[OpenSearch<br/>tenant-n index-prefix]
```

- `hotrod-n`: dịch vụ demo + tự call api => gen traces.
- `otelcol-n`: thu thập traces => gửi đồng thời cho jaeger và VictoriaTraces.
- `victoriatraces` multi-tenant, via headers (`AccountID`, `ProjectID`).
- `opensearch` multi-tenant, via index prefixes (`tenant-1`, `tenant-2`).
- `jaeger-ui-n`: ui cho VictoriaTraces.
- `jaeger-n`: be+ui cho jaeger.

## Releases

| Release          | Namespace          | Purpose                                        |
| ---------------- | ------------------ | ---------------------------------------------- |
| `ingress-nginx`  | `ingress-nginx`    | Ingress controller                             |
| `vm-operator`    | `monitoring`       | VictoriaMetrics operator                       |
| `victoriatraces` | `monitoring`       | Shared trace backend (VictoriaTraces)          |
| `opensearch`     | `opensearch`       | Shared trace storage (OpenSearch)              |
| `hotrod-n`       | `cluster-tenant-n` | Tenant-n demo app + gen traces                 |
| `otelcol-n`      | `cluster-tenant-n` | Tenant-n collector, send traces to jaeger + vt |
| `jaeger-n`       | `cluster-tenant-n` | Tenant-n Jaeger backend + built-in UI          |
| `jaeger-ui-n`    | `cluster-tenant-n` | Tenant-n Jaeger UI to visualize VictoriaTraces |

## URLs

| URL                            | Description                                 |
| ------------------------------ | ------------------------------------------- |
| `http://hotrod-tenant-n.local` | Tenant-n HotROD app                         |
| `http://jaeger-tenant-n.local` | Tenant-n Jaeger UI (OpenSearch backend)     |
| `http://vt-tenant-n.local`     | Tenant-n Jaeger UI (VictoriaTraces backend) |
| `http://opensearch-api.local`  | OpenSearch API                              |

## Components

### HotROD (`charts/hotrod`)

Custom chart deploying the [HotROD](https://github.com/jaegertracing/jaeger/tree/main/examples/hotrod) demo app, add a sidecar container that runs a load generator continuously sends random requests to produce steady trace traffic.

- Exports traces via OTLP/HTTP to its namespace-local collector.
- Tenant-n endpoint: `http://otelcol-n-opentelemetry-collector:4318/v1/traces`
- Values: [`values/hotrod-n.yaml`](./values/hotrod-n.yaml)

![HotROD UI](./images/1-hotrod-ui.png)

### OpenTelemetry Collector (`otelcol-n`)

Runs in `deployment` mode. Each collector:

- Receives OTLP on ports `4317` (gRPC) and `4318` (HTTP).
- Adds tenant attributes to every span (`tenant.project_slug`, `tenant.tenant_id`).
- Exports to `otlp_http/victoriatraces` with tenant-scoped `AccountID`/`ProjectID` headers.
- Exports to `otlp_http/jaeger` targeting its namespace-local Jaeger instance on port `4318`.

Values: [`values/otelcol-n.yaml`](./values/otelcol-n.yaml)

### OpenSearch + Jaeger (`jaeger-n`)

Upstream `jaegertracing/jaeger` chart (v4.11.0) in Jaeger v2 all-in-one mode. Each instance:

- Accepts OTLP on ports `4317`/`4318`.
- Stores traces in the shared OpenSearch cluster under a multi-tenant index prefix (`tenant-n`).
- Runs a `Spark CronJob` hourly to compute service dependency graphs.
- url: http://jaeger-tenant-n.local

Values: [`values/opensearch.yaml`](./values/opensearch.yaml), [`values/jaeger-n.yaml`](./values/jaeger-n.yaml)

![Jaeger traces list](./images/3-jaeger-traces.png)

![Jaeger trace detail waterfall](./images/3-jaeger-trace-detail.png)

![Jaeger select traces to compare](./images/3-jaeger-select-traces-to-compare.png)

![Jaeger trace comparison DAG](./images/3-jaeger-traces-to-compare.png)

![Jaeger service map force directed](./images/3-jaeger-forced-service-maps.png)

![Jaeger service map hierarchical](./images/3-jaeger-hier-service-maps.png)

OpenSearch stores raw span and service index documents, accessible via the OpenSearch API:

![OpenSearch service index](./images/4-os-service-index.png)

![OpenSearch span index](./images/4-os-span-index.png)

### VictoriaTraces + Jaeger UI (`charts/jaeger-ui`)

- Backend for traces, multi-tenant: `AccountID` and `ProjectID`.
- url: http://vt-tenant-n.local

Values: [`values/jaeger-ui-n.yaml`](./values/jaeger-ui-n.yaml), [`values/victoriatraces.yaml`](./values/victoriatraces.yaml)

Internally, VictoriaTraces stores spans as logs in VictoriaLogs and exposes a Jaeger-compatible query API:

![VictoriaTraces architecture](./images/5-vtraces-architecture.png)

![VictoriaTraces HA setup](./images/5-vtraces-ha-setup.png)

![VictoriaTraces traces explorer](./images/2-victoriatraces.png)

## Cluster

Cluster shape is defined in [`kind-config.yaml`](./kind-config.yaml):

- 1 control-plane
- 2 workers

## Key Files

| File                                                         | Purpose                                         |
| ------------------------------------------------------------ | ----------------------------------------------- |
| [`helmfile.yaml`](./helmfile.yaml)                           | All release definitions and dependency ordering |
| [`kind-config.yaml`](./kind-config.yaml)                     | Kind cluster definition                         |
| [`charts/hotrod`](./charts/hotrod)                           | Custom HotROD chart with load generator         |
| [`charts/jaeger-ui`](./charts/jaeger-ui)                     | Custom Jaeger UI chart for VictoriaTraces       |
| [`values/ingress-nginx.yaml`](./values/ingress-nginx.yaml)   | Ingress controller                              |
| [`values/victoriatraces.yaml`](./values/victoriatraces.yaml) | VictoriaTraces backend                          |
| [`values/opensearch.yaml`](./values/opensearch.yaml)         | Shared OpenSearch storage                       |
| [`values/hotrod-1.yaml`](./values/hotrod-1.yaml)             | Tenant-1 HotROD config                          |
| [`values/otelcol-1.yaml`](./values/otelcol-1.yaml)           | Tenant-1 collector pipeline                     |
| [`values/jaeger-1.yaml`](./values/jaeger-1.yaml)             | Tenant-1 Jaeger + config Spark job              |
| [`values/jaeger-ui-1.yaml`](./values/jaeger-ui-1.yaml)       | Tenant-1 VictoriaTraces UI config               |
| [`values/hotrod-2.yaml`](./values/hotrod-2.yaml)             | Tenant-2 HotROD config                          |
| [`values/otelcol-2.yaml`](./values/otelcol-2.yaml)           | Tenant-2 collector pipeline                     |
| [`values/jaeger-2.yaml`](./values/jaeger-2.yaml)             | Tenant-2 Jaeger + config Spark job              |
| [`values/jaeger-ui-2.yaml`](./values/jaeger-ui-2.yaml)       | Tenant-2 VictoriaTraces UI config               |

## Compare

|                     | Jaeger + OpenSearch                                                                                              | VictoriaTraces                                                           |
| ------------------- | ---------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| **Storage**         | OpenSearch - separate cluster, index per tenant via prefix, allow different storage type                         | VictoriaLogs (built-in) - spans stored as logs internally, single binary |
| **Multi-tenancy**   | Index prefix per tenant (`tenant-1`, `tenant-2`)                                                                 | Native: `AccountID` / `ProjectID` headers                                |
| **Service graph**   | Yes - full depth (e.g. frontend → driver → redis-manual → mysql), powered by hourly (configurable) Spark CronJob | Yes - direct dependencies only (first hop), real-time, no Spark needed   |
| **HA setup**        | Addon type => 1 cluster = 1 jaeger release                                                                       | Built-in: dual single-node + vmauth load balancer                        |
| **Raw data access** | OpenSearch API - full JSON span/service documents queryable                                                      | VictoriaLogs API - LogsQL queries on span data                           |
| **Complexity**      | High - Jaeger + OpenSearch + Spark CronJob                                                                       | Low - single binary, no external storage                                 |
| **Maturity**        | Mature, widely adopted                                                                                           | Newer project (VictoriaMetrics ecosystem)                                |

### Service graph comparison

Jaeger (via Spark job) computes full multi-hop dependencies:

![Jaeger service graph](./images/6-service-graph-jaeger.png)

VictoriaTraces shows only direct (first-hop) dependencies, computed in real-time:

![VictoriaTraces service graph](./images/6-service-graph-vt.png)

### Problems

- Not a problem:
  - API compatibility
  - Đủ các tính năng chính: traces list, trace detail, compare traces, service graph

- Jaeger
  - Mỗi tenant sẽ cài như một addon, cần check auth với dịch vụ logging, cần đảm bảo LB đủ khỏe
  - Spark job chạy hourly, nên service graph không real-time. Tuy nhiên thì lại đầy đủ hơn so với VictoriaTraces.
  - Không có built-in multi-tenant
  - Hiệu năng xử lý log không bằng VictoriaLogs (theo như so sánh trong docs [so-sanh-tracing-tools.md](./so-sanh-tracing-tools.md))
  - **Định hướng:** Cài như 1 addon (có cấu hình spark job), lưu log theo tenant trên opensearch.

- VictoriaTraces
  - Không có built-in service graph, chỉ show direct dependencies (first hop) thôi không đầy đủ như Jaeger, nhưng bù lại là real-time.
  - Chưa release v1 => might breaking changes, nhma có vẻ khá tiềm năng, not sure though
  - **Định hướng:** Cài 1 VictoriaTraces cho tất cả tenant, dùng built-in service graph, lưu log theo tenant trong VictoriaLogs.