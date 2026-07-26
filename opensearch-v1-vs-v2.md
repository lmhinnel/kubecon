# OpenSearch v1 vs v2 vs v3

## Summary

| | v1 | v2 | v3 |
|---|---|---|---|
| Lucene | Older Lucene | Lucene 9.1 — perf + new capabilities | Lucene 10 — async I/O fetch, segment-partition search parallelism |
| Runtime | — | — | Requires JVM 21 minimum (virtual threads, pattern-matching switch) |
| Terminology | Legacy naming | Inclusive-terminology rename (e.g. master → cluster manager) | — |
| Breaking API changes | — | Notifications plugin added, changed the Destination API | Java Security Manager removed; JS client requires strict (non-camelCase) params, drops Node <14 |
| Performance | Baseline | Incremental gains | Up to 8.4x faster than v1 in some benchmarks |
| Compatibility | Breaking changes only land on major versions; minor versions within a major are cross-compatible | Same policy | Wire-compatible with the last 2.x minor for in-place upgrade; index data still needs special handling across majors |
| Status | **EOL 2025-05-06** — no more security patches | Maintenance mode (bug fixes + security patches only) | Actively developed — current release line (3.7.0 as of writing) |

## Which to use

**v3.** v1 is unsupported, v2 only gets patches, and v3 is where new features and the performance work land — plus it's a straightforward in-place upgrade from the last 2.x minor.

## What this repo already does

`helmfile.yaml` pins `opensearch/opensearch` and `opensearch/opensearch-dashboards` at chart **3.7.0**, which deploys OpenSearch app version 3.7.0 — already on v3. No action needed; this comparison is here for context if you ever see older OpenSearch clusters/docs referencing v1 or v2 config.

## Sources

- [OpenSearch 2.0 is now available! (opensearch.org)](https://opensearch.org/blog/opensearch-2-0-is-now-available/)
- [OpenSearch version 3.0: New features, breaking changes from Apache Lucene 10 (opensearch.org)](https://opensearch.org/blog/opensearch-3-0-what-to-expect/)
- [Breaking changes — OpenSearch Documentation](https://docs.opensearch.org/latest/breaking-changes/)
- [OpenSearch | endoflife.date](https://endoflife.date/opensearch)
- [OpenSearch End of Life (EOL) Dates and End of Support (EOS) Dates](https://eosl.date/eol/product/opensearch/)
