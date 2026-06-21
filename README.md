# Jaeger Demo Architecture

This repository defines a local Kubernetes observability demo built (well but actually focus only in distributed tracing in multi-tenant) around Jaeger, OpenSearch, OpenTelemetry Collector, VictoriaTraces, and a custom HotROD workload. The deployment is orchestrated with `helmfile` and is intended to run on a multi-node `kind` cluster.

## Purpose

The stack demonstrates these ideas:

- A sample application (`HotROD`) emitting OTLP traces.
- An OpenTelemetry Collector fan-out pipeline.
- Jaeger as the main trace UI and dependency analysis layer.
- OpenSearch as Jaeger's trace storage backend.
- VictoriaTraces as a second trace backend receiving the same data.
- OpenSearch Dashboards as a UI for raw search data.
- NGINX Ingress for local host-based access.

## Deployment Topology

The cluster shape is defined in [values/kind-config.yaml](./values/kind-config.yaml): one control-plane node and two workers.

The deployed releases are defined in [helmfile.yaml](./helmfile.yaml):

- `ingress-nginx` in namespace `ingress-nginx`
- `hotrod` in namespace `jaeger-system`
- `opensearch` in namespace `opensearch`
- `opensearch-dashboards` in namespace `opensearch`
- `vm-operator` in namespace `monitoring`
- `victoriatraces` in namespace `monitoring`
- `jaeger` in namespace `jaeger-system`
- `otelcol` in namespace `otel-system`

Dependency ordering is also expressed there with `needs`, so the ingress controller, storage, and tracing backends come up before the collector and workload depend on them.

## High-Level Architecture

```text
User / Browser
  |
  +--> ingress-nginx
         |
         +--> hotrod.local ------------> HotROD UI
         +--> jaeger.local ------------> Jaeger UI / Query
         +--> opensearch.local --------> OpenSearch Dashboards
         +--> opensearch-api.local ----> OpenSearch API
         +--> victoriatraces.local ----> VictoriaTraces

HotROD app
  |
  +--> OTLP HTTP --> OpenTelemetry Collector
                       |
                       +--> Jaeger OTLP ingest
                       |      |
                       |      +--> OpenSearch storage
                       |      +--> Spark dependencies job
                       |
                       +--> VictoriaTraces OTLP HTTP ingest

HotROD load deployment
  |
  +--> generates random requests to HotROD
```

## Request and Trace Flow

### 1. Traffic generation

The custom HotROD Helm chart lives under [charts/hotrod](./charts/hotrod/Chart.yaml).

It deploys:

- A `hotrod` application `Deployment` and `Service` in [charts/hotrod/templates/hotrod.yaml](./charts/hotrod/templates/hotrod.yaml)
- An `Ingress` for `hotrod.local` in [charts/hotrod/templates/ingress.yaml](./charts/hotrod/templates/ingress.yaml)
- A `hotrod-load` `Deployment` in [charts/hotrod/templates/load-cronjob.yaml](./charts/hotrod/templates/load-cronjob.yaml)

The load generator continuously:

- Sleeps a random `1-10` seconds
- Sends a random `1-10` requests to the HotROD service
- Alternates between `/config` and `/dispatch`
- Adds a baggage header so traces are easier to correlate

This creates steady demo traffic without requiring manual interaction.

Related logs:

- [logs/hotrod-app.log](./logs/hotrod-app.log)
- [logs/hotrod-curl.log](./logs/hotrod-curl.log)

![HotROD UI](./images/1-hotrod-ui.png)

### 2. Application instrumentation

HotROD is configured to export traces to the OpenTelemetry Collector over OTLP/HTTP using:

- `OTEL_EXPORTER_OTLP_ENDPOINT=http://otelcol-opentelemetry-collector.otel-system.svc.cluster.local:4318`

That configuration appears in [charts/hotrod/templates/hotrod.yaml](./charts/hotrod/templates/hotrod.yaml).

### 3. Collector fan-out

The collector configuration is in [values/otelcol.yaml](./values/otelcol.yaml).

It runs in `deployment` mode and defines:

- An `otlp` receiver on ports `4317` and `4318`
- `memory_limiter` and `batch` processors
- Two exporters:
  - `otlp/jaeger` to `jaeger.jaeger-system.svc.cluster.local:4317`
  - `otlphttp/victoriatraces` to VictoriaTraces HTTP ingest

This means every trace from HotROD is duplicated to both Jaeger and VictoriaTraces.

Related log:

- [logs/otel.log](./logs/otel.log)

### 4. Jaeger ingest, query, and dependency analysis

Jaeger values are defined in [values/jaeger.yaml](./values/jaeger.yaml).

This deployment uses the `jaegertracing/jaeger` Helm chart in an all-in-one style deployment, but with an explicit v2-style `userconfig` that enables:

- `healthcheckv2`
- `jaeger_storage`
- `jaeger_query`
- An OTLP receiver
- A `jaeger_storage_exporter`

Jaeger stores traces in OpenSearch using two logical backends:

- `primary_store_elasticsearch`
- `archive_store_elasticsearch`

Both point to the same OpenSearch cluster endpoint with basic auth embedded in the URL and TLS host verification disabled.

The Jaeger UI is exposed through `jaeger.local`.

#### Spark dependencies job

The Jaeger chart also enables the Spark dependencies CronJob:

