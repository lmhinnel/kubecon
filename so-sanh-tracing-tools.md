# So Sánh Công Cụ Distributed Tracing: AWS X-Ray, Google Cloud Trace, Alibaba Cloud ASM & Jaeger

## Mục lục

1. [Tổng quan](#1-tổng-quan)
2. [AWS X-Ray](#2-aws-x-ray)
3. [Google Cloud Trace](#3-google-cloud-trace)
4. [Alibaba Cloud ASM Tracing](#4-alibaba-cloud-asm-tracing)
5. [Jaeger (Open Source)](#5-jaeger-open-source)
6. [Bảng so sánh tổng hợp](#6-bảng-so-sánh-tổng-hợp)

## 1. Tổng quan

Distributed tracing là trụ cột thứ ba của observability (cùng với metrics và logs), cho phép theo dõi luồng request xuyên suốt các microservice. Dưới đây là so sánh chi tiết bốn công cụ phổ biến nhất hiện nay: ba managed service từ các cloud provider lớn và một giải pháp open source hàng đầu.

| Tiêu chí | AWS X-Ray | GCP Cloud Trace | Alibaba ASM | Jaeger |
|---|---|---|---|---|
| Loại | Managed (AWS) | Managed (GCP) | Managed (Alibaba) | Open Source (CNCF) |
| License | Proprietary | Proprietary | Proprietary | Apache 2.0 |
| Chuẩn hỗ trợ | OpenTelemetry, X-Ray SDK | OpenTelemetry, OTLP | B3, W3C, Zipkin | OTLP, Jaeger, Zipkin, Kafka |
| Chi phí | Theo trace ingested | Theo span ingested | Theo usage | Tự host (infra cost) |

---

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

---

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

---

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

---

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

![Jaeger Search Traces: scatter plot timeline, form lọc theo service/operation/tag, danh sách trace](https://www.jaegertracing.io/img/frontend-ui/embed-search-traces.png)

*Nguồn: Jaeger v2.19 Docs - Giao diện tìm kiếm trace với scatter plot timeline và danh sách kết quả*

Màn hình search gồm:
- **Scatter plot**: Trục X là thời gian, trục Y là duration — nhận diện latency spike trực quan
- **Filter panel**: Lọc theo service, operation, tags, duration range, giới hạn số trace trả về
- **Trace list**: Tên service, số span, thời gian, duration — click để xem chi tiết

**Trace Detail View — Phân tích chi tiết trace:**

![Jaeger Trace View: Gantt chart timeline của spans với expand/collapse và minimap](https://www.jaegertracing.io/img/frontend-ui/embed-trace-view.png)

*Nguồn: Jaeger v2.19 Docs - Trace detail view với Gantt chart và span hierarchy*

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

---

## 6. Bảng so sánh tổng hợp

### 6.1 Kiến trúc & Tích hợp

| Tiêu chí | AWS X-Ray | GCP Cloud Trace | Alibaba ASM | Jaeger |
|---|---|---|---|---|
| **Deployment model** | Fully managed SaaS | Fully managed SaaS | Managed + Istio mesh | Self-hosted |
| **Instrumentation** | SDK / OTel agent | OTel agent / SDK | Sidecar auto (Envoy) | OTel / SDK |
| **Code change required** | Có (SDK setup) | Có (OTel setup) | Ít nhất (header prop) | Có (OTel setup) |
| **Service mesh required** | Không | Không | **Có (Istio)** | Không |
| **Multi-cloud** | Hạn chế | Hạn chế | Hạn chế | **Fully supported** |
| **On-premise** | Không | Không | Không | **Có** |

### 6.2 Tính năng Tracing

| Tính năng | AWS X-Ray | GCP Cloud Trace | Alibaba ASM | Jaeger |
|---|---|---|---|---|
| **Distributed trace** | ✅ | ✅ | ✅ | ✅ |
| **Service/Trace Map** | ✅ | ✅ (DAG) | ✅ (Mesh Topology) | ✅ |
| **Sampling** | Rules-based | Config-based | % + CRD | Adaptive + Tail-based |
| **Custom tags** | ✅ | ✅ | ✅ (CRD) | ✅ |
| **Tail-based sampling** | ❌ | ❌ | ❌ | ✅ |
| **Adaptive sampling** | ❌ | ❌ | ❌ | ✅ |
| **SLO integration** | Partial (CW Alarms) | Partial (SLO API) | **Built-in** | Thủ công |
| **AI/GenAI tracing** | Partial | **✅ Native** | ❌ | ❌ |

### 6.3 Quan sát và Phân tích

| Tính năng | AWS X-Ray | GCP Cloud Trace | Alibaba ASM | Jaeger |
|---|---|---|---|---|
| **UI/Console** | AWS Console | GCP Console | Alibaba Console | Jaeger UI (OSS) |
| **SQL query on traces** | Insights API | **Observability Analytics** | ❌ | ❌ |
| **BigQuery/Analytics export** | ❌ | **✅** | ❌ | ❌ |
| **Logs correlation** | CloudWatch | Cloud Logging | SLS | Manual/Grafana |
| **Metrics correlation** | CloudWatch | Cloud Monitoring | Prometheus/ARMS | Prometheus/SPM |
| **Dashboard** | CloudWatch | Custom dashboards | Grafana | Grafana/SPM |

### 6.4 OpenTelemetry Compatibility

| | AWS X-Ray | GCP Cloud Trace | Alibaba ASM | Jaeger |
|---|---|---|---|---|
| **OTLP receiver** | ✅ | ✅ | Qua Zipkin/B3 | **✅ Native** |
| **OTel Collector** | Exporter có sẵn | Exporter có sẵn | Thông qua Envoy | **Built-in (v2)** |
| **W3C TraceContext** | ✅ | ✅ | Partial | ✅ |

---

*Báo cáo tham khảo tài liệu chính thức từ:*
- *[AWS X-Ray Developer Guide](https://docs.aws.amazon.com/xray/latest/devguide/aws-xray.html)*
- *[Google Cloud Trace - Finding Traces](https://docs.cloud.google.com/trace/docs/finding-traces)*
- *[Alibaba Cloud ASM Observability Overview](https://www.alibabacloud.com/help/en/asm/sidecar/observable-overview)*
- *[Jaeger v2.19 Architecture](https://www.jaegertracing.io/docs/2.19/architecture/)*
