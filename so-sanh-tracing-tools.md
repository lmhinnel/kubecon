# So Sánh Công Cụ Distributed Tracing: AWS X-Ray, Google Cloud Trace, Alibaba Cloud ASM, Jaeger & VictoriaTraces

## Mục lục

1. [Tổng quan](#1-tổng-quan)
2. [AWS X-Ray](#2-aws-x-ray)
3. [Google Cloud Trace](#3-google-cloud-trace)
4. [Alibaba Cloud ASM Tracing](#4-alibaba-cloud-asm-tracing)
5. [Jaeger (Open Source)](#5-jaeger-open-source)
6. [VictoriaTraces (Open Source)](#6-victoriatraces-open-source)
7. [Bảng so sánh tổng hợp](#7-bảng-so-sánh-tổng-hợp)
8. [So sánh chi tiết: Jaeger vs VictoriaTraces](#8-so-sánh-chi-tiết-jaeger-vs-victoriatraces)
9. [Kết luận: Khuyến nghị dùng VictoriaTraces](#9-kết-luận-khuyến-nghị-dùng-victoriatraces)

## 1. Tổng quan

Distributed tracing là trụ cột thứ ba của observability (cùng với metrics và logs), cho phép theo dõi luồng request xuyên suốt các microservice. Dưới đây là so sánh chi tiết năm công cụ: ba managed service từ các cloud provider lớn, Jaeger (CNCF graduated), và VictoriaTraces (giải pháp open source mới nổi từ VictoriaMetrics).

| Tiêu chí | AWS X-Ray | GCP Cloud Trace | Alibaba ASM | Jaeger | VictoriaTraces |
|---|---|---|---|---|---|
| Loại | Managed (AWS) | Managed (GCP) | Managed (Alibaba) | Open Source (CNCF) | Open Source |
| License | Proprietary | Proprietary | Proprietary | Apache 2.0 | Apache 2.0 |
| Chuẩn hỗ trợ | OpenTelemetry, X-Ray SDK | OpenTelemetry, OTLP | B3, W3C, Zipkin | OTLP, Jaeger, Zipkin, Kafka | OTLP, Jaeger Query API |
| Chi phí | Theo trace ingested | Theo span ingested | Theo usage | Tự host (infra cost) | Tự host (infra cost) |

Các ví dụ trong tài liệu này sử dụng **HotROD** (Rides On Demand) — ứng dụng demo của Jaeger gồm 5 microservice (frontend, customer, driver, route, redis) để sinh trace data thực tế:

![HotROD demo app — giao diện đặt xe với danh sách trace kèm latency và trace ID](images/1-hotrod-ui.png)

*HotROD: ứng dụng demo sinh trace data thực tế, mỗi lần đặt xe tạo ra một distributed trace qua nhiều service*

## 2. AWS X-Ray

**Nguồn tài liệu:** https://docs.aws.amazon.com/xray/latest/devguide/aws-xray.html

### 2.1 Kiến trúc và cách hoạt động

AWS X-Ray là service thu thập dữ liệu về các request mà ứng dụng phục vụ, cung cấp công cụ để xem, filter và phân tích dữ liệu nhằm xác định sự cố và tối ưu hiệu năng.

**Luồng dữ liệu cốt lõi:**

Thay vì gửi trace data trực tiếp lên X-Ray, các client SDK gửi JSON segment documents đến một daemon process đang lắng nghe trên UDP. X-Ray Daemon buffer các segment trong queue và upload lên X-Ray theo batch.

![Cách X-Ray SDK hoạt động - dữ liệu từ ứng dụng qua Daemon lên X-Ray service](https://docs.aws.amazon.com/images/xray/latest/devguide/images/xray-how-it-works.png)

*Nguồn: AWS X-Ray Developer Guide - Sơ đồ luồng dữ liệu từ ứng dụng qua X-Ray Daemon*

### 2.2 Trace Map và Service Map

X-Ray sử dụng trace data từ các AWS resource để tạo ra **trace map** chi tiết, hiển thị client, front-end service, và các backend service. Trace map giúp xác định bottleneck, latency spike và các vấn đề cần giải quyết.

![Trace map hiển thị client, front-end và backend services với latency và status](https://docs.aws.amazon.com/images/xray/latest/devguide/images/scorekeep-gettingstarted-cw-servicemap-simplified.png)

*Nguồn: AWS X-Ray Developer Guide - Service Map trong console thực tế*

### 2.3 Timeline và Segment Detail

Giao diện X-Ray hiển thị detailed information về từng request, bao gồm thông tin về response và tất cả các downstream calls đến AWS resources, microservices, databases, và web APIs.

![X-Ray timeline chi tiết segment với latency breakdown của từng service call](https://docs.aws.amazon.com/images/xray/latest/devguide/images/scorekeep-cw-timeline-segment.png)

*Nguồn: AWS X-Ray Developer Guide - Timeline view với segment breakdown thực tế*

### 2.4 Tính năng nổi bật

- **X-Ray Daemon**: Buffer và batch upload, available cho Linux, Windows, macOS; tích hợp sẵn trên Elastic Beanstalk và Lambda
- **AWS Service Integration**: Lambda, API Gateway, ECS, EKS, EC2, DynamoDB tự động instrumented
- **Sampling rules**: Configurable sampling để kiểm soát chi phí
- **Groups và Insights**: Filter expression, anomaly detection tự động
- **CloudWatch integration**: Native integration với CloudWatch Metrics, Logs

### 2.5 Giới hạn

- Phụ thuộc chặt vào AWS ecosystem — khó migrate sang multi-cloud
- SDK riêng của X-Ray (dù đã hỗ trợ OTel)
- Chi phí tăng nhanh ở scale lớn

## 3. Google Cloud Trace

**Nguồn tài liệu:** https://docs.cloud.google.com/trace/docs/finding-traces

### 3.1 Tổng quan kiến trúc

Google Cloud Trace (trước đây là Stackdriver Trace) là distributed tracing system thu thập latency data từ ứng dụng và hiển thị trong Google Cloud console. Hỗ trợ đầy đủ OpenTelemetry và OTLP.

### 3.2 Trace Explorer — Giao diện phân tích chính

Trace Explorer là công cụ trung tâm để xem aggregate representation của trace data, tìm và khám phá individual trace hoặc trace chứa label cụ thể.

![Trace Explorer với heatmap, latency percentile chart và span table](https://docs.cloud.google.com/static/trace/images/trace-explorer-example.png)

*Nguồn: Google Cloud Trace Docs - Giao diện Trace Explorer thực tế trong GCP Console*

**Các thành phần của Trace Explorer:**
- **Heatmap**: Màu sắc thể hiện số lượng span — cell tối hơn = nhiều span hơn
- **Latency Percentiles**: Hiển thị P50, P90, P95, P99
- **Span Rate**: Tốc độ span theo thời gian
- **Spans table**: Danh sách individual span, sortable theo duration
- **Grouped table**: Nhóm span theo service và span name với thống kê latency

### 3.3 Trace Flyout — Chi tiết trace

Khi chọn một trace, flyout hiển thị timeline dạng Gantt chart và thông tin chi tiết của từng span.

![Trace flyout hiển thị span timeline và attributes panel song song](https://docs.cloud.google.com/static/stackdriver/images/trace-flyout-example.png)

*Nguồn: Google Cloud Trace Docs - Trace detail flyout với span hierarchy*

### 3.4 DAG View — Directed Acyclic Graph

Cloud Trace hỗ trợ visualize trace dưới dạng Directed Acyclic Graph (DAG), giúp hiểu rõ hơn call hierarchy phức tạp.

![Directed Acyclic Graph view của trace với latency và status trên từng node](https://docs.cloud.google.com/static/stackdriver/images/trace-flyout-dag-example.png)

*Nguồn: Google Cloud Trace Docs - DAG view hiển thị dependency graph thực tế*

### 3.5 GenAI Observability

Cloud Trace hỗ trợ OpenTelemetry GenAI semantic conventions, cho phép trace LLM calls với Inputs/Outputs tab:

![GenAI events trong Trace Explorer với prompt/response tracking](https://docs.cloud.google.com/static/stackdriver/docs/instrumentation/images/trace-explorer-langgraph-ai-events.png)

*Nguồn: Google Cloud Trace Docs - AI Agent tracing với LangGraph*

### 3.6 Tính năng nổi bật

- **Observability Analytics**: SQL query trực tiếp trên span data với BigQuery integration
- **Trace Scopes**: Cross-project trace aggregation
- **App Hub integration**: Link trace với application topology
- **30-day retention** mặc định
- **MCP Server tracing**: Hỗ trợ trace MCP calls (tính năng mới 2026)

### 3.7 Giới hạn

- Phụ thuộc GCP Console
- Chi phí theo span — workload lớn tốn kém
- Cross-cloud tracing cần cấu hình phức tạp

## 4. Alibaba Cloud ASM Tracing

**Nguồn tài liệu:** https://www.alibabacloud.com/help/en/asm/sidecar/observable-overview

### 4.1 Triết lý thiết kế: Observability-as-a-Mesh

Alibaba Cloud Service Mesh (ASM) tiếp cận observability theo hướng hoàn toàn khác — tích hợp trực tiếp vào **Istio service mesh** thay vì là một service độc lập. ASM thu thập ba loại telemetry từ **sidecar proxies** (Envoy) và **gateway pods**: logs, metrics, và traces.

![Feature overview: ASM thu thập logs, metrics, traces từ sidecar proxies](https://help-static-aliyun-doc.aliyuncs.com/assets/img/en-US/2811653961/p701269.png)

*Nguồn: Alibaba Cloud ASM Docs - Tổng quan tính năng observability*

### 4.2 Kiến trúc Telemetry CRD

ASM sử dụng Istio **Telemetry CRD** để cung cấp cách cấu hình tập trung cách thu thập telemetry data. CRD follow mô hình kế thừa 3 tầng:

1. **Mesh-wide**: Một Telemetry CRD `default` trong namespace `istio-system`
2. **Namespace-level**: Một CRD `default` mỗi namespace (override mesh-wide)
3. **Workload-level**: CRD với workload selector (override namespace-level)

![Observability architecture với Telemetry CRDs, sidecar proxies và backends](https://help-static-aliyun-doc.aliyuncs.com/assets/img/en-US/2811653961/p701271.png)

*Nguồn: Alibaba Cloud ASM Docs - Kiến trúc thu thập telemetry qua CRDs*

### 4.3 Distributed Tracing trong ASM

ASM hỗ trợ distributed tracing thông qua Jaeger và Zipkin. Envoy proxies tự động generate spans, nhưng **application phải propagate** các HTTP headers sau từ inbound sang outbound request:

```
x-request-id, x-b3-traceid, x-b3-spanid, x-b3-parentspanid,
x-b3-sampled, x-b3-flags, x-ot-span-context
```

Cấu hình tracing qua Telemetry CRD:

![Tracing configuration UI với sampling rate và custom tags](https://help-static-aliyun-doc.aliyuncs.com/assets/img/en-US/9524553961/p701188.png)

*Nguồn: Alibaba Cloud ASM Docs - Giao diện cấu hình tracing rules*

Tương đương YAML:
```yaml
tracing:
- customTags:
    mytag1:
      literal:
        value: fixedvalue
  providers:
  - name: zipkin
  randomSamplingPercentage: 90
```

### 4.4 Mesh Topology — Visualize Service Communication

ASM cung cấp **Mesh Topology** — visual map của service-to-service communication trong mesh, giúp identify dependencies, trace traffic flows, và spot anomalies.

![Mesh Topology view với service nodes và traffic flows](https://help-static-aliyun-doc.aliyuncs.com/assets/img/en-US/9524553961/p701122.png)

*Nguồn: Alibaba Cloud ASM Docs - Mesh Topology thực tế*

### 4.5 SLO Management tích hợp

ASM tích hợp sẵn **SLO Management** dựa trên tracing và metrics data:

| SLI Type | Plugin | Failure Criteria |
|---|---|---|
| Availability | `availability` | HTTP 429 hoặc 5XX |
| Latency | `latency` | Vượt ngưỡng cấu hình |

![SLO configuration với Alertmanager integration](https://help-static-aliyun-doc.aliyuncs.com/assets/img/en-US/9524553961/p701181.png)

*Nguồn: Alibaba Cloud ASM Docs - SLO configuration gắn với tracing*

### 4.6 Tính năng nổi bật

- **Sidecar-native**: Không cần instrument application code — Envoy xử lý tự động
- **Telemetry CRD**: Centralized, declarative configuration
- **Dual backend**: Gửi trace đến managed Alibaba service HOẶC self-managed Jaeger/Zipkin
- **SLO-linked tracing**: Trace data trực tiếp phục vụ SLO alerting
- **Prometheus integration**: Managed Service for Prometheus với Grafana dashboard

### 4.7 Giới hạn

- Yêu cầu Istio service mesh — overhead phức tạp hơn
- B3 header propagation vẫn cần code change trong application
- Chi phí Managed Service for Prometheus ở production

## 5. Jaeger (Open Source)

**Nguồn tài liệu:** https://www.jaegertracing.io/docs/2.19/architecture/

### 5.1 Định vị trong hệ sinh thái

Jaeger là CNCF graduated project, được thiết kế như một **versatile và flexible tracing platform**. Đặc biệt, Jaeger v2 được xây dựng trên nền **OpenTelemetry Collector framework** — nghĩa là nó không chỉ là tracing backend mà còn là OTel Collector có khả năng mở rộng cao.

### 5.2 Roles trong Jaeger Architecture

| Role | Chức năng |
|---|---|
| **collector** | Nhận trace data từ application, ghi vào storage backend |
| **query** | Phục vụ API và Jaeger UI để query và visualize traces |
| **ingester** | Đọc span từ Kafka và ghi vào storage; dùng trong split architecture |
| **all-in-one** | Collector + Query trong một process (dev/test) |
| **agent** | Host agent / sidecar chuyển tiếp data đến collector (khuyến nghị dùng OTel Collector thay thế) |

### 5.3 Kiến trúc Direct-to-Storage

Deployment phổ biến nhất: collectors nhận data từ traced applications và ghi thẳng vào storage.

[![Jaeger architecture direct to storage](https://www.jaegertracing.io/img/architecture-v2-2024.png)](https://www.jaegertracing.io/img/architecture-v2-2024.png)

*Nguồn: Jaeger v2.19 Docs - Architecture diagram: Direct to Storage deployment*

### 5.4 Kiến trúc Via Kafka (Production Scale)

Để tránh mất data khi storage không kịp handle, Kafka đóng vai trò như persistent queue trung gian. Nhiều **ingester** có thể deploy để scale ingestion, tự động partition load.

[![Jaeger architecture via Kafka](https://www.jaegertracing.io/img/architecture-v2-kafka-2024.png)](https://www.jaegertracing.io/img/architecture-v2-kafka-2024.png)

*Nguồn: Jaeger v2.19 Docs - Architecture với Kafka buffer*

### 5.5 Tích hợp với OpenTelemetry Collector

Jaeger v2 **không cần** OTel Collector để hoạt động (vì bản thân nó là OTel Collector distribution). Tuy nhiên, nếu đã có OTel Collectors trong pipeline, chúng có thể đặt phía trước Jaeger:

[![Jaeger với OpenTelemetry Collector](https://www.jaegertracing.io/img/architecture-v2-otel.png)](https://www.jaegertracing.io/img/architecture-v2-otel.png)

*Nguồn: Jaeger v2.19 Docs - Architecture với OTel Collector phía trước Jaeger*

### 5.6 Jaeger Binary — OTel Collector trên nền

Jaeger binary bao gồm các OTel Collector components:

[![Jaeger binary components](https://www.jaegertracing.io/img/architecture-v2-binary.png)](https://www.jaegertracing.io/img/architecture-v2-binary.png)

*Nguồn: Jaeger v2.19 Docs - Cấu trúc Jaeger binary và các components*

**Components chính:**

- **Receivers**: OTLP, Jaeger, Kafka, Zipkin
- **Processors**: Batch, Tail Sampling, Memory Limiter, Attributes, Filter
- **Exporters**: OTLP, OTLP HTTP, Kafka, Prometheus
- **Extensions**: Health Check v2, zPages, pprof

### 5.7 Jaeger UI — Giao diện tìm kiếm và phân tích

Jaeger UI cung cấp giao diện web trực quan để tìm kiếm, lọc, và phân tích traces. UI hỗ trợ cả chế độ standalone và **embedded mode** cho phép nhúng vào các portal nội bộ.

**Search Traces — Màn hình tìm kiếm chính:**

![Jaeger Search Traces: scatter plot timeline, form lọc theo service/operation/tag, danh sách trace](images/3-jaeger-traces.png)

*Jaeger UI thực tế — scatter plot (trục X: thời gian, trục Y: duration) và danh sách trace với span count*

Màn hình search gồm:
- **Scatter plot**: Trục X là thời gian, trục Y là duration — nhận diện latency spike trực quan
- **Filter panel**: Lọc theo service, operation, tags, duration range, giới hạn số trace trả về
- **Trace list**: Tên service, số span, thời gian, duration — click để xem chi tiết

**Trace Detail View — Phân tích chi tiết trace:**

![Jaeger Trace View: Gantt chart timeline của spans với expand/collapse và minimap](images/3-jaeger-trace-detail.png)

*Jaeger UI thực tế — trace `frontend: GET /dispatch` với Gantt chart, span hierarchy color-coded theo service và minimap*

Trace detail view hiển thị:
- **Gantt chart**: Timeline của từng span, màu phân biệt service, nested hierarchy
- **Minimap**: Overview toàn bộ trace, hỗ trợ zoom vào khoảng thời gian cụ thể
- **Span details**: Tags, logs, process info, references của từng span khi click
- **Critical path**: Highlight path dài nhất qua trace

### 5.8 Storage Backends hỗ trợ

- **In-memory**: Dev/test only
- **Badger**: Embedded, single-instance production
- **Elasticsearch / OpenSearch**: Recommended cho production scale
- **Cassandra**: High throughput workloads
- **ClickHouse**: Analytics-optimized

**Jaeger + OpenSearch — Service Index và Span Index:**

Jaeger lưu trace data vào 2 index riêng biệt trên Elasticsearch/OpenSearch. Dưới đây là ví dụ thực tế từ OpenSearch Dashboards:

![OpenSearch service index của Jaeger với cấu trúc document và các field](images/4-os-service-index.png)

*OpenSearch Discover — `jaeger-main-jaeger-service-*` index: mỗi document là một service/operation pair, dùng để populate dropdown trong Jaeger UI*

![OpenSearch span index của Jaeger với full span JSON document](images/4-os-span-index.png)

*OpenSearch Discover — `jaeger-main-jaeger-span-*` index: mỗi document là một span với đầy đủ tags, logs, references và process info; bar chart hiển thị span rate theo thời gian*

### 5.9 Tính năng nổi bật

- **Protocol agnostic**: OTLP, Jaeger native, Zipkin, Kafka — nhận được tất cả
- **Adaptive Sampling**: Tự động điều chỉnh sampling rate theo service
- **Tail-based Sampling**: Quyết định sample sau khi trace hoàn tất (quan trọng cho error tracing)
- **Service Performance Monitoring (SPM)**: RED metrics từ trace data
- **Vendor-neutral**: Chạy on-prem, bất kỳ cloud, hoặc hybrid
- **CNCF Graduated**: Long-term stability, community lớn

### 5.10 Giới hạn

- Tự quản lý: phải tự lo storage, scaling, backup
- Không có managed layer — cần team ops
- UI đơn giản hơn so với commercial solutions
- Chi phí storage và infra ở scale lớn

## 6. VictoriaTraces (Open Source)

**Nguồn tài liệu:**
- GitHub: https://github.com/VictoriaMetrics/VictoriaTraces
- Blog: https://victoriametrics.com/blog/dev-note-distributed-tracing-with-victorialogs/
- Docs: https://docs.victoriametrics.com/victoriatraces/

### 6.1 Định vị và trạng thái

VictoriaTraces là distributed tracing database mới nhất của VictoriaMetrics — công ty đứng sau VictoriaMetrics (time-series DB) và VictoriaLogs (log storage). Tính đến tháng 6/2026, dự án đang ở **v0.9.3 (pre-1.0)**, API và on-disk format chưa ổn định hoàn toàn.

**Điểm khác biệt chính so với Jaeger:**
- **Không cần external storage backend** — storage engine tích hợp sẵn (không phụ thuộc Elasticsearch, ClickHouse, hay Cassandra)
- **Jaeger API compatible** — Jaeger Frontend và Grafana Jaeger datasource kết nối trực tiếp, không cần plugin riêng
- **Hiệu quả tài nguyên vượt trội** — benchmark cho thấy dùng ít RAM và CPU hơn đáng kể so với Grafana Tempo và Jaeger+Elasticsearch

### 6.2 Kiến trúc Storage

VictoriaTraces xây dựng trên storage engine của **VictoriaLogs** — sử dụng **LSM-Tree columnar storage**. Spans được flatten thành key-value fields:

- **Stream fields** (indexed): các field có cardinality thấp như `service.name`, `span.name`, `span.kind` — dùng để filter nhanh
- **Ordinary fields**: các attribute còn lại được lưu dạng column, không index trực tiếp
- **Per-day partitions**: dữ liệu được chia theo ngày tại `<storageDataPath>/partitions/YYYYMMDD`, hỗ trợ multi-tier storage (NVMe → HDD)

Không có dedicated `trace_id` index — thay vào đó dùng time-range window (`trace_id_lookbehind_step`) để tìm kiếm theo trace ID.

**Kiến trúc nội bộ VictoriaTraces:**

![VictoriaTraces internal architecture: OTLP → Trace Span Transformer → VictoriaLogs → Query → Jaeger APIs → Grafana/Jaeger UI](images/5-vtraces-architecture.png)

*VictoriaTraces architecture: spans OTLP được transform thành log entries, lưu vào VictoriaLogs engine, query layer expose Jaeger-compatible API ra ngoài*

### 6.3 Deployment Mode

**Single-node (đơn giản nhất):**

```
[Application] --OTLP--> [VictoriaTraces :10428]
                               |
                        [/select/vmui]     <- Built-in UI
                        [/select/jaeger/]  <- Jaeger API
```

**Cluster mode (production scale):**

| Component | Role |
|---|---|
| `vtinsert` | Nhận OTLP spans từ collector, forward đến vtstorage |
| `vtstorage` | Lưu trace data, scale out bằng cách thêm node |
| `vtselect` | Xử lý query, fan-out đến tất cả vtstorage nodes |

Cluster mode kích hoạt bằng flag `-storageNode` trên vtinsert/vtselect. Không cần Zookeeper hay coordination layer bên ngoài.

**HA Setup:** Chạy nhiều single-node instance phía sau load balancer, dùng OTel Collector để nhân bản spans sang tất cả replicas.

![VictoriaTraces HA setup: Apps → Trace Collector → 2x VictoriaTraces Single-Node → vmauth → Grafana/VMUI/HTTP API](images/5-vtraces-ha-setup.png)

*High Availability setup: OTel Collector fan-out spans sang nhiều VictoriaTraces single-node, vmauth làm load balancer và auth gateway cho Grafana, VMUI và HTTP API*

### 6.4 Ingestion và API

**Nhận dữ liệu:**
- OTLP/gRPC (mặc định port `:4317`, flag `-otlpGRPCListenAddr`)
- OTLP/HTTP

**Query API (Jaeger-compatible):**

| Endpoint | Mô tả |
|---|---|
| `/select/jaeger/api/services` | Danh sách services |
| `/select/jaeger/api/services/{svc}/operations` | Danh sách operations của service |
| `/select/jaeger/api/traces` | Tìm kiếm trace (filter: service, operation, tags, duration, time range) |
| `/select/jaeger/api/traces/{trace_id}` | Lấy trace cụ thể theo ID |
| `/select/jaeger/api/dependencies` | **Service dependency graph** |

VictoriaTraces mở rộng filter tag của Jaeger: hỗ trợ filter đồng thời theo **span attributes**, **resource attributes**, và **instrumentation scope attributes** — trong khi Jaeger gốc chỉ filter theo span tags.

### 6.5 Built-in UI và Giao diện

VictoriaTraces có **built-in UI** tại `/select/vmui` (TypeScript frontend, ~40% codebase). Ngoài ra do implement đầy đủ Jaeger Query API, có thể dùng:

- **Jaeger Frontend** — tất cả tính năng của Jaeger UI (trace search, trace detail, system architecture/service graph, compare traces)
- **Grafana** — qua Grafana Jaeger datasource (không cần plugin tùy chỉnh), bao gồm trace detail, service graph panel, và node graph

Demo có sẵn tại:
- Built-in UI: `play-vtraces.victoriametrics.com`
- Grafana: `play-grafana.victoriametrics.com/explore`

**VictoriaTraces built-in UI (vmui) — Traces Explorer thực tế:**

![VictoriaTraces Traces Explorer: bar chart theo thời gian và bảng span với stream_id, trace_id, duration](images/2-victoriatraces.png)

*VictoriaTraces vmui — Traces Explorer: bar chart hiển thị span distribution, bảng kết quả với đầy đủ stream fields (service.name, span.name) và trace ID để drill-down*

### 6.6 Hiệu năng — Benchmark vs Các Alternatives

Benchmark được thực hiện trên cùng workload với **Jaeger+ClickHouse**, **Jaeger+Elasticsearch**, và **Grafana Tempo**:

| Metric | Jaeger+Elasticsearch | Jaeger+ClickHouse | Grafana Tempo | VictoriaTraces |
|---|---|---|---|---|
| Ổn định @ 5k spans/s | Crash | Ổn định | Ổn định | Ổn định |
| CPU @ 10k spans/s | — | 0.69 vCPU | ~2.0 vCPU | **0.50 vCPU** |
| RAM @ 10k spans/s | — | ~1.12 GiB | ~4.6 GiB (OOM) | **~1.15 GiB** |
| Disk (same window) | — | 5.86 GiB | — | **3.27 GiB** |
| RAM vs Tempo | — | — | Baseline | **3.7x ít hơn** |
| CPU vs Tempo | — | — | Baseline | **2.6x ít hơn** |

Tại 30k spans/s: trung bình ~1.2 vCPU (peak 2.6), chưa qua profiling hay optimization.

### 6.7 Retention và Disk Management

```
-retentionPeriod=7d           # Mặc định 7 ngày, range 1d–100y
-futureRetention=2d           # Chấp nhận dữ liệu từ tương lai tối đa 2 ngày
-retention.maxDiskSpaceUsageBytes=100GiB  # Drop partition cũ khi vượt ngưỡng
-retention.maxDiskUsagePercent=80         # Hoặc theo % filesystem (exclusive với trên)
```

Tối thiểu luôn giữ 2 ngày dữ liệu bất kể retention config.

### 6.8 Multitenancy

Hỗ trợ multitenancy qua HTTP headers trên mỗi request:
- `AccountID` — định danh tenant
- `ProjectID` — phân biệt project trong cùng account

Kết hợp với **vmauth** để phân quyền per-tenant.

### 6.9 Tính năng nổi bật

- **Zero external dependencies**: Storage tích hợp sẵn, không cần Elasticsearch/ClickHouse/Cassandra
- **Jaeger API drop-in**: Thay thế Jaeger backend mà không cần thay đổi Grafana hay Jaeger Frontend
- **Resource efficient**: 3.7x ít RAM và 2.6x ít CPU hơn Grafana Tempo
- **~10x compression**: Compress trace data natively
- **Multi-tier storage**: Tự động migrate cold partitions sang HDD
- **Monitoring built-in**: Prometheus metrics + Grafana dashboard (ID `24136` cho single-node)

### 6.10 Giới hạn

- **Pre-1.0**: On-disk format và API có thể thay đổi, chưa backward-compatible guarantee
- **Không có native sampling**: Phải xử lý sampling hoàn toàn ở tầng OTel Collector trước khi gửi vào
- **Không có trace_id index**: Lookup theo trace_id phải scan theo time window — ảnh hưởng nếu window không được tune đúng
- **Community nhỏ hơn Jaeger**: ~415 GitHub stars (tính đến 6/2026), so với Jaeger ~21k stars
- **Không có Grafana Tempo API**: Chỉ implement Jaeger Query API, không phải Tempo API

## 7. Bảng so sánh tổng hợp

### 7.1 Kiến trúc & Tích hợp

| Tiêu chí | AWS X-Ray | GCP Cloud Trace | Alibaba ASM | Jaeger | VictoriaTraces |
|---|---|---|---|---|---|
| **Deployment model** | Fully managed SaaS | Fully managed SaaS | Managed + Istio mesh | Self-hosted | Self-hosted |
| **Instrumentation** | SDK / OTel agent | OTel agent / SDK | Sidecar auto (Envoy) | OTel / SDK | OTel / SDK |
| **Code change required** | Có (SDK setup) | Có (OTel setup) | Ít nhất (header prop) | Có (OTel setup) | Có (OTel setup) |
| **Service mesh required** | Không | Không | **Có (Istio)** | Không | Không |
| **Multi-cloud** | Hạn chế | Hạn chế | Hạn chế | **Fully supported** | **Fully supported** |
| **On-premise** | Không | Không | Không | **Có** | **Có** |
| **External storage needed** | N/A (managed) | N/A (managed) | N/A (managed) | **Có** (ES/CH/Cassandra) | **Không** (built-in) |

### 7.2 Tính năng Tracing

| Tính năng | AWS X-Ray | GCP Cloud Trace | Alibaba ASM | Jaeger | VictoriaTraces |
|---|---|---|---|---|---|
| **Distributed trace** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Service/Trace Map** | ✅ | ✅ (DAG) | ✅ (Mesh Topology) | ✅ | ✅ (via Jaeger API) |
| **Compare Traces** | ❌ | ❌ | ❌ | **✅ Built-in** | ✅ (qua Jaeger/Grafana) |
| **Sampling** | Rules-based | Config-based | % + CRD | Adaptive + Tail-based | OTel Collector only |
| **Custom tags** | ✅ | ✅ | ✅ (CRD) | ✅ | ✅ |
| **Tail-based sampling** | ❌ | ❌ | ❌ | **✅** | ❌ |
| **Adaptive sampling** | ❌ | ❌ | ❌ | **✅** | ❌ |
| **SLO integration** | Partial (CW Alarms) | Partial (SLO API) | **Built-in** | Thủ công | Thủ công |
| **AI/GenAI tracing** | Partial | **✅ Native** | ❌ | ❌ | ❌ |
| **Multitenancy** | IAM-based | IAM-based | Namespace-based | Header-based (v2) | AccountID/ProjectID |

### 7.3 Quan sát và Phân tích

| Tính năng | AWS X-Ray | GCP Cloud Trace | Alibaba ASM | Jaeger | VictoriaTraces |
|---|---|---|---|---|---|
| **UI/Console** | AWS Console | GCP Console | Alibaba Console | Jaeger UI (OSS) | Built-in UI + Jaeger UI |
| **SQL query on traces** | Insights API | **Observability Analytics** | ❌ | ❌ | ❌ |
| **BigQuery/Analytics export** | ❌ | **✅** | ❌ | ❌ | ❌ |
| **Logs correlation** | CloudWatch | Cloud Logging | SLS | Manual/Grafana | Manual/Grafana |
| **Metrics correlation** | CloudWatch | Cloud Monitoring | Prometheus/ARMS | Prometheus/SPM | Prometheus/Grafana |
| **Dashboard** | CloudWatch | Custom dashboards | Grafana | Grafana/SPM | Grafana (dashboard ID 24136) |

### 7.4 OpenTelemetry Compatibility

| | AWS X-Ray | GCP Cloud Trace | Alibaba ASM | Jaeger | VictoriaTraces |
|---|---|---|---|---|---|
| **OTLP receiver** | ✅ | ✅ | Qua Zipkin/B3 | **✅ Native** | **✅ Native** |
| **OTel Collector** | Exporter có sẵn | Exporter có sẵn | Thông qua Envoy | **Built-in (v2)** | Upstream (không built-in) |
| **W3C TraceContext** | ✅ | ✅ | Partial | ✅ | ✅ |
| **Jaeger Query API** | ❌ | ❌ | ❌ | **✅ Native** | **✅ Drop-in** |

## 8. So sánh chi tiết: Jaeger vs VictoriaTraces

Cả Jaeger và VictoriaTraces đều là open source, self-hosted, và nhận dữ liệu qua OTLP. Phần này so sánh trực tiếp các tính năng UI và vận hành quan trọng nhất.

### 8.1 Services Graph (System Architecture)

**Jaeger:**

Jaeger UI có tab **"System Architecture"** hiển thị dependency graph giữa các services, tự động xây dựng từ span relationships. Graph được render dưới dạng directed graph (DAG) cho thấy service nào gọi service nào.

- Graph tự động cập nhật từ trace data
- Node: service name; Edge: call relationship với số lượng call trên mỗi cạnh
- Hiển thị được trong Jaeger UI embedded mode
- Dữ liệu lấy từ `jaeger-spark-dependencies` (Spark job) hoặc service dependencies job trong collector

Jaeger UI hỗ trợ 2 kiểu layout cho service graph:

![Jaeger System Architecture — Force Directed Layout: frontend ở giữa, route/driver/customer/redis/mysql xung quanh với số call trên cạnh](images/3-jaeger-forced-service-maps.png)

*Force Directed Layout — frontend là focal service, các node tỏa ra theo lực hút/đẩy; số trên cạnh = tổng số call*

![Jaeger System Architecture — Hierarchical Layout: frontend và jaeger ở đỉnh, route/customer/driver ở giữa, mysql/redis-manual ở đáy](images/3-jaeger-hier-service-maps.png)

*Hierarchical Layout — hiển thị rõ ràng tầng gọi (call depth): tầng 1 → tầng 2 → tầng 3; phù hợp với hệ thống có cấu trúc phân lớp rõ ràng*

**VictoriaTraces:**

VictoriaTraces cung cấp endpoint `/select/jaeger/api/dependencies` — trả về service dependency graph dạng JSON tương thích với Jaeger Frontend. Background task trong VictoriaTraces tự động xây dựng service-to-service và service-to-database relationship từ spans.

Kết quả:
- Sử dụng **Jaeger Frontend** → hiển thị tab "System Architecture" giống hệt Jaeger gốc
- Sử dụng **Grafana** → dùng "Node Graph" panel để visualize dependency graph từ Jaeger datasource

| Tiêu chí | Jaeger | VictoriaTraces |
|---|---|---|
| **Service dependency graph** | ✅ Built-in (System Architecture tab) | ✅ Via Jaeger API `/dependencies` |
| **Grafana Node Graph** | ✅ (qua Jaeger datasource) | ✅ (qua Jaeger datasource) |
| **Tự động từ spans** | ✅ (Spark job hoặc collector) | ✅ (background task) |
| **Real-time vs batch** | Thường batch (Spark) | Background task (gần real-time hơn) |

---

### 8.2 Compare Traces (So sánh 2 Traces)

**Jaeger UI — Built-in Compare:**

Jaeger UI có tính năng **Compare** tích hợp sẵn: chọn 2 traces từ search results và xem side-by-side diff. Giao diện hiển thị:

- Các span chỉ có trong trace A (màu đỏ)
- Các span chỉ có trong trace B (màu xanh)
- Các span chung (màu xám), với highlight về latency difference
- Đặc biệt hữu ích để so sánh "trace lỗi" vs "trace thành công" hoặc "before vs after deploy"

**Bước 1 — Chọn traces để compare từ search results:**

![Jaeger Search: 4 traces được chọn (checkbox) với nút "Compare Traces" xuất hiện ở cuối danh sách](images/3-jaeger-select-traces-to-compare.png)

*Jaeger Search UI — tick checkbox vào các trace muốn compare, nút "Compare Traces" xuất hiện sau khi chọn từ 2 trace trở lên*

**Bước 2 — Compare view: DAG diff side-by-side:**

![Jaeger Compare: A (frontend GET /dispatch 757ms/39 spans) vs B (frontend GET /dispatch 692ms/40 spans), highlight node redis-manual GetDriver màu xanh lá (+1 span, +8%)](images/3-jaeger-traces-to-compare.png)

*Compare tab thực tế: trace A (757ms, 39 spans) vs trace B (692ms, 40 spans) — node `redis-manual: GetDriver` highlight xanh lá vì trace B có thêm 1 call (+8%) so với trace A*

**VictoriaTraces — Compare qua Grafana hoặc Jaeger Frontend:**

VictoriaTraces không có built-in compare trong UI riêng của mình. Tuy nhiên:

1. **Qua Jaeger Frontend**: Kết nối Jaeger Frontend vào VictoriaTraces API → dùng Compare tab của Jaeger UI bình thường
2. **Qua Grafana Explore**: Split panel — mở 2 trace song song trong 2 query panel, từ đó so sánh thủ công span-by-span

| Tiêu chí | Jaeger | VictoriaTraces |
|---|---|---|
| **Built-in compare UI** | **✅ Native** | ❌ (UI riêng chưa có) |
| **Compare qua Jaeger Frontend** | ✅ | ✅ (Jaeger API compatible) |
| **Compare qua Grafana** | ✅ (Explore split panel) | ✅ (Explore split panel) |
| **Diff highlighting** | **✅** (color-coded spans) | Chỉ qua Jaeger Frontend |

---

### 8.3 Trace Search UI

**Jaeger:**
- Scatter plot: trục X = thời gian, trục Y = duration → nhận diện latency spike trực quan
- Filter: service, operation, tags (key=value), duration range, limit
- Kết quả: danh sách trace với service, span count, thời gian, duration

**VictoriaTraces:**
- Built-in UI tại `/select/vmui` — giao diện đơn giản hơn Jaeger UI
- Jaeger-compatible search qua `/select/jaeger/api/traces` với cùng filter params
- **Enhanced tag filter**: hỗ trợ filter đồng thời theo `span.attr.*`, `resource.attr.*`, và `scope.attr.*` — Jaeger gốc chỉ có `span.tags`
- Khi dùng Jaeger Frontend hoặc Grafana: UX giống Jaeger hoàn toàn

| Tiêu chí | Jaeger | VictoriaTraces |
|---|---|---|
| **Scatter plot** | ✅ | ✅ (qua Jaeger Frontend) |
| **Filter by service/op/tag** | ✅ | ✅ |
| **Filter resource attributes** | Thông qua tags | **✅ Native (enhanced)** |
| **Filter scope attributes** | ❌ | **✅ Native (enhanced)** |
| **Built-in UI quality** | Tốt (Jaeger UI) | Cơ bản (vmui); tốt qua Jaeger Frontend |

---

### 8.4 Trace Detail View

**Jaeger:**
- **Gantt chart** với span hierarchy, color-coded theo service
- **Minimap** + zoom vào khoảng thời gian cụ thể
- Span detail: tags, logs, process info, references
- **Critical path** highlighting — tự động highlight path dài nhất
- Hỗ trợ **embedded mode** cho phép nhúng vào portal nội bộ

**VictoriaTraces:**
- Qua Jaeger Frontend: hiển thị đầy đủ Gantt chart, minimap, critical path — như Jaeger gốc
- Qua Grafana Jaeger datasource: trace detail với span timeline tích hợp trong Explore/Dashboard

| Tiêu chí | Jaeger | VictoriaTraces |
|---|---|---|
| **Gantt chart timeline** | ✅ | ✅ (qua Jaeger Frontend/Grafana) |
| **Critical path highlight** | ✅ | ✅ (qua Jaeger Frontend) |
| **Span tags/logs** | ✅ | ✅ |
| **Embedded mode** | ✅ | ✅ (Jaeger Frontend embed) |
| **Minimap** | ✅ | ✅ (qua Jaeger Frontend) |

---

### 8.5 Sampling

| Tiêu chí | Jaeger | VictoriaTraces |
|---|---|---|
| **Head-based sampling** | ✅ (probabilistic, rate-limiting) | ❌ (upstream OTel Collector) |
| **Tail-based sampling** | **✅ Built-in** | ❌ (OTel Collector Tail Sampling processor) |
| **Adaptive sampling** | **✅ Built-in** | ❌ |
| **Remote sampling config** | ✅ (Jaeger Collector API) | ❌ |

Đây là điểm yếu lớn nhất của VictoriaTraces so với Jaeger. Nếu cần tail-based sampling (giữ trace lỗi dù rate thấp), bắt buộc phải có OTel Collector với Tail Sampling processor trước VictoriaTraces.

---

### 8.6 Storage và Vận hành

| Tiêu chí | Jaeger | VictoriaTraces |
|---|---|---|
| **Storage backend** | ES, ClickHouse, Cassandra, Badger | **Self-contained (built-in)** |
| **External dependencies** | **Có** (phải deploy & manage) | Không |
| **Compression** | Phụ thuộc backend | **~10x built-in** |
| **Disk usage** | Phụ thuộc backend | ~3.27 GiB @ 10k spans/s/window |
| **RAM** | Phụ thuộc backend | **3.7x ít hơn Tempo** |
| **Horizontal scaling** | Scale Collector; storage tùy backend | Scale vtinsert/vtselect/vtstorage riêng biệt |
| **Multi-tier storage** | Phụ thuộc backend | **Tích hợp sẵn** (NVMe → HDD) |
| **Retention config** | Phụ thuộc backend | Flag đơn giản (`-retentionPeriod`) |


## 9. Kết luận: VictoriaTraces

### 9.1 Lý do chọn VictoriaTraces thay vì Jaeger

| Tiêu chí | Jaeger | VictoriaTraces | Ưu thế |
|---|---|---|---|
| **External storage** | Bắt buộc (ES/ClickHouse/Cassandra) | Không cần | VictoriaTraces đơn giản hơn đáng kể về ops |
| **RAM @ 10k spans/s** | ~4.6 GiB (với Tempo reference) | ~1.15 GiB | VictoriaTraces tiết kiệm **3.7x** |
| **CPU @ 10k spans/s** | ~2.0 vCPU (Tempo) | ~0.50 vCPU | VictoriaTraces tiết kiệm **2.6x** |
| **Disk compression** | Phụ thuộc backend | ~10x built-in | VictoriaTraces nhỏ hơn ~44% |
| **Jaeger UI compatibility** | Native | Drop-in API | Không cần thay đổi frontend |
| **Grafana compatibility** | Có (Jaeger datasource) | Có (Jaeger datasource) | Tương đương |
| **Ops complexity** | Cao (quản lý storage riêng) | Thấp (all-in-one) | VictoriaTraces ít component hơn |

**Điểm đánh đổi cần chấp nhận:** VictoriaTraces hiện tại chưa có tail-based sampling và adaptive sampling built-in. Nếu cần các tính năng này, bắt buộc phải thêm **OTel Collector với Tail Sampling processor** phía trước VictoriaTraces — đây là kiến trúc tiêu chuẩn và được khuyến nghị chính thức.

### 9.2 Kiến trúc khuyến nghị

```
[Applications]
      |
      | OTLP gRPC/HTTP
      v
[OpenTelemetry Collector]          <- Tail-based sampling, batching, routing
      |
      | OTLP
      v
[VictoriaTraces]                   <- Storage, query, retention management
      |
      +---> /select/jaeger/        <- Jaeger Frontend (search, compare, graph)
      +---> /select/vmui           <- Built-in UI
      +---> Grafana                <- Dashboard, alerting, correlation với metrics/logs
```

**Cho môi trường production:**
- Deploy **VictoriaTraces cluster** (vtinsert + vtstorage + vtselect) để horizontal scale
- Dùng **vmauth** để phân quyền multitenancy theo team/project
- Cấu hình **multi-tier storage**: NVMe cho hot data (7 ngày), HDD cho warm data (30–90 ngày)
- Import Grafana dashboard ID **24136** để monitor VictoriaTraces

---

*Báo cáo tham khảo tài liệu chính thức từ:*
- *[AWS X-Ray Developer Guide](https://docs.aws.amazon.com/xray/latest/devguide/aws-xray.html)*
- *[Google Cloud Trace - Finding Traces](https://docs.cloud.google.com/trace/docs/finding-traces)*
- *[Alibaba Cloud ASM Observability Overview](https://www.alibabacloud.com/help/en/asm/sidecar/observable-overview)*
- *[Jaeger v2.19 Architecture](https://www.jaegertracing.io/docs/2.19/architecture/)*
- *[VictoriaTraces GitHub](https://github.com/VictoriaMetrics/VictoriaTraces)*
- *[VictoriaTraces Docs](https://docs.victoriametrics.com/victoriatraces/)*
- *[VictoriaMetrics Blog — Distributed Tracing with VictoriaLogs](https://victoriametrics.com/blog/dev-note-distributed-tracing-with-victorialogs/)*