- Enabled in [values/jaeger.yaml](./values/jaeger.yaml)
- Runs on schedule `0 * * * *`
- Uses image `ghcr.io/jaegertracing/spark-dependencies/spark-dependencies:v0.7.2-opensearch`
- Uses `OS_*` environment variables for OpenSearch connectivity
- Sets `JAVA_OPTS=-Xms512m -Xmx512m` to satisfy Spark driver memory requirements

This job computes service dependency data that Jaeger can display in its dependency graph view.

Related log:

- [logs/jaeger.log](./logs/jaeger.log)

Jaeger screenshots:

![Jaeger Traces](./images/3-jaeger-traces.png)

![Jaeger Trace Detail](./images/3-jaeger-trace-detail.png)

![Jaeger Traces To Compare](./images/3-jaeger-traces-to-compare.png)

![Jaeger Select Traces To Compare](./images/3-jaeger-select-traces-to-compare.png)

![Jaeger Forced Service Maps](./images/3-jaeger-forced-service-maps.png)

![Jaeger Hierarchical Service Maps](./images/3-jaeger-hier-service-maps.png)

## Storage Layer

### OpenSearch

OpenSearch values are in [values/opensearch.yaml](./values/opensearch.yaml).

Current characteristics:

- Single-node cluster
- `10Gi` persistent volume
- Security plugin disabled with `plugins.security.disabled: true`
- Admin password still provided as an env var
- Exposed by ingress at `opensearch-api.local`

Jaeger writes trace, service, sampling, and dependency indices here with prefix `jaeger-main`.

Related log:

- [logs/os.log](./logs/os.log)

OpenSearch index screenshots:

![OpenSearch Service Index](./images/4-os-service-index.png)

![OpenSearch Span Index](./images/4-os-span-index.png)

### OpenSearch Dashboards

Dashboard values are in [values/opensearch-dashboards.yaml](./values/opensearch-dashboards.yaml), with a separate ingress manifest in [values/opensearch-dashboards-ingress.yaml](./values/opensearch-dashboards-ingress.yaml).

It connects directly to the in-cluster OpenSearch service and is exposed at `opensearch.local`.

Related log:

- [logs/os-dashboards.log](./logs/os-dashboards.log)

### VictoriaTraces

VictoriaTraces values are in [values/victoriatraces.yaml](./values/victoriatraces.yaml).

This backend receives the same traces as Jaeger via the collector fan-out. It provides:

- `5Gi` persistent storage
- One day of retention
- Ingress at `victoriatraces.local`

It is useful as a second tracing backend for comparison or validation.

Related log:

- [logs/victoriatraces-vt-single-server.log](./logs/victoriatraces-vt-single-server.log)

![VictoriaTraces UI](./images/2-victoriatraces.png)

## Networking and Ingress

The ingress controller is configured in [values/ingress-nginx.yaml](./values/ingress-nginx.yaml) as a `LoadBalancer` service.

Local hostnames used by this repo:

- `hotrod.local`
- `jaeger.local`
- `opensearch.local`
- `opensearch-api.local`
- `victoriatraces.local`

These names are only useful once your local DNS or `/etc/hosts` resolves them to the ingress endpoint.

## Namespaces

- `ingress-nginx`: ingress controller
- `jaeger-system`: HotROD and Jaeger
- `opensearch`: OpenSearch and Dashboards
- `monitoring`: VictoriaMetrics operator and VictoriaTraces
- `otel-system`: OpenTelemetry Collector

## Files and Their Roles

### Active deployment files

- [helmfile.yaml](./helmfile.yaml): top-level orchestration
- [values/kind-config.yaml](./values/kind-config.yaml): local cluster definition
- [values/ingress-nginx.yaml](./values/ingress-nginx.yaml): ingress controller values
- [values/jaeger.yaml](./values/jaeger.yaml): Jaeger and Spark dependencies values
- [values/otelcol.yaml](./values/otelcol.yaml): OTEL Collector pipeline
- [values/opensearch.yaml](./values/opensearch.yaml): OpenSearch values
- [values/opensearch-dashboards.yaml](./values/opensearch-dashboards.yaml): Dashboards values
- [values/opensearch-dashboards-ingress.yaml](./values/opensearch-dashboards-ingress.yaml): Dashboards ingress
- [values/victoriatraces.yaml](./values/victoriatraces.yaml): VictoriaTraces values
- [charts/hotrod](./charts/hotrod/Chart.yaml): custom demo application chart

### Reference or alternate files

- [values/hotrod.yaml](./values/hotrod.yaml): standalone HotROD manifest; not used by `helmfile` because the custom chart is used instead
- [values/victoriametrics.yaml](./values/victoriametrics.yaml): VictoriaMetrics server config; currently not referenced by `helmfile.yaml`
- [charts/hotrod/files/curls.sh](./charts/hotrod/files/curls.sh): earlier curl examples; current load script is embedded in the template ConfigMap
- [so-sanh-tracing-tools.md](./so-sanh-tracing-tools.md): comparison document for tracing products; not part of deployment

## Operational Notes

- OpenSearch is configured as a single node, so this is a demo or workshop topology rather than a production HA design.
- Jaeger storage is configured through OpenSearch-compatible Elasticsearch settings because that is how the current Jaeger chart exposes the backend.
- The Spark dependencies job uses the OpenSearch-specific image variant to avoid the older Elasticsearch-Hadoop version mismatch.
- The collector duplicates traces to both Jaeger and VictoriaTraces, which is useful for backend comparison but doubles trace export traffic.

The result is a compact but realistic observability lab for comparing trace backends and demonstrating OpenTelemetry-to-Jaeger data flow on Kubernetes.
